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

    def call(self, workspace, args, body=None, raw=False):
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
                           permission_mode=args[args.index("--permission-mode") + 1], custom_args=[])
            if self.bad_create:
                created["workspace_id"] = TEAM
            self.agents.append(created)
            if self.create_lost:
                self.create_lost = False
                raise bridge.BridgeError("Creation response lost")
            return copy.deepcopy(created)
        return super().call(workspace, args, body, raw)


class InterfaceSetupTests(unittest.TestCase):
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

    def test_owned_agent_managed_disabling_args_reused_and_preserved(self):
        managed = ["-c", 'skills.config=[{name="bmad",enabled=false},{name="documents:documents",enabled=false}]',
                   "-c", "skills.bundled.enabled=false"]
        selected = self.add_interface(custom_args=copy.deepcopy(managed))
        before = copy.deepcopy(self.cli.agents)
        self.run_setup()
        self.assertFalse(self.path.exists())
        self.args.setup_mode = "run"
        self.run_setup()
        self.run_setup()
        self.assertEqual(bridge.config_load(self.path)["agent_id"], INTERFACE)
        self.assertEqual(selected["custom_args"], managed)
        self.assertEqual(self.cli.agents, before)
        self.assertFalse(any(args[:2] in (["agent", "create"], ["agent", "update"])
                             for _, args, _ in self.cli.calls))

    def test_managed_disabling_args_reject_changes_and_injected_options(self):
        def managed(body):
            return ["-c", "skills.config=[" + body + "]", "-c", "skills.bundled.enabled=false"]
        valid = managed('{name="bmad",enabled=false}')
        invalid = [
            managed(""), managed('{name="",enabled=false}'),
            managed('{name="bmad",enabled=true}'), managed('{name="multica-verification",enabled=false}'),
            managed('{name="MULTICA-verification",enabled=false}'),
            managed('{name="bmad",enabled=false},{name="bmad",enabled=false}'),
            managed('{name="bmad",enabled=false},{name="BMAD",enabled=false}'),
            managed('{name="bmad",enabled=false,path="other"}'),
            managed('{enabled=false,name="bmad"}'), managed('{name="bmad",enabled=false},'),
            managed('{name="bmad",enabled=false}\n'), managed('{name=" bmad",enabled=false}'),
            managed('{name="../bmad",enabled=false}'), managed('{name="bmad\\"",enabled=false}'),
            managed('{name="bmad",enabled=false}],model="other",skills.config=['),
            valid + ["--unsafe"], ["--config", valid[1], "-c", valid[3]],
            ["-c", valid[1], "-c", "skills.bundled.enabled=true"],
            ["-c", valid[1], "-c", "skills.bundled.enabled=false -c model=other"],
            ["-c", valid[3], "-c", valid[1]], tuple(valid), ["-c", 42, "-c", valid[3]],
            managed('{name="' + "a" * 129 + '",enabled=false}'),
            managed(",".join('{name="skill-%d",enabled=false}' % n for n in range(257))),
        ]
        for args in invalid:
            with self.subTest(args=args):
                self.cli.agents = self.cli.agents[:2]
                self.add_interface(custom_args=args)
                before = copy.deepcopy(self.cli.agents)
                self.args.setup_mode = "run"
                with self.assertRaises(bridge.BridgeError):
                    self.run_setup()
                self.assertEqual(self.cli.agents, before)
                self.assertFalse(self.path.exists())
                self.assertEqual(self.writes(), [])

    def test_managed_isolation_parser_bounds_and_owned_marker(self):
        def managed(names):
            return ["-c", "skills.config=[" + ",".join('{name="%s",enabled=false}' % name for name in names) + "]",
                    "-c", "skills.bundled.enabled=false"]
        for args in (None, [], managed(["a" * 128]), managed(["skill-%d" % n for n in range(256)])):
            self.assertTrue(setup_module.reusable_runtime_args(args))
        self.assertFalse(setup_module.reusable_runtime_args(managed([("a" * 120) + str(n) for n in range(256)])))
        self.add_interface(instructions="unrelated agent", custom_args=managed(["bmad"]))
        with self.assertRaises(bridge.BridgeError):
            self.run_setup()
        self.assertFalse(self.path.exists())
        self.assertEqual(self.writes(), [])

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
                                 "task-scoped comment reply threading"):
                    self.assertIn(required, text)
                for private_id in (PRIVATE, AGENT, SQUAD, FIX, INTERFACE):
                    self.assertNotIn(private_id, text)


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
squads = [dict(id=squad,name='DevSquad [software-development]',workspace_id=private,leader_id=agent),
          dict(id=fix,name='BugfixSquad [bug-fix]',workspace_id=private,leader_id=leader)]
agents = [dict(id=x,name=n,workspace_id=private,runtime_id=runtime,permission_mode='private',custom_args=[],instructions='Leader')
          for x,n in [(agent,'DevelopmentLeader'),(leader,'FixLeader')]]
stored = root/'agents.json'
if stored.exists(): agents = json.loads(stored.read_text(encoding='utf-8'))
if args[:2] == ['workspace','list']: value=[dict(id=team,name='Team'),dict(id=private,name='Personal')]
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

    def run_ps(self, *args, input_text=None):
        return subprocess.run([self.pwsh, "-NoProfile", "-File", str(ROOT / "scripts/multica-bridge/multica-interface-setup.ps1"),
                               "-Config", str(self.config), "-PythonPath", sys.executable,
                               "-CliPath", str(self.native)] + list(args), cwd=str(self.folder), env=self.env,
                              input=input_text, text=True, encoding="utf-8", capture_output=True, timeout=40)

    def test_powershell_default_preview_then_run_and_reuse(self):
        common = ["-TeamWorkspace", TEAM, "-PrivateWorkspace", PRIVATE,
                  "-DevelopmentSquad", SQUAD, "-FixSquad", FIX]
        result = self.run_ps(*common)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(self.config.exists())
        self.assertFalse((self.folder / "agents.json").exists())
        result = self.run_ps(*common, "-Mode", "run")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(bridge.config_load(self.config)["agent_id"], INTERFACE)
        result = self.run_ps(*common, "-Mode", "run")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        calls = [json.loads(x) for x in (self.folder / "calls.jsonl").read_text().splitlines()]
        self.assertEqual(sum(x[1][:2] == ["agent", "create"] for x in calls), 1)
        self.assertTrue(all(x[0] in (TEAM, PRIVATE) for x in calls))

    def test_powershell_interactive_without_uuid_parameters_is_read_only(self):
        result = self.run_ps("-Interactive", input_text="1\n1\n1\n2\n")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Development Squad", result.stdout)
        self.assertIn("Fix Squad", result.stdout)
        self.assertFalse(self.config.exists())
        self.assertFalse((self.folder / "agents.json").exists())

    def test_native_v2_worker_start_status_stop_and_offline_json(self):
        result = self.run_ps("-TeamWorkspace", TEAM, "-PrivateWorkspace", PRIVATE,
                             "-DevelopmentSquad", SQUAD, "-FixSquad", FIX, "-Mode", "run")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        config = bridge.config_load(self.config)
        config["poll_seconds"] = 3600
        bridge.atomic_json(self.config, config)
        def operation(mode, output=None):
            command = [self.pwsh, "-NoProfile", "-File", str(ROOT / "scripts/multica-bridge/multica-bridge.ps1"),
                       "-Config", str(self.config), "-PythonPath", sys.executable, "-Mode", mode]
            if output:
                command += ["-Output", output]
            return subprocess.run(command, cwd=str(self.folder), env=self.env, text=True,
                                  encoding="utf-8", capture_output=True, timeout=40)
        try:
            result = operation("start")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                rows = [json.loads(x) for x in (self.folder / "calls.jsonl").read_text().splitlines()]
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
