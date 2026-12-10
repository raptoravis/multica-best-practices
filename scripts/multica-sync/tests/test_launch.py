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
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts'))
from native_cli_fixture import build_proxy

spec = importlib.util.spec_from_file_location('multica_launch_tests', ROOT / 'scripts/multica-sync/launch.py')
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)

WORKSPACE = "11111111-1111-1111-1111-111111111111"
WANTED = ['-c', 'sandbox_mode="danger-full-access"', '-c', 'approval_policy="never"']

# A native executable exercises Windows argv and UTF-8, without any network.
FAKE_CLI = r'''
using System;
using System.IO;
using System.Text;
using System.Linq;
using System.Collections.Generic;
using System.Web.Script.Serialization;
class FakeMultica {
  static JavaScriptSerializer json = new JavaScriptSerializer();
  static string folder = Environment.GetEnvironmentVariable("MULTICA_LOGIN_FIXTURE");
  static Dictionary<string,object> state;
  static void Print(object value) { Console.WriteLine(json.Serialize(value)); }
  static Dictionary<string,object> Record(string id, string runtime, object args) {
    return new Dictionary<string,object> { {"id",id}, {"name",id == "a" ? "设计师" : "BackendDev"},
      {"workspace_id","11111111-1111-1111-1111-111111111111"}, {"runtime_id",runtime},
      {"custom_args",args}, {"instructions", "regular"},
      {"mcp_config",new { token = "DO_NOT_LEAK_RECORD" }} };
  }
  static int Main(string[] argv) {
    Console.OutputEncoding = new UTF8Encoding(false);
    if (Environment.GetEnvironmentVariable("MULTICA_TOKEN") != "FIXTURE_TOKEN" ||
        Environment.GetEnvironmentVariable("MULTICA_SERVER_URL") != "https://fixture.example.com") return 10;
    state = json.Deserialize<Dictionary<string,object>>(File.ReadAllText(Path.Combine(folder,"state.json")));
    string mode = (string)state["mode"];
    File.AppendAllText(Path.Combine(folder,"calls.jsonl"),json.Serialize(argv)+"\n");
    if (argv.Length > 1 && argv[0] == "--workspace-id") {
      if (argv[1] != "11111111-1111-1111-1111-111111111111") return 9;
      argv = argv.Skip(2).ToArray();
    }
    if (argv[0] == "config") return mode == "config_failed" ? 7 : 0;
    if (argv[0] == "login") return mode == "login_failed" ? 7 : 0;
    if (argv[0] == "auth") return mode == "auth_failed" ? 7 : 0;
    if (argv[0] == "workspace" && argv[1] == "switch") return mode == "switch_failed" ? 7 : 0;
    if (argv[0] == "workspace") {
      if (mode == "no_workspace") return 7;
      if (argv.Length != 4 || argv[1] != "get" || argv[2] != "--output") return 12;
      Print(new { id= mode == "invalid_workspace" ? "invalid" : "11111111-1111-1111-1111-111111111111", slug="test-workspace" });
      return 0;
    }
    if (argv[0] == "runtime") {
      if (mode == "no_antigravity") Print(new object[] { new {id="codex-runtime",name="Local Codex",provider="codex"} });
      else Print(new object[] { new {id="codex-runtime",name="Local Codex",provider="codex"}, new {id="ag-runtime",name="Local Antigravity",provider="antigravity"}, new {id="other-runtime",name="Other",provider="claude"}, new {id="grok-runtime",name="Local Grok",provider="grok"}, new {id="omp-runtime",name="Local OMP",provider="omp"} });
      return 0;
    }
    if (argv[0] == "user" && argv.Length >= 3 && argv[1] == "profile" && argv[2] == "get") {
      Print(new { id="u1", username="alice", name="Alice" });
      return 0;
    }
    if (!File.Exists(Path.Combine(folder,"bootstrap.json"))) return 11;
    if (argv[1] == "list") {
      if (mode == "empty") Print(new object[] {});
      else if (mode == "single" || mode == "interface_only") Print(new object[] { new { id="a",runtime_id="codex-runtime" } });
      else Print(new object[] { new { id="a",runtime_id="codex-runtime" }, new { id="b",runtime_id="codex-runtime" }, new { id="c",runtime_id="other-runtime" } });
      return 0;
    }
    string id = argv[2];
    if (argv[1] == "update") {
      if (mode == "update_failed") return 7;
      if (mode != "bad_readback") state[id] = json.DeserializeObject(argv[Array.IndexOf(argv,"--custom-args")+1]);
    } else {
      string key = "reads_"+id;
      int reads = state.ContainsKey(key) ? Convert.ToInt32(state[key])+1 : 1;
      state[key] = reads;
      if (mode == "invalid_json") { Console.Write("{\"secret\":\"DO_NOT_LEAK_RECORD\","); return 0; }
      if (mode == "concurrent" && id == "a" && reads == 2) state[id] = new object[] {"--unrelated"};
      if (mode == "runtime_changed" && reads == 2) {
        Print(Record(id,"other-runtime",state[id])); return 0;
      }
    }
    File.WriteAllText(Path.Combine(folder,"state.json"),json.Serialize(state));
    Print(Record(id,"codex-runtime",state[id]));
    return 0;
  }
}
'''


POSIX_FAKE = r'''
import json, os, sys
from pathlib import Path
folder=Path(os.environ['MULTICA_LOGIN_FIXTURE'])
state=json.loads((folder/'state.json').read_text(encoding='utf-8')); mode=state['mode']; args=sys.argv[1:]
if os.environ.get('MULTICA_TOKEN')!='FIXTURE_TOKEN' or os.environ.get('MULTICA_SERVER_URL')!='https://fixture.example.com': sys.exit(10)
with (folder/'calls.jsonl').open('a',encoding='utf-8') as f: f.write(json.dumps(args)+'\n')
if args[:1]==['--workspace-id']:
    if args[1]!='11111111-1111-1111-1111-111111111111': sys.exit(9)
    args=args[2:]
def output(value): print(json.dumps(value,ensure_ascii=False))
def record(agent_id):
    return dict(id=agent_id,name='设计师' if agent_id=='a' else 'BackendDev',workspace_id='11111111-1111-1111-1111-111111111111',runtime_id='other-runtime' if mode=='runtime_changed' and state.get('reads_'+agent_id)==2 else 'codex-runtime',custom_args=state[agent_id],instructions='regular',mcp_config=dict(token='DO_NOT_LEAK_RECORD'))
if args[0] in ('config','login','auth') or args[:2]==['workspace','switch']:
    stage='switch' if args[0]=='workspace' else args[0]
    sys.exit(7 if mode==stage+'_failed' else 0)
if args[0]=='workspace':
    if mode=='no_workspace': sys.exit(7)
    output(dict(id='invalid' if mode=='invalid_workspace' else '11111111-1111-1111-1111-111111111111',slug='test-workspace')); sys.exit(0)
if args[0]=='runtime':
    values=[dict(id='codex-runtime',name='Local Codex',provider='codex')]
    if mode!='no_antigravity': values+=[dict(id='ag-runtime',name='Local Antigravity',provider='antigravity'),dict(id='other-runtime',name='Other',provider='claude'),dict(id='grok-runtime',name='Local Grok',provider='grok'),dict(id='omp-runtime',name='Local OMP',provider='omp')]
    output(values); sys.exit(0)
if args[:3]==['user','profile','get']:
    output(dict(id='u1',username='alice',name='Alice')); sys.exit(0)
if not (folder/'bootstrap.json').exists(): sys.exit(11)
if args[1]=='list':
    ids=[] if mode=='empty' else ['a'] if mode in ('single','interface_only') else ['a','b','c']
    output([dict(id=i,runtime_id='other-runtime' if i=='c' else 'codex-runtime') for i in ids]); sys.exit(0)
i=args[2]
if args[1]=='update':
    if mode=='update_failed': sys.exit(7)
    if mode!='bad_readback': state[i]=json.loads(args[args.index('--custom-args')+1])
else:
    state['reads_'+i]=state.get('reads_'+i,0)+1
    if mode=='invalid_json': print('{"secret":"DO_NOT_LEAK_RECORD",'); sys.exit(0)
    if mode=='concurrent' and i=='a' and state['reads_a']==2: state[i]=['--unrelated']
(folder/'state.json').write_text(json.dumps(state),encoding='utf-8'); output(record(i))
'''


class LaunchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build = tempfile.TemporaryDirectory(prefix="multica-fake-cli-")
        cls.cli = build_proxy(cls.build.name,FAKE_CLI,'LAUNCH_FIXTURE_PYTHON','LAUNCH_FIXTURE_SCRIPT',
                              references=('System.Web.Extensions.dll',))

    @classmethod
    def tearDownClass(cls):
        cls.build.cleanup()

    def setUp(self):
        self.fixture = tempfile.TemporaryDirectory(prefix="multica-launch-")
        self.addCleanup(self.fixture.cleanup)
        self.folder = Path(self.fixture.name)
        self.state_path = self.folder / "state.json"
        self.sync_dir = self.folder / "repo/scripts/multica-sync"
        self.sync_dir.mkdir(parents=True)
        for name in ("launch.py", "local_state.py", "agent_args.py", "multica_client.py", "starter_names.py"):
            shutil.copyfile(ROOT / "scripts/multica-sync" / name, self.sync_dir / name)
        (self.sync_dir / "config.local.json").write_text(json.dumps({
            "base_url": "https://fixture.example.com", "api_token": "FIXTURE_TOKEN"
        }), encoding="utf-8")
        (self.sync_dir / "bootstrap_squad.py").write_text('''import json, os, pathlib, sys
folder = pathlib.Path(os.environ["MULTICA_LOGIN_FIXTURE"])
(folder / "bootstrap.json").write_text(json.dumps({"argv": sys.argv[1:], "cwd": str(pathlib.Path.cwd()), "python": sys.executable}))
print("Skill: planned sync; Agent: planned update; Squad: planned binding")
print("[WARN] fixture warning", file=sys.stderr)
print("[SKIP] fixture optional asset")
sys.exit(7 if json.loads((folder / "state.json").read_text())["mode"] == "bootstrap_failed" else 0)
''', encoding="utf-8")
        (self.folder / "fake.py").write_text(POSIX_FAKE,encoding="utf-8")
        (self.folder / "invoke.py").write_text('''import json, os, pathlib, runpy, sys
folder=pathlib.Path(os.environ["MULTICA_LOGIN_FIXTURE"])
before=pathlib.Path.cwd()
original=pathlib.Path.open
if json.loads((folder/"state.json").read_text())["mode"] == "backup_failed":
    def guarded(self,*args,**kwargs):
        if self.name.startswith("agent-args-backup-"): raise OSError("fixture failure")
        return original(self,*args,**kwargs)
    pathlib.Path.open=guarded
sys.argv=[str(folder/"repo/scripts/multica-sync/launch.py")]+sys.argv[1:]
try: runpy.run_path(sys.argv[0],run_name="__main__")
finally:
    assert pathlib.Path.cwd()==before
    (folder/"restored.txt").write_text("yes")
''',encoding="utf-8")

    def run_launch(self, mode="ok", agent="codex", shell=None, reset=True, launch_mode="run", extra_env=None,
                   python_path=None, runtime=None, name_prefix=None):
        if reset:
            (self.folder / "bootstrap.json").unlink(missing_ok=True)
            (self.folder / "restored.txt").unlink(missing_ok=True)
            state = {"mode": mode, "a": [], "b": None, "c": ["--keep"]}
            if mode == "conflict":
                state["b"] = ["--custom"]
            self.state_path.write_text(json.dumps(state), encoding="utf-8")
        command = [sys.executable,str(self.folder / "invoke.py"),"--mode",launch_mode,"--cli-path",str(self.cli)]
        if agent is not None:
            command += ["--provider", agent]
        if python_path:
            command += ['--python-path', python_path]
        if runtime:
            command += ['--runtime', runtime]
        if name_prefix:
            command += ['--name-prefix', name_prefix]
        env = {k: v for k, v in os.environ.items() if k not in {
            "MULTICA_API_TOKEN", "MULTICA_API_URL", "MULTICA_WORKSPACE"
        }}
        env.update(LAUNCH_FIXTURE_PYTHON=sys.executable, LAUNCH_FIXTURE_SCRIPT=str(self.folder/"fake.py"),
                   MULTICA_LOGIN_FIXTURE=str(self.folder), MULTICA_TOKEN="WRONG_PARENT_TOKEN",
                   MULTICA_SERVER_URL="https://wrong.example.com")
        env.update(extra_env or {})
        result = subprocess.run(command, cwd=self.folder, env=env, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=40)
        self.assertEqual((self.folder / "restored.txt").read_text(), "yes")
        return result

    def calls(self):
        path = self.folder / "calls.jsonl"
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []

    def updates(self):
        return [call for call in self.calls() if "update" in call]

    def test_codex_setup_is_delegated_to_bootstrap_without_workspace_sweep(self):
        result = self.run_launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), [
            ["workspace", "get", "--output", "json"],
            ["--workspace-id", WORKSPACE, "user", "profile", "get", "--output", "json"],
            ["--workspace-id", WORKSPACE, "runtime", "list", "--output", "json"],
        ])
        bootstrap_args = json.loads((self.folder / "bootstrap.json").read_text())["argv"]
        self.assertEqual(bootstrap_args[bootstrap_args.index("--workspace") + 1], WORKSPACE)
        self.assertEqual(bootstrap_args[bootstrap_args.index("--runtime") + 1], "codex-runtime")
        import socket
        self.assertEqual(bootstrap_args[bootstrap_args.index("--name-prefix") + 1],
                         f"alice[{socket.gethostname()}]")
        self.assertFalse(self.updates())
        self.assertFalse(list(self.sync_dir.glob("agent-args-backup-*.json")))

    def test_plain_launch_and_antigravity_provider_resolve_runtime(self):
        (self.folder / "calls.jsonl").unlink(missing_ok=True)
        result = self.run_launch(agent=None)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), [
            ["workspace", "get", "--output", "json"],
            ["--workspace-id", WORKSPACE, "user", "profile", "get", "--output", "json"],
        ])
        bootstrap_args = json.loads((self.folder / "bootstrap.json").read_text())["argv"]
        self.assertEqual(bootstrap_args[bootstrap_args.index("--workspace") + 1], WORKSPACE)
        self.assertNotIn("--runtime", bootstrap_args)
        self.assertIn("--name-prefix", bootstrap_args)
        self.assertFalse(list(self.sync_dir.glob("agent-args-backup-*.json")))

        # Explicit --name-prefix skips user profile lookup and forwards exact prefix.
        (self.folder / "calls.jsonl").unlink(missing_ok=True)
        result = self.run_launch(agent=None, name_prefix="custom[box]")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), [["workspace", "get", "--output", "json"]])
        bootstrap_args = json.loads((self.folder / "bootstrap.json").read_text())["argv"]
        self.assertEqual(bootstrap_args[bootstrap_args.index("--name-prefix") + 1], "custom[box]")

        (self.folder / "calls.jsonl").unlink(missing_ok=True)
        result = self.run_launch(agent="antigravity")
        self.assertEqual(result.returncode, 0, result.stderr)
        bootstrap_args = json.loads((self.folder / "bootstrap.json").read_text())["argv"]
        self.assertEqual(bootstrap_args[bootstrap_args.index("--runtime") + 1], "ag-runtime")

        # Mismatched --provider + --runtime stops before bootstrap
        result = self.run_launch(agent="antigravity", runtime="codex-runtime")
        self.assertEqual(result.returncode, 1)
        self.assertIn("does not match --provider", result.stderr)
        self.assertFalse((self.folder / "bootstrap.json").exists())

        # Missing matching provider stops before bootstrap
        result = self.run_launch(mode="no_antigravity", agent="antigravity")
        self.assertEqual(result.returncode, 1)
        self.assertIn("No runtime matches the requested --provider", result.stderr)
        self.assertFalse((self.folder / "bootstrap.json").exists())

        for provider_name, expected_runtime in (('claude', 'other-runtime'), ('grok', 'grok-runtime'), ('omp', 'omp-runtime')):
            (self.folder / "calls.jsonl").unlink(missing_ok=True)
            result = self.run_launch(agent=provider_name)
            self.assertEqual(result.returncode, 0, result.stderr)
            bootstrap_args = json.loads((self.folder / "bootstrap.json").read_text())["argv"]
            self.assertEqual(bootstrap_args[bootstrap_args.index("--runtime") + 1], expected_runtime)

        # Unsupported provider is rejected by parser
        result = self.run_launch(agent="unknown-provider")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.folder / "bootstrap.json").exists())

    def test_explicit_python_and_runtime_are_forwarded_without_changing_defaults(self):
        result = self.run_launch(agent=None, python_path=sys.executable, runtime='selected-runtime')
        self.assertEqual(result.returncode, 0, result.stderr)
        bootstrap = json.loads((self.folder / 'bootstrap.json').read_text())
        self.assertEqual(Path(bootstrap['python']).resolve(), Path(sys.executable).resolve())
        self.assertEqual(bootstrap['argv'][bootstrap['argv'].index('--runtime') + 1], 'selected-runtime')

    def test_launcher_does_not_touch_existing_or_interface_arguments(self):
        for mode in ('interface', 'interface_only', 'conflict', 'concurrent'):
            with self.subTest(mode=mode):
                result = self.run_launch(mode=mode)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse(self.updates())
                state = json.loads(self.state_path.read_text())
                self.assertEqual(state['a'], [])
                self.assertEqual(state['b'], ['--custom'] if mode == 'conflict' else None)

    def test_dry_run_only_preflights_and_never_changes_arguments(self):
        result = self.run_launch(launch_mode="dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Skill: planned sync; Agent: planned update; Squad: planned binding", result.stdout)
        self.assertIn("[SKIP] fixture optional asset", result.stdout)
        self.assertIn("[WARN] fixture warning", result.stderr)
        self.assertFalse(self.updates())
        self.assertFalse(list(self.sync_dir.glob("agent-args-backup-*.json")))
        self.assertIn("--dry-run", json.loads((self.folder / "bootstrap.json").read_text())["argv"])
        self.assertEqual(json.loads(self.state_path.read_text())["a"], [])

    def test_old_local_and_python_workspace_selectors_do_not_override_cli(self):
        path = self.sync_dir / "config.local.json"
        config = json.loads(path.read_text())
        config["workspace"] = "old-local-workspace"
        path.write_text(json.dumps(config), encoding="utf-8")
        result = self.run_launch(extra_env={"MULTICA_WORKSPACE": "old-environment-workspace"})
        self.assertEqual(result.returncode, 0, result.stderr)
        bootstrap_args = json.loads((self.folder / "bootstrap.json").read_text())["argv"]
        self.assertEqual(bootstrap_args[bootstrap_args.index("--workspace") + 1], WORKSPACE)
        self.assertEqual(self.calls()[0], ["workspace", "get", "--output", "json"])

    def test_errors_stop_before_updates_and_do_not_dump_records(self):
        for mode in ("bootstrap_failed", "invalid_workspace", "no_workspace"):
            with self.subTest(mode=mode):
                (self.folder / "calls.jsonl").unlink(missing_ok=True)
                result = self.run_launch(mode)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(self.updates())
                self.assertNotIn("DO_NOT_LEAK_RECORD", result.stdout + result.stderr)
                if mode in ("invalid_workspace", "no_workspace"):
                    self.assertFalse((self.folder / "bootstrap.json").exists())

    def test_plain_python_entry_needs_no_shell(self):
        result = self.run_launch(agent=None)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.folder / "bootstrap.json").exists())


class ChildOutputTests(unittest.TestCase):
    def test_successful_text_preserves_both_streams_and_redacts_all_known_credentials(self):
        env = dict(MULTICA_API_TOKEN='TOKEN', MULTICA_TOKEN='TOKEN-cli',
                   MULTICA_COOKIE='COOKIE-中文', MULTICA_CSRF='CSRF-value')
        text = ' '.join(env.values()).encode('utf-8')
        output, errors = io.StringIO(), io.StringIO()
        result = subprocess.CompletedProcess([], 0, b'Skill Agent Squad ' + text + b'\n', b'[WARN] [SKIP] ' + text + b'\n')
        with patch.object(launcher.subprocess, 'run', return_value=result), \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            launcher.child(['fixture'], env)
        self.assertEqual(output.getvalue(), 'Skill Agent Squad ' + ' '.join(['[redacted]'] * 4) + '\n')
        self.assertEqual(errors.getvalue(), '[WARN] [SKIP] ' + ' '.join(['[redacted]'] * 4) + '\n')

    def test_failed_and_structured_children_never_display_raw_output(self):
        secret = 'DO_NOT_PRINT_RAW_CHILD'
        for status, structured, payload, succeeds in (
                (7, False, secret, False), (7, True, secret, False),
                (0, True, '{"secret":"' + secret + '"}', True), (0, True, secret, False)):
            with self.subTest(status=status, structured=structured, succeeds=succeeds):
                result = subprocess.CompletedProcess([], status, payload.encode(), secret.encode())
                output, errors = io.StringIO(), io.StringIO()
                with patch.object(launcher.subprocess, 'run', return_value=result), \
                        contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                    if succeeds:
                        self.assertEqual(launcher.child(['fixture'], {}, structured), {'secret': secret})
                    else:
                        with self.assertRaises(launcher.LaunchError) as raised:
                            launcher.child(['fixture'], {}, structured)
                        self.assertNotIn(secret, str(raised.exception))
                self.assertEqual(output.getvalue() + errors.getvalue(), '')

    def test_native_cli_skips_windows_path_shim_and_falls_back_to_desktop_exe(self):
        with tempfile.TemporaryDirectory(prefix='multica-cli-shim-') as folder:
            root = Path(folder)
            shim = root / 'multica.cmd'
            shim.write_text('@echo off\n', encoding='utf-8')
            local_app = root / 'LocalAppData'
            bundled = local_app / 'Programs/@multicadesktop/resources/app.asar.unpacked/resources/bin/multica.exe'
            bundled.parent.mkdir(parents=True)
            bundled.write_bytes(b'MZ')
            bundled.chmod(0o755)
            env = {k: v for k, v in os.environ.items() if k not in ('MULTICA_CLI_PATH', 'LOCALAPPDATA')}
            env['LOCALAPPDATA'] = str(local_app)
            env['PATH'] = str(root)
            with patch.dict(os.environ, env, clear=True), \
                    patch.object(launcher.os, 'name', 'nt'), \
                    patch.object(launcher.os, 'access', return_value=True), \
                    patch.object(launcher.shutil, 'which', return_value=str(shim)):
                self.assertEqual(launcher.native_cli(), str(bundled.resolve()))
                with self.assertRaises(launcher.LaunchError):
                    launcher.native_cli(str(shim))
            env.pop('LOCALAPPDATA')
            with patch.dict(os.environ, env, clear=True), \
                    patch.object(launcher.os, 'name', 'nt'), \
                    patch.object(launcher.os, 'access', return_value=True), \
                    patch.object(launcher.shutil, 'which', return_value=str(shim)):
                with self.assertRaises(launcher.LaunchError):
                    launcher.native_cli()


class LoginTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        LaunchTests.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        cls.build.cleanup()

    def setUp(self):
        LaunchTests.setUp(self)
        shutil.copyfile(ROOT/'scripts/multica-login.py',self.sync_dir.parent/'multica-login.py')

    def execute(self,mode='ok',workspace='workspace with 空格'):
        self.state_path.write_text(json.dumps(dict(mode=mode)),encoding='utf-8')
        (self.folder/'calls.jsonl').unlink(missing_ok=True)
        env=dict(os.environ,MULTICA_LOGIN_FIXTURE=str(self.folder),MULTICA_TOKEN='FIXTURE_TOKEN',
                 MULTICA_SERVER_URL='https://fixture.example.com',LAUNCH_FIXTURE_PYTHON=sys.executable,
                 LAUNCH_FIXTURE_SCRIPT=str(self.folder/'fake.py'))
        return subprocess.run([sys.executable,str(self.sync_dir.parent/'multica-login.py'),
                               '--workspace',workspace,'--cli-path',str(self.cli)],env=env,cwd=self.folder,
                              capture_output=True,text=True,encoding='utf-8',timeout=30)

    def test_login_cloud_switch_and_status_preserve_argv(self):
        result=self.execute()
        self.assertEqual(result.returncode,0,result.stderr)
        calls=LaunchTests.calls(self)
        self.assertEqual(calls,[['config','set','server_url','https://api.multica.ai'],
                                ['config','set','app_url','https://multica.ai'],['login'],
                                ['workspace','switch','workspace with 空格'],['auth','status']])

    def test_each_failure_stops_later_steps_and_blank_workspace_never_calls_cli(self):
        for stage,count in (('config',1),('login',3),('switch',4),('auth',5)):
            with self.subTest(stage=stage):
                result=self.execute(stage+'_failed')
                self.assertEqual(result.returncode,1,result.stderr)
                self.assertEqual(len(LaunchTests.calls(self)),count)
        result=self.execute(workspace=' ')
        self.assertNotEqual(result.returncode,0)
        self.assertEqual(LaunchTests.calls(self),[])
