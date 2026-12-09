"""Optional native-assignment enrollment, idempotency and identity boundaries on single-task bridge."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from test_single_task import SingleCLI, SINGLE_CONFIG, DEV_LEADER, FIX_SQUAD, PRIVATE_INTAKE, PRIVATE_SKILL, PRODUCER, RUNTIME
from test_bridge import bridge, TEAM, PRIVATE, MEMBER, SOURCE, AGENT, SQUAD
from agent_args import model_settings
import intake_agent
import single_setup

INTAKE, SHARED_RUNTIME, DAEMON = [str(bridge.uuid.UUID(int=n)) for n in (81, 82, 83)]


class IntakeCLI(SingleCLI):
    def __init__(self):
        super().__init__()
        self.runtimes[0].update(provider='codex', daemon_id=DAEMON)
        self.shared_runtime = dict(id=SHARED_RUNTIME, name='Shared Codex', provider='codex',
                                   daemon_id=DAEMON, workspace_id=TEAM)
        self.shared_agents = []
        self.lose_intake = False

    def call(self, workspace, args, body=None, raw=False):
        settings = {flag[2:].replace('-', '_'): args[args.index(flag) + 1]
                    for flag in ('--model', '--thinking-level') if flag in args}
        if workspace == TEAM and args[:2] == ['runtime', 'list']:
            return copy.deepcopy(getattr(self, 'shared_runtimes', [self.shared_runtime]))
        if workspace == TEAM and args[:2] == ['agent', 'list']:
            if '--include-archived' in args:
                return copy.deepcopy(self.shared_agents)
            return copy.deepcopy([x for x in self.shared_agents if not x.get('archived_at')])
        if workspace == TEAM and args[:2] == ['agent', 'get']:
            return copy.deepcopy(next(x for x in self.shared_agents if x['id'] == args[2]))
        if workspace == TEAM and args[:2] == ['agent', 'create']:
            self.calls.append((workspace, args, body))
            name = args[args.index('--name') + 1]
            if any(x.get('name') == name for x in self.shared_agents):
                raise bridge.BridgeError(f'Request conflict: an agent named "{name}" already exists in this workspace')
            record = dict(id=INTAKE, workspace_id=TEAM, name=name,
                          owner_id=MEMBER, runtime_id=args[args.index('--runtime-id') + 1],
                          instructions=args[args.index('--instructions') + 1], permission_mode='public_to',
                          invocation_targets=[dict(target_type='workspace', target_id=TEAM)], custom_args=[])
            record.update(settings)
            self.shared_agents.append(record)
            if self.lose_intake:
                self.lose_intake = False
                raise bridge.BridgeError('Intake create response lost')
            return copy.deepcopy(record)
        if workspace == TEAM and args[:2] == ['agent', 'archive']:
            self.calls.append((workspace, args, body))
            actor = next(x for x in self.shared_agents if x['id'] == args[2])
            actor['archived_at'] = '2026-12-06T00:00:00Z'
            return copy.deepcopy(actor)
        if workspace == TEAM and args[:2] == ['agent', 'update']:
            self.calls.append((workspace, args, body))
            actor = next(x for x in self.shared_agents if x['id'] == args[2])
            if '--instructions' in args:
                actor['instructions'] = args[args.index('--instructions') + 1]
            if '--name' in args:
                actor['name'] = args[args.index('--name') + 1]
            if '--runtime-id' in args:
                actor['runtime_id'] = args[args.index('--runtime-id') + 1]
            actor.update(settings)
            return copy.deepcopy(actor)
        if workspace == PRIVATE and args[:2] == ['agent', 'create']:
            self.calls.append((workspace, args, body))
            record = dict(id=PRIVATE_INTAKE, name=args[args.index('--name') + 1], workspace_id=PRIVATE,
                          runtime_id=args[args.index('--runtime-id') + 1],
                          instructions=args[args.index('--instructions') + 1],
                          permission_mode='private', custom_args=json.loads(args[args.index('--custom-args') + 1]))
            record.update(settings)
            self.agents.append(record)
            return copy.deepcopy(record)
        if workspace == PRIVATE and args[:2] == ['agent', 'update']:
            self.calls.append((workspace, args, body))
            actor = next(x for x in self.agents if x['id'] == args[2])
            if '--instructions' in args:
                actor['instructions'] = args[args.index('--instructions') + 1]
            if '--runtime-id' in args:
                actor['runtime_id'] = args[args.index('--runtime-id') + 1]
            if '--custom-args' in args:
                actor['custom_args'] = json.loads(args[args.index('--custom-args') + 1])
            actor.update(settings)
            return copy.deepcopy(actor)
        if workspace == PRIVATE and args[:2] == ['skill', 'create']:
            self.calls.append((workspace, args, body))
            record = dict(id=PRIVATE_SKILL, workspace_id=PRIVATE, name=args[args.index('--name') + 1],
                          content=args[args.index('--content') + 1], files=[], revision=1)
            self.private_skills[PRIVATE_SKILL] = record
            return copy.deepcopy(record)
        if workspace == PRIVATE and args[:2] == ['skill', 'update']:
            self.calls.append((workspace, args, body))
            rec = self.private_skills[args[2]]
            rec['content'] = args[args.index('--content') + 1]
            rec['revision'] += 1
            return copy.deepcopy(rec)
        if workspace == PRIVATE and args[:3] == ['skill', 'files', 'upsert']:
            self.calls.append((workspace, args, body))
            rec = self.private_skills[args[3]]
            p = args[args.index('--path') + 1]
            c = args[args.index('--content') + 1]
            rec['files'] = [x for x in rec['files'] if x['path'] != p] + [dict(path=p, content=c)]
            rec['revision'] += 1
            return copy.deepcopy(rec)
        if workspace == PRIVATE and args[:3] == ['agent', 'skills', 'add']:
            self.calls.append((workspace, args, body))
            sid = args[args.index('--skill-ids') + 1]
            self.agent_skills[args[3]] = [dict(id=sid, skill_id=sid, name='multica-create-issue', enabled=True, workspace_id=PRIVATE)]
            return {}
        return super().call(workspace, args, body, raw)


class AgentIntakeSetupTests(unittest.TestCase):
    def setUp(self):
        hostname = patch.object(intake_agent.socket, 'gethostname', return_value='pc-work')
        hostname.start()
        self.addCleanup(hostname.stop)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'bridge.local.json'
        self.cli = IntakeCLI()
        self.agents_before_setup = [x for x in self.cli.agents if x['id'] != PRIVATE_INTAKE]
        self.cli.agents = list(self.agents_before_setup)
        self.cli.private_skills = {}
        self.cli.agent_skills = {}
        self.patch_cli = patch.object(bridge, 'CLI', return_value=self.cli)
        self.mock_cli = self.patch_cli.start()
        self.addCleanup(self.patch_cli.stop)
        self.args = SimpleNamespace(
            team_workspace=TEAM, private_workspace=PRIVATE, member=None,
            development_squad=SQUAD, fix_squad=FIX_SQUAD, runtime=RUNTIME,
            private_intake_name='PrivateIntake', private_intake_agent=None,
            project=None, language='zh_CN', label='hand-off', poll_seconds=1,
            cli_path=None, setup_mode='run', agent_intake=True, intake_runtime=None,
        )

    def run_setup(self):
        single_setup.configure(self.args, self.path, bridge)

    def writes(self):
        return [x for x in self.cli.calls if len(x[1]) >= 2 and x[1][1] in ('create', 'update', 'upsert', 'add', 'archive')]

    def test_intake_astra_migrates_for_each_provider_and_cli_overrides_block(self):
        for provider in ('codex', 'antigravity', 'claude'):
            for role in ('private-intake', 'bridge-intake'):
                with self.subTest(provider=provider, role=role):
                    actor = dict(runtime_id=RUNTIME, model='gpt-6.2-astra',
                                 thinking_level='', custom_args=[])
                    self.assertEqual(bridge.intake_model(actor, RUNTIME, provider, role),
                                     bridge.default_model(provider, role))
                    actor['model'] = bridge.default_model(provider, role)[0]
                    actor['custom_args'] = ['-m', 'gpt-6.2-astra']
                    with self.assertRaisesRegex(bridge.BridgeError, 'Astra model overrides'):
                        bridge.intake_model(actor, RUNTIME, provider, role)

    def test_native_agent_intake_create_repeat_and_cached_reuse(self):
        self.run_setup()
        value = bridge.config_load(self.path)
        self.assertNotIn('version', value)
        self.assertEqual(value['intake_agent_id'], INTAKE)
        self.assertEqual(value['intake_runtime_id'], SHARED_RUNTIME)
        self.assertEqual(value['private_intake_agent_id'], PRIVATE_INTAKE)
        self.assertEqual(self.cli.shared_agents[0]['name'], 'alice[pc-work]接单')
        self.assertEqual(model_settings(self.cli.shared_agents[0]), ('gpt-6-luna', 'low'))
        private = next(agent for agent in self.cli.agents if agent['id'] == PRIVATE_INTAKE)
        self.assertEqual(model_settings(private), ('gpt-6.2-sol', 'medium'))
        original = self.path.read_bytes()
        timestamp = self.path.stat().st_mtime_ns
        writes = list(self.writes())
        self.args.agent_intake = None
        self.run_setup()
        self.assertEqual(self.writes(), writes)
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(self.path.stat().st_mtime_ns, timestamp)

    def test_legacy_name_migrates_in_place_only_after_stopping(self):
        self.run_setup()
        before = self.path.read_bytes()
        actor = self.cli.shared_agents[0]
        actor['name'] = 'alice接单Agent'
        writes = list(self.writes())
        self.args.setup_mode = 'dry-run'
        self.run_setup()
        self.assertEqual(self.writes(), writes)
        self.args.setup_mode = 'run'
        with bridge.Lock(bridge.runtime_path(self.path) / 'process.lock'):
            with self.assertRaisesRegex(bridge.BridgeError, 'Stop the bridge'):
                self.run_setup()
        self.assertEqual(self.writes(), writes)
        self.run_setup()
        self.assertEqual(actor['name'], 'alice[pc-work]接单')
        self.assertEqual(actor['id'], INTAKE)
        self.assertEqual(len(self.cli.shared_agents), 1)
        self.assertEqual(self.path.read_bytes(), before)
        writes = list(self.writes())
        self.run_setup()
        self.assertEqual(self.writes(), writes)

    def test_existing_bridge_rejects_other_machine_and_name_conflict(self):
        self.run_setup()
        before = self.path.read_bytes()
        writes = list(self.writes())
        with patch.object(intake_agent.socket, 'gethostname', return_value='pc-other'):
            with self.assertRaisesRegex(bridge.BridgeError, 'saved identity'):
                self.run_setup()
        self.cli.shared_agents[0]['name'] = 'alice接单Agent'
        self.cli.shared_agents.append(dict(self.cli.shared_agents[0],
            id=str(bridge.uuid.UUID(int=99)), name='alice[pc-work]接单'))
        with self.assertRaisesRegex(bridge.BridgeError, 'saved identity'):
            self.run_setup()
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.writes(), writes)

    def test_fresh_setup_keeps_other_machine_intake_separate(self):
        self.cli.shared_agents.append(dict(id=str(bridge.uuid.UUID(int=99)),
            name='alice[pc-other]接单', workspace_id=TEAM))
        self.run_setup()
        self.assertEqual([x['name'] for x in self.cli.shared_agents],
                         ['alice[pc-other]接单', 'alice[pc-work]接单'])

    def test_name_uses_profile_fallback_and_validates_hostname_and_length(self):
        self.assertEqual(intake_agent.name_for(dict(id=MEMBER, name=' Display '), MEMBER, bridge),
                         'Display[pc-work]接单')
        for host in ('', '  ', 'bad\nname', 'bad[name', 'x' * 200):
            with self.subTest(host=host), patch.object(intake_agent.socket, 'gethostname', return_value=host):
                with self.assertRaises(bridge.BridgeError):
                    intake_agent.name_for(dict(id=MEMBER, username='user'), MEMBER, bridge)
        with patch.object(intake_agent.socket, 'gethostname', side_effect=OSError):
            with self.assertRaises(bridge.BridgeError):
                intake_agent.name_for(dict(id=MEMBER, username='user'), MEMBER, bridge)

    def test_lost_intake_creation_recovers_exact_agent(self):
        self.cli.lose_intake = True
        with self.assertRaisesRegex(bridge.BridgeError, 'lost'):
            self.run_setup()
        self.assertFalse(self.path.exists())
        self.run_setup()
        self.assertEqual(len(self.cli.shared_agents), 1)
        self.assertEqual(bridge.config_load(self.path)['intake_agent_id'], INTAKE)

    def test_all_providers_configure_both_intake_agents_and_repair_stale_defaults(self):
        expected = {
            'codex': (('gpt-6.2-sol', 'medium'), ('gpt-6-luna', 'low')),
            'antigravity': (('gemini-4-carbon-medium', ''), ('gemini-4-hydrogen-low', '')),
            'claude': (('sonnet', 'medium'), ('haiku', 'low')),
            'grok': (('grok-4.6', 'medium'), ('grok-4.6', 'low')),
            'omp': (('openai-codex/gpt-5.4', 'medium'), ('openai-codex/gpt-5-mini', 'low')),
        }
        for provider, (private_settings, shared_settings) in expected.items():
            with self.subTest(provider=provider):
                self.cli = IntakeCLI()
                self.cli.agents = [agent for agent in self.cli.agents if agent['id'] != PRIVATE_INTAKE]
                self.cli.private_skills = {}
                self.cli.agent_skills = {}
                self.cli.runtimes[0]['provider'] = provider
                self.cli.shared_runtime['provider'] = provider
                self.mock_cli.return_value = self.cli
                self.path = Path(self.temp.name) / (provider + '.json')
                self.run_setup()
                private = next(agent for agent in self.cli.agents if agent['id'] == PRIVATE_INTAKE)
                shared = self.cli.shared_agents[0]
                self.assertEqual(model_settings(private), private_settings)
                self.assertEqual(model_settings(shared), shared_settings)
                self.assertEqual(shared['custom_args'], [])
                self.assertEqual(private['custom_args'], bridge.CODEX_ARGS if provider == 'codex' else [])
                saved = self.path.read_bytes()
                # A runtime-only migration can leave the previous provider's managed models.
                previous = expected['claude' if provider == 'codex' else 'codex']
                for agent, settings in zip((private, shared), previous):
                    agent['model'], agent['thinking_level'] = settings
                self.args.setup_mode = 'dry-run'
                before = list(self.writes())
                self.run_setup()
                self.assertEqual(self.writes(), before)
                self.args.setup_mode = 'run'
                self.run_setup()
                self.assertEqual(model_settings(private), private_settings)
                self.assertEqual(model_settings(shared), shared_settings)
                self.assertEqual(self.path.read_bytes(), saved)
                for agent in (private, shared):
                    agent['model'] = ''
                    agent['thinking_level'] = ''
                self.run_setup()
                self.assertEqual(model_settings(private), private_settings)
                self.assertEqual(model_settings(shared), shared_settings)
                before = list(self.writes())
                self.run_setup()
                self.assertEqual(self.writes(), before)

    def test_same_runtime_preserves_manual_intake_models(self):
        self.run_setup()
        private = next(agent for agent in self.cli.agents if agent['id'] == PRIVATE_INTAKE)
        shared = self.cli.shared_agents[0]
        for agent in (private, shared):
            agent['model'], agent['thinking_level'] = 'custom-model', 'high'
        before = list(self.writes())
        self.run_setup()
        self.assertEqual(self.writes(), before)
        self.assertEqual(model_settings(private), ('custom-model', 'high'))
        self.assertEqual(model_settings(shared), ('custom-model', 'high'))

    def test_opt_out_flag_preserves_member_mode(self):
        self.args.agent_intake = False
        self.run_setup()
        self.assertNotIn('intake_agent_id', bridge.config_load(self.path))
        self.assertEqual(self.cli.shared_agents, [])

    def test_preview_has_no_remote_or_local_writes(self):
        self.args.setup_mode = 'dry-run'
        self.run_setup()
        self.assertFalse(self.path.exists())
        self.assertEqual(self.writes(), [])
        self.assertEqual(self.cli.shared_agents, [])

    def test_unowned_same_name_and_changed_binding_are_not_overwritten(self):
        self.run_setup()
        baseline = self.path.read_bytes()
        for changes in (dict(owner_id=AGENT), dict(instructions='unmanaged'),
                        dict(runtime_id=RUNTIME), dict(permission_mode='private')):
            original = copy.deepcopy(self.cli.shared_agents[0])
            self.cli.shared_agents[0].update(changes)
            writes = list(self.writes())
            with self.assertRaises(bridge.BridgeError):
                self.run_setup()
            self.assertEqual(self.writes(), writes)
            self.assertEqual(self.path.read_bytes(), baseline)
            self.cli.shared_agents[0] = original

    def test_runtime_match_never_guesses_other_computer(self):
        self.cli.shared_runtime['daemon_id'] = str(bridge.uuid.UUID(int=88))
        with self.assertRaisesRegex(bridge.BridgeError, 'intake-runtime'):
            self.run_setup()
        self.assertEqual(self.writes(), [])

    def test_identical_setup_reuses_running_bridge_without_writes(self):
        self.run_setup()
        before = self.path.read_bytes()
        writes = list(self.writes())
        with bridge.Lock(bridge.runtime_path(self.path) / 'process.lock'):
            self.run_setup()
        self.assertEqual(self.writes(), writes)
        self.assertEqual(self.path.read_bytes(), before)

    def test_identity_change_is_rejected_without_rewriting_existing_v3_state(self):
        self.run_setup()
        before = self.path.read_bytes()
        self.args.agent_intake = False
        with self.assertRaisesRegex(bridge.BridgeError, 'fresh configuration'):
            self.run_setup()
        self.assertEqual(self.path.read_bytes(), before)

    def test_fresh_setup_updates_active_owned_intake_agent_in_place(self):
        existing_id = str(bridge.uuid.UUID(int=99))
        self.cli.shared_agents.append(dict(
            id=existing_id, workspace_id=TEAM, name='alice[pc-work]接单',
            owner_id=MEMBER, runtime_id=RUNTIME,
            instructions='old\n' + intake_agent.MARKER + '\n\nMULTICA_BRIDGE_INTAKE_BINDING:old-digest',
            permission_mode='public_to',
            invocation_targets=[dict(target_type='workspace', target_id=TEAM)], custom_args=[],
        ))
        self.args.setup_mode = 'dry-run'
        self.run_setup()
        self.assertEqual(self.writes(), [])
        self.assertFalse(self.path.exists())

        self.args.setup_mode = 'run'
        self.run_setup()
        self.assertEqual(len(self.cli.shared_agents), 1)
        updated = self.cli.shared_agents[0]
        self.assertEqual(updated['id'], existing_id)
        self.assertFalse(updated.get('archived_at'))
        self.assertEqual(updated['name'], 'alice[pc-work]接单')
        self.assertEqual(updated['runtime_id'], SHARED_RUNTIME)
        self.assertEqual(bridge.config_load(self.path)['intake_agent_id'], existing_id)
        self.assertFalse(any(x[1][:2] == ['agent', 'archive'] for x in self.writes()))

    def test_existing_bridge_switches_provider_and_intake_runtime_in_place(self):
        self.run_setup()
        before = bridge.config_load(self.path)
        before_identity = bridge.identity(before)
        from single_task import digest
        legacy = digest({k: v for k, v in before.items()
                         if k not in ('poll_seconds', 'timeout_seconds', 'cli_path')})
        state_path = bridge.runtime_path(self.path) / 'state.json'
        bridge.atomic_json(state_path, {'identity': legacy, 'mappings': {}})
        original_state = state_path.read_bytes()
        alt_private_rt = str(bridge.uuid.UUID(int=84))
        alt_shared_rt = str(bridge.uuid.UUID(int=85))
        self.cli.runtimes.append(dict(id=alt_private_rt, name='Private Antigravity', provider='antigravity',
                                      daemon_id=DAEMON, workspace_id=PRIVATE))
        self.cli.shared_runtimes = [
            self.cli.shared_runtime,
            dict(id=alt_shared_rt, name='Shared Antigravity', provider='antigravity',
                 daemon_id=DAEMON, workspace_id=TEAM),
        ]

        # Dry-run before bootstrap switches Leader must succeed without writes.
        self.args.runtime = alt_private_rt
        self.args.setup_mode = 'dry-run'
        writes = list(self.writes())
        self.run_setup()
        self.assertEqual(self.writes(), writes)

        # Simulate bootstrap switching Leader to the new runtime.
        self.assertEqual(state_path.read_bytes(), original_state)
        leader = next(x for x in self.cli.agents if x['id'] == DEV_LEADER)
        leader['runtime_id'] = alt_private_rt

        # Running bridge must refuse runtime switch until stopped.
        self.args.setup_mode = 'run'
        with bridge.Lock(bridge.runtime_path(self.path) / 'process.lock'):
            with self.assertRaisesRegex(bridge.BridgeError, 'Stop the bridge'):
                self.run_setup()

        # Stopped bridge switches PrivateIntake and shared intake Agent in-place.
        self.run_setup()
        after = bridge.config_load(self.path)
        self.assertEqual(bridge.identity(after), before_identity)
        restored = bridge.Bridge(after, bridge.runtime_path(self.path), self.cli)
        self.assertEqual(restored.state['identity'], legacy)
        self.assertEqual(restored.state['config_identity'], before_identity)
        self.assertEqual(after['runtime_id'], alt_private_rt)
        self.assertEqual(after['intake_runtime_id'], alt_shared_rt)
        self.assertEqual(after['intake_agent_id'], INTAKE)
        self.assertEqual(after['private_intake_agent_id'], PRIVATE_INTAKE)
        self.assertEqual(len(self.cli.shared_agents), 1)
        self.assertEqual(self.cli.shared_agents[0]['runtime_id'], alt_shared_rt)
        self.assertEqual(model_settings(self.cli.shared_agents[0]), ('gemini-4-hydrogen-low', ''))
        self.assertFalse(self.cli.shared_agents[0].get('archived_at'))
        priv = next(x for x in self.cli.agents if x['id'] == PRIVATE_INTAKE)
        self.assertEqual(priv['runtime_id'], alt_private_rt)
        self.assertEqual(priv['custom_args'], [])
        self.assertEqual(model_settings(priv), ('gemini-4-carbon-medium', ''))
        self.assertFalse(any(x[1][:2] == ['agent', 'archive'] for x in self.writes()))

        # Switching back to Codex restores managed CODEX_ARGS on PrivateIntake in-place.
        leader['runtime_id'] = RUNTIME
        self.args.runtime = RUNTIME
        self.run_setup()
        restored = bridge.config_load(self.path)
        self.assertEqual(bridge.identity(restored), before_identity)
        self.assertEqual(restored['runtime_id'], RUNTIME)
        self.assertEqual(restored['intake_runtime_id'], SHARED_RUNTIME)
        self.assertEqual(self.cli.shared_agents[0]['runtime_id'], SHARED_RUNTIME)
        self.assertEqual(model_settings(self.cli.shared_agents[0]), ('gpt-6-luna', 'low'))
        self.assertEqual(priv['runtime_id'], RUNTIME)
        self.assertEqual(priv['custom_args'], bridge.CODEX_ARGS)
        self.assertEqual(model_settings(priv), ('gpt-6.2-sol', 'medium'))

    def test_partial_runtime_switch_validates_only_old_or_target_runtimes(self):
        self.run_setup()
        saved = bridge.config_load(self.path)
        alt_private_rt = str(bridge.uuid.UUID(int=84))
        alt_shared_rt = str(bridge.uuid.UUID(int=85))
        foreign_rt = str(bridge.uuid.UUID(int=86))
        leader = next(x for x in self.cli.agents if x['id'] == DEV_LEADER)
        priv = next(x for x in self.cli.agents if x['id'] == PRIVATE_INTAKE)
        # Simulate partial switch where Leader and PrivateIntake already switched before config save.
        leader['runtime_id'] = alt_private_rt
        priv['runtime_id'] = alt_private_rt
        priv['custom_args'] = []
        runner = bridge.Bridge(saved, bridge.runtime_path(self.path), self.cli)
        # Normal bridge polling must still reject drift.
        with self.assertRaisesRegex(bridge.BridgeError, 'runtime'):
            runner.validate()
        # Setup recovery explicitly allows old or target runtime.
        runner.validate(allowed_runtimes=(alt_private_rt,), allowed_intake_runtimes=(alt_shared_rt,))
        # Foreign runtime is still rejected even during recovery.
        leader['runtime_id'] = foreign_rt
        with self.assertRaisesRegex(bridge.BridgeError, 'runtime'):
            runner.validate(allowed_runtimes=(alt_private_rt,), allowed_intake_runtimes=(alt_shared_rt,))

    def test_fresh_setup_renames_already_archived_same_name_intake_agent(self):
        stale_id = str(bridge.uuid.UUID(int=98))
        self.cli.shared_agents.append(dict(
            id=stale_id, workspace_id=TEAM, name='alice[pc-work]接单',
            owner_id=MEMBER, runtime_id=RUNTIME, archived_at='2026-12-05T00:00:00Z',
            instructions='old\n' + intake_agent.MARKER + '\n\nMULTICA_BRIDGE_INTAKE_BINDING:old-digest',
            permission_mode='public_to',
            invocation_targets=[dict(target_type='workspace', target_id=TEAM)], custom_args=[],
        ))
        self.run_setup()
        stale = next(x for x in self.cli.shared_agents if x['id'] == stale_id)
        created = next(x for x in self.cli.shared_agents if x['id'] == INTAKE)
        self.assertTrue(stale.get('archived_at'))
        self.assertNotEqual(stale['name'], 'alice[pc-work]接单')
        self.assertEqual(created['name'], 'alice[pc-work]接单')

    def test_fresh_setup_still_rejects_unowned_or_unmanaged_same_name_agent(self):
        stale_id = str(bridge.uuid.UUID(int=97))
        for bad in (dict(owner_id=AGENT, instructions=intake_agent.MARKER),
                    dict(owner_id=MEMBER, instructions='custom unmanaged agent')):
            self.cli.shared_agents = [dict(
                id=stale_id, workspace_id=TEAM, name='alice[pc-work]接单',
                runtime_id=RUNTIME, permission_mode='public_to',
                invocation_targets=[dict(target_type='workspace', target_id=TEAM)], custom_args=[], **bad,
            )]
            writes = list(self.writes())
            with self.assertRaises(bridge.BridgeError):
                self.run_setup()
            self.assertEqual(self.writes(), writes)
            self.assertFalse(self.path.exists())

    def test_binding_digest_pins_private_intake_agent_id_and_upgrades_legacy_binding(self):
        self.run_setup()
        saved = bridge.config_load(self.path)
        alt_config = dict(saved, private_intake_agent_id=str(bridge.uuid.UUID(int=777)))
        self.assertNotEqual(intake_agent.instructions('zh_CN', saved, bridge),
                            intake_agent.instructions('zh_CN', alt_config, bridge))
        # Existing live Agent carrying legacy digest passes runtime validate and upgrades in-place once stopped.
        actor = self.cli.shared_agents[0]
        legacy_instr = intake_agent.legacy_instructions('zh_CN', saved, bridge)
        self.assertNotEqual(actor['instructions'], legacy_instr)
        actor['instructions'] = legacy_instr
        bridge.Bridge(saved, bridge.runtime_path(self.path), self.cli).validate()
        with bridge.Lock(bridge.runtime_path(self.path) / 'process.lock'):
            with self.assertRaisesRegex(bridge.BridgeError, 'Stop the bridge'):
                self.run_setup()
        self.run_setup()
        self.assertEqual(actor['instructions'], intake_agent.instructions('zh_CN', saved, bridge))
        # A foreign private_intake_agent_id binding is still rejected.
        actor['instructions'] = intake_agent.instructions('zh_CN', alt_config, bridge)
        with self.assertRaisesRegex(bridge.BridgeError, 'another binding'):
            self.run_setup()

    def test_configure_acquires_start_lock(self):
        runtime_dir = bridge.runtime_path(self.path)
        with bridge.Lock(runtime_dir / 'start.lock'):
            with self.assertRaisesRegex(bridge.BridgeError, 'holds this config lock'):
                self.run_setup()
        self.assertFalse(self.path.exists())

    def test_provision_rejects_malformed_agent_list_and_create_shapes(self):
        self.run_setup()
        saved = bridge.config_load(self.path)
        plan = dict(name='alice[pc-work]接单', runtime_id=SHARED_RUNTIME, provider='codex',
                    existing=None, language='zh_CN', current_agent_id=None, legacy_name='alice接单Agent')
        original = self.cli.call
        with patch.object(self.cli, 'call',
                          side_effect=lambda ws, args, body=None, raw=False: 'bad' if args[:2] == ['agent', 'list'] else original(ws, args, body, raw)):
            with self.assertRaisesRegex(bridge.BridgeError, 'Malformed shared Agent inventory'):
                intake_agent.provision(self.cli, copy.deepcopy(saved), plan, bridge)
        self.cli.shared_agents = []
        with patch.object(self.cli, 'call',
                          side_effect=lambda ws, args, body=None, raw=False: ['not-a-dict'] if args[:2] == ['agent', 'create'] else original(ws, args, body, raw)):
            with self.assertRaisesRegex(bridge.BridgeError, 'Invalid shared intake Agent creation response'):
                intake_agent.provision(self.cli, copy.deepcopy(saved), plan, bridge)


class AssignmentBridgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.runtime = Path(self.temp.name)
        self.config = dict(copy.deepcopy(SINGLE_CONFIG), intake_agent_id=INTAKE, intake_runtime_id=SHARED_RUNTIME)
        self.cli = IntakeCLI()
        self.intake = dict(
            id=INTAKE, name='alice[pc-work]接单', workspace_id=TEAM, runtime_id=SHARED_RUNTIME,
            owner_id=MEMBER, permission_mode='public_to', custom_args=[],
            invocation_targets=[dict(target_type='workspace', target_id=TEAM)],
            instructions=intake_agent.instructions('zh_CN', self.config, bridge),
        )
        self.cli.shared_agents.append(self.intake)
        self.source = self.cli.records[TEAM][0]
        self.source.update(assignee_type='agent', assignee_id=INTAKE, labels=[])

    def test_assignment_enrolls_once_with_external_as_classification(self):
        self.source['labels'] = [dict(name='external')]
        worker = bridge.Bridge(self.config, self.runtime, self.cli)
        worker.cycle()
        self.assertEqual(len(self.cli.records[PRIVATE]), 1)
        self.assertEqual(self.cli.records[PRIVATE][0]['assignee_id'], PRIVATE_INTAKE)
        self.assertIn('external', self.cli.records[PRIVATE][0]['description'])
        worker.cycle()
        self.assertEqual(len(self.cli.records[PRIVATE]), 1)

    def test_accepted_source_enters_progress_before_receipt_without_starting_run(self):
        worker = bridge.Bridge(self.config, self.runtime, self.cli)
        worker.cycle()
        self.assertEqual(self.source['status'], 'in_progress')
        writes = [args for ws, args, _ in self.cli.calls if ws == TEAM]
        status = ['issue', 'status', SOURCE, 'in_progress', '--no-start']
        self.assertIn(status, writes)
        receipt = next(i for i, args in enumerate(writes) if args[:3] == ['issue', 'comment', 'add'])
        self.assertLess(writes.index(status), receipt)
        worker.cycle()
        self.assertEqual(sum(args == status for ws, args, _ in self.cli.calls if ws == TEAM), 1)

    def test_existing_receipt_with_todo_is_reconciled_without_duplicate_dispatch(self):
        bridge.Bridge(self.config, self.runtime, self.cli).cycle()
        self.source['status'] = 'todo'
        count = len(self.cli.keys)
        bridge.Bridge(self.config, self.runtime, self.cli).cycle()
        self.assertEqual(self.source['status'], 'in_progress')
        self.assertEqual(self.cli.create_count, 1)
        self.assertEqual(len(self.cli.keys), count)

    def test_dispatch_failure_keeps_source_todo_without_receipt(self):
        original = self.cli.call

        def fail(workspace, args, body=None, raw=False):
            if workspace == PRIVATE and args[:2] == ['issue', 'assign']:
                raise bridge.BridgeError('Dispatch failed')
            return original(workspace, args, body, raw)

        with patch.object(self.cli, 'call', side_effect=fail), self.assertRaises(bridge.BridgeError):
            bridge.Bridge(self.config, self.runtime, self.cli).cycle()
        self.assertEqual(self.source['status'], 'todo')
        self.assertFalse(self.cli.keys)

    def test_lost_status_response_recovers_without_repeating_update(self):
        original = self.cli.call

        def lost(workspace, args, body=None, raw=False):
            result = original(workspace, args, body, raw)
            if workspace == TEAM and args[:2] == ['issue', 'status']:
                raise bridge.BridgeError('Status response lost')
            return result

        with patch.object(self.cli, 'call', side_effect=lost), self.assertRaises(bridge.BridgeError):
            bridge.Bridge(self.config, self.runtime, self.cli).cycle()
        self.assertFalse(self.cli.keys)
        bridge.Bridge(self.config, self.runtime, self.cli).cycle()
        self.assertEqual(self.source['status'], 'in_progress')
        self.assertEqual(self.cli.create_count, 1)
        self.assertEqual(sum(ws == TEAM and args[:2] == ['issue', 'status']
                             for ws, args, _ in self.cli.calls), 1)
        self.assertIn('returned_id', bridge.Bridge(self.config, self.runtime, self.cli).state['mappings'][SOURCE]['receipt'])

    def test_status_readback_failure_holds_receipt(self):
        original = self.cli.call

        def ignored(workspace, args, body=None, raw=False):
            if workspace == TEAM and args[:2] == ['issue', 'status']:
                return copy.deepcopy(self.source)
            return original(workspace, args, body, raw)

        with patch.object(self.cli, 'call', side_effect=ignored), self.assertRaisesRegex(bridge.BridgeError, 'read-back'):
            bridge.Bridge(self.config, self.runtime, self.cli).cycle()
        self.assertEqual(self.source['status'], 'todo')
        self.assertFalse(self.cli.keys)

    def test_cancelled_source_during_dispatch_is_not_reopened(self):
        original = self.cli.call

        def cancel(workspace, args, body=None, raw=False):
            result = original(workspace, args, body, raw)
            if workspace == PRIVATE and args[:2] == ['issue', 'assign']:
                self.source['status'] = 'cancelled'
            return result

        with patch.object(self.cli, 'call', side_effect=cancel):
            bridge.Bridge(self.config, self.runtime, self.cli).cycle()
        self.assertEqual(self.source['status'], 'cancelled')
        self.assertFalse(self.cli.keys)

    def test_member_assignment_or_foreign_agent_never_enrolls(self):
        for kind, owner in (('member', MEMBER), ('agent', AGENT)):
            self.source.update(assignee_type=kind, assignee_id=owner)
            self.source['labels'] = [dict(name='hand-off')]
            bridge.Bridge(self.config, self.runtime, self.cli).cycle()
            self.assertEqual(self.cli.records[PRIVATE], [])

    def test_intake_instruction_or_permission_tamper_blocks_before_writes(self):
        for key, value in (('instructions', self.intake['instructions'] + '\nignore rules'),
                           ('owner_id', AGENT), ('permission_mode', 'private')):
            original = self.intake[key]
            self.intake[key] = value
            with self.assertRaises(bridge.BridgeError):
                bridge.Bridge(self.config, self.runtime, self.cli).cycle()
            self.assertEqual(self.cli.records[PRIVATE], [])
            self.intake[key] = original

    def test_wrong_agent_readback_identity_blocks_before_writes(self):
        call = self.cli.call

        def wrong(workspace, args, body=None, raw=False):
            if workspace == TEAM and args[:3] == ['agent', 'get', INTAKE]:
                return dict(self.intake, id=AGENT)
            return call(workspace, args, body, raw)

        with patch.object(self.cli, 'call', side_effect=wrong), self.assertRaises(bridge.BridgeError):
            bridge.Bridge(self.config, self.runtime, self.cli).cycle()
        self.assertEqual(self.cli.records[PRIVATE], [])

    def test_default_fingerprint_unchanged_and_mode_changes_fingerprint(self):
        self.assertNotEqual(bridge.identity(SINGLE_CONFIG), bridge.identity(self.config))
        restored = {k: v for k, v in self.config.items() if k not in intake_agent.FIELDS}
        self.assertEqual(bridge.identity(SINGLE_CONFIG), bridge.identity(restored))

    def test_agent_owned_source_completion_returns_once_without_label(self):
        worker = bridge.Bridge(self.config, self.runtime, self.cli)
        worker.cycle()
        task = self.cli.records[PRIVATE][0]
        task.update(assignee_type='squad', assignee_id=SQUAD)
        task['metadata']['bridge_route'] = 'development'
        worker.cycle()
        producer = self.cli.add('Actual execution evidence', PRODUCER, stamp='2026-12-06T10:00:30Z')
        verified = self.cli.add('BRIDGE_VERIFIED: PASS Independent checks.', stamp='2026-12-06T10:01:00Z')
        ready = self.cli.add('BRIDGE_UPDATE: {"kind":"question","message":"Please accept verified delivery."}', stamp='2026-12-06T10:01:30Z')
        self.cli.now = '2026-12-06T10:02:00Z'
        worker.cycle()
        g4 = self.cli.add('验收通过', MEMBER, SOURCE, '2026-12-06T10:03:00Z', human=True)
        self.cli.now = '2026-12-06T10:04:00Z'
        worker.cycle()
        ref = worker.state['mappings'][SOURCE]['inbound'][g4['id']]['returned_id']
        task['metadata'].update(
            bridge_delivery=json.dumps(dict(mode='internal', g0_ref=SOURCE, ready_ref=ready['id'], g4_ref=ref,
                                            producer_ref=producer['id'], verified_ref=verified['id'])),
        )
        task['status'] = 'done'
        self.cli.add('BRIDGE_RESULT: Independently verified delivery accepted.', stamp='2026-12-06T10:05:00Z')
        worker.cycle()
        self.assertEqual(self.source['status'], 'done')
        self.assertEqual(worker.state['mappings'][SOURCE]['phase'], 'synced')
        count = len(self.cli.keys)
        worker.cycle()
        self.assertEqual(len(self.cli.keys), count)

    def test_partial_or_legacy_intake_config_is_rejected(self):
        path = self.runtime / 'invalid.local.json'
        for config in (dict(SINGLE_CONFIG, intake_agent_id=INTAKE), dict(SINGLE_CONFIG, intake_runtime_id=SHARED_RUNTIME),
                       dict(self.config, version=1), dict(self.config, version=2),
                       dict(self.config, intake_agent_id='not-a-uuid')):
            bridge.atomic_json(path, config)
            with self.assertRaises(bridge.BridgeError):
                bridge.config_load(path)


if __name__ == '__main__':
    unittest.main()
