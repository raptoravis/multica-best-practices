"""Guidance contract checks plus a complete native-CLI bilingual replay."""
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_guidance as guidance


class ServiceGuardTests(unittest.TestCase):
    def test_daily_commands_distinguish_optional_setup_and_daemon(self):
        output = '\n'.join([
            'python multica-setup.py --mode run --bridge',
            'python multica-setup.py --mode start --start-bridge',
            'python multica-setup.py --mode start --start-daemon --start-bridge',
            'python multica-setup.py --mode run',
        ])
        self.assertEqual(guidance.printed_command(output, 'run', 'chs', bridge=True),
                         ['--mode','run','--bridge'])
        self.assertEqual(guidance.printed_command(output, 'start', 'chs'),
                         ['--mode','start','--start-bridge'])
        self.assertIn('--start-daemon', guidance.printed_command(output, 'start', 'chs', daemon=True))

    def test_windows_and_posix_services_are_intercepted(self):
        for cli, script, spelling in (
                ('C:/fixture/bin/multica.exe', 'C:/fixture/scripts/multica-bridge/bridge.py',
                 'c:\\fixture\\scripts\\multica-bridge\\bridge.py'),
                ('/fixture/bin/multica', '/fixture/scripts/multica-bridge/bridge.py',
                 '/fixture/scripts/multica-bridge/bridge.py')):
            with self.subTest(cli=cli):
                delegate = Mock(return_value='native dry-run passed')
                guard = guidance.ServiceGuard(cli, script, delegate)
                self.assertEqual(guard([cli, 'daemon', 'status', '--output', 'json']), {'status': 'stopped'})
                guard([cli, 'daemon', 'start'])
                self.assertEqual(guard([cli, 'daemon', 'status', '--output', 'json']), {'status': 'running'})
                guard([sys.executable, spelling, 'start', '--config', 'fixture.json'])
                self.assertTrue(guard.bridge)
                self.assertEqual(delegate.call_args.args[0],
                                 [sys.executable, spelling, 'dry-run', '--config', 'fixture.json'])
                self.assertEqual(guard([sys.executable, spelling, 'status']), {'running': True})
                delegate.assert_called_once()

    def test_unknown_launches_and_all_stops_never_reach_delegate(self):
        for command in (
                ['/unknown/multica', 'daemon', 'start'],
                ['C:\\unknown\\bridge.py', 'start'],
                [sys.executable, '/unknown/bridge.py', 'start'],
                [sys.executable, 'C:\\unknown\\multica-bridge\\bridge.py', 'start'],
                [sys.executable, '/fixture/bridge.py', 'stop'],
                [sys.executable, '/fixture/bridge.py', 'run'],
                [sys.executable, '/fixture/bridge.py', 'once'],
                [sys.executable, '/fixture/bridge.py', '_worker'],
                ['/fixture/multica', 'daemon', 'stop'],
                ['/fixture/multica', 'daemon', 'start', '--unknown'],
                ['/unknown/python', '/fixture/bridge.py', 'start']):
            with self.subTest(command=command):
                delegate = Mock()
                guard = guidance.ServiceGuard('/fixture/multica', '/fixture/bridge.py', delegate)
                with self.assertRaises(guidance.GuidanceError):
                    guard(command)
                delegate.assert_not_called()

    def test_failed_real_preflight_does_not_report_bridge_ready(self):
        delegate = Mock(side_effect=RuntimeError('fixture subprocess failure'))
        guard = guidance.ServiceGuard('/fixture/multica', '/fixture/bridge.py', delegate)
        with self.assertRaises(RuntimeError):
            guard([sys.executable, '/fixture/bridge.py', 'start'])
        self.assertFalse(guard.bridge)

    def test_children_without_explicit_env_receive_the_isolated_profile(self):
        delegate = Mock(return_value='read-only probe')
        env = {'HOME': 'fixture-home', 'USERPROFILE': 'fixture-profile'}
        guard = guidance.ServiceGuard('/fixture/multica', '/fixture/bridge.py', delegate, env)
        guard([sys.executable, '-c', 'pass'])
        self.assertIs(delegate.call_args.kwargs['env'], env)


class ReplayContractTests(unittest.TestCase):
    def test_public_entry_forwards_arguments_and_restores_interpreter_state(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'multica-setup.py').write_text(
                (guidance.ROOT / 'multica-setup.py').read_text(encoding='utf-8'), encoding='utf-8')
            library = root / 'scripts/multica-sync'
            library.mkdir(parents=True)
            (library / 'setup_wizard.py').write_text(
                'raise AssertionError("The isolation proxy must remain in use")\n', encoding='utf-8')
            argv, path = sys.argv, sys.path
            modules = dict(sys.modules)
            importers = dict(sys.path_importer_cache)
            streams = sys.stdin, sys.stdout, sys.stderr
            stream_config = [(getattr(stream, 'encoding', None), getattr(stream, 'errors', None))
                             for stream in streams]
            bytecode = sys.dont_write_bytecode
            arguments = ['--mode', 'status', '--output-lang', 'en']
            with patch.object(guidance.wizard, 'main', return_value=23) as main:
                self.assertEqual(guidance.run_entry(root, arguments), 23)
            main.assert_called_once_with(arguments, root=root, default_api_url='https://api.multica.ai')
            self.assertIs(sys.argv, argv)
            self.assertIs(sys.path, path)
            self.assertEqual(sys.modules, modules)
            self.assertEqual(sys.path_importer_cache, importers)
            self.assertEqual((sys.stdin, sys.stdout, sys.stderr), streams)
            self.assertEqual([(getattr(stream, 'encoding', None), getattr(stream, 'errors', None))
                              for stream in streams], stream_config)
            self.assertEqual(sys.dont_write_bytecode, bytecode)

    def test_public_entry_failure_restores_mutated_interpreter_state(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'multica-setup.py').write_text(
                'import sys, io\n'
                'sys.argv.append("fixture-argument")\n'
                'sys.path.append("fixture-path")\n'
                'sys.modules["fixture_entry_module"] = io\n'
                'for stream in (sys.stdout, sys.stderr):\n'
                '    if hasattr(stream, "reconfigure"):\n'
                '        stream.reconfigure(errors="strict")\n'
                'sys.stdout = sys.stderr = io.StringIO()\n'
                'sys.dont_write_bytecode = not sys.dont_write_bytecode\n'
                'raise RuntimeError("fixture-entry-failure")\n', encoding='utf-8')
            argv, path = sys.argv, sys.path
            modules = dict(sys.modules)
            streams = sys.stdin, sys.stdout, sys.stderr
            stream_config = [(getattr(stream, 'encoding', None), getattr(stream, 'errors', None))
                             for stream in streams]
            bytecode = sys.dont_write_bytecode
            with self.assertRaisesRegex(RuntimeError, 'fixture-entry-failure'):
                guidance.run_entry(root, ['--mode', 'dry-run'])
            self.assertIs(sys.argv, argv)
            self.assertIs(sys.path, path)
            self.assertEqual(sys.modules, modules)
            self.assertEqual((sys.stdin, sys.stdout, sys.stderr), streams)
            self.assertEqual([(getattr(stream, 'encoding', None), getattr(stream, 'errors', None))
                              for stream in streams], stream_config)
            self.assertEqual(sys.dont_write_bytecode, bytecode)

    def test_snapshot_contains_task_and_label_state(self):
        api = guidance.ReplayFixture()
        initial = api.snapshot()
        api.issue['status'] = 'done'
        self.assertNotEqual(initial, api.snapshot())
        api.issue['status'] = 'todo'
        api.labels.append({'id': guidance.LABEL, 'name': 'private-agent'})
        self.assertNotEqual(initial, api.snapshot())
        api.labels.clear()
        api.inventory_requests += 1
        self.assertNotEqual(initial, api.snapshot())
        api.requests.append(dict(method='POST', path='/api/runtimes/fixture/local-skills'))
        self.assertEqual(api.counts()['writes'], 1)

    def test_assignment_without_no_start_is_rejected(self):
        api = guidance.ReplayFixture()
        with self.assertRaises(KeyError):
            api.route('PUT', '/api/issues/' + guidance.ISSUE,
                      dict(assignee_type='member', assignee_id=guidance.fixture.USER), guidance.fixture.TEAM)
        self.assertIsNone(api.issue['assignee_id'])

    def test_explicit_missing_cli_fails_instead_of_skip(self):
        with tempfile.TemporaryDirectory() as folder:
            missing = str(Path(folder) / 'missing-native-cli')
            with patch.object(guidance.os, 'environ', dict(os.environ, MULTICA_GUIDANCE_CLI=missing)), \
                    self.assertRaises(guidance.GuidanceError):
                guidance.discover_cli()
            with contextlib.redirect_stderr(io.StringIO()) as errors:
                result = guidance.main(['--cli-path', missing, '--output', str(Path(folder) / 'evidence.json')])
            self.assertEqual(result, 1)
            self.assertIn('Explicit guidance CLI', errors.getvalue())
            self.assertNotIn(folder, errors.getvalue())


class NativeGuidanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cli = guidance.discover_cli()
        if cls.cli is None:
            raise unittest.SkipTest('Native Multica CLI >=0.14.0 unavailable; set MULTICA_GUIDANCE_CLI to require replay.')

    def test_complete_native_replay_in_both_languages(self):
        with tempfile.TemporaryDirectory(prefix='guidance-test-') as folder:
            report = guidance.verify_guidance(self.cli, Path(folder))
            self.assertEqual([case['language'] for case in report['cases']], ['chs', 'en'])
            for case in report['cases']:
                self.assertEqual(tuple(row['name'] for row in case['stages']), guidance.STAGES)
                self.assertEqual(len(case['stages']), 14)
                self.assertEqual(case['stages'][11]['api_write_delta'], 3)
                self.assertTrue(all(row['api_write_delta'] == 0 for row in case['stages']
                                    if row['name'] not in ('02-first-install', '06-bridge-setup', '11-task-opt-in')))
            evidence = json.dumps(report)
            self.assertNotIn(folder, evidence)
            self.assertNotIn(str(self.cli), evidence)
            self.assertNotIn(guidance.fixture.TOKEN, evidence)

    def test_broken_public_entry_fails_the_formal_replay_at_cold_preview(self):
        prepare = guidance.onboarding.prepare
        faults = (
            ('import', 'import setup_wizard', 'import fixture_missing_entry_module'),
            ('delegation', 'setup_wizard.main(', 'setup_wizard.missing_main('),
            ('arguments', 'sys.argv[1:]', "['--mode', 'status']"),
            ('module-directory', "'scripts/multica-sync'", "'scripts/fixture-missing-sync'"),
            ('missing-module-path',
             "    sys.path.insert(0, str(Path(__file__).resolve().parent / 'scripts/multica-sync'))", ''),
        )
        for language in ('chs', 'en'):
            for name, original, replacement in faults:
                def broken_copy(folder, known=True):
                    paths = prepare(folder, known)
                    entry = paths[0] / 'multica-setup.py'
                    source = entry.read_text(encoding='utf-8')
                    self.assertIn(original, source)
                    entry.write_text(source.replace(original, replacement, 1), encoding='utf-8')
                    return paths

                with self.subTest(language=language, fault=name), tempfile.TemporaryDirectory() as folder, \
                        patch.object(guidance.onboarding, 'prepare', side_effect=broken_copy), \
                        patch.object(guidance.wizard, 'main', wraps=guidance.wizard.main) as main, \
                        self.assertRaisesRegex(guidance.GuidanceError, language + '/01-cold-preview:'):
                    guidance.verify_case(Path(folder), self.cli, language)
                if name in ('module-directory', 'missing-module-path'):
                    main.assert_not_called()

    def test_removing_actual_printed_commands_fails_at_cold_preview(self):
        def remove_command(stage, text):
            return '\n'.join(line for line in text.splitlines()
                             if not line.startswith('python multica-setup.py '))

        for language in ('chs', 'en'):
            with self.subTest(language=language), tempfile.TemporaryDirectory() as folder, \
                    self.assertRaisesRegex(guidance.GuidanceError,
                                           language + '/01-cold-preview: Missing or ambiguous printed run command'):
                guidance.verify_case(Path(folder), self.cli, language, output_filter=remove_command)

    def test_losing_bridge_in_actual_recovery_command_fails(self):
        def lose_bridge(stage, text):
            return text.replace(' --bridge', '') if stage == '04-missing-team-preview' else text

        for language in ('chs', 'en'):
            with self.subTest(language=language), tempfile.TemporaryDirectory() as folder, \
                    self.assertRaisesRegex(guidance.GuidanceError,
                                           language + '/04-missing-team-preview: Printed recovery lost --bridge'):
                guidance.verify_case(Path(folder), self.cli, language, output_filter=lose_bridge)


if __name__ == '__main__':
    unittest.main()
