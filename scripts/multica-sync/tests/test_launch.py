import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[3]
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
      {"custom_args",args}, {"instructions", ((string)state["mode"] == "interface" || (string)state["mode"] == "interface_only") && id == "a" ? "MULTICA_BRIDGE_INTERFACE_V1" : "regular"},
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
    if (!File.Exists(Path.Combine(folder,"bootstrap.json"))) return 11;
    if (argv[0] == "runtime") {
      Print(new object[] { new {id="codex-runtime",provider="codex"}, new {id="other-runtime",provider="claude"} });
      return 0;
    }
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


class LaunchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pwsh = shutil.which("pwsh")
        csc = Path(os.environ.get("WINDIR", "")) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
        if os.name != "nt" or not cls.pwsh or not csc.is_file():
            raise unittest.SkipTest("Native launch tests require Windows, pwsh and .NET Framework csc")
        cls.build = tempfile.TemporaryDirectory(prefix="multica-fake-cli-")
        source = Path(cls.build.name) / "Fake.cs"
        source.write_text(FAKE_CLI, encoding="utf-8")
        cls.cli = Path(cls.build.name) / "multica.exe"
        subprocess.run([str(csc), "/nologo", "/codepage:65001", "/r:System.Web.Extensions.dll",
                        "/out:" + str(cls.cli), str(source)], check=True, capture_output=True)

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
        shutil.copyfile(ROOT / "scripts/multica-sync/launch.ps1", self.sync_dir / "launch.ps1")
        (self.sync_dir / "config.local.json").write_text(json.dumps({
            "base_url": "https://fixture.example.com", "api_token": "FIXTURE_TOKEN"
        }), encoding="utf-8")
        (self.sync_dir / "bootstrap_squad.py").write_text('''import json, os, pathlib, sys
folder = pathlib.Path(os.environ["MULTICA_LOGIN_FIXTURE"])
(folder / "bootstrap.json").write_text(json.dumps({"argv": sys.argv[1:], "cwd": str(pathlib.Path.cwd()), "python": sys.executable}))
sys.exit(7 if json.loads((folder / "state.json").read_text())["mode"] == "bootstrap_failed" else 0)
''', encoding="utf-8")
        (self.folder / "invoke.ps1").write_text('''param([string]$Mode = 'run', [string]$Agent, [string]$CliPath, [string]$PythonPath, [string]$Runtime)
$before = (Get-Location).Path
$launchParams = @{ Mode = $Mode; CliPath = $CliPath }
if ($PSBoundParameters.ContainsKey('Agent')) { $launchParams.Agent = $Agent }
if ($PSBoundParameters.ContainsKey('PythonPath')) { $launchParams.PythonPath = $PythonPath }
if ($PSBoundParameters.ContainsKey('Runtime')) { $launchParams.Runtime = $Runtime }
if ((Get-Content -LiteralPath (Join-Path $PSScriptRoot 'state.json') -Raw | ConvertFrom-Json).mode -eq 'backup_failed') {
    function global:Set-Content {
        [CmdletBinding()]
        param([Parameter(ValueFromPipeline)]$Value, [string]$LiteralPath, [string]$Encoding)
        process { Write-Error 'Simulated backup write failure' }
    }
}
try { & (Join-Path $PSScriptRoot 'repo/scripts/multica-sync/launch.ps1') @launchParams }
finally {
    if ((Get-Location).Path -ne $before) { throw 'Caller working directory not restored' }
    [IO.File]::WriteAllText((Join-Path $PSScriptRoot 'restored.txt'), 'yes')
}
''', encoding="utf-8")

    def run_launch(self, mode="ok", agent="codex", shell=None, reset=True, launch_mode="run", extra_env=None,
                   python_path=None, runtime=None):
        if reset:
            (self.folder / "bootstrap.json").unlink(missing_ok=True)
            (self.folder / "restored.txt").unlink(missing_ok=True)
            state = {"mode": mode, "a": [], "b": None, "c": ["--keep"]}
            if mode == "conflict":
                state["b"] = ["--custom"]
            self.state_path.write_text(json.dumps(state), encoding="utf-8")
        command = [shell or self.pwsh, "-NoProfile", "-NonInteractive", "-File",
                   str(self.folder / "invoke.ps1"), "-Mode", launch_mode, "-CliPath", str(self.cli)]
        if agent is not None:
            command += ["-agent", agent]
        if python_path:
            command += ['-PythonPath', python_path]
        if runtime:
            command += ['-Runtime', runtime]
        env = {k: v for k, v in os.environ.items() if k not in {
            "MULTICA_API_TOKEN", "MULTICA_API_URL", "MULTICA_WORKSPACE"
        }}
        env.update(MULTICA_LOGIN_FIXTURE=str(self.folder), MULTICA_TOKEN="WRONG_PARENT_TOKEN",
                   MULTICA_SERVER_URL="https://wrong.example.com")
        env.update(extra_env or {})
        result = subprocess.run(command, cwd=self.folder, env=env, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=40)
        self.assertEqual((self.folder / "restored.txt").read_text(), "yes")
        return result

    def calls(self):
        path = self.folder / "calls.jsonl"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def updates(self):
        return [call for call in self.calls() if "update" in call]

    def test_codex_quotes_workspace_filter_backup_and_idempotency(self):
        result = self.run_launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("设计师", result.stdout)
        self.assertEqual(self.calls()[0], ["workspace", "get", "--output", "json"])
        bootstrap_args = json.loads((self.folder / "bootstrap.json").read_text())["argv"]
        self.assertEqual(bootstrap_args[bootstrap_args.index("--workspace") + 1], WORKSPACE)
        self.assertEqual({call[4] for call in self.updates()}, {"a", "b"})
        for call in self.updates():
            self.assertEqual(call[:2], ["--workspace-id", WORKSPACE])
            self.assertEqual(json.loads(call[call.index("--custom-args") + 1]), WANTED)
        state = json.loads(self.state_path.read_text())
        self.assertEqual(state["a"], WANTED)
        self.assertEqual(state["b"], WANTED)
        self.assertEqual(state["c"], ["--keep"])
        backup = next(self.sync_dir.glob("agent-args-backup-*.json")).read_text(encoding="utf-8-sig")
        self.assertNotIn("mcp_config", backup)
        self.assertNotIn("DO_NOT_LEAK_RECORD", backup)
        self.assertEqual(self.run_launch(reset=False).returncode, 0)
        self.assertEqual(len(self.updates()), 2)

    def test_plain_launch_and_other_agent_reuse_cli_workspace(self):
        for agent in (None, "claude"):
            with self.subTest(agent=agent):
                (self.folder / "calls.jsonl").unlink(missing_ok=True)
                result = self.run_launch(agent=agent)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.calls(), [["workspace", "get", "--output", "json"]])
                bootstrap_args = json.loads((self.folder / "bootstrap.json").read_text())["argv"]
                self.assertEqual(bootstrap_args[bootstrap_args.index("--workspace") + 1], WORKSPACE)
                self.assertTrue((self.folder / "bootstrap.json").exists())
                self.assertFalse(list(self.sync_dir.glob("agent-args-backup-*.json")))

    def test_explicit_python_and_runtime_are_forwarded_without_changing_defaults(self):
        result = self.run_launch(agent=None, python_path=sys.executable, runtime='selected-runtime')
        self.assertEqual(result.returncode, 0, result.stderr)
        bootstrap = json.loads((self.folder / 'bootstrap.json').read_text())
        self.assertEqual(Path(bootstrap['python']).resolve(), Path(sys.executable).resolve())
        self.assertEqual(bootstrap['argv'][bootstrap['argv'].index('--runtime') + 1], 'selected-runtime')

    def test_owned_interface_arguments_are_preserved_and_empty_backup_is_avoided(self):
        result = self.run_launch(mode='interface')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([call[4] for call in self.updates()], ['b'])
        self.assertEqual(json.loads(self.state_path.read_text())['a'], [])
        backup_count = len(list(self.sync_dir.glob('agent-args-backup-*.json')))
        result = self.run_launch(mode='interface_only')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('No eligible', result.stdout)
        self.assertEqual(len(list(self.sync_dir.glob('agent-args-backup-*.json'))), backup_count)

    def test_dry_run_only_preflights_and_never_changes_arguments(self):
        result = self.run_launch(launch_mode="dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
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

    def test_empty_and_single_agent_arrays(self):
        for mode, count in (("empty", 0), ("single", 1)):
            with self.subTest(mode=mode):
                (self.folder / "calls.jsonl").unlink(missing_ok=True)
                result = self.run_launch(mode)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(len(self.updates()), count)

    def test_errors_stop_before_updates_and_do_not_dump_records(self):
        for mode in ("bootstrap_failed", "invalid_workspace", "no_workspace",
                     "invalid_json", "conflict", "concurrent", "runtime_changed", "backup_failed"):
            with self.subTest(mode=mode):
                (self.folder / "calls.jsonl").unlink(missing_ok=True)
                result = self.run_launch(mode)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(self.updates())
                self.assertNotIn("DO_NOT_LEAK_RECORD", result.stdout + result.stderr)
                if mode in ("invalid_workspace", "no_workspace"):
                    self.assertFalse((self.folder / "bootstrap.json").exists())

    def test_write_and_readback_failures_stop_remaining_agents(self):
        for mode in ("update_failed", "bad_readback"):
            with self.subTest(mode=mode):
                (self.folder / "calls.jsonl").unlink(missing_ok=True)
                result = self.run_launch(mode)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(len(self.updates()), 1)
                self.assertEqual(self.updates()[0][4], "a")

    def test_windows_powershell_plain_launch_and_codex_version_guard(self):
        shell = shutil.which("powershell")
        if not shell:
            self.skipTest("Windows PowerShell not available")
        result = self.run_launch(agent=None, shell=shell)
        self.assertEqual(result.returncode, 0, result.stderr)
        (self.folder / "calls.jsonl").unlink(missing_ok=True)
        result = self.run_launch(shell=shell)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.calls())
