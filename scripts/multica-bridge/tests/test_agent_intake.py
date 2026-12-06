"""Optional native-assignment enrollment, idempotency and identity boundaries."""
import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import test_interface_setup as setup_fixture
from test_interface_bridge import InterfaceCLI, V2
from test_bridge import bridge, TEAM, PRIVATE, MEMBER, SOURCE, AGENT
import intake_agent

INTAKE, SHARED_RUNTIME, DAEMON = [str(bridge.uuid.UUID(int=n)) for n in (81, 82, 83)]
RUNTIME, INTERFACE = setup_fixture.RUNTIME, setup_fixture.INTERFACE


class IntakeCLI(setup_fixture.SetupCLI):
    def __init__(self):
        super().__init__()
        self.profile.update(username='raptoravis', name='Display name')
        self.runtimes[0].update(provider='codex', daemon_id=DAEMON)
        self.shared_runtime = dict(id=SHARED_RUNTIME, name='Shared Codex', provider='codex',
                                   daemon_id=DAEMON, workspace_id=TEAM)
        self.shared_agents = []
        self.lose_intake = False

    def call(self, workspace, args, body=None, raw=False):
        if workspace == TEAM and args[:2] == ['runtime', 'list']:
            return copy.deepcopy([self.shared_runtime])
        if workspace == TEAM and args[:2] == ['agent', 'list']:
            return copy.deepcopy(self.shared_agents)
        if workspace == TEAM and args[:2] == ['agent', 'get']:
            return copy.deepcopy(next(x for x in self.shared_agents if x['id'] == args[2]))
        if workspace == TEAM and args[:2] == ['agent', 'create']:
            self.calls.append((workspace, args, body))
            record = dict(id=INTAKE, workspace_id=TEAM, name=args[args.index('--name') + 1],
                          owner_id=MEMBER, runtime_id=args[args.index('--runtime-id') + 1],
                          instructions=args[args.index('--instructions') + 1], permission_mode='public_to',
                          invocation_targets=[dict(target_type='workspace', target_id=TEAM)], custom_args=[])
            self.shared_agents.append(record)
            if self.lose_intake:
                self.lose_intake = False
                raise bridge.BridgeError('Intake create response lost')
            return copy.deepcopy(record)
        if workspace == TEAM and args[:2] == ['agent', 'update']:
            self.calls.append((workspace, args, body))
            self.shared_agents[0]['instructions'] = args[args.index('--instructions') + 1]
            return copy.deepcopy(self.shared_agents[0])
        return super().call(workspace, args, body, raw)


class AgentIntakeSetupTests(unittest.TestCase):
    tearDown = setup_fixture.InterfaceSetupTests.tearDown
    run_setup = setup_fixture.InterfaceSetupTests.run_setup
    writes = setup_fixture.InterfaceSetupTests.writes

    def setUp(self):
        setup_fixture.InterfaceSetupTests.setUp(self)
        self.cli = IntakeCLI()
        self.patch_cli.stop()
        self.patch_cli = patch.object(bridge, 'CLI', return_value=self.cli)
        self.patch_cli.start()
        self.args.agent_intake = True
        self.args.intake_runtime = None
        self.args.setup_mode = 'run'

    def test_native_agent_intake_create_repeat_and_cached_reuse(self):
        self.run_setup()
        value = bridge.config_load(self.path)
        self.assertEqual(value['intake_agent_id'], INTAKE)
        self.assertEqual(value['intake_runtime_id'], SHARED_RUNTIME)
        self.assertEqual(self.cli.shared_agents[0]['name'], 'raptoravis接单Agent')
        original = self.path.read_bytes()
        timestamp = self.path.stat().st_mtime_ns
        writes = list(self.writes())
        self.args.agent_intake = None
        self.run_setup()
        self.assertEqual(self.writes(), writes)
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(self.path.stat().st_mtime_ns, timestamp)

    def test_lost_intake_creation_recovers_exact_agent(self):
        self.cli.lose_intake = True
        with self.assertRaisesRegex(bridge.BridgeError, 'lost'):
            self.run_setup()
        self.assertFalse(self.path.exists())
        self.run_setup()
        self.assertEqual(len(self.cli.shared_agents), 1)
        self.assertEqual(bridge.config_load(self.path)['intake_agent_id'], INTAKE)

    def test_standalone_without_intake_flag_preserves_member_mode(self):
        self.args.agent_intake = None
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

    def test_source_mode_toggle_requires_stopped_quiescent_state(self):
        self.run_setup()
        config = bridge.config_load(self.path)
        runtime = bridge.runtime_path(self.path)
        worker = bridge.Bridge(config, runtime, None)
        worker.save()
        self.args.agent_intake = False
        self.run_setup()
        self.assertNotIn('intake_agent_id', bridge.config_load(self.path))
        self.assertEqual(len(self.cli.shared_agents), 1)
        self.args.agent_intake = True
        self.run_setup()
        self.assertEqual(len(self.cli.shared_agents), 1)
        before = self.path.read_bytes()
        with bridge.Lock(runtime / 'process.lock'):
            self.args.agent_intake = False
            with self.assertRaises(bridge.BridgeError):
                self.run_setup()
        self.assertEqual(self.path.read_bytes(), before)

    def test_runtime_match_never_guesses_other_computer(self):
        self.cli.shared_runtime['daemon_id'] = str(bridge.uuid.UUID(int=88))
        with self.assertRaisesRegex(bridge.BridgeError, 'intake-runtime'):
            self.run_setup()
        self.assertEqual(self.writes(), [])

    def test_identical_setup_reuses_running_bridge_without_writes(self):
        self.run_setup()
        config = bridge.config_load(self.path)
        before = self.path.read_bytes()
        writes = list(self.writes())
        with bridge.Lock(bridge.runtime_path(self.path) / 'process.lock'):
            self.run_setup()
        self.assertEqual(self.writes(), writes)
        self.assertEqual(self.path.read_bytes(), before)

    def test_mode_switch_preserves_completed_maps_and_blocks_pending(self):
        self.run_setup()
        config = bridge.config_load(self.path)
        runtime = bridge.runtime_path(self.path)
        worker = bridge.Bridge(config, runtime, None)
        ids = [str(bridge.uuid.UUID(int=n)) for n in (91, 92, 93, 94)]
        entry = dict(mirror_id=ids[0], phase='synced', route='development', child_id=ids[1],
                     route_reason='Original classification', result='Accepted result',
                     result_comment_id=ids[2], returned_result_id=ids[3])
        worker.state['mappings'][SOURCE] = entry
        worker.save()
        self.args.agent_intake = False
        self.run_setup()
        restored = bridge.Bridge(bridge.config_load(self.path), runtime, None)
        self.assertEqual(restored.state['mappings'][SOURCE], entry)
        self.assertEqual(len(list(runtime.glob('config-transition-*.json'))), 1)
        restored.state['mappings'][SOURCE] = dict(mirror_id=ids[0], phase='assigned')
        restored.save()
        before = self.path.read_bytes()
        writes = list(self.writes())
        self.args.agent_intake = True
        with self.assertRaises(bridge.BridgeError):
            self.run_setup()
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.writes(), writes)


class AssignmentBridgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.runtime = Path(self.temp.name)
        self.config = dict(copy.deepcopy(V2), intake_agent_id=INTAKE, intake_runtime_id=SHARED_RUNTIME)
        self.cli = InterfaceCLI()
        self.intake = dict(id=INTAKE, name='raptoravis接单Agent', workspace_id=TEAM, runtime_id=SHARED_RUNTIME,
            owner_id=MEMBER, permission_mode='public_to', custom_args=[],
            invocation_targets=[dict(target_type='workspace', target_id=TEAM)],
            instructions=intake_agent.instructions('zh_CN', self.config, bridge))
        self.cli.agents.append(self.intake)
        self.source = self.cli.records[TEAM][0]
        self.source.update(assignee_type='agent', assignee_id=INTAKE, labels=[])

    def test_assignment_without_label_enrolls_once_and_preserves_external(self):
        self.source['labels'] = [dict(name='external')]
        worker = bridge.Bridge(self.config, self.runtime, self.cli)
        worker.cycle()
        self.assertEqual(len(self.cli.records[PRIVATE]), 1)
        self.assertIn('external', self.cli.records[PRIVATE][0]['description'])
        worker.cycle()
        self.assertEqual(len(self.cli.records[PRIVATE]), 1)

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
        self.assertNotEqual(bridge.identity(V2), bridge.identity(self.config))
        restored = {k: v for k, v in self.config.items() if k not in intake_agent.FIELDS}
        self.assertEqual(bridge.identity(V2), bridge.identity(restored))

    def test_agent_owned_source_completion_returns_once_without_label(self):
        worker = bridge.Bridge(self.config, self.runtime, self.cli)
        worker.cycle()
        self.cli.dispatch(status='done')
        parent = self.cli.records[PRIVATE][0]
        parent['status'] = 'done'
        self.cli.add_comment(parent['id'], 'BRIDGE_RESULT: Scope delivered and human acceptance recorded.')
        worker.cycle()
        self.assertEqual(self.source['status'], 'done')
        self.assertEqual(worker.state['mappings'][SOURCE]['phase'], 'synced')
        count = len(self.cli.keys)
        worker.cycle()
        self.assertEqual(len(self.cli.keys), count)

    def test_partial_or_legacy_intake_config_is_rejected(self):
        path = self.runtime / 'invalid.local.json'
        for config in (dict(V2, intake_agent_id=INTAKE), dict(V2, intake_runtime_id=SHARED_RUNTIME),
                       dict(self.config, version=1), dict(self.config, intake_agent_id='not-a-uuid')):
            bridge.atomic_json(path, config)
            with self.assertRaises(bridge.BridgeError):
                bridge.config_load(path)


if __name__ == '__main__':
    unittest.main()
