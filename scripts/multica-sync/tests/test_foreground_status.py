"""Tests for setup_wizard --foreground validation and --mode status health display."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import setup_wizard


class ForegroundAndHealthStatusTests(unittest.TestCase):
    def test_failed_status_reports_process_state_before_error_without_write_warning(self):
        for running, state, label in ((True, 'error', 'Bridge: running (unhealthy)'),
                                       (False, 'error', 'Bridge: stopped (unhealthy)'),
                                       (False, 'crashed', 'Bridge: stopped (crashed)')):
            with self.subTest(running=running), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                runtime = root / '.cache/bridge.local.runtime'
                runtime.mkdir(parents=True)
                (runtime / 'process.lock').write_bytes(b'0')
                (runtime / 'health.json').write_text(json.dumps({'status': state}), encoding='utf-8')
                api = SimpleNamespace(is_running=mock.Mock(return_value=running))
                out = io.StringIO()
                with mock.patch.object(setup_wizard, 'run_child', side_effect=setup_wizard.ChildError('bridge status', 'command', 1)), \
                     mock.patch.object(setup_wizard, 'safe_target'), \
                     mock.patch.object(setup_wizard, 'load_bridge_module', return_value=api), \
                     redirect_stdout(out), mock.patch('sys.stderr', out):
                    code = setup_wizard.main(['--mode', 'status', '--output-lang', 'en'], root=root)
                text = out.getvalue()
                self.assertEqual(code, 1)
                self.assertTrue(text.startswith(label), text)
                self.assertLess(text.index(label), text.index('bridge status (exit 1)'))
                self.assertIn('counts unavailable', text)
                self.assertNotIn('Completed stages', text)
                self.assertNotIn('write', text)
                self.assertNotIn('Tasks: pending', text)

    def test_failed_status_does_not_trust_stale_health_when_process_probe_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runtime = root / '.cache/bridge.local.runtime'
            runtime.mkdir(parents=True)
            (runtime / 'process.lock').write_bytes(b'0')
            (runtime / 'health.json').write_text('{"status":"ok"}', encoding='utf-8')
            wizard = object.__new__(setup_wizard.Wizard)
            wizard.root = root
            wizard.console = setup_wizard.Console('en')
            api = SimpleNamespace(is_running=mock.Mock(side_effect=OSError()))
            out = io.StringIO()
            with mock.patch.object(setup_wizard, 'load_bridge_module', return_value=api), \
                 mock.patch.object(setup_wizard, 'safe_target'), redirect_stdout(out):
                wizard.failed_bridge_status(root / '.cache/bridge.local.json')
            api.is_running.assert_called_once_with(runtime)
            self.assertTrue(out.getvalue().startswith('Bridge: unknown'))
            self.assertNotIn('Health: ok', out.getvalue())

    def test_failed_status_without_runtime_reports_stopped_without_creating_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            wizard = object.__new__(setup_wizard.Wizard)
            wizard.root = Path(tmp)
            wizard.console = setup_wizard.Console('en')
            api = SimpleNamespace(is_running=mock.Mock())
            out = io.StringIO()
            with mock.patch.object(setup_wizard, 'load_bridge_module', return_value=api), \
                 mock.patch.object(setup_wizard, 'safe_target'), redirect_stdout(out):
                wizard.failed_bridge_status(wizard.root / '.cache/bridge.local.json')
            self.assertTrue(out.getvalue().startswith('Bridge: stopped'))
            api.is_running.assert_not_called()
            self.assertEqual(list(wizard.root.iterdir()), [])

    def test_foreground_argument_validation(self):
        parser = setup_wizard.parser(output_lang='en')
        # Valid combinations
        for argv in (
            ['--mode', 'start', '--foreground'],
            ['--mode', 'start', '--start-bridge', '--foreground'],
            ['--mode', 'start', '--start-daemon', '--start-bridge', '--foreground'],
            ['--mode', 'run', '--start-bridge', '--foreground'],
        ):
            args = parser.parse_args(argv)
            setup_wizard.validate_args(args)
        # Invalid combinations
        for argv in (
            ['--foreground'],
            ['--mode', 'status', '--foreground'],
            ['--mode', 'stop', '--foreground'],
            ['--mode', 'run', '--foreground'],
            ['--mode', 'run', '--no-bridge', '--start-bridge', '--foreground'],
            ['--mode', 'start', '--start-daemon', '--foreground'],
            ['--mode', 'bridge-config', '--foreground'],
        ):
            args = parser.parse_args(argv)
            with self.assertRaises(setup_wizard.SetupError, msg=f'should reject {argv}'):
                setup_wizard.validate_args(args)

    def test_degraded_status_explains_held_tasks_in_both_languages(self):
        for lang, label in [('en', 'Held tasks: 1'), ('chs', '受阻任务: 1')]:
            wizard = object.__new__(setup_wizard.Wizard)
            wizard.console = setup_wizard.Console(lang)
            buf = io.StringIO()
            with redirect_stdout(buf):
                wizard.show_bridge_status({'running': True, 'pending': 1, 'synced': 4},
                                          {'status': 'degraded', 'task_warnings': 1, 'consecutive_failures': 0})
            self.assertIn(label, buf.getvalue())
            self.assertIn('flush', buf.getvalue())
            self.assertNotIn('CLI failed', buf.getvalue())

    def test_show_bridge_status_prints_health_details(self):
        wizard = object.__new__(setup_wizard.Wizard)
        wizard.console = setup_wizard.Console('en')
        status = {'running': False, 'pending': 2, 'synced': 1}
        health = {
            'status': 'crashed',
            'last_heartbeat_at': '2026-12-07T02:00:00+00:00',
            'consecutive_failures': 3,
            'last_error': 'Crashed (RuntimeError)',
        }
        buf = io.StringIO()
        with redirect_stdout(buf):
            wizard.show_bridge_status(status, health)
        out = buf.getvalue()
        self.assertIn('Bridge: stopped', out)
        self.assertIn('Tasks: pending 2 / synced 1', out)
        self.assertIn('Health: crashed', out)
        expected = datetime.fromisoformat(health['last_heartbeat_at']).astimezone().isoformat()
        self.assertIn('Last heartbeat: ' + expected, out)
        self.assertIn('Consecutive failures: 3', out)
        self.assertIn('Last error: Crashed (RuntimeError)', out)

    def test_heartbeat_uses_system_timezone_in_both_languages(self):
        for lang, label in (('chs', '最近心跳: '), ('en', 'Last heartbeat: ')):
            for offset in (8, -5):
                for stamp in ('2026-12-07T23:00:00.123456+00:00', '2026-12-07T23:00:00.123456Z'):
                    with self.subTest(lang=lang, offset=offset, stamp=stamp):
                        wizard = object.__new__(setup_wizard.Wizard)
                        wizard.console = setup_wizard.Console(lang)
                        local = datetime(2026, 12, 7, 23, microsecond=123456, tzinfo=timezone.utc).astimezone(
                            timezone(timedelta(hours=offset)))
                        parsed = mock.Mock()
                        parsed.astimezone.return_value = local
                        out = io.StringIO()
                        with mock.patch.object(setup_wizard, 'datetime') as clock, redirect_stdout(out):
                            clock.fromisoformat.return_value = parsed
                            wizard.show_bridge_status({'running': True}, {'last_heartbeat_at': stamp})
                        clock.fromisoformat.assert_called_once_with('2026-12-07T23:00:00.123456+00:00')
                        parsed.astimezone.assert_called_once_with()
                        self.assertIn(label + local.isoformat(), out.getvalue())

    def test_heartbeat_preserves_invalid_or_naive_timestamps(self):
        wizard = object.__new__(setup_wizard.Wizard)
        wizard.console = setup_wizard.Console('en')
        for stamp in ('unknown', '2026-12-07T02:00:00'):
            with self.subTest(stamp=stamp), redirect_stdout(io.StringIO()) as out:
                wizard.show_bridge_status({'running': True}, {'last_heartbeat_at': stamp})
                self.assertIn('Last heartbeat: ' + stamp, out.getvalue())

    def test_services_foreground_runs_bridge_run_directly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wizard = object.__new__(setup_wizard.Wizard)
            wizard.root = root
            wizard.console = setup_wizard.Console('en')
            wizard.python = sys.executable
            wizard.bridge_script = root / 'bridge.py'
            wizard.bridge_path = root / '.cache' / 'bridge.local.json'
            wizard.legacy_bridge_path = root / 'legacy.json'
            wizard.env = {}
            wizard.cli = SimpleNamespace(path='multica.exe')
            wizard.completed = []
            wizard.bridge_status = mock.Mock(return_value={'running': False, 'pending': 0, 'synced': 0})
            called = []

            def fake_run(cmd, env=None):
                called.append(cmd)
                return SimpleNamespace(returncode=0)

            with mock.patch.object(setup_wizard.local_state, 'migrate_bridge'), \
                 mock.patch.object(setup_wizard.subprocess, 'run', side_effect=fake_run):
                wizard.services(daemon=False, bridge=True, foreground=True)

            self.assertEqual(len(called), 1)
            self.assertIn('run', called[0])
            self.assertNotIn('start', called[0])
            self.assertIn('bridge stopped', wizard.completed)


if __name__ == '__main__':
    unittest.main()
