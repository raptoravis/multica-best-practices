"""Provisioning tests use fake servers only; no authenticated CLI is contacted."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import test_bridge


bridge = test_bridge.bridge
ROOT = test_bridge.ROOT
spec = importlib.util.spec_from_file_location("interface_setup", ROOT / "scripts/multica-bridge/interface_setup.py")
setup_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup_module)
TEAM, PRIVATE, MEMBER, AGENT, SOURCE, MIRROR, COMMENT = (
    test_bridge.TEAM, test_bridge.PRIVATE, test_bridge.MEMBER, test_bridge.AGENT,
    test_bridge.SOURCE, test_bridge.MIRROR, test_bridge.COMMENT)
SQUAD = test_bridge.SQUAD
FIX, FIX_LEADER, RUNTIME, INTERFACE = [str(bridge.uuid.UUID(int=n)) for n in range(20, 24)]


class SetupCLI(test_bridge.FakeCLI):
    def __init__(self):
        super().__init__()
        self.agents = [dict(id=agent_id, name=name, workspace_id=PRIVATE, runtime_id=RUNTIME,
                            permission_mode="private", instructions="Leader", custom_args=[])
                       for agent_id, name in ((AGENT, "DevelopmentLeader"), (FIX_LEADER, "FixLeader"))]
        self.squads.append(dict(id=FIX, name=bridge.squad_name(starter="bug-fix"), workspace_id=PRIVATE,
                                leader_id=FIX_LEADER))
        self.runtimes = [dict(id=RUNTIME, provider="fake", status="online")]
        self.bad_create = False
        self.create_lost = False
        self.drop_args = False
        self.skills, self.bindings = {}, {}

    def call(self, workspace, args, body=None, raw=False):
        if args[:1] == ['skill'] or args[:2] == ['agent', 'skills']:
            self.calls.append((workspace, list(args), body))
            assert workspace == PRIVATE
            if args[:2] == ['skill', 'list']:
                return copy.deepcopy(list(self.skills.values()))
            if args[:2] == ['skill', 'create']:
                identifier = str(bridge.uuid.UUID(int=25))
                self.skills[identifier] = dict(id=identifier, workspace_id=PRIVATE,
                    name=args[args.index('--name') + 1], content=args[args.index('--content') + 1], files=[])
                return copy.deepcopy(self.skills[identifier])
            if args[:2] == ['skill', 'get']:
                return copy.deepcopy(self.skills[args[2]])
            if args[:2] == ['skill', 'update']:
                self.skills[args[2]]['content'] = args[args.index('--content') + 1]
                return copy.deepcopy(self.skills[args[2]])
            if args[:3] == ['skill', 'files', 'upsert']:
                files = self.skills[args[3]]['files']
                path = args[args.index('--path') + 1]
                files[:] = [x for x in files if x['path'] != path]
                files.append(dict(path=path, content=args[args.index('--content') + 1]))
                return files[-1]
            if args[:3] == ['agent', 'skills', 'list']:
                return copy.deepcopy([self.skills[key] for key in self.bindings.get(args[3], [])])
            if args[:3] == ['agent', 'skills', 'add']:
                self.bindings.setdefault(args[3], []).append(args[args.index('--skill-ids') + 1])
                return {}
            raise AssertionError(args)
        if args[:2] == ['agent', 'update']:
            self.calls.append((workspace, list(args), body))
            record = next(x for x in self.agents if x['id'] == args[2])
            if '--instructions' in args:
                record['instructions'] = args[args.index('--instructions') + 1]
            if '--custom-args' in args:
                if not self.drop_args:
                    record['custom_args'] = json.loads(args[args.index('--custom-args') + 1])
            return copy.deepcopy(record)
        if args[:2] in (["agent", "get"], ["runtime", "list"], ["agent", "create"]):
            self.calls.append((workspace, list(args), body))
            assert workspace == PRIVATE
            if args[:2] == ["runtime", "list"]:
                return copy.deepcopy(self.runtimes)
            if args[:2] == ["agent", "get"]:
                return copy.deepcopy(next(x for x in self.agents if x["id"] == args[2]))
            created = dict(id=INTERFACE, name=args[args.index("--name") + 1], workspace_id=PRIVATE,
                           runtime_id=args[args.index("--runtime-id") + 1],
                           instructions=args[args.index("--instructions") + 1],
                           permission_mode=args[args.index("--permission-mode") + 1],
                           custom_args=json.loads(args[args.index('--custom-args') + 1]))
            if self.bad_create:
                created["workspace_id"] = TEAM
            if self.drop_args:
                created['custom_args'] = []
            self.agents.append(created)
            if self.create_lost:
                self.create_lost = False
                raise bridge.BridgeError("Creation response lost")
            return copy.deepcopy(created)
        return super().call(workspace, args, body, raw)


class InterfaceSetupTests(unittest.TestCase):
    def test_codex_interface_sets_custom_args_and_pins_runtime_with_verified_readback(self):
        self.args.setup_mode = 'run'
        self.cli.runtimes[0]['provider'] = 'codex'
        self.run_setup()
        created = next(x for x in self.cli.agents if x['id'] == INTERFACE)
        self.assertEqual(created['custom_args'], bridge.CODEX_ARGS)
        self.assertEqual(bridge.config_load(self.path)['interface_runtime_id'], RUNTIME)
        self.run_setup()
        self.assertEqual(len(self.writes()), 1)

    def test_codex_interface_failed_argument_readback_never_saves_config(self):
        self.args.setup_mode = 'run'
        self.cli.runtimes[0]['provider'] = 'codex'
        self.cli.drop_args = True
        with self.assertRaisesRegex(bridge.BridgeError, 'custom_args read-back'):
            self.run_setup()
        self.assertFalse(self.path.exists())

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="interface-setup-")
        self.path = Path(self.temp.name) / "config.local.json"
        self.cli = SetupCLI()
        self.args = SimpleNamespace(team_workspace=TEAM, private_workspace=PRIVATE, interactive=False,
                                    member=None, development_squad=None, fix_squad=None,
                                    interface_name="BridgeInterface", interface_agent=None, runtime=None,
                                    setup_mode="dry-run", language="zh_CN", cli_path=None,
                                    label="private-agent", poll_seconds=15)
        self.patch_cli = patch.object(bridge, "CLI", return_value=self.cli)
        self.patch_base = patch.object(bridge, "configured_squad_base", return_value=bridge.squad_name())
        self.patch_cli.start()
        self.patch_base.start()

    def tearDown(self):
        self.patch_cli.stop()
        self.patch_base.stop()
        self.temp.cleanup()

    def run_setup(self):
        setup_module.interface_setup(self.args, self.path, bridge)

    def test_explicit_project_addition_upgrades_only_an_empty_stopped_v2_bridge(self):
        self.args.setup_mode = 'run'
        self.run_setup()
        previous = bridge.read_json(self.path)
        identifier = str(bridge.uuid.UUID(int=71))
        original = self.cli.call
        def call(ws, args, *rest, **kw):
            if args[:2] == ['project', 'get']:
                return dict(id=identifier, workspace_id=PRIVATE, title='Product')
            return original(ws, args, *rest, **kw)
        self.cli.call = call
        state_path = bridge.runtime_path(self.path) / 'state.json'
        bridge.atomic_json(state_path, dict(version=1, identity=bridge.identity(previous), mappings={}))
        self.args.project = identifier
        self.run_setup()
        saved = bridge.config_load(self.path)
        self.assertEqual(saved['project_id'], identifier)
        self.assertEqual(bridge.read_json(state_path)['identity'], bridge.identity(saved))
        self.args.project = str(bridge.uuid.UUID(int=72))
        with self.assertRaises(bridge.BridgeError): self.run_setup()

    def test_project_addition_does_not_orphan_existing_mappings(self):
        self.args.setup_mode = 'run'
        self.run_setup()
        previous = bridge.read_json(self.path)
        identifier = str(bridge.uuid.UUID(int=71))
        original = self.cli.call
        self.cli.call = lambda ws, args, *rest, **kw: (dict(id=identifier, workspace_id=PRIVATE)
            if args[:2] == ['project', 'get'] else original(ws, args, *rest, **kw))
        bridge.atomic_json(bridge.runtime_path(self.path) / 'state.json',
                           dict(version=1, identity=bridge.identity(previous), mappings={SOURCE:dict(mirror_id=MIRROR, phase='created')}))
        self.args.project = identifier
        with self.assertRaisesRegex(bridge.BridgeError, 'different routing'): self.run_setup()
        self.assertEqual(bridge.read_json(self.path), previous)

    def writes(self):
        return [call for call in self.cli.calls if call[1][:2] == ["agent", "create"]]

    def add_interface(self, **kwargs):
        record = dict(id=INTERFACE, name="BridgeInterface", workspace_id=PRIVATE, runtime_id=RUNTIME,
                      instructions=setup_module.template_instructions("zh_CN", bridge),
                      permission_mode="private", custom_args=[])
        record.update(kwargs)
        self.cli.agents.append(record)
        return record

    def test_default_dry_run_reads_only_without_config_or_runtime_directory(self):
        self.run_setup()
        self.assertFalse(self.path.exists())
        self.assertFalse(bridge.runtime_path(self.path).exists())
        self.assertEqual(self.writes(), [])
        self.assertTrue(all(x[0] in (TEAM, PRIVATE) for x in self.cli.calls))

    def test_run_creates_owned_agent_inferred_runtime_and_atomic_v2_config(self):
        self.args.setup_mode = "run"
        self.run_setup()
        config = bridge.config_load(self.path)
        self.assertEqual(config["version"], 2)
        self.assertNotIn("squad_id", config)
        self.assertEqual(config["routes"], {"development": dict(squad_id=SQUAD, leader_id=AGENT),
                                            "bug_fix": dict(squad_id=FIX, leader_id=FIX_LEADER)})
        self.assertEqual(config["agent_id"], INTERFACE)
        create = self.writes()[0][1]
        self.assertEqual(create[create.index("--runtime-id") + 1], RUNTIME)
        self.assertEqual(create[create.index("--permission-mode") + 1], "private")
        self.assertIn(setup_module.OWNED_MARKER, create[create.index("--instructions") + 1])
        self.assertNotIn("--instructions-stdin", create)
        self.run_setup()
        self.assertEqual(len(self.writes()), 1)

    def test_lost_create_response_reuses_owned_agent_on_retry(self):
        self.args.setup_mode = "run"
        self.cli.create_lost = True
        with self.assertRaises(bridge.BridgeError):
            self.run_setup()
        self.assertFalse(self.path.exists())
        self.run_setup()
        self.assertEqual(len(self.writes()), 1)
        self.assertEqual(bridge.config_load(self.path)["agent_id"], INTERFACE)

    def test_unsuffixed_development_squad_and_explicit_fix_name(self):
        self.cli.squads[0]["name"] = bridge.squad_name()
        self.args.fix_squad = bridge.squad_name(starter="bug-fix")
        self.args.setup_mode = "run"
        self.run_setup()
        self.assertEqual(bridge.config_load(self.path)["routes"]["development"]["squad_id"], SQUAD)

    def test_interactive_selects_workspaces_and_separate_squads(self):
        self.args.team_workspace = self.args.private_workspace = None
        self.args.interactive = True
        with patch("builtins.input", side_effect=["1", "1", "1", "2"]):
            self.run_setup()
        self.assertEqual((self.args.team_workspace, self.args.private_workspace), (TEAM, PRIVATE))
        self.assertFalse(self.path.exists())

    def test_existing_unowned_or_custom_agent_is_never_modified(self):
        cases = [dict(instructions="not our agent"), dict(custom_args=["--unsafe"]),
                 dict(custom_args=["-c", 'skills.config=[{name="example-skill",enabled=false}]',
                                   "-c", "skills.bundled.enabled=false"]),
                 dict(custom_args={"not": "an array"}), dict(runtime_id=FIX),
                 dict(permission_mode="default"), dict(archived_at="now"), dict(workspace_id=TEAM)]
        for changed in cases:
            with self.subTest(changed=changed):
                self.cli.agents = self.cli.agents[:2]
                self.add_interface(**changed)
                with self.assertRaises(bridge.BridgeError):
                    self.run_setup()
                self.assertEqual(self.writes(), [])
                self.assertFalse(self.path.exists())

    def test_owned_agent_empty_args_reused_without_modification(self):
        for args in (None, []):
            with self.subTest(args=args):
                self.cli.agents = self.cli.agents[:2]
                selected = self.add_interface(custom_args=args)
                before = copy.deepcopy(self.cli.agents)
                self.args.setup_mode = "dry-run"
                self.run_setup()
                self.args.setup_mode = "run"
                self.run_setup()
                self.run_setup()
                self.assertEqual(bridge.config_load(self.path)["agent_id"], INTERFACE)
                self.assertEqual(selected["custom_args"], args)
                self.assertEqual(self.cli.agents, before)
                self.assertFalse(any(call_args[:2] in (["agent", "create"], ["agent", "update"])
                                     for _, call_args, _ in self.cli.calls))

    def test_duplicate_names_need_explicit_selector(self):
        self.add_interface()
        self.add_interface(id=MIRROR)
        with self.assertRaises(bridge.BridgeError):
            self.run_setup()
        self.args.interface_agent = INTERFACE
        self.run_setup()
        self.assertEqual(self.writes(), [])

    def test_same_squad_or_missing_fix_refuses_without_bootstrap(self):
        self.args.fix_squad = SQUAD
        with self.assertRaises(bridge.BridgeError):
            self.run_setup()
        self.args.fix_squad = None
        self.cli.squads = self.cli.squads[:1]
        with self.assertRaises(bridge.BridgeError):
            self.run_setup()
        self.assertEqual(self.writes(), [])

    def test_changed_existing_config_rejected_before_remote_create(self):
        bridge.atomic_json(self.path, test_bridge.CONFIG)
        before = self.path.read_bytes()
        self.args.setup_mode = "run"
        with self.assertRaises(bridge.BridgeError):
            self.run_setup()
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual(self.writes(), [])

    def test_bad_created_agent_not_saved(self):
        self.args.setup_mode = "run"
        self.cli.bad_create = True
        with self.assertRaises(bridge.BridgeError):
            self.run_setup()
        self.assertFalse(self.path.exists())

    def test_malformed_runtime_and_leader_are_safe(self):
        self.cli.runtimes = []
        with self.assertRaises(bridge.BridgeError):
            self.run_setup()
        self.assertEqual(self.writes(), [])
        self.cli.runtimes = [dict(id=RUNTIME)]
        self.cli.agents[0]["workspace_id"] = TEAM
        with self.assertRaises(bridge.BridgeError):
            self.run_setup()
        self.assertEqual(self.writes(), [])

    def test_bilingual_templates_encode_classification_recovery_and_completion_contract(self):
        for language in ("zh_CN", "en_US"):
            with self.subTest(language=language):
                text = setup_module.template_instructions(language, bridge)
                for required in (setup_module.OWNED_MARKER, "development", "bug_fix", "bridge_route_reason",
                                 "bridge_child_id", "parent_issue_id", "multica-interface:v1:",
                                 "BRIDGE_UPDATE:", "BRIDGE_RESULT:", "G0/G4", "in_review", "reply", "PAT",
                                 "task-scoped comment reply threading", "multica-create-issue",
                                 "MULTICA_CREATE_ISSUE_INTERFACE_V1"):
                    self.assertIn(required, text)
                for private_id in (PRIVATE, AGENT, SQUAD, FIX, INTERFACE):
                    self.assertNotIn(private_id, text)

    def test_interface_skill_installed_bound_and_reused_with_templates(self):
        self.run_setup()
        self.assertEqual(self.cli.skills, {})
        self.args.setup_mode = 'run'
        self.run_setup()
        self.assertEqual(len(self.cli.skills), 1)
        skill = next(iter(self.cli.skills.values()))
        self.assertEqual(skill['name'], 'multica-create-issue')
        self.assertIn('MULTICA_CREATE_ISSUE_INTERFACE_V1', skill['content'])
        self.assertEqual(len(skill['files']), 5)
        self.assertEqual(self.cli.bindings[INTERFACE], [skill['id']])
        before = copy.deepcopy((self.cli.skills, self.cli.bindings))
        self.run_setup()
        self.assertEqual(before, (self.cli.skills, self.cli.bindings))

    def test_same_name_unowned_skill_blocks_before_interface_creation(self):
        identifier = str(bridge.uuid.UUID(int=25))
        self.cli.skills[identifier] = dict(id=identifier, workspace_id=PRIVATE,
                                          name='multica-create-issue', content='custom skill', files=[])
        for mode in ('dry-run', 'run'):
            self.args.setup_mode = mode
            with self.assertRaises(bridge.BridgeError):
                self.run_setup()
            self.assertEqual(self.writes(), [])
            self.assertFalse(self.path.exists())

    def test_existing_owned_interface_instructions_upgrade_retains_identity(self):
        self.add_interface(instructions=setup_module.OWNED_MARKER + '\nold instructions')
        self.args.setup_mode = 'run'
        self.run_setup()
        self.assertEqual(bridge.config_load(self.path)['agent_id'], INTERFACE)
        self.assertIn('multica-create-issue', self.cli.agents[-1]['instructions'])
        self.assertEqual(self.writes(), [])

    def test_partial_skill_upload_recovers_without_duplicate_skill_or_agent(self):
        self.args.setup_mode = 'run'
        original = self.cli.call
        def fail_file(workspace, args, *rest, **kwargs):
            if args[:3] == ['skill', 'files', 'upsert']:
                raise bridge.BridgeError('Simulated file failure')
            return original(workspace, args, *rest, **kwargs)
        with patch.object(self.cli, 'call', side_effect=fail_file):
            with self.assertRaises(bridge.BridgeError):
                self.run_setup()
        self.assertFalse(self.path.exists())
        self.assertEqual(len(self.cli.skills), 1)
        self.assertEqual(self.writes(), [])
        self.run_setup()
        self.assertEqual(len(self.cli.skills), 1)
        self.assertEqual(len(self.writes()), 1)

    def test_missing_binding_readback_never_saves_config(self):
        self.args.setup_mode = 'run'
        original = self.cli.call
        def missing(workspace, args, *rest, **kwargs):
            if args[:3] == ['agent', 'skills', 'list']:
                return []
            return original(workspace, args, *rest, **kwargs)
        with patch.object(self.cli, 'call', side_effect=missing):
            with self.assertRaises(bridge.BridgeError):
                self.run_setup()
        self.assertFalse(self.path.exists())

    def test_portable_child_skill_retains_recovery_and_task_credential_contract(self):
        for language in ('zh_CN', 'en_US'):
            content, files = setup_module.interface_skill.payload(language, bridge)
            for required in ('bridge_child_intake', 'creating', 'assigned', 'parent_issue_id',
                             'multica-interface:v1:', 'bridge_child_id', '--no-start', 'PAT', 'G0/G4'):
                self.assertIn(required, content)
            self.assertEqual(set(files), {'references/intake-inference.md', 'references/external-implementation.md'} | {'templates/' + starter + '.issue.md'
                                          for starter in ('software-development','software-development-reviewed','bug-fix')})
            self.assertTrue(files['templates/bug-fix.issue.md'].startswith('# Bug'))

    def test_external_protocol_bundles_human_completion_without_required_artifacts(self):
        for language in ('zh_CN', 'en_US'):
            content, files = setup_module.interface_skill.payload(language, bridge)
            self.assertIn('(references/external-implementation.md)', content)
            self.assertNotIn('../../../../templates/', content)
            policy = files['references/external-implementation.md']
            for required in ('EXTERNAL_IMPLEMENTATION_V1', '`external`', 'SKIPPED_EXTERNAL',
                             'awaiting_external', 'accepted', 'completion_ref',
                             'external_execution', 'processed_events', 'external_pr'):
                self.assertIn(required, policy)
            receipt = json.loads(policy.split('```json\n', 1)[1].split('\n```', 1)[0])
            self.assertEqual(receipt['version'], 2)
            self.assertEqual(receipt['mode'], 'external')
            self.assertEqual(receipt['phase'], 'awaiting_external')
            self.assertIsNone(receipt['commit'])
            self.assertIsNone(receipt['completion_ref'])
            for removed_gate in ('pr', 'head', 'accepted_head', 'repository', 'base'):
                self.assertNotIn(removed_gate, receipt)
            if language == 'zh_CN':
                self.assertIn('无需任何附件、hash、链接', policy)
                self.assertIn('本条即 G4', policy)
                self.assertIn('“收到”“好”“继续”', policy)
            else:
                self.assertIn('No attachment, hash, URL', policy)
                self.assertIn('This comment is G4', policy)
                self.assertIn('“Received”, “OK”, “continue”', policy)
            for starter in ('software-development', 'software-development-reviewed', 'bug-fix'):
                self.assertIn('`external`', files['templates/' + starter + '.issue.md'])

    def test_portable_inference_policy_is_bilingual_and_keeps_authorization_boundaries(self):
        for language in ('zh_CN', 'en_US'):
            content, files = setup_module.interface_skill.payload(language, bridge)
            self.assertIn('references/intake-inference.md', content)
            policy = files['references/intake-inference.md']
            for required in ('INTAKE_INFERENCE_V1', 'development', 'bug_fix', 'G0/G4', 'BLOCKED'):
                self.assertIn(required, policy)
            if language == 'zh_CN':
                for required in ('测试桥接', '不改业务代码', '一个最关键', '推断不是已确认事实'):
                    self.assertIn(required, policy)
            else:
                for required in ('test the bridge', 'no business-code', 'one most consequential', 'Inference is not confirmation'):
                    self.assertIn(required, policy)


NATIVE_FAKE = r'''
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
workspace = args[1] if args and args[0] == '--workspace-id' else None
if workspace: args = args[2:]
root = Path(os.environ['BRIDGE_TEST_DATA'])
with (root/'calls.jsonl').open('a', encoding='utf-8') as f: f.write(json.dumps([workspace,args])+'\n')
if '--version' in args: print('multica 0.14.0'); sys.exit(0)
team, private, member, agent = os.environ['BRIDGE_TEST_IDS'].split(',')
squad = os.environ['BRIDGE_TEST_SQUAD_ID']
fix, leader, runtime, interface = [str(__import__('uuid').UUID(int=n)) for n in range(20,24)]
squads = [dict(id=squad,name='DevSquad',workspace_id=private,leader_id=agent),
          dict(id=fix,name='BugfixSquad',workspace_id=private,leader_id=leader)]
agents = [dict(id=x,name=n,workspace_id=private,runtime_id=runtime,permission_mode='private',custom_args=[],instructions='Leader')
          for x,n in [(agent,'DevelopmentLeader'),(leader,'FixLeader')]]
stored = root/'agents.json'
if stored.exists(): agents = json.loads(stored.read_text(encoding='utf-8'))
skill_file = root/'skills.json'
skills = json.loads(skill_file.read_text(encoding='utf-8')) if skill_file.exists() else {}
binding_file = root/'bindings.json'
bindings = json.loads(binding_file.read_text(encoding='utf-8')) if binding_file.exists() else {}
if args[:2] == ['skill','list']: value=list(skills.values())
elif args[:2] == ['skill','get']: value=skills[args[2]]
elif args[:2] == ['skill','create']:
 key=str(__import__('uuid').UUID(int=25))
 value=dict(id=key,name=args[args.index('--name')+1],workspace_id=private,content=args[args.index('--content')+1],files=[])
 skills[key]=value; skill_file.write_text(json.dumps(skills,ensure_ascii=False),encoding='utf-8')
elif args[:2] == ['skill','update']:
 value=skills[args[2]]; value['content']=args[args.index('--content')+1]
 skill_file.write_text(json.dumps(skills,ensure_ascii=False),encoding='utf-8')
elif args[:3] == ['skill','files','upsert']:
 files=skills[args[3]]['files']; path=args[args.index('--path')+1]
 files[:]=[x for x in files if x['path']!=path]
 value=dict(path=path,content=args[args.index('--content')+1]); files.append(value)
 skill_file.write_text(json.dumps(skills,ensure_ascii=False),encoding='utf-8')
elif args[:3] == ['agent','skills','list']: value=[skills[key] for key in bindings.get(args[3],[])]
elif args[:3] == ['agent','skills','add']:
 bindings.setdefault(args[3],[]).append(args[args.index('--skill-ids')+1]); value={}
 binding_file.write_text(json.dumps(bindings),encoding='utf-8')
elif args[:2] == ['agent','update']:
 value=next(x for x in agents if x['id']==args[2]); value['instructions']=args[args.index('--instructions')+1]
 stored.write_text(json.dumps(agents,ensure_ascii=False),encoding='utf-8')
elif args[:2] == ['workspace','list']: value=[dict(id=team,name='Team'),dict(id=private,name='Personal')]
elif args[:2] == ['workspace','get']: value=dict(id=workspace)
elif args[:3] == ['workspace','member','list']: value=[dict(user_id=member,name='团队成员')]
elif args[:3] == ['user','profile','get']: value=dict(id=member)
elif args[:2] == ['squad','list']: value=squads
elif args[:2] == ['squad','get']: value=next(x for x in squads if x['id']==args[2])
elif args[:2] == ['runtime','list']: value=[dict(id=runtime,provider='fake',status='online')]
elif args[:2] == ['agent','list']: value=agents
elif args[:2] == ['agent','get']: value=next(x for x in agents if x['id']==args[2])
elif args[:2] == ['issue','list']: value=dict(issues=[],offset=int(args[args.index('--offset')+1]),limit=100,total=0,has_more=False)
elif args[:2] == ['agent','create']:
 value=dict(id=interface,name=args[args.index('--name')+1],workspace_id=private,runtime_id=args[args.index('--runtime-id')+1],
            instructions=args[args.index('--instructions')+1],permission_mode=args[args.index('--permission-mode')+1],custom_args=[])
 agents.append(value); stored.write_text(json.dumps(agents,ensure_ascii=False),encoding='utf-8')
else: raise RuntimeError('unexpected command')
print(json.dumps(value,ensure_ascii=False))
'''


class NativeInterfaceSetupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_bridge.ProcessTests.setUpClass.__func__(cls)
        cls.fake.write_text(NATIVE_FAKE, encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.build.cleanup()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="interface-native-")
        self.folder = Path(self.temp.name)
        self.config = self.folder / "config.local.json"
        self.env = dict(os.environ, BRIDGE_TEST_PYTHON=sys.executable, BRIDGE_TEST_FAKE=str(self.fake),
                        BRIDGE_TEST_DATA=str(self.folder), BRIDGE_TEST_IDS=",".join([TEAM, PRIVATE, MEMBER, AGENT]),
                        BRIDGE_TEST_SQUAD_ID=SQUAD, PYTHONIOENCODING="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def run_setup_cli(self, *args, input_text=None):
        return subprocess.run([sys.executable,str(ROOT / "scripts/multica-bridge/bridge.py"),"interface-setup",
                               "--config",str(self.config),"--cli-path",str(self.native)] + list(args),
                              cwd=str(self.folder),env=self.env,input=input_text,text=True,encoding="utf-8",capture_output=True,timeout=40)

    def test_python_default_preview_then_run_and_reuse(self):
        common = ["--team-workspace", TEAM, "--private-workspace", PRIVATE,
                  "--development-squad", SQUAD, "--fix-squad", FIX]
        result = self.run_setup_cli(*common)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(self.config.exists())
        self.assertFalse((self.folder / "agents.json").exists())
        result = self.run_setup_cli(*common, "--setup-mode", "run")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(bridge.config_load(self.config)["agent_id"], INTERFACE)
        result = self.run_setup_cli(*common, "--setup-mode", "run")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        calls = [json.loads(x) for x in (self.folder / "calls.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(sum(x[1][:2] == ["agent", "create"] for x in calls), 1)
        self.assertTrue(all(x[0] in (TEAM, PRIVATE) for x in calls))

    def test_python_interactive_without_uuid_parameters_is_read_only(self):
        result = self.run_setup_cli("--interactive", input_text="1\n1\n1\n2\n")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Development Squad", result.stdout)
        self.assertIn("Fix Squad", result.stdout)
        self.assertFalse(self.config.exists())
        self.assertFalse((self.folder / "agents.json").exists())

    def test_native_v2_worker_start_status_stop_and_offline_json(self):
        result = self.run_setup_cli("--team-workspace", TEAM, "--private-workspace", PRIVATE,
                             "--development-squad", SQUAD, "--fix-squad", FIX, "--setup-mode", "run")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        config = bridge.config_load(self.config)
        config["poll_seconds"] = 3600
        bridge.atomic_json(self.config, config)
        def operation(mode, output=None):
            command = [sys.executable,str(ROOT / "scripts/multica-bridge/bridge.py"),mode,
                       "--config",str(self.config)]
            if output:
                command += ["--output",output]
            return subprocess.run(command, cwd=str(self.folder), env=self.env, text=True,
                                  encoding="utf-8", capture_output=True, timeout=40)
        try:
            result = operation("start")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                rows = [json.loads(x) for x in (self.folder / "calls.jsonl").read_text(encoding="utf-8").splitlines()]
                if sum(x[1][:2] == ["issue", "list"] for x in rows) >= 4:
                    break
                time.sleep(0.05)
            else:
                self.fail("Native v2 worker did not finish its first cycle")
            calls = (self.folder / "calls.jsonl").read_bytes()
            result = operation("status", "json")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            value = json.loads(result.stdout)
            self.assertTrue(value["running"])
            self.assertEqual(set(value), {"running", "total", "pending", "synced", "phases"})
            self.assertEqual(calls, (self.folder / "calls.jsonl").read_bytes())
        finally:
            result = operation("stop")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(bridge.is_running(bridge.runtime_path(self.config)))


if __name__ == "__main__":
    unittest.main()
