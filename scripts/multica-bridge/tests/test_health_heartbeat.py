"""Tests for bridge health.json tracking, foreground heartbeats, and background notifications."""
import io
import json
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


if __name__ == "__main__":
    unittest.main()
