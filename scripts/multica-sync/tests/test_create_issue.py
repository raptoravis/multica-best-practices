import copy
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import sys
import unittest
import uuid
from unittest import mock


ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location(
    'skill_create_issue', ROOT / '.agents/skills/multica-create-issue/scripts/create_issue.py')
intake = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(intake)


def uid():
    return str(uuid.uuid4())


class FakeCLI:
    server_url = 'https://multica.example.invalid'

    def __init__(self):
        self.workspace = uid()
        self.squads = {name: dict(id=uid(), workspace_id=self.workspace, name=name, leader_id=uid())
                       for name in ('DevSquad', 'DevReviewSquad', 'BugfixSquad')}
        self.items, self.writes = {}, []
        self.lose_create = self.fail_create = self.fail_assign = self.lose_assign = False

    def check_version(self, workspace):
        return None

    def issues(self, workspace):
        return copy.deepcopy([item for item in self.items.values() if item['workspace_id'] == workspace])

    def call(self, workspace, args, body=None, raw=False):
        if args == ['workspace', 'list']:
            return [dict(id=self.workspace, name='fixture-workspace')]
        if args[:2] == ['workspace', 'get']:
            return dict(id=self.workspace)
        if args == ['squad', 'list']:
            return copy.deepcopy(list(self.squads.values()))
        if args[:2] == ['squad', 'get']:
            return copy.deepcopy(next(item for item in self.squads.values() if item['id'] == args[2]))
        if args[:2] == ['agent', 'get']:
            return dict(id=args[2], workspace_id=self.workspace)
        if args[:2] == ['issue', 'get']:
            return copy.deepcopy(self.items[args[2]])
        if args[:3] == ['issue','metadata','set']:
            self.writes.append('metadata')
            item=self.items[args[3]]
            item.setdefault('metadata',{})[args[args.index('--key')+1]]=args[args.index('--value')+1]
            return copy.deepcopy(item)
        if args[:2] == ['issue', 'create']:
            self.writes.append('create')
            if self.fail_create:
                raise intake.IntakeError('Simulated rejected request.')
            identifier = uid()
            item = dict(id=identifier, workspace_id=workspace, title=args[args.index('--title') + 1],
                        description=body, status='todo', assignee_type=None, assignee_id=None,
                        labels=[], identifier='FIXTURE-1')
            self.items[identifier] = item
            if self.lose_create:
                self.lose_create = False
                raise intake.IntakeError('Simulated lost creation response.')
            return copy.deepcopy(item)
        if args[:2] == ['issue', 'assign']:
            self.writes.append('assign')
            if self.fail_assign:
                raise intake.IntakeError('Simulated assignment failure.')
            assert '--no-start' in args
            item = self.items[args[2]]
            item.update(assignee_type='squad', assignee_id=args[args.index('--to-id') + 1])
            if self.lose_assign:
                self.lose_assign = False
                raise intake.IntakeError('Simulated lost assignment response.')
            return copy.deepcopy(item)
        raise AssertionError(args)


class FakeTeamCLI(FakeCLI):
    def __init__(self):
        super().__init__()
        self.team, self.member, self.interface = uid(), uid(), uid()
        self.runtime, self.skill = uid(), uid()
        self.config = dict(team_workspace_id=self.team, private_workspace_id=self.workspace,
                           member_id=self.member, private_intake_agent_id=self.interface,
                           runtime_id=self.runtime, label='fixture-opt-in',
                           routes={key: dict(squad_id=self.squads[name]['id'], leader_id=self.squads[name]['leader_id'])
                                   for key, name in (('development', 'DevSquad'), ('bug_fix', 'BugfixSquad'))})

    def call(self, workspace, args, body=None, raw=False):
        if args[:3]==['squad','member','list']:return []
        if self.config.get('intake_agent_id') and args[:3] == ['agent', 'get', self.config['intake_agent_id']]:
            import intake_agent
            return dict(id=self.config['intake_agent_id'], workspace_id=self.team, owner_id=self.member,
                        runtime_id=self.config['intake_runtime_id'], permission_mode='public_to', custom_args=[],
                        invocation_targets=[dict(target_type='workspace', target_id=self.team)],
                        instructions=intake_agent.instructions('zh_CN', self.config, intake.bridge))
        if args[:3] == ['agent', 'skills', 'list']:
            return [dict(id=self.skill, name='multica-create-issue', workspace_id=self.workspace)]
        if args[:2] == ['skill', 'get']:
            import mirror_intake_skill
            return dict(id=self.skill, name='multica-create-issue', workspace_id=self.workspace,
                        content=mirror_intake_skill.payload('zh_CN', intake.bridge)[0])
        if args[:2] == ['agent', 'get']:
            import private_intake
            return dict(id=args[2], workspace_id=self.workspace, name='fixture-agent', runtime_id=self.runtime,
                        custom_args=[], permission_mode='private',
                        instructions=private_intake.template_instructions('zh_CN', intake.bridge))
        if args == ['workspace', 'list']:
            return [dict(id=self.workspace, name='private-fixture'), dict(id=self.team, name='team-fixture')]
        if args[:2] == ['workspace', 'get']:
            return dict(id=workspace, name='fixture')
        if args == ['squad', 'list'] and workspace == self.team:
            return []
        if args == ['agent', 'list']:
            return [dict(id=identifier, workspace_id=self.workspace, name='fixture-agent')
                    for identifier in {self.interface} | {item['leader_id'] for item in self.squads.values()}]
        if args == ['user', 'profile', 'get']:
            return dict(id=self.member)
        if args[:3] == ['workspace', 'member', 'list']:
            return [dict(user_id=self.member)]
        return super().call(workspace, args, body, raw)


class CreateIssueTests(unittest.TestCase):
    def setUp(self):
        self.cli = FakeCLI()
        self.data = dict(request_id=uid(), title='搜索结果为空时显示引导',
                         description='# Feature\n\n## Goal\n展示空态\n\n## Acceptance\n- [ ] 无结果时展示提示',
                         starter='software-development', language='zh_CN', workspace=self.cli.workspace)
        self.state, self.saved = {}, []

    def plan(self):
        return intake.target(self.cli, self.data, {})

    def save(self, state):
        self.saved.append(copy.deepcopy(state))

    def execute(self, mode='run', plan=None):
        return intake.execute(self.cli, plan or self.plan(), self.state, self.save, mode)

    def test_preview_has_no_writes_or_journal_updates(self):
        result = self.execute('dry-run')
        self.assertEqual(result['action'], 'create_then_assign_no_start')
        self.assertEqual(self.cli.writes, [])
        self.assertEqual(self.state, {})
        self.assertEqual(self.saved, [])

    def test_feature_bug_and_reviewed_routes_use_exact_squads(self):
        for starter, name in intake.STARTER_NAMES.items():
            self.data['starter'] = starter
            self.assertEqual(self.plan()['squad_id'], self.cli.squads[name]['id'])

    def test_create_and_assign_without_start_or_status_changes(self):
        result = self.execute()
        self.assertEqual(self.cli.writes, ['create', 'assign'])
        self.assertTrue(result['created'])
        self.assertTrue(result['assigned'])
        self.assertFalse(result['model_started'])
        self.assertEqual(result['status'], 'todo')
        self.assertEqual(self.state['phase'], 'assigned')

    def test_repeat_has_zero_remote_writes(self):
        first = self.execute()
        self.cli.writes.clear()
        second = self.execute()
        self.assertEqual(second['issue_id'], first['issue_id'])
        self.assertEqual(self.cli.writes, [])

    def test_trimmed_terminal_newline_recovers_same_issue(self):
        original = self.cli.call
        def trim_readback(workspace, args, body=None, raw=False):
            result = original(workspace, args, body, raw)
            if args[:2] == ['issue', 'get']:
                result['description'] = result['description'].rstrip('\n')
            return result
        self.cli.call = trim_readback
        first = self.execute()
        self.cli.writes.clear()
        second = self.execute()
        self.assertEqual(second['issue_id'], first['issue_id'])
        self.assertEqual(self.cli.writes, [])

    def test_actual_body_changes_still_block_recovery(self):
        for change in ('content', 'trailing-space', 'marker'):
            with self.subTest(change=change):
                self.setUp()
                first = self.execute()
                item = self.cli.items[first['issue_id']]
                if change == 'content':
                    item['description'] = item['description'].replace('展示空态', '改变需求')
                elif change == 'trailing-space':
                    item['description'] = item['description'].rstrip('\n') + '  \n'
                else:
                    item['description'] = item['description'].replace('multica-create-issue:', 'changed-marker:')
                self.cli.writes.clear()
                with self.assertRaisesRegex(intake.IntakeError, 'content differs'):
                    self.execute()
                self.assertEqual(self.cli.writes, [])

    def test_assignment_failure_resumes_same_issue(self):
        self.cli.fail_assign = True
        with self.assertRaises(intake.IntakeError):
            self.execute()
        original = self.state['issue_id']
        self.cli.fail_assign = False
        result = self.execute()
        self.assertEqual(result['issue_id'], original)
        self.assertEqual(self.cli.writes.count('create'), 1)

    def test_lost_creation_response_recovers_by_marker(self):
        self.cli.lose_create = True
        with self.assertRaises(intake.IntakeError):
            self.execute()
        self.assertEqual(self.state['phase'], 'creating')
        self.assertNotIn('issue_id', self.state)
        result = self.execute()
        self.assertTrue(result['assigned'])
        self.assertEqual(self.cli.writes.count('create'), 1)

    def test_unknown_create_outcome_never_blindly_retries(self):
        self.cli.fail_create = True
        with self.assertRaises(intake.IntakeError):
            self.execute()
        self.cli.fail_create = False
        with self.assertRaisesRegex(intake.IntakeError, 'uncertain'):
            self.execute()
        self.assertEqual(self.cli.writes, ['create'])

    def test_lost_assignment_response_recovers_without_reassigning(self):
        self.cli.lose_assign = True
        with self.assertRaises(intake.IntakeError):
            self.execute()
        result = self.execute()
        self.assertTrue(result['assigned'])
        self.assertEqual(self.cli.writes, ['create', 'assign'])

    def test_other_owner_is_preserved(self):
        self.cli.fail_assign = True
        with self.assertRaises(intake.IntakeError):
            self.execute()
        current = self.cli.items[self.state['issue_id']]
        current.update(assignee_type='member', assignee_id=uid())
        self.cli.fail_assign = False
        with self.assertRaisesRegex(intake.IntakeError, 'ownership/status'):
            self.execute()
        self.assertEqual(self.cli.writes.count('create'), 1)
        self.assertEqual(current['assignee_type'], 'member')

    def test_concurrent_owner_change_before_assignment_is_preserved(self):
        plan = self.plan()
        original = intake.validate_target
        def validate(cli, current_plan):
            original(cli, current_plan)
            if cli.items:
                next(iter(cli.items.values())).update(assignee_type='member', assignee_id=uid())
        with mock.patch.object(intake, 'validate_target', side_effect=validate):
            with self.assertRaisesRegex(intake.IntakeError, 'before assignment'):
                self.execute(plan=plan)
        self.assertEqual(self.cli.writes, ['create'])
        self.assertEqual(next(iter(self.cli.items.values()))['assignee_type'], 'member')

    def test_changed_content_or_target_never_creates_another(self):
        self.execute()
        self.data['title'] = 'Different scope'
        with self.assertRaisesRegex(intake.IntakeError, 'identity differs'):
            self.execute()
        self.assertEqual(self.cli.writes.count('create'), 1)

    def test_different_api_cannot_reuse_journal_identity(self):
        self.execute()
        self.cli.server_url = 'https://another.example.invalid'
        with self.assertRaisesRegex(intake.IntakeError, 'identity differs'):
            self.execute()

    def test_stale_workspace_cannot_fall_back(self):
        self.data['workspace'] = uid()
        with self.assertRaises(intake.setup.SetupError):
            self.plan()
        self.assertEqual(self.cli.writes, [])

    def test_archived_or_cross_workspace_squad_rejected(self):
        self.cli.squads['DevSquad']['archived_at'] = 'fixture'
        with self.assertRaises(intake.setup.SetupError):
            self.plan()
        del self.cli.squads['DevSquad']['archived_at']
        self.cli.squads['DevSquad']['workspace_id'] = uid()
        with self.assertRaises(intake.setup.SetupError):
            self.plan()

    def test_duplicate_request_markers_stop_before_assignment(self):
        self.cli.fail_assign = True
        with self.assertRaises(intake.IntakeError):
            self.execute()
        item = copy.deepcopy(next(iter(self.cli.items.values())))
        item['id'] = uid()
        self.cli.items[item['id']] = item
        self.state.clear()
        with self.assertRaisesRegex(intake.IntakeError, 'Multiple Issues'):
            self.execute()

    def test_corrupt_state_is_not_reset(self):
        self.state.update(phase='assigned', fingerprint='invalid')
        with self.assertRaisesRegex(intake.IntakeError, 'invalid'):
            self.execute()
        self.assertEqual(self.cli.writes, [])

    def test_request_validation_and_utf8(self):
        with tempfile.TemporaryDirectory(prefix='multica-issue-request-') as temp:
            source = Path(temp) / 'draft.local.json'
            source.write_text(json.dumps(self.data, ensure_ascii=False), encoding='utf-8')
            self.assertEqual(intake.request(source)['title'], self.data['title'])
            self.data['description'] += '<!-- multica-create-issue:injected -->'
            source.write_text(json.dumps(self.data), encoding='utf-8')
            with self.assertRaises(intake.IntakeError):
                intake.request(source)

    def test_native_cli_uses_utf8_stdin_and_suppresses_raw_errors(self):
        cli = intake.NativeCLI.__new__(intake.NativeCLI)
        cli.path, cli.timeout, cli.env = 'fixture-cli', 1, {}
        with mock.patch.object(intake.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, b'{}', b'')) as run:
            cli.call(self.cli.workspace, ['issue', 'create', '--description-stdin'], '中文\n正文')
        self.assertEqual(run.call_args.kwargs['input'], '中文\n正文'.encode('utf-8'))
        self.assertFalse(run.call_args.kwargs['shell'])
        with mock.patch.object(intake.subprocess, 'run', return_value=subprocess.CompletedProcess([], 3, b'', b'SECRET')):
            with self.assertRaises(intake.IntakeError) as error:
                cli.call(self.cli.workspace, ['issue', 'get', uid()])
        self.assertNotIn('SECRET', str(error.exception))

    def bridge_plan(self, folder, agent_mode=False):
        self.cli = FakeTeamCLI()
        if agent_mode:
            self.cli.config.update(intake_agent_id=uid(), intake_runtime_id=uid())
        self.data.update(delivery='bridge', workspace=self.cli.team)
        path = Path(folder) / 'bridge.local.json'
        path.write_text(json.dumps(self.cli.config), encoding='utf-8')
        return intake.target(self.cli, self.data, {}, bridge_path=path)

    def test_bridge_enrolls_team_source_without_cross_workspace_assignment(self):
        with tempfile.TemporaryDirectory(prefix='multica-bridge-intake-') as temp:
            plan = self.bridge_plan(temp)
            calls = []
            def enroll(identifier):
                calls.append(identifier)
                self.cli.items[identifier].update(assignee_type='member', assignee_id=self.cli.member,
                                                  labels=[dict(name=self.cli.config['label'])])
            result = intake.execute(self.cli, plan, self.state, self.save, 'run', enroll)
            self.assertTrue(result['enrolled'])
            self.assertTrue(result['assignment_pending'])
            self.assertFalse(result['assigned'])
            self.assertEqual(self.cli.items[result['issue_id']]['workspace_id'], self.cli.team)
            self.assertEqual(self.cli.writes, ['create','metadata'])
            intake.execute(self.cli, plan, self.state, self.save, 'run', enroll)
            self.assertEqual(calls, [result['issue_id']])

    def test_bridge_agent_intake_retries_preserve_agent_owner_and_labels(self):
        with tempfile.TemporaryDirectory(prefix='multica-agent-intake-') as temp:
            plan = self.bridge_plan(temp, agent_mode=True)
            calls = []
            def enroll(identifier):
                calls.append(identifier)
                self.cli.items[identifier].update(assignee_type='agent', assignee_id=self.cli.config['intake_agent_id'])
            first = intake.execute(self.cli, plan, self.state, self.save, 'run', enroll)
            second = intake.execute(self.cli, plan, self.state, self.save, 'run', enroll)
            self.assertTrue(first['enrolled'])
            self.assertEqual(first['issue_id'], second['issue_id'])
            self.assertEqual(calls, [first['issue_id']])
            self.assertEqual(self.cli.items[first['issue_id']]['labels'], [])
            self.assertEqual(self.cli.writes, ['create','metadata'])

    def test_bridge_enrollment_failure_reuses_created_source(self):
        with tempfile.TemporaryDirectory(prefix='multica-bridge-intake-') as temp:
            plan = self.bridge_plan(temp)
            with self.assertRaises(intake.IntakeError):
                intake.execute(self.cli, plan, self.state, self.save, 'run',
                               lambda _: (_ for _ in ()).throw(intake.IntakeError('Enrollment failed')))
            original = self.state['issue_id']
            def enroll(identifier):
                self.cli.items[identifier].update(assignee_type='member', assignee_id=self.cli.member,
                                                  labels=[self.cli.config['label']])
            result = intake.execute(self.cli, plan, self.state, self.save, 'run', enroll)
            self.assertEqual(result['issue_id'], original)
            self.assertEqual(self.cli.writes.count('create'), 1)

    def test_bridge_route_change_stops_before_creation(self):
        with tempfile.TemporaryDirectory(prefix='multica-bridge-intake-') as temp:
            plan = self.bridge_plan(temp)
            self.cli.config['routes']['development']['leader_id'] = uid()
            plan['bridge_path'].write_text(json.dumps(self.cli.config), encoding='utf-8')
            with self.assertRaisesRegex(intake.IntakeError, 'routing changed'):
                intake.execute(self.cli, plan, self.state, self.save, 'run')
            self.assertEqual(self.cli.writes, [])

    def test_bridge_rejects_private_workspace_as_team_source(self):
        with tempfile.TemporaryDirectory(prefix='multica-bridge-intake-') as temp:
            self.bridge_plan(temp)
            self.data['workspace'] = self.cli.workspace
            with self.assertRaisesRegex(intake.IntakeError, 'fixed bridge source'):
                intake.target(self.cli, self.data, {}, bridge_path=Path(temp) / 'bridge.local.json')

    def test_main_readonly_and_durable_journal_with_isolated_git(self):
        with tempfile.TemporaryDirectory(prefix='multica-issue-main-') as temp:
            root = Path(temp)
            subprocess.run(['git', 'init', '--quiet', str(root)], check=True, capture_output=True, env=os.environ.copy())
            (root / '.gitignore').write_text('*.local.json\n*.runtime/\n', encoding='utf-8')
            source = root / 'request.local.json'
            source.write_text(json.dumps(self.data, ensure_ascii=False), encoding='utf-8')
            wizard = mock.Mock()
            wizard.cache.return_value = {}
            wizard.connection.return_value = ({}, 'fixture-secret', self.cli.server_url)
            wizard.env = {'MULTICA_API_TOKEN': 'fixture-secret', 'MULTICA_API_URL': self.cli.server_url}
            output = io.StringIO()
            with mock.patch.object(intake, 'ROOT', root), mock.patch.object(intake.setup, 'Wizard', return_value=wizard), \
                    mock.patch.object(intake, 'NativeCLI', return_value=self.cli), contextlib.redirect_stdout(output):
                self.assertEqual(intake.main(['--request-file', str(source)]), 0)
                self.assertFalse((root / 'scripts').exists())
                self.assertEqual(intake.main(['--request-file', str(source), '--mode', 'run']), 0)
                state_path = root / '.cache/issue-intake' / (self.data['request_id'] + '.runtime/state.local.json')
                saved = state_path.read_bytes()
                self.cli.writes.clear()
                self.assertEqual(intake.main(['--request-file', str(source), '--mode', 'run']), 0)
                self.assertEqual(self.cli.writes, [])
                self.assertEqual(state_path.read_bytes(), saved)
            self.assertNotIn('fixture-secret', output.getvalue())

    def test_standalone_help_does_not_read_credentials_or_write_bytecode(self):
        with tempfile.TemporaryDirectory(prefix='multica-issue-help-') as temp:
            root = Path(temp)
            (root / 'multica-setup.py').write_text('', encoding='utf-8')
            sync = root / 'scripts/multica-sync'
            sync.mkdir(parents=True)
            (sync / 'setup_wizard.py').write_text(
                'from types import SimpleNamespace\n'
                'def load_bridge_module(root): return SimpleNamespace(CLI=object)\n'
                'def Wizard(*args, **kwargs): raise AssertionError("credentials must stay unread")\n', encoding='utf-8')
            (sync / 'starter_names.py').write_text('STARTER_NAMES = {}\ndef squad_name(*args): pass\n', encoding='utf-8')
            (sync / 'local_state.py').write_bytes((ROOT / 'scripts/multica-sync/local_state.py').read_bytes())
            script = root / 'skill/scripts/create_issue.py'
            script.parent.mkdir(parents=True)
            script.write_bytes((ROOT / '.agents/skills/multica-create-issue/scripts/create_issue.py').read_bytes())
            env = os.environ.copy()
            env.pop('PYTHONDONTWRITEBYTECODE', None)
            env.pop('PYTHONPYCACHEPREFIX', None)
            result = subprocess.run([sys.executable, str(script), '--help'], capture_output=True,
                                    timeout=20, env=env)
            self.assertEqual(result.returncode, 0, result.stderr.decode('utf-8', errors='replace'))
            self.assertEqual(list(root.rglob('__pycache__')), [])

    def test_native_bridge_enrollment_error_reports_created_source(self):
        with tempfile.TemporaryDirectory(prefix='multica-issue-enrollment-') as temp:
            root = Path(temp)
            subprocess.run(['git', 'init', '--quiet', str(root)], check=True, capture_output=True, env=os.environ.copy())
            (root / '.gitignore').write_text('*.local.json\n*.runtime/\n', encoding='utf-8')
            self.bridge_plan(temp)
            self.cli.path = 'fixture-cli'
            bridge_path = root / '.cache/bridge.local.json'
            bridge_path.parent.mkdir(parents=True)
            bridge_path.write_text(json.dumps(self.cli.config), encoding='utf-8')
            source = root / 'request.local.json'
            source.write_text(json.dumps(self.data), encoding='utf-8')
            wizard = mock.Mock()
            wizard.cache.return_value = {}
            wizard.connection.return_value = ({}, 'fixture-secret', self.cli.server_url)
            wizard.env = {'MULTICA_API_TOKEN': 'fixture-secret', 'MULTICA_API_URL': self.cli.server_url}
            wizard.task.side_effect = intake.setup.ChildError('assignment', 'network')
            output = io.StringIO()
            with mock.patch.object(intake, 'ROOT', root), mock.patch.object(intake.setup, 'Wizard', return_value=wizard), \
                    mock.patch.object(intake, 'NativeCLI', return_value=self.cli), contextlib.redirect_stdout(output):
                self.assertEqual(intake.main(['--request-file', str(source), '--mode', 'run']), 1)
            result = json.loads(output.getvalue())
            self.assertIn(result['issue_id'], self.cli.items)
            self.assertEqual(result['phase'], 'enrolling')
            self.assertIn('network', result['error'])
            self.assertNotIn('fixture-secret', output.getvalue())

    def test_empty_string_unassigned_assignee_type_is_accepted_for_direct_squad(self):
        original_call = self.cli.call

        def call_with_empty_assignee(workspace, args, body=None, raw=False):
            result = original_call(workspace, args, body, raw)
            if args[:2] == ['issue', 'create']:
                self.cli.items[result['id']]['assignee_type'] = ''
                result['assignee_type'] = ''
            return result

        with mock.patch.object(self.cli, 'call', side_effect=call_with_empty_assignee):
            result = self.execute()
        self.assertTrue(result['created'])
        self.assertTrue(result['assigned'])
        self.assertEqual(self.state['phase'], 'assigned')

    def test_discover_mode_ignores_stale_cached_workspace_id(self):
        cli = FakeTeamCLI()
        wizard = mock.Mock()
        wizard.cache.return_value = {'workspace_id': uid()}
        wizard.connection.return_value = ({}, 'fixture-secret', cli.server_url)
        wizard.env = {'MULTICA_API_TOKEN': 'fixture-secret', 'MULTICA_API_URL': cli.server_url}
        output = io.StringIO()
        with mock.patch.object(intake.setup, 'Wizard', return_value=wizard), \
                mock.patch.object(intake, 'NativeCLI', return_value=cli), \
                contextlib.redirect_stdout(output):
            rc = intake.main(['--mode', 'discover'])
        self.assertEqual(rc, 0, output.getvalue())
        report = json.loads(output.getvalue())
        self.assertEqual(len(report['workspaces']), 2)
        self.assertEqual(report['squads'], [])


if __name__ == '__main__':
    unittest.main()
