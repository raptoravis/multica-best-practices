"""Offline destructive-boundary checks; never access a real workspace."""
import contextlib
import copy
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
from unittest.mock import patch
import uuid

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts/multica-sync'))
import setup_cleanup as cleanup
import setup_wizard as wizard
from multica_client import MulticaClient

WORKSPACE, OTHER, SQUAD, AGENT, SKILL, RUNTIME = [str(uuid.UUID(int=n)) for n in range(1, 7)]
URL = 'https://fixture.example.invalid'
TOKEN = 'SECRET_FIXTURE_NEVER_PRINT'


class FakeCLI:
    def __init__(self):
        self.calls = []
        self.values = {kind: {} for kind in cleanup.KINDS}
        for kind, identifier in (('squad', SQUAD), ('agent', AGENT), ('skill', SKILL)):
            self.values[kind][identifier] = dict(id=identifier, name=kind, workspace_id=WORKSPACE)
        self.fail = None
        self.ignore_write = False
        self.members, self.bindings = {}, {}

    def check_version(self):
        pass

    def call(self, workspace, args, raw=False):
        self.calls.append((workspace, list(args)))
        kind, action = args[:2]
        if kind == 'workspace':
            value = dict(id=WORKSPACE, name='private')
            return [value] if action == 'list' else value
        if args[:3] == ['squad', 'member', 'list']:
            return self.members.get(args[3], [])
        if args[:3] == ['agent', 'skills', 'list']:
            return self.bindings.get(args[3], [])
        if action == 'list':
            return copy.deepcopy(list(self.values[kind].values()))
        identifier = args[2]
        record = self.values[kind].get(identifier)
        if record is None:
            raise wizard.ChildError('cleanup resource lookup', 'not-found', 4)
        if action == 'get':
            return copy.deepcopy(record)
        if kind == self.fail:
            raise wizard.ChildError('cleanup deletion', 'timeout')
        if not self.ignore_write:
            if kind == 'skill':
                del self.values[kind][identifier]
            else:
                record['archived_at'] = 'fixture'
        return ''

    def writes(self):
        return [args for _, args in self.calls if args[1] in ('archive', 'delete')]


class CleanupTests(unittest.TestCase):
    def test_cleanup_includes_only_associated_shared_intake(self):
        shared_agent, unrelated = str(uuid.UUID(int=21)), str(uuid.UUID(int=22))
        parent = self.cli
        class ScopedCLI(FakeCLI):
            def call(inner, workspace, args, raw=False):
                if args[:2] == ['workspace', 'list']:
                    return [dict(id=WORKSPACE, name='private'), dict(id=OTHER, name='team')]
                if args[:2] == ['workspace', 'get']:
                    return dict(id=workspace)
                result = super().call(workspace, args, raw)
                if len(args) == 2 and args[1] == 'list' and isinstance(result, list):
                    return [x for x in result if x.get('workspace_id') == workspace]
                return result
        self.cli = ScopedCLI()
        self.cli.values = parent.values
        self.cli.values['agent'][shared_agent] = dict(id=shared_agent, workspace_id=OTHER, name='alice接单Agent')
        self.cli.values['agent'][unrelated] = dict(id=unrelated, workspace_id=OTHER, name='Unrelated shared Agent')
        self.journal.data['resources'].append(dict(receipt=str(uuid.uuid4()), api_url=URL,
            workspace_id=OTHER, execution_workspace_id=WORKSPACE, kind='agent', id=shared_agent,
            name='alice接单Agent', status='created'))
        self.journal.save()
        code, output = self.invoke('--cleanup', '--mode', 'run', '--yes')
        self.assertEqual(code, 0, output)
        self.assertTrue(self.cli.values['agent'][shared_agent].get('archived_at'))
        self.assertFalse(self.cli.values['agent'][unrelated].get('archived_at'))
        self.assertIn((OTHER, ['agent', 'archive', shared_agent]), self.cli.calls)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='setup-cleanup-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True, capture_output=True, env=os.environ.copy())
        (self.root / '.gitignore').write_text('.cache/\n*.local.json\n*.local.env\n*.runtime/\nsquad-bootstrap.json\n', encoding='utf-8')
        self.sync = self.root / 'scripts/multica-sync'
        self.sync.mkdir(parents=True)
        self.cache = self.root / '.cache'
        self.cache.mkdir()
        self.journal = cleanup.Journal(self.root)
        for kind, identifier in (('squad', SQUAD), ('agent', AGENT), ('skill', SKILL)):
            self.journal.data['resources'].append(dict(receipt=str(uuid.uuid4()), api_url=URL,
                workspace_id=WORKSPACE, kind=kind, id=identifier, name=kind, status='created'))
        self.journal.save()
        self.cli = FakeCLI()
        self.env = patch.dict(os.environ, {'MULTICA_API_TOKEN': TOKEN, 'MULTICA_API_URL': URL})
        self.env.start()
        self.addCleanup(self.env.stop)

    def invoke(self, *args, running=False):
        output = io.StringIO()
        with patch.object(wizard, 'CLI', return_value=self.cli), \
                patch.object(wizard, 'native_cli', return_value='fixture-cli'), \
                patch.object(wizard.Wizard, 'bridge_status', return_value={'running': running}), \
                patch.object(wizard, 'stdin_terminal', return_value=False), \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = wizard.main([*args, '--output-lang', 'en'], self.root)
        self.assertNotIn(TOKEN, output.getvalue())
        return code, output.getvalue()

    def seed_cache(self):
        # Broken cache remains clearable without parsing config or requiring tools.
        for name in ('setup.local.json', 'preflight.local.json'):
            (self.cache / name).write_text('{broken', encoding='utf-8')
        (self.cache / 'config.local.json').write_text('{secret-config', encoding='utf-8')

    def seed_legacy(self):
        config = json.loads((ROOT / 'scripts/multica-sync/squad-bootstrap.example.json').read_text(encoding='utf-8'))
        config['agents'] = [x for x in config['agents'] if x['stem'] in ('leader', 'backend-developer')]
        (self.sync / 'squad-bootstrap.example.json').write_text(json.dumps(config), encoding='utf-8')
        for stem in ('leader', 'backend-developer'):
            target = self.root / 'templates/zh_CN/agents' / (stem + '.md')
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / 'templates/zh_CN/agents' / (stem + '.md'), target)
        target = self.root / 'templates/zh_CN/squad/software-development/squad.md'
        target.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / 'templates/zh_CN/squad/software-development/squad.md', target)
        source = next((ROOT / 'templates/zh_CN/skills').glob('**/multica-verification/SKILL.md'))
        skill_path = self.root / 'templates/zh_CN/skills/multica-verification/SKILL.md'
        skill_path.parent.mkdir(parents=True)
        shutil.copyfile(source, skill_path)
        def body(path):
            return path.read_text(encoding='utf-8').split('```text\n', 1)[1].split('\n```', 1)[0]
        backend = str(uuid.UUID(int=7))
        self.cli.values['agent'] = {
            AGENT: dict(id=AGENT, name='Leader', workspace_id=WORKSPACE, runtime_id=RUNTIME,
                        instructions=body(self.root / 'templates/zh_CN/agents/leader.md')),
            backend: dict(id=backend, name='BackendDev', workspace_id=WORKSPACE, runtime_id=RUNTIME,
                          instructions=body(self.root / 'templates/zh_CN/agents/backend-developer.md')),
            OTHER: dict(id=OTHER, name='Leader', workspace_id=WORKSPACE, instructions='My personal helper'),
        }
        self.cli.values['squad'][SQUAD].update(name='DevSquad', leader_id=AGENT, instructions=body(target))
        self.cli.members[SQUAD] = [dict(member_id=x, member_type='agent') for x in (AGENT, backend)]
        self.cli.values['skill'][SKILL].update(name='multica-verification',
                                              content=skill_path.read_text(encoding='utf-8'), files=[])
        self.cli.bindings = {x: [dict(id=SKILL, name='multica-verification')] for x in (AGENT, backend)}
        self.journal.path.unlink()
        # A genuine pre-receipt setup selection, without needing the product repo.
        state = dict(version=1, workspace_id=WORKSPACE, team_workspace_id=None, runtime_id=RUNTIME,
            repos=[str(self.root / 'product')], starter='software-development', bridge=False, agent=None,
            language='zh_CN', cli_path=str(Path(sys.executable).resolve()), python_path=str(Path(sys.executable).resolve()))
        (self.cache / 'setup.local.json').write_text(json.dumps(state), encoding='utf-8')
        return backend

    def test_preview_is_read_only_and_run_requires_confirmation(self):
        before = self.journal.path.read_bytes()
        self.assertEqual(self.invoke('--cleanup')[0], 0)
        self.assertFalse(self.cli.writes())
        self.assertEqual(self.journal.path.read_bytes(), before)
        code, output = self.invoke('--cleanup', '--mode', 'run')
        self.assertEqual(code, 1)
        self.assertIn('confirmation', output)
        self.assertFalse(self.cli.writes())

    def test_cleanup_exact_ids_order_and_idempotency(self):
        unrelated = dict(id=OTHER, name='personal', workspace_id=WORKSPACE)
        self.cli.values['agent'][OTHER] = unrelated
        code, output = self.invoke('--cleanup', '--mode', 'run', '--yes')
        self.assertEqual(code, 0, output)
        self.assertEqual(self.cli.writes(), [['squad', 'delete', SQUAD],
            ['agent', 'archive', AGENT], ['skill', 'delete', SKILL, '--yes']])
        self.assertEqual(self.cli.values['agent'][OTHER], unrelated)
        self.assertTrue(all(x['status'] == 'deleted' for x in cleanup.Journal(self.root).data['resources']))
        self.cli.calls.clear()
        self.assertEqual(self.invoke('--cleanup', '--mode', 'run', '--yes')[0], 0)
        self.assertFalse(self.cli.writes())

    def test_partial_failure_persists_receipts_and_retry_reads_back(self):
        self.cli.fail = 'agent'
        self.assertEqual(self.invoke('--cleanup', '--mode', 'run', '--yes')[0], 1)
        states = [x['status'] for x in cleanup.Journal(self.root).data['resources']]
        self.assertEqual(states, ['deleted', 'created', 'created'])
        self.cli.fail = None
        self.cli.calls.clear()
        self.assertEqual(self.invoke('--cleanup', '--mode', 'run', '--yes')[0], 0)
        self.assertNotIn(['squad', 'delete', SQUAD], self.cli.writes())

    def test_already_archived_or_missing_is_recovered(self):
        self.cli.values['agent'][AGENT]['archived_at'] = 'fixture'
        del self.cli.values['skill'][SKILL]
        self.assertEqual(self.invoke('--cleanup', '--mode', 'run', '--yes')[0], 0)
        self.assertEqual(self.cli.writes(), [['squad', 'delete', SQUAD]])

    def test_wrong_identity_or_active_bridge_blocks_all_deletions(self):
        for field, value in (('workspace_id', OTHER), ('id', OTHER), ('name', 'renamed')):
            with self.subTest(field=field):
                record = self.cli.values['skill'][SKILL]
                original = record[field]
                record[field] = value
                self.assertEqual(self.invoke('--cleanup', '--mode', 'run', '--yes')[0], 1)
                self.assertFalse(self.cli.writes())
                record[field] = original
        self.assertEqual(self.invoke('--cleanup', '--mode', 'run', '--yes', running=True)[0], 1)
        self.assertFalse(self.cli.writes())

    def test_unrelated_squad_or_agent_references_block_cleanup(self):
        self.cli.values['squad'][OTHER] = dict(id=OTHER, name='personal', workspace_id=WORKSPACE)
        self.cli.members[OTHER] = [dict(member_id=AGENT, member_type='agent')]
        self.assertEqual(self.invoke('--cleanup', '--mode', 'run', '--yes')[0], 1)
        self.assertFalse(self.cli.writes())
        del self.cli.values['squad'][OTHER]
        self.cli.values['agent'][OTHER] = dict(id=OTHER, name='personal', workspace_id=WORKSPACE)
        self.cli.bindings[OTHER] = [dict(id=SKILL)]
        self.assertEqual(self.invoke('--cleanup', '--mode', 'run', '--yes')[0], 1)
        self.assertFalse(self.cli.writes())

    def test_unconfirmed_write_never_clears_cache_or_receipt(self):
        (self.cache / 'preflight.local.json').write_text('{}', encoding='utf-8')
        self.cli.ignore_write = True
        self.assertEqual(self.invoke('--cleanup', '--cleancache', '--mode', 'run', '--yes')[0], 1)
        self.assertTrue((self.cache / 'preflight.local.json').exists())
        self.assertTrue(all(x['status'] == 'created' for x in cleanup.Journal(self.root).data['resources']))

    def test_pending_receipts_block_and_an_empty_scope_is_a_success(self):
        self.journal.data['resources'][0].update(status='pending', id=None)
        self.journal.save()
        self.assertEqual(self.invoke('--cleanup', '--mode', 'run', '--yes')[0], 1)
        self.journal.data['resources'] = []
        self.journal.save()
        code, output = self.invoke('--cleanup', '--workspace', WORKSPACE, '--mode', 'run', '--yes')
        self.assertEqual(code, 0, output)
        self.assertIn('No pending receipts', output)
        self.assertFalse(self.cli.writes())

    def test_legacy_preview_and_confirmed_cleanup_without_any_creation_journal(self):
        backend = self.seed_legacy()
        before = copy.deepcopy(self.cli.values)
        code, output = self.invoke('--cleanup')
        self.assertEqual(code, 0, output)
        self.assertIn('[legacy]', output)
        self.assertFalse(self.journal.path.exists())
        self.assertEqual(self.cli.values, before)
        self.assertEqual(self.invoke('--cleanup', '--mode', 'run')[0], 1)
        self.assertFalse(self.journal.path.exists())
        code, output = self.invoke('--cleanup', '--mode', 'run', '--yes')
        self.assertEqual(code, 0, output)
        self.assertEqual(len(self.cli.writes()), 4)
        self.assertEqual(self.cli.values['agent'][OTHER], before['agent'][OTHER])
        self.assertTrue(self.cli.values['agent'][backend]['archived_at'])
        recovered = cleanup.Journal(self.root).data['resources']
        self.assertEqual(len(recovered), 4)
        self.assertTrue(all(x['status'] == 'deleted' and 'legacy_fingerprint' in x for x in recovered))
        self.cli.calls.clear()
        self.assertEqual(self.invoke('--cleanup', '--mode', 'run', '--yes')[0], 0)
        self.assertFalse(self.cli.writes())

    def test_legacy_partial_failure_retries_saved_ids_without_duplicates(self):
        self.seed_legacy()
        self.cli.fail = 'agent'
        self.assertEqual(self.invoke('--cleanup', '--mode', 'run', '--yes')[0], 1)
        saved = cleanup.Journal(self.root).data['resources']
        self.assertEqual(len(saved), 4)
        self.assertEqual(next(x['status'] for x in saved if x['kind'] == 'squad'), 'deleted')
        self.cli.fail = None
        self.cli.calls.clear()
        self.assertEqual(self.invoke('--cleanup', '--mode', 'run', '--yes')[0], 0)
        self.assertNotIn(['squad', 'delete', SQUAD], self.cli.writes())
        self.assertEqual(len(cleanup.Journal(self.root).data['resources']), 4)

    def test_legacy_historical_prompt_and_suffixed_squad_name_are_supported(self):
        self.seed_legacy()
        self.cli.values['agent'][AGENT]['instructions'] = '【我是谁】\n旧版 Leader 使用 `multica-verification`。'
        self.cli.values['squad'][SQUAD]['name'] = 'DevSquad [software-development]'
        code, output = self.invoke('--cleanup', '--mode', 'run', '--yes')
        self.assertEqual(code, 0, output)
        self.assertEqual(len(self.cli.writes()), 4)

    def test_legacy_and_recorded_resources_merge_without_claiming_unrelated_names(self):
        self.seed_legacy()
        self.journal = cleanup.Journal(self.root)
        self.journal.data['resources'] = [dict(receipt=str(uuid.uuid4()), api_url=URL,
            workspace_id=WORKSPACE, kind='agent', id=AGENT, name='Leader', status='created')]
        self.journal.save()
        code, output = self.invoke('--cleanup', '--mode', 'run', '--yes')
        self.assertEqual(code, 0, output)
        saved = cleanup.Journal(self.root).data['resources']
        self.assertEqual(len(saved), 4)
        self.assertEqual(len([x for x in saved if x['id'] == AGENT]), 1)
        self.assertNotIn('archived_at', self.cli.values['agent'][OTHER])

    def test_legacy_bridge_resources_and_private_workspace_fallback(self):
        self.seed_legacy()
        (self.cache / 'setup.local.json').unlink()
        wizard_path = self.root / '.cache/bridge.local.json'
        wizard_path.parent.mkdir(parents=True, exist_ok=True)
        wizard_path.write_text(json.dumps(dict(private_workspace_id=WORKSPACE)), encoding='utf-8')
        interface, skill = str(uuid.UUID(int=8)), str(uuid.UUID(int=9))
        self.cli.values['agent'][interface] = dict(id=interface, name='OldCustomPrivateIntake',
            workspace_id=WORKSPACE, instructions='MULTICA_PRIVATE_INTAKE')
        self.cli.values['skill'][skill] = dict(id=skill, name='multica-create-issue',
            workspace_id=WORKSPACE, content='MULTICA_CREATE_ISSUE_MIRROR')
        self.cli.bindings[interface] = [dict(id=skill, name='multica-create-issue')]
        code, output = self.invoke('--cleanup', '--mode', 'run', '--yes')
        self.assertEqual(code, 0, output)
        self.assertEqual(len(self.cli.writes()), 6)

    def test_legacy_shared_references_and_changed_evidence_stop_before_deletion(self):
        self.seed_legacy()
        self.cli.bindings[OTHER] = [dict(id=SKILL, name='multica-verification')]
        self.assertEqual(self.invoke('--cleanup', '--mode', 'run', '--yes')[0], 1)
        self.assertFalse(self.cli.writes())
        self.assertFalse(self.journal.path.exists())
        self.cli.bindings.pop(OTHER)
        def mutate(_):
            self.cli.values['agent'][AGENT]['instructions'] += '\nUser changed this agent.'
            return True
        with patch.object(cleanup, 'confirm', side_effect=mutate):
            code, output = self.invoke('--cleanup', '--mode', 'run', '--yes')
        self.assertEqual(code, 1, output)
        self.assertIn('evidence changed', output)
        self.assertFalse(self.cli.writes())

    def test_legacy_orphan_skill_and_same_name_unrelated_skill(self):
        self.seed_legacy()
        self.cli.values['agent'] = {OTHER: self.cli.values['agent'][OTHER]}
        self.cli.values['squad'] = {}
        self.cli.bindings = {}
        unrelated = str(uuid.UUID(int=10))
        self.cli.values['skill'][unrelated] = dict(id=unrelated, name='multica-verification',
            workspace_id=WORKSPACE, content='My unrelated package')
        code, output = self.invoke('--cleanup', '--mode', 'run', '--yes')
        self.assertEqual(code, 0, output)
        self.assertEqual(self.cli.writes(), [['skill', 'delete', SKILL, '--yes']])
        self.assertIn(unrelated, self.cli.values['skill'])

    def test_legacy_combined_cleanup_saves_recovery_before_clearing_cache(self):
        self.seed_legacy()
        code, output = self.invoke('--cleanup', '--cleancache', '--mode', 'run', '--yes')
        self.assertEqual(code, 0, output)
        self.assertFalse((self.cache / 'setup.local.json').exists())
        self.assertEqual(len(cleanup.Journal(self.root).data['resources']), 4)

    def test_legacy_custom_squad_name_keeps_the_development_roster(self):
        self.seed_legacy()
        path = self.sync / 'squad-bootstrap.example.json'
        config = json.loads(path.read_text(encoding='utf-8'))
        source = json.loads((ROOT / 'scripts/multica-sync/squad-bootstrap.example.json').read_text(encoding='utf-8'))
        config['agents'].append(next(x for x in source['agents'] if x['stem'] == 'architect'))
        config['squad']['name'] = 'CustomDevelopment'
        path.write_text(json.dumps(config), encoding='utf-8')
        text = (ROOT / 'templates/zh_CN/agents/architect.md').read_text(encoding='utf-8')
        target = self.root / 'templates/zh_CN/agents/architect.md'
        target.write_text(text, encoding='utf-8')
        identifier = str(uuid.UUID(int=10))
        self.cli.values['agent'][identifier] = dict(id=identifier, name='Architect', workspace_id=WORKSPACE,
            instructions=text.split('```text\n', 1)[1].split('\n```', 1)[0])
        self.cli.values['squad'][SQUAD]['name'] = 'CustomDevelopment'
        self.cli.members[SQUAD].append(dict(member_id=identifier, member_type='agent'))
        code, output = self.invoke('--cleanup', '--mode', 'run', '--yes')
        self.assertEqual(code, 0, output)
        self.assertEqual(len(self.cli.writes()), 5)

    def test_project_recovery_survives_offline_cache_reset(self):
        path = self.cache / 'project-bindings.local.json'
        contents = b'{"version":1,"bindings":{"pending":{"creating":true}}}'
        path.write_bytes(contents)
        code, output = self.invoke('--cleancache', '--mode', 'run', '--yes')
        self.assertEqual(code, 0, output)
        self.assertEqual(path.read_bytes(), contents)
        self.assertFalse(self.cli.calls)

    def test_cache_cleanup_resets_connection_offline_and_preserves_receipts(self):
        self.seed_cache()
        owned = self.journal.path.read_bytes()
        environment = dict(os.environ)
        profile = self.root / 'native-profile.local.json'
        profile.write_bytes(b'host-managed login')
        product = self.root / 'product/MULTICA.md'
        product.parent.mkdir()
        product.write_bytes(b'existing product declarations')
        with patch.object(wizard.Wizard, 'connection', side_effect=AssertionError('must stay offline')):
            self.assertEqual(self.invoke('--cleancache')[0], 0)
            self.assertTrue((self.cache / 'setup.local.json').exists())
            self.assertEqual(self.invoke('--cleancache', '--mode', 'run', '--yes')[0], 0)
        self.assertFalse((self.cache / 'setup.local.json').exists())
        self.assertFalse((self.cache / 'preflight.local.json').exists())
        self.assertFalse((self.cache / 'config.local.json').exists())
        self.assertEqual(self.journal.path.read_bytes(), owned)
        self.assertEqual(profile.read_bytes(), b'host-managed login')
        self.assertEqual(product.read_bytes(), b'existing product declarations')
        self.assertEqual(dict(os.environ), environment)
        self.assertFalse(self.cli.calls)

    def test_reset_clears_new_and_legacy_cache_locations(self):
        self.seed_cache()
        for name in ('setup.local.json', 'preflight.local.json'):
            (self.sync / name).write_bytes(b'{conflicting legacy cache')
        code, output = self.invoke('--cleancache', '--mode', 'run', '--yes')
        self.assertEqual(code, 0, output)
        for folder in (self.cache, self.sync):
            for name in ('setup.local.json', 'preflight.local.json'):
                self.assertFalse((folder / name).exists())
        self.assertTrue(self.journal.path.exists())

    def seed_bridge_reset(self):
        bridge_config = self.root / '.cache/bridge.local.json'
        bridge_config.parent.mkdir(parents=True, exist_ok=True)
        script = self.root / 'scripts/multica-bridge/bridge.py'
        script.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / 'scripts/multica-bridge/bridge.py', script)
        bridge_config.write_bytes(b'{broken bridge config')
        state = bridge_config.with_suffix('.runtime') / 'state.json'
        state.parent.mkdir()
        state.write_bytes(b'{historical mappings')
        (state.parent / 'bridge.log').write_bytes(b'historical log')
        return bridge_config, state

    def test_reset_archives_bridge_mappings_and_removes_active_config(self):
        self.seed_cache()
        bridge_config, state = self.seed_bridge_reset()
        config_before, state_before = bridge_config.read_bytes(), state.read_bytes()
        code, output = self.invoke('--cleancache')
        self.assertEqual(code, 0, output)
        self.assertTrue(bridge_config.exists())
        self.assertFalse(list(bridge_config.parent.glob('config.reset-*.runtime')))
        code, output = self.invoke('--cleancache', '--mode', 'run', '--yes')
        self.assertEqual(code, 0, output)
        self.assertFalse(bridge_config.exists())
        self.assertFalse(state.exists())
        backup, = bridge_config.parent.glob('config.reset-*.runtime')
        self.assertEqual((backup / 'state.json').read_bytes(), state_before)
        self.assertEqual((backup / 'config.local.json').read_bytes(), config_before)
        self.assertEqual((state.parent / 'bridge.log').read_bytes(), b'historical log')
        with patch.dict(os.environ, {'MULTICA_API_TOKEN': '', 'MULTICA_API_URL': ''}):
            obj = wizard.Wizard(wizard.parser().parse_args([]), self.root)
            obj.args.default_api_url = None
            self.assertEqual(obj.cache(), {})
            self.assertEqual(obj.connection(), ({}, None, ''))
            self.assertEqual(obj.bridge_config()[1], None)
        self.assertFalse(self.cli.calls)

    def test_running_bridge_blocks_reset_without_removing_credentials(self):
        self.seed_cache()
        bridge_config, state = self.seed_bridge_reset()
        bridge = wizard.load_bridge_module(self.root)
        before = {path: path.read_bytes() for path in (bridge_config, state, self.cache / 'config.local.json')}
        with bridge.Lock(state.parent / 'process.lock'):
            code, output = self.invoke('--cleancache', '--mode', 'run', '--yes')
        self.assertEqual(code, 1, output)
        self.assertIn('Stop the bridge', output)
        self.assertEqual({path: path.read_bytes() for path in before}, before)
        self.assertFalse(list(bridge_config.parent.glob('config.reset-*.runtime')))

    def test_reset_refuses_configuration_created_since_preview(self):
        obj = wizard.Wizard(wizard.parser().parse_args(['--cleancache']), self.root)
        plan = cleanup.cache_plan(obj)
        target = self.cache / 'config.local.json'
        target.write_bytes(b'{new connection')
        with self.assertRaises(wizard.SetupError):
            cleanup.remove_caches(obj, plan)
        self.assertEqual(target.read_bytes(), b'{new connection')

    def test_cache_symlink_and_concurrent_change_are_refused(self):
        obj = wizard.Wizard(wizard.parser().parse_args(['--cleancache']), self.root)
        target = self.cache / 'setup.local.json'
        target.write_text('{}', encoding='utf-8')
        plan = cleanup.cache_plan(obj)
        target.write_text('{changed}', encoding='utf-8')
        with self.assertRaises(wizard.SetupError):
            cleanup.remove_caches(obj, plan)
        target.unlink()
        try:
            target.symlink_to(self.journal.path)
        except OSError:
            return
        with self.assertRaises(wizard.SetupError):
            cleanup.cache_plan(obj)

    def test_other_workspace_receipts_survive_and_api_mismatch_cannot_delete(self):
        foreign = dict(receipt=str(uuid.uuid4()), api_url=URL, workspace_id=OTHER,
                       kind='agent', id=OTHER, name='foreign', status='created')
        self.journal.data['resources'].append(foreign)
        self.journal.save()
        with patch.dict(os.environ, MULTICA_API_URL='https://different.example.invalid'):
            self.assertEqual(self.invoke('--cleanup', '--workspace', WORKSPACE, '--mode', 'run', '--yes')[0], 1)
            self.assertFalse(self.cli.writes())
        code, output = self.invoke('--cleanup', '--workspace', WORKSPACE, '--mode', 'run', '--yes')
        self.assertEqual(code, 0, output)
        self.assertEqual(cleanup.Journal(self.root).data['resources'][-1], foreign)

    def test_interactive_cancel_preserves_scope_and_confirmation_can_execute(self):
        obj = wizard.Wizard(wizard.parser().parse_args(['--cleanup', '--mode', 'run']), self.root)
        with patch.object(wizard, 'stdin_terminal', return_value=True), \
                patch.object(obj.console, 'prompt', return_value='no'):
            with self.assertRaises(KeyboardInterrupt):
                cleanup.confirm(obj)
        with patch.object(wizard, 'stdin_terminal', return_value=True), \
                patch.object(obj.console, 'prompt', return_value='CLEAN'):
            self.assertTrue(cleanup.confirm(obj))

    def test_cleanup_flag_conflicts_fail_before_io(self):
        for args in (['--yes'], ['--cleanup', '--mode', 'start'], ['--cleanup', '--repo', 'product'],
                     ['--cleancache', '--workspace', WORKSPACE], ['--cleanup', '--yes'],
                     ['--cleanup', '--start-bridge'], ['--cleanup', '--bridge']):
            with self.subTest(args=args):
                self.assertEqual(self.invoke(*args)[0], 1)
        self.assertFalse(self.cli.calls)

    def test_http_create_receipts_precede_request_and_capture_returned_ids(self):
        self.journal.data['resources'] = []
        self.journal.save()
        client = MulticaClient(URL, TOKEN)
        response = dict(id=AGENT, name='new', workspace_id=WORKSPACE)
        def send(*args, **kwargs):
            entry = cleanup.Journal(self.root).data['resources'][0]
            self.assertEqual(entry['status'], 'pending')
            self.assertIsNone(entry['id'])
            return response, 201
        with patch.dict(os.environ, MULTICA_SETUP_TRACK_CREATES='1'), \
                patch.object(cleanup, '__file__', str(self.sync / 'setup_cleanup.py')), \
                patch.object(client, '_send_request', side_effect=send):
            client.create_agent(WORKSPACE, {'name': 'new'})
        entry = cleanup.Journal(self.root).data['resources'][0]
        self.assertEqual((entry['status'], entry['id']), ('created', AGENT))

    def test_ambiguous_create_leaves_pending_and_updates_never_claim_ownership(self):
        self.journal.data['resources'] = []
        self.journal.save()
        client = MulticaClient(URL, TOKEN)
        with patch.dict(os.environ, MULTICA_SETUP_TRACK_CREATES='1'), \
                patch.object(cleanup, '__file__', str(self.sync / 'setup_cleanup.py')), \
                patch.object(client, '_send_request', side_effect=TimeoutError):
            with self.assertRaises(TimeoutError):
                client.create_skill(WORKSPACE, {'name': 'new'})
        self.assertEqual(cleanup.Journal(self.root).data['resources'][0]['status'], 'pending')
        before = self.journal.path.read_bytes()
        with patch.dict(os.environ, MULTICA_SETUP_TRACK_CREATES='1'), \
                patch.object(client, '_send_request', return_value=({}, 200)):
            client.update_skill(WORKSPACE, SKILL, {'content': 'new'})
        self.assertEqual(self.journal.path.read_bytes(), before)

    def test_bridge_create_uses_the_same_journal(self):
        path = ROOT / 'scripts/multica-bridge/bridge.py'
        spec = importlib.util.spec_from_file_location('cleanup_bridge_test', path)
        bridge = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bridge)
        self.journal.data['resources'] = []
        self.journal.save()
        with patch.dict(os.environ, MULTICA_SETUP_TRACK_CREATES='1'), \
                patch.object(cleanup, '__file__', str(self.sync / 'setup_cleanup.py')), \
                patch.object(bridge, 'cli_path', return_value='fixture-cli'), \
                patch.object(bridge.CLI, '_call', return_value=dict(id=SKILL)):
            bridge.CLI(None).call(WORKSPACE, ['skill', 'create', '--name', 'interface'])
        entry = cleanup.Journal(self.root).data['resources'][0]
        self.assertEqual((entry['kind'], entry['id'], entry['status']), ('skill', SKILL, 'created'))

    def test_native_cli_cleanup_against_loopback_api(self):
        try:
            cli_path = wizard.native_cli(os.environ.get('MULTICA_GUIDANCE_CLI'))
        except wizard.SetupError:
            self.skipTest('Native CLI not installed; other cleanup tests remain offline')
        sys.path.insert(0, str(ROOT / 'scripts/tests'))
        from onboarding_fixture import Fixture, PRIVATE, RUNTIME as NATIVE_RUNTIME, TOKEN as NATIVE_TOKEN
        self.journal.data['resources'] = []
        self.journal.save()
        with Fixture() as fixture, patch.dict(os.environ, MULTICA_SETUP_TRACK_CREATES='1',
                MULTICA_API_TOKEN=NATIVE_TOKEN, MULTICA_API_URL=fixture.url), \
                patch.object(cleanup, '__file__', str(self.sync / 'setup_cleanup.py')):
            client = MulticaClient(fixture.url, NATIVE_TOKEN)
            skill, _ = client.create_skill(PRIVATE, {'name': 'owned-skill', 'content': 'fixture'})
            agent = client.create_agent(PRIVATE, {'name': 'owned-agent', 'runtime_id': NATIVE_RUNTIME,
                'instructions': 'fixture', 'skill_ids': [skill['id']]})
            squad = client.create_squad(PRIVATE, {'name': 'owned-squad', 'leader_id': agent['id']})
            output = io.StringIO()
            with patch.object(wizard.Wizard, 'bridge_status', return_value={'running': False}), \
                    contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                code = wizard.main(['--cleanup', '--workspace', PRIVATE, '--cli-path', cli_path,
                    '--mode', 'run', '--yes', '--output-lang', 'en'], self.root)
            self.assertEqual(code, 0, output.getvalue() + repr(fixture.requests))
            self.assertNotIn(NATIVE_TOKEN, output.getvalue())
            self.assertTrue(fixture.data['agents'][agent['id']]['archived_at'])
            self.assertTrue(fixture.data['squads'][squad['id']]['archived_at'])
            self.assertNotIn(skill['id'], fixture.data['skills'])
            self.assertEqual(fixture.external_attempts, 0)

    def test_native_cli_recovers_and_cleans_a_pre_receipt_install(self):
        try:
            cli_path = wizard.native_cli(os.environ.get('MULTICA_GUIDANCE_CLI'))
        except wizard.SetupError:
            self.skipTest('Native CLI not installed')
        sys.path.insert(0, str(ROOT / 'scripts/tests'))
        from onboarding_fixture import Fixture, PRIVATE, RUNTIME as NATIVE_RUNTIME, TOKEN as NATIVE_TOKEN
        self.seed_legacy()
        with Fixture() as fixture, patch.dict(os.environ, MULTICA_API_TOKEN=NATIVE_TOKEN,
                                              MULTICA_API_URL=fixture.url):
            client = MulticaClient(fixture.url, NATIVE_TOKEN)
            skill, _ = client.create_skill(PRIVATE, {'name': 'multica-verification',
                'content': self.cli.values['skill'][SKILL]['content'], 'files': []})
            agents = []
            for value in self.cli.values['agent'].values():
                if value['id'] != OTHER:
                    agents.append(client.create_agent(PRIVATE, dict(name=value['name'],
                        runtime_id=NATIVE_RUNTIME, instructions=value['instructions'], skill_ids=[skill['id']])))
            squad = client.create_squad(PRIVATE, dict(name='DevSquad', leader_id=agents[0]['id']))
            client.update_squad(PRIVATE, squad['id'], {'instructions': self.cli.values['squad'][SQUAD]['instructions']})
            for agent in agents:
                client.add_squad_member(PRIVATE, squad['id'], agent['id'])
            self.assertFalse(self.journal.path.exists())
            output = io.StringIO()
            with patch.object(wizard.Wizard, 'bridge_status', return_value={'running': False}), \
                    contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                code = wizard.main(['--cleanup', '--workspace', PRIVATE, '--cli-path', cli_path,
                    '--mode', 'run', '--yes', '--output-lang', 'en'], self.root)
            self.assertEqual(code, 0, output.getvalue() + repr(fixture.requests))
            self.assertNotIn(NATIVE_TOKEN, output.getvalue())
            self.assertEqual(len(cleanup.Journal(self.root).data['resources']), 4)
            self.assertTrue(all(value['archived_at'] for value in fixture.data['agents'].values()))
            self.assertTrue(fixture.data['squads'][squad['id']]['archived_at'])
            self.assertNotIn(skill['id'], fixture.data['skills'])
            self.assertEqual(fixture.external_attempts, 0)


    def test_verified_intake_rename_updates_only_exact_ownership_receipt(self):
        fake_script = self.sync / 'setup_cleanup.py'
        fake_script.write_text('', encoding='utf-8')
        actor = dict(id=AGENT, workspace_id=WORKSPACE, name='user[pc-work]接单')
        with patch.object(cleanup, '__file__', str(fake_script)):
            original = (self.cache / cleanup.JOURNAL).read_bytes()
            cleanup.rename_owned_agent_receipt(dict(actor, id=RUNTIME), WORKSPACE, 'agent')
            cleanup.rename_owned_agent_receipt(actor, OTHER, 'agent')
            cleanup.rename_owned_agent_receipt(actor, WORKSPACE, 'different-name')
            self.assertEqual((self.cache / cleanup.JOURNAL).read_bytes(), original)
            cleanup.rename_owned_agent_receipt(actor, WORKSPACE, 'agent')
            after = cleanup.Journal(self.root).data['resources']
            self.assertEqual(next(x for x in after if x['id'] == AGENT)['name'], actor['name'])
            self.assertEqual(next(x for x in after if x['id'] == SKILL)['name'], 'skill')
            saved = (self.cache / cleanup.JOURNAL).read_bytes()
            cleanup.rename_owned_agent_receipt(actor, WORKSPACE, 'agent')
            self.assertEqual((self.cache / cleanup.JOURNAL).read_bytes(), saved)
            self.cli.values['agent'][AGENT]['name'] = actor['name']
            code, output = self.invoke('--cleanup', '--mode', 'run', '--yes')
            self.assertEqual(code, 0, output)
            self.assertTrue(self.cli.values['agent'][AGENT].get('archived_at'))

    def test_recover_owned_skill_resolves_pending_mirror_intake_receipt(self):
        fake_script = self.sync / 'setup_cleanup.py'
        fake_script.write_text('', encoding='utf-8')
        recovered_skill = str(uuid.UUID(int=99))
        with patch.dict(os.environ, MULTICA_SETUP_TRACK_CREATES='1', MULTICA_API_URL=URL), \
                patch.object(cleanup, '__file__', str(fake_script)):
            with cleanup.creation('skill', WORKSPACE, URL, 'multica-create-issue'):
                pass
            pending = [x for x in cleanup.Journal(self.root).data['resources'] if x['name'] == 'multica-create-issue']
            self.assertEqual([x['status'] for x in pending], ['pending'])
            cleanup.recover_owned_skill(dict(id=recovered_skill, name='multica-create-issue'), WORKSPACE)
            resolved = [x for x in cleanup.Journal(self.root).data['resources'] if x['name'] == 'multica-create-issue']
            self.assertEqual([(x['kind'], x['id'], x['status']) for x in resolved],
                             [('skill', recovered_skill, 'created')])

    def test_legacy_shared_intake_not_found_or_archived_does_not_abort_cleanup(self):
        shared_agent = str(uuid.UUID(int=93))
        shared_runtime = str(uuid.UUID(int=94))
        member_id = str(uuid.UUID(int=95))
        private_intake_id = str(uuid.UUID(int=96))
        (self.cache / 'bridge.local.json').write_text(json.dumps(dict(
            team_workspace_id=OTHER, private_workspace_id=WORKSPACE, member_id=member_id,
            runtime_id=RUNTIME, private_intake_agent_id=private_intake_id,
            intake_agent_id=shared_agent, intake_runtime_id=shared_runtime,
            label='hand-off', poll_seconds=5,
            routes=dict(development=dict(squad_id=SQUAD, leader_id=AGENT),
                        bug_fix=dict(squad_id=SQUAD, leader_id=AGENT)),
        )), encoding='utf-8')
        parent = self.cli
        for mode in ('not-found', 'archived'):
            with self.subTest(mode=mode):
                class IntakeCLI(FakeCLI):
                    def call(inner, workspace, args, raw=False):
                        if args == ['workspace', 'list']:
                            return [dict(id=WORKSPACE, name='Execution'), dict(id=OTHER, name='Shared')]
                        if args[:2] == ['workspace', 'get']:
                            return dict(id=workspace)
                        if workspace == OTHER and args == ['agent', 'get', shared_agent]:
                            if mode == 'not-found':
                                raise wizard.ChildError('agent lookup', 'not-found', 4)
                            return dict(id=shared_agent, workspace_id=OTHER, name='alice[host]接单',
                                        archived_at='2026-01-01T00:00:00Z')
                        result = super().call(workspace, args, raw)
                        if len(args) == 2 and args[1] == 'list' and isinstance(result, list):
                            return [x for x in result if x.get('workspace_id') == workspace]
                        return result
                self.cli = IntakeCLI()
                self.cli.values = copy.deepcopy(parent.values)
                real_loader = wizard.load_bridge_module
                with patch.object(wizard, 'load_bridge_module', side_effect=lambda _root: real_loader(ROOT)):
                    code, output = self.invoke('--cleanup', '--mode', 'dry-run')
                self.assertEqual(code, 0, output)


if __name__ == '__main__':
    unittest.main()
