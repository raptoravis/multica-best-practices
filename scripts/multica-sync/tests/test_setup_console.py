"""Presentation and read-only authentication boundary regressions."""
import contextlib
import io
import os
import shlex
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import setup_wizard as wizard
from setup_console import Console, display_width, wrap

ROOT = Path(__file__).resolve().parents[3]
SECRET = 'OPAQUE_FAKE_TEST_CREDENTIAL'


class ConsoleTests(unittest.TestCase):
    def test_recovery_command_preserves_setup_intent_and_has_no_optional_markup(self):
        for language in ('chs', 'en'):
            for flags in ([], ['--bridge'], ['--no-bridge']):
                with self.subTest(language=language, flags=flags):
                    args = wizard.parser(output_lang=language).parse_args(
                        ['--repo', '../product space', '--api-url', 'https://self.example.invalid',
                         '--workspace', 'private', '--starter', 'software-development-reviewed'] + flags)
                    obj = wizard.Wizard(args)
                    obj.console = Console(language, width=24)
                    output = io.StringIO()
                    with contextlib.redirect_stdout(output):
                        obj.run_hint()
                    lines = output.getvalue().splitlines()
                    self.assertEqual(len(lines), 1)
                    self.assertNotIn('[--', lines[0])
                    restored = wizard.parser(output_lang=language).parse_args(shlex.split(lines[0])[2:])
                    wizard.validate_args(restored)
                    self.assertEqual(restored.mode, 'run')
                    for key in ('repo', 'api_url', 'workspace', 'starter', 'bridge', 'output_lang'):
                        self.assertEqual(getattr(restored, key), getattr(args, key))

    def test_next_steps_follow_bridge_and_service_choices_in_both_languages(self):
        for language in ('chs', 'en'):
            for bridge, retained, services in ((False, False, []), (False, True, []),
                                              (True, False, []), (True, False, ['--start-daemon']),
                                              (True, False, ['--start-bridge']),
                                              (True, False, ['--start-daemon', '--start-bridge'])):
                with self.subTest(language=language, bridge=bridge, services=services):
                    args = wizard.parser(output_lang=language).parse_args(['--mode', 'run'] + services)
                    obj = wizard.Wizard(args)
                    obj.console = Console(language, width=48)
                    output = io.StringIO()
                    with patch.object(obj, 'bridge_path') as path, contextlib.redirect_stdout(output):
                        path.exists.return_value = retained
                        obj.next_steps({'dev': 'DevSquad', 'fix': 'BugfixSquad'}, bridge)
                    lines = output.getvalue().splitlines()
                    commands = [line for line in lines if line.startswith('python multica-setup.py ')]
                    self.assertEqual(any('--mode run --bridge' in line for line in commands), not bridge)
                    starts = [line for line in commands if '--mode start ' in line]
                    self.assertEqual(len(starts), 2 if bridge else 1)
                    self.assertEqual(any('--mode opt-in --issue APP-123' in line for line in commands), bridge)
                    self.assertEqual(any('--mode status' in line for line in commands), bridge or retained)
                    self.assertTrue(any('--mode dry-run' in line for line in commands))
                    if bridge:
                        self.assertIn('--start-bridge', starts[0])
                        self.assertNotIn('--start-daemon', starts[0])
                        self.assertIn('--start-daemon --start-bridge', starts[1])
                        if '--start-bridge' in services:
                            self.assertIn('explicitly started' if language == 'en' else '本次已显式启动', output.getvalue())
                    else:
                        self.assertIn('--start-daemon', starts[0])
                        self.assertNotIn('--start-bridge', starts[0])
                    for command in commands:
                        parsed = wizard.parser(output_lang=language).parse_args(command.split()[2:])
                        wizard.validate_args(parsed)
                        self.assertEqual(parsed.output_lang, language)
                    if language == 'en':
                        self.assertFalse(any('\u4e00' <= char <= '\u9fff' for char in output.getvalue()))
                    else:
                        self.assertIn('安装完成', output.getvalue())

    def test_independent_daily_handoff_uses_actual_squads_without_service_actions(self):
        args = wizard.parser(output_lang='en').parse_args(['--mode', 'run'])
        obj = wizard.Wizard(args)
        output = io.StringIO()
        with patch.object(obj, 'bridge_path') as path, patch.object(obj, 'services') as services, \
                patch.object(wizard, 'run_child') as child, contextlib.redirect_stdout(output):
            path.exists.return_value = False
            obj.next_steps({'software-development-reviewed':'CustomReview', 'bug-fix':'CustomFix'}, False)
        text = output.getvalue()
        self.assertIn('CustomReview', text)
        self.assertIn('CustomFix', text)
        self.assertIn('independent workspace', text)
        self.assertIn('does not require --mode run', text)
        self.assertNotIn(' --start-bridge', text)
        self.assertIn('native CLI daemon (optional)', text)
        self.assertNotIn(' --mode opt-in ', text)
        services.assert_not_called()
        child.assert_not_called()

    def test_optional_login_uses_discovered_cli_and_safe_api_origin_without_token(self):
        obj = wizard.Wizard(wizard.parser(output_lang='en').parse_args(['--mode','run']))
        obj.cli = type('CLI', (), {'path': '/fixture/native tools/multica'})()
        obj.used_tokens = [SECRET]
        obj.env = {'MULTICA_API_URL':'https://api.example.invalid', 'MULTICA_API_TOKEN':SECRET}
        for url in ('https://api.example.invalid', 'https://api.example.invalid?token=' + SECRET):
            obj.env['MULTICA_API_URL'] = url
            output = io.StringIO()
            with patch.object(obj, 'bridge_path') as path, contextlib.redirect_stdout(output):
                path.exists.return_value = False
                obj.next_steps({'software-development':'DevSquad','bug-fix':'BugfixSquad'}, False)
            lines = [line for line in output.getvalue().splitlines()
                     if '/fixture/native tools/multica' in line and '--token' in line]
            self.assertEqual(len(lines), 1)
            self.assertIn('/fixture/native tools/multica', lines[0])
            self.assertNotIn(SECRET, output.getvalue())
            self.assertIn('API_URL' if '?' in url else 'https://api.example.invalid', lines[0])

    def test_cjk_paths_and_combining_marks_wrap_at_display_width(self):
        for width in (48, 60, 80):
            value = wrap('已有项目上下文 ' * 15 + ' e\u0301 ' + 'x' * 120, width)
            self.assertTrue(all(display_width(line) <= width for line in value.splitlines()))
            self.assertNotIn('\n\u0301', value)
        self.assertEqual(display_width('项目 e\u0301'), 6)
        self.assertEqual(Console(width=500).width, 88)

    def test_root_help_locales_both_orders_and_no_config_reads(self):
        for language in ('chs', 'en'):
            for arguments in (['--output-lang', language, '--help'], ['--help', '--output-lang', language]):
                output = io.StringIO()
                with patch.object(wizard, 'Wizard') as child, patch.object(wizard, 'read_object') as config, \
                        contextlib.redirect_stdout(output), self.assertRaises(SystemExit) as result:
                    wizard.main(arguments, default_api_url='https://public.example.invalid')
                self.assertEqual(result.exception.code, 0)
                child.assert_not_called()
                config.assert_not_called()
                text = output.getvalue()
                self.assertIn('--output-lang', text)
                self.assertIn('--language', text)
                if language == 'en':
                    self.assertFalse(any('\u4e00' <= c <= '\u9fff' for c in text))
                else:
                    self.assertIn('终端输出语言', text)
                    self.assertNotIn(' / Examples', text)
                    self.assertNotIn('this project has no deployment', text)

    def test_python39_optional_arguments_heading_is_localized(self):
        for heading in ('options:', 'optional arguments:'):
            with self.subTest(heading=heading), patch.object(wizard.argparse.ArgumentParser, 'format_help',
                    return_value='usage: setup\n\n' + heading + '\n  --help\n'):
                text = wizard.parser().format_help()
            self.assertIn('选项:', text)
            self.assertNotIn(heading, text)

    def test_pipe_help_width_and_default_language(self):
        env = dict(os.environ, COLUMNS='60', PYTHONDONTWRITEBYTECODE='1')
        result = subprocess.run([sys.executable, '-B', str(ROOT / 'multica-setup.py'), '--help'],
                                capture_output=True, encoding='utf-8', env=env, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('终端输出语言', result.stdout)
        self.assertTrue(all(display_width(line) <= 60 for line in result.stdout.splitlines()))

    def test_no_lang_alias_and_locale_does_not_count_as_setup_flag(self):
        for args in (['--lang', 'en_US'], ['--output-lang', SECRET]):
            output = io.StringIO()
            with contextlib.redirect_stderr(output), patch.object(wizard, 'Wizard') as child:
                self.assertEqual(wizard.main(args), 1)
            child.assert_not_called()
            self.assertNotIn(SECRET, output.getvalue())
        for language in ('chs', 'en'):
            args = wizard.parser(output_lang=language).parse_args(['--mode', 'status', '--output-lang', language])
            wizard.validate_args(args)
            self.assertEqual(args.output_lang, language)
            self.assertIsNone(args.language)
        args = wizard.parser().parse_args(['--language', 'en_US'])
        self.assertEqual(args.output_lang, 'chs')

    def test_narrow_context_report_and_guided_prompts_use_one_locale(self):
        for language in ('chs', 'en'):
            with self.subTest(language=language), tempfile.TemporaryDirectory() as folder:
                ui = Console(language, width=60)
                plan = wizard.project_context.plan_completion(folder)
                output = io.StringIO()
                prompts = []
                def defer(marker):
                    prompts.append(marker)
                    return ''
                with contextlib.redirect_stdout(output), patch('builtins.input', side_effect=defer):
                    wizard.project_context.guided_completion(plan, console=ui)
                    obj = wizard.Wizard(wizard.parser(output_lang=language).parse_args([]))
                    obj.console = ui
                    obj.project_report(plan, 1)
                text = output.getvalue()
                self.assertTrue(all(display_width(line) <= 60 for line in text.splitlines()))
                self.assertTrue(all(display_width(line) <= 60 for prompt in prompts for line in prompt.splitlines()))
                self.assertEqual(len(prompts), 5)
                self.assertFalse((Path(folder) / 'MULTICA.md').exists())
                if language == 'en':
                    self.assertFalse(any('\u4e00' <= c <= '\u9fff' for c in text + ''.join(prompts)))
                else:
                    self.assertIn('开工前待确认', text)
                    self.assertNotIn(' / Unknown', text)


class DiagnosticTests(unittest.TestCase):
    def test_overlapping_credential_prefixes_are_redacted_longest_first(self):
        values = [dict(id='11111111-1111-1111-1111-111111111111', name='FAKE_PREFIX_SUFFIX_TO_HIDE'),
                  dict(id='22222222-2222-2222-2222-222222222222', name='FAKE_PREFIX')]
        output = io.StringIO()
        with patch('builtins.input', return_value='1'), contextlib.redirect_stdout(output):
            wizard.select(values, None, 'Workspace', interactive=True,
                          secret=['', None, 'FAKE_PREFIX', 'FAKE_PREFIX_SUFFIX_TO_HIDE'], console=Console('en'))
        self.assertNotIn('FAKE_PREFIX', output.getvalue())
        self.assertNotIn('SUFFIX_TO_HIDE', output.getvalue())
        self.assertIn('[redacted]', output.getvalue())

    def test_every_native_operation_has_a_specific_localized_name(self):
        workspace = '11111111-1111-1111-1111-111111111111'
        for args, operation in wizard.NATIVE_OPERATIONS.items():
            with self.subTest(args=args), patch.object(wizard.subprocess, 'run', return_value=
                    subprocess.CompletedProcess([], 5, SECRET.encode(), SECRET.encode())):
                with self.assertRaises(wizard.ChildError) as caught:
                    wizard.CLI('fixture-native', {}).call(workspace, list(args))
            self.assertEqual(caught.exception.operation, operation)
            self.assertIn(operation, caught.exception.diagnostic(Console('en')))
            self.assertIn(wizard.OPERATION_NAMES[operation], caught.exception.diagnostic(Console('chs')))
            self.assertNotIn(SECRET, caught.exception.diagnostic(Console('en')))

    def test_setup_minimum_version_accepts_newer_numeric_releases(self):
        client = wizard.CLI('fixture-native', {})
        for version in ('0.14.0', '0.14.1', '0.15.0', '1.0.0', 'v0.14.0+build.7',
                        'v1.0.0-rc.1+build.7', '0.14.1-rc.1'):
            with self.subTest(version=version), patch.object(client, 'call', return_value='multica ' + version):
                client.check_version()
        for version in ('0.13.9', 'v0.13.99+build.7', '0.14.0-rc.1', '0.14.0-rc.1+build.7',
                        '0.14', '0.14.0unknown', SECRET):
            with self.subTest(version=version), patch.object(client, 'call', return_value='multica ' + version), \
                    self.assertRaises(wizard.SetupError) as caught:
                client.check_version()
            self.assertIn('>=0.14.0', str(caught.exception))
            self.assertNotIn(SECRET, str(caught.exception))

    def test_native_exit_categories_never_echo_hostile_records(self):
        for code, category in ((2, 'network'), (3, 'authentication'), (4, 'not-found'),
                               (5, 'validation'), (8, 'command')):
            with self.subTest(code=code), patch.object(wizard.subprocess, 'run', return_value=
                    subprocess.CompletedProcess(['untrusted'], code, SECRET.encode(),
                                                (SECRET + '<tool_call>\x1b[31m').encode())):
                with self.assertRaises(wizard.ChildError) as error:
                    wizard.CLI('fixture-native', {}).call(None, ['workspace', 'list'])
                self.assertEqual(error.exception.category, category)
                for language in ('chs', 'en'):
                    message = error.exception.diagnostic(Console(language))
                    self.assertNotIn(SECRET, message)
                    self.assertNotIn('tool_call', message)
                self.assertIn('workspace discovery', error.exception.diagnostic(Console('en')))
        with patch.object(wizard.subprocess, 'run', return_value=subprocess.CompletedProcess([], 3, b'', b'')):
            with self.assertRaises(wizard.ChildError) as error:
                wizard.run_child(['fixture-python'])
        self.assertEqual(error.exception.category, 'command')

    def test_timeout_and_malformed_json_have_controlled_step(self):
        for result, category in ((subprocess.TimeoutExpired(SECRET, 1), 'timeout'),
                                 (subprocess.CompletedProcess([], 0, SECRET.encode(), b''), 'invalid-data')):
            kwargs = {'side_effect': result} if isinstance(result, Exception) else {'return_value': result}
            with patch.object(wizard.subprocess, 'run', **kwargs), self.assertRaises(wizard.ChildError) as error:
                wizard.CLI('fixture-native', {}).call(None, ['workspace', 'list'])
            self.assertEqual(error.exception.category, category)
            self.assertNotIn(SECRET, error.exception.diagnostic(Console('en')))

    def test_only_readonly_auth_query_can_retry_and_environment_is_child_only(self):
        args = wizard.parser(output_lang='en').parse_args(['--mode', 'run'])
        obj = wizard.Wizard(args)
        obj.env.update(MULTICA_API_TOKEN='old-fake', MULTICA_TOKEN='old-fake',
                       MULTICA_API_URL='https://public.example.invalid/api')
        obj.token_source = 'environment'
        obj.cli = wizard.CLI('fixture-native', obj.env)
        before = dict(os.environ)
        output = io.StringIO()
        with patch.object(obj.cli, 'call', side_effect=[wizard.ChildError('workspace discovery', 'authentication', 3), []]) as call, \
                patch.object(wizard.getpass, 'getpass', return_value=SECRET) as prompt, \
                contextlib.redirect_stdout(output):
            self.assertEqual(obj.preflight_call(None, ['workspace', 'list'], True), [])
        self.assertEqual(call.call_count, 2)
        prompt.assert_called_once()
        self.assertEqual(obj.env['MULTICA_TOKEN'], SECRET)
        self.assertEqual(obj.env['MULTICA_API_TOKEN'], SECRET)
        self.assertEqual(os.environ, before)
        self.assertTrue(obj.replaced_token)
        self.assertIn('calling terminal', output.getvalue())
        self.assertNotIn(SECRET, output.getvalue())
        for args in (['workspace', 'list'], ['agent', 'list']):
            with patch.object(obj.cli, 'call', side_effect=wizard.ChildError('agent discovery', 'authentication')), \
                    patch.object(wizard.getpass, 'getpass') as prompt, self.assertRaises(wizard.ChildError):
                obj.preflight_call(None if args[0] == 'workspace' else '11111111-1111-1111-1111-111111111111', args, True)
            prompt.assert_not_called()
        for interactive, category in ((False, 'authentication'), (True, 'network'), (True, 'validation')):
            with patch.object(obj.cli, 'call', side_effect=wizard.ChildError('workspace discovery', category)), \
                    patch.object(wizard.getpass, 'getpass') as prompt, self.assertRaises(wizard.ChildError):
                obj.preflight_call(None, ['workspace', 'list'], interactive)
            prompt.assert_not_called()

    def test_all_setup_errors_operations_and_stages_are_localized(self):
        import ast
        import setup_console
        sync_dir = ROOT / 'scripts/multica-sync'
        files = ('setup_wizard.py', 'setup_cleanup.py', 'project_binding.py',
                 'single_configure.py', 'project_setup.py', 'local_state.py')
        missing_errors, missing_ops, missing_stages = [], [], []
        for filename in files:
            tree = ast.parse((sync_dir / filename).read_text(encoding='utf-8'))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                name = node.func.id if isinstance(node.func, ast.Name) else (
                    node.func.attr if isinstance(node.func, ast.Attribute) else '')
                if name in ('SetupError', 'MissingSelection', 'LocalStateError') and node.args:
                    arg = node.args[0]
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        if arg.value not in setup_console.ERRORS:
                            missing_errors.append(f'{filename}:{node.lineno}: {arg.value}')
                if name == 'run_child':
                    for kw in node.keywords:
                        if kw.arg == 'operation' and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                            if kw.value.value not in wizard.OPERATION_NAMES:
                                missing_ops.append(f'{filename}:{node.lineno}: {kw.value.value}')
                if name == 'stage' and node.args:
                    arg = node.args[0]
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        if arg.value not in wizard.STAGES:
                            missing_stages.append(f'{filename}:{node.lineno}: {arg.value}')
        for dynamic_op in ('bridge service stop', 'bridge service flush',
                           'single-task bridge preview', 'single-task bridge configuration',
                           'Starter preview', 'Starter bootstrap'):
            if dynamic_op not in wizard.OPERATION_NAMES:
                missing_ops.append(dynamic_op)
        self.assertEqual(missing_errors, [])
        self.assertEqual(missing_ops, [])
        self.assertEqual(missing_stages, [])


if __name__ == '__main__':
    unittest.main()
