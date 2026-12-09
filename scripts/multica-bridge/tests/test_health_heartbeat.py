"""Tests for bridge health.json tracking, foreground heartbeats, and background notifications."""
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bridge as bridge_mod


class FakeBridge:
    def __init__(self, outcomes, stop_file):
        self.outcomes = list(outcomes)
        self.stop_file = stop_file
        self.state = {"mappings": {"s1": {"phase": "assigned"}, "s2": {"phase": "synced"}}}
        self.cli = SimpleNamespace(path="fake-cli")

    def preflight(self):
        return None

    def cycle(self):
        action = self.outcomes.pop(0) if self.outcomes else "ok"
        if not self.outcomes:
            self.stop_file.touch()
        if isinstance(action, Exception):
            raise action
        self.task_warnings = {'count': 1 if action == 'held' else 0}


class HealthAndHeartbeatTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.config_path = self.base / "bridge.local.json"
        self.runtime = self.base / "bridge.local.runtime"
        self.runtime.mkdir()
        self.config = {"poll_seconds": 1, "timeout_seconds": 5, "cli_path": "fake-cli"}

    def _run_worker(self, mode, outcomes, background=False):
        stop_file = self.runtime / "stop"
        fake = FakeBridge(outcomes, stop_file)
        args = SimpleNamespace(mode=mode, cli_path="fake-cli", nonce="test-nonce")
        stdout_buf, stderr_buf = io.StringIO(), io.StringIO()
        notifications = []

        def factory(*_a, **_kw):
            return fake

        with mock.patch.object(bridge_mod, "Bridge", side_effect=factory), \
             mock.patch.object(bridge_mod, "CLI", return_value=fake.cli), \
             mock.patch.object(bridge_mod, "notify_user", side_effect=lambda t, m: notifications.append((t, m))), \
             mock.patch.object(bridge_mod.time, "sleep", return_value=None), \
             redirect_stdout(stdout_buf), redirect_stderr(stderr_buf):
            bridge_mod.worker(args, self.config_path, self.config, self.runtime, background=background)
        return stdout_buf.getvalue(), stderr_buf.getvalue(), notifications, bridge_mod.read_health(self.runtime)

    def test_foreground_emits_heartbeat_error_recovery_and_writes_health(self):
        err = bridge_mod.BridgeError("Auth failed for 12345678-1234-1234-1234-123456789abc.")
        out, err_out, notifications, health = self._run_worker("run", [err, "ok"], background=False)
        self.assertIn("Bridge started in foreground", out)
        self.assertIn("RECOVERED | pending=1 synced=1", out)
        self.assertIn("STOPPED", out)
        self.assertIn("ERROR (x1): Auth failed for [id].", err_out)
        self.assertNotIn("12345678-1234-1234-1234-123456789abc", err_out)
        self.assertEqual(notifications, [])
        self.assertIsNotNone(health)
        self.assertEqual(health["mode"], "foreground")
        self.assertEqual(health["status"], "stopped")
        self.assertEqual(health["consecutive_failures"], 0)
        self.assertIsNotNone(health["last_ok_at"])
        self.assertIsNotNone(health["stopped_at"])

    def test_held_tasks_are_degraded_without_failure_storm_and_notify_once(self):
        out, errors, notices, health = self._run_worker('run', ['held', 'held'], background=True)
        self.assertIn('DEGRADED', out)
        self.assertEqual(errors, '')
        self.assertEqual(health['consecutive_failures'], 0)
        self.assertEqual(health['task_warnings'], 1)
        self.assertIsNone(health['last_error'])
        self.assertEqual(len(notices), 1)
        self.assertIn('Attention', notices[0][0])

    def test_unavailable_task_recovery_clears_warning_and_notifies_once(self):
        _, _, notices, health = self._run_worker('run', ['held', 'held', 'ok', 'ok'], background=True)
        self.assertEqual(len(notices), 2)
        self.assertIn('recovered', notices[-1][1])
        self.assertEqual(health['task_warnings'], 0)
        self.assertIsNone(health['warning'])

    def test_start_delegates_remote_work_to_worker_and_waits_for_matching_ready(self):
        args = SimpleNamespace(cli_path="fake-cli")
        child = mock.Mock()
        child.poll.return_value = None
        ready = self.runtime / 'ready.json'
        # A stale or foreign handshake must never count as successful startup.
        def spawn(command, **kwargs):
            self.assertFalse(ready.exists())
            self.nonce = command[command.index('--nonce') + 1]
            bridge_mod.atomic_json(ready, {'nonce': 'foreign'})
            return child

        def publish_ready(_):
            bridge_mod.atomic_json(ready, {'nonce': self.nonce})

        bridge_mod.atomic_json(ready, {'nonce': 'stale'})
        with mock.patch.object(bridge_mod, 'CLI', return_value=SimpleNamespace(path='fake-cli')), \
             mock.patch.object(bridge_mod, 'Bridge') as factory, \
             mock.patch.object(bridge_mod, 'is_running', side_effect=[False, True]), \
             mock.patch.object(bridge_mod.subprocess, 'Popen', side_effect=spawn), \
             mock.patch.object(bridge_mod.time, 'sleep', side_effect=publish_ready) as sleep, \
             redirect_stdout(io.StringIO()) as output:
            bridge_mod.start(args, self.config_path, self.config, self.runtime)
        factory.assert_not_called()  # No duplicate remote preflight or task scan.
        sleep.assert_called_once()
        self.assertIn('Background bridge started', output.getvalue())

    def test_start_rejects_worker_exit_before_ready(self):
        child = mock.Mock()
        child.poll.return_value = 1
        with mock.patch.object(bridge_mod, 'CLI', return_value=SimpleNamespace(path='fake-cli')), \
             mock.patch.object(bridge_mod, 'is_running', return_value=False), \
             mock.patch.object(bridge_mod.subprocess, 'Popen', return_value=child), \
             self.assertRaisesRegex(bridge_mod.BridgeError, 'exited during startup'):
            bridge_mod.start(SimpleNamespace(cli_path='fake-cli'), self.config_path, self.config, self.runtime)

    def test_failed_worker_preflight_never_publishes_ready_or_processes_tasks(self):
        fake = mock.Mock()
        fake.preflight.side_effect = bridge_mod.BridgeError('Workspace identity changed.')
        args = SimpleNamespace(mode='_worker', cli_path='fake-cli', nonce='test-nonce')
        with mock.patch.object(bridge_mod, 'Bridge', return_value=fake), \
             mock.patch.object(bridge_mod, 'CLI'), \
             self.assertRaisesRegex(bridge_mod.BridgeError, 'Workspace identity changed'):
            bridge_mod.worker(args, self.config_path, self.config, self.runtime, background=True)
        fake.preflight.assert_called_once()
        fake.cycle.assert_not_called()
        self.assertFalse((self.runtime / 'ready.json').exists())

    def test_worker_preflight_precedes_ready_and_first_real_cycle(self):
        fake = mock.Mock()
        ready = self.runtime / 'ready.json'
        def preflight():
            self.assertFalse(ready.exists())
        def cycle():
            self.assertEqual(bridge_mod.read_json(ready)['nonce'], 'test-nonce')
            (self.runtime / 'stop').touch()
        fake.preflight.side_effect = preflight
        fake.cycle.side_effect = cycle
        args = SimpleNamespace(mode='_worker', cli_path='fake-cli', nonce='test-nonce')
        with mock.patch.object(bridge_mod, 'Bridge', return_value=fake), \
             mock.patch.object(bridge_mod, 'CLI'):
            bridge_mod.worker(args, self.config_path, self.config, self.runtime, background=True)
        fake.preflight.assert_called_once()
        fake.cycle.assert_called_once_with()

    def test_background_deduplicates_notifications_and_notifies_recovery(self):
        err = bridge_mod.BridgeError("Shared intake Agent instructions/binding changed; writes held.")
        _out, _err_out, notifications, health = self._run_worker(
            "_worker", [err, err, err, "ok"], background=True
        )
        # First failure does not alert; 2nd triggers once; 3rd deduplicated; 4th recovery alerts once.
        self.assertEqual(len(notifications), 2)
        self.assertIn("Error", notifications[0][0])
        self.assertIn("x2", notifications[0][1])
        self.assertIn("recovered", notifications[1][1].lower())
        self.assertEqual(health["mode"], "background")
        self.assertEqual(health["status"], "stopped")
        self.assertEqual(health["consecutive_failures"], 0)

    def test_background_crash_writes_crashed_health_and_notifies(self):
        stop_file = self.runtime / "stop"
        fake = FakeBridge([RuntimeError("boom")], stop_file)
        args = SimpleNamespace(mode="_worker", cli_path="fake-cli", nonce="test-nonce")
        notifications = []
        with mock.patch.object(bridge_mod, "Bridge", return_value=fake), \
             mock.patch.object(bridge_mod, "CLI", return_value=fake.cli), \
             mock.patch.object(bridge_mod, "notify_user", side_effect=lambda t, m: notifications.append((t, m))):
            with self.assertRaises(RuntimeError):
                bridge_mod.worker(args, self.config_path, self.config, self.runtime, background=True)
        health = bridge_mod.read_health(self.runtime)
        self.assertEqual(health["status"], "crashed")
        self.assertIn("RuntimeError", health["last_error"])
        self.assertEqual(len(notifications), 1)
        self.assertIn("Crashed", notifications[0][0])

    def test_start_tolerates_transient_ready_read_errors_and_non_dict(self):
        args = SimpleNamespace(cli_path="fake-cli")
        child = mock.Mock()
        child.poll.return_value = None
        ready = self.runtime / 'ready.json'

        def spawn(command, **kwargs):
            self.nonce = command[command.index('--nonce') + 1]
            ready.write_text('[]', encoding='utf-8')
            return child

        step = [0]

        def on_sleep(_):
            step[0] += 1
            if step[0] == 1:
                ready.write_text('{partial', encoding='utf-8')
            else:
                bridge_mod.atomic_json(ready, {'nonce': self.nonce})

        with mock.patch.object(bridge_mod, 'CLI', return_value=SimpleNamespace(path='fake-cli')), \
             mock.patch.object(bridge_mod, 'is_running', side_effect=[False, True]), \
             mock.patch.object(bridge_mod.subprocess, 'Popen', side_effect=spawn), \
             mock.patch.object(bridge_mod.time, 'sleep', side_effect=on_sleep), \
             redirect_stdout(io.StringIO()):
            bridge_mod.start(args, self.config_path, self.config, self.runtime)
        self.assertEqual(step[0], 2)

    def test_worker_tolerates_transient_permission_error_unlinking_flush(self):
        stop_file = self.runtime / "stop"
        flush_file = self.runtime / "flush"
        flush_file.touch()
        fake = FakeBridge(["ok"], stop_file)
        fake.invalidate_change_probe = mock.Mock()
        args = SimpleNamespace(mode="once", cli_path="fake-cli", nonce="test-nonce")
        real_unlink = Path.unlink

        def flaky_unlink(path_self, *a, **kw):
            if path_self == flush_file:
                raise PermissionError("locked by flush")
            return real_unlink(path_self, *a, **kw)

        with mock.patch.object(bridge_mod, "Bridge", return_value=fake), \
             mock.patch.object(bridge_mod, "CLI", return_value=fake.cli), \
             mock.patch.object(Path, "unlink", flaky_unlink):
            bridge_mod.worker(args, self.config_path, self.config, self.runtime, background=False)
        fake.invalidate_change_probe.assert_called_once()

    def test_notify_user_uses_windows_env_vars_and_reaps_finished_procs(self):
        proc1 = mock.Mock()
        proc1.poll.return_value = 0
        proc2 = mock.Mock()
        proc2.poll.return_value = None
        bridge_mod._NOTIFY_PROCS[:] = []
        with mock.patch.dict(os.environ, {}, clear=True), \
             mock.patch.object(bridge_mod.os, "name", "nt"), \
             mock.patch.object(bridge_mod.subprocess, "Popen", side_effect=[proc1, proc2]) as popen:
            bridge_mod.notify_user("Title ‘smart’ 'quote'", "Body ’inject‘")
            cmd = popen.call_args.args[0]
            env = popen.call_args.kwargs["env"]
            self.assertNotIn("smart", cmd[-1])
            self.assertNotIn("inject", cmd[-1])
            self.assertIn("$env:MULTICA_NOTIFY_TITLE", cmd[-1])
            self.assertIn("$env:MULTICA_NOTIFY_MESSAGE", cmd[-1])
            self.assertEqual(env["MULTICA_NOTIFY_TITLE"], "Title ‘smart’ 'quote'")
            self.assertEqual(env["MULTICA_NOTIFY_MESSAGE"], "Body ’inject‘")
            bridge_mod.notify_user("Second", "Message")
        proc1.poll.assert_called_once()
        self.assertEqual(bridge_mod._NOTIFY_PROCS, [proc2])
        bridge_mod._NOTIFY_PROCS[:] = []


if __name__ == "__main__":
    unittest.main()
