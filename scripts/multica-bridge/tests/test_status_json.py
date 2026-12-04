"""Independent AC1-6 acceptance tests: real entry points, synthetic local data only.

No implementation import or mocked main: both adapters execute the shipped scripts.
The child-only sitecustomize guard rejects CLI construction, network, further
processes and writes to config/state; OS lock fixtures use a separate process.
"""
import copy
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts/multica-bridge/bridge.py"
PHASES = ("created", "assigned", "result_pending", "commented", "synced")
FAKE_IDS = [str(uuid.UUID(int=n)) for n in range(101, 141)]
SECRET = "FAKE-ONLY-token-status-acceptance"
SUMMARY = "FAKE-ONLY-private-summary-\u4e2d\u6587"

GUARD = r'''
import os
import sys
os.environ['STATUS_ACCEPTANCE_GUARD'] = 'active'
def forbidden(what):
    raise RuntimeError('STATUS_ACCEPTANCE_FORBIDDEN:' + what)
def profile(frame, event, arg):
    if event != 'call' or not frame.f_code.co_filename.endswith('bridge.py'):
        return
    if frame.f_code.co_name == 'atomic_json':
        forbidden('atomic_json')
    if (frame.f_code.co_name == '__init__'
            and type(frame.f_locals.get('self')).__name__ == 'CLI'):
        forbidden('CLI construction')
def audit(event, args):
    if event.startswith('socket.') or event in ('subprocess.Popen', 'os.system', 'os.posix_spawn'):
        forbidden(event)
    protected = {os.path.normcase(os.path.abspath(p))
                 for p in os.environ['STATUS_ACCEPTANCE_PROTECTED'].split(os.pathsep)}
    if event == 'open' and isinstance(args[0], (str, bytes)):
        path, mode, flags = args
        if (os.path.normcase(os.path.abspath(path)) in protected
                and ((mode and any(c in mode for c in 'wax+'))
                     or flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))):
            forbidden('protected file write')
    if event in ('os.rename', 'os.remove', 'os.rmdir'):
        for path in args[:2] if event == 'os.rename' else args[:1]:
            if isinstance(path, (str, bytes)) and os.path.normcase(os.path.abspath(path)) in protected:
                forbidden('protected file mutation')
sys.setprofile(profile)
sys.addaudithook(audit)
'''

# Independent native locking, rather than calling bridge.is_running or bridge.Lock.
LOCK_HOLDER = r'''
import os, sys
with open(sys.argv[1], 'a+b') as stream:
    if os.fstat(stream.fileno()).st_size == 0:
        stream.write(b'0'); stream.flush()
    stream.seek(0)
    if os.name == 'nt':
        import msvcrt
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
    print('LOCKED', flush=True)
    sys.stdin.readline()
'''


class StatusFixture:
    endpoint = "python"

    def setUp(self):
        if self.endpoint == "powershell" and not shutil.which("powershell"):
            self.skipTest("Windows PowerShell executable unavailable")
        self.temporary = tempfile.TemporaryDirectory(prefix="status acceptance ")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.config_path = self.base / "synthetic config.local.json"
        self.runtime = self.config_path.with_suffix(".runtime")
        self.state_path = self.runtime / "state.json"
        self.config = dict(version=1, team_workspace_id=FAKE_IDS[0],
                           private_workspace_id=FAKE_IDS[1], member_id=FAKE_IDS[2],
                           agent_id=FAKE_IDS[3], squad_id=FAKE_IDS[4],
                           label="FAKE-ONLY-private-label", cli_path=str(self.base / "no-cli.exe"))
        self.save_config()
        guard = self.base / "guard"
        guard.mkdir()
        (guard / "sitecustomize.py").write_text(GUARD, encoding="utf-8")
        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith("MULTICA_") and k not in {"PYTHONPATH", "PYTHONHOME"}}
        self.env.update(PYTHONPATH=str(guard), PYTHONDONTWRITEBYTECODE="1",
                        MULTICA_TOKEN=SECRET, MULTICA_API_TOKEN=SECRET,
                        MULTICA_API_URL="http://invalid.invalid",
                        STATUS_ACCEPTANCE_PROTECTED=os.pathsep.join(map(str, (self.config_path, self.state_path))))

    def save_config(self):
        self.config_path.write_text(json.dumps(self.config), encoding="utf-8")

    def state(self, phases=PHASES):
        keys = ["team_workspace_id", "private_workspace_id", "member_id", "agent_id", "label"]
        if "squad_id" in self.config:
            keys.append("squad_id")
        digest = hashlib.sha256(json.dumps([self.config[k] for k in keys]).encode()).hexdigest()
        mappings = {}
        for n, phase in enumerate(phases):
            entry = dict(mirror_id=FAKE_IDS[20 + n], phase=phase)
            if phase in {"result_pending", "commented", "synced"}:
                entry["result"] = SUMMARY
            mappings[FAKE_IDS[6 + n]] = entry
        return dict(version=1, identity=digest, mappings=mappings)

    def save_state(self, value):
        self.runtime.mkdir(exist_ok=True)
        self.state_path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")

    def fingerprint(self, path):
        if not path.exists():
            return None
        return path.read_bytes(), path.stat().st_mtime_ns

    def execute(self, mode="status", output="json", extra=()):
        if self.endpoint == "python":
            command = [sys.executable, str(SCRIPT), mode, "--config", str(self.config_path)]
            if output is not None:
                command += ["--output", output]
        else:
            command = [shutil.which("powershell"), "-NoLogo", "-NoProfile", "-NonInteractive",
                       "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "scripts/multica-bridge/multica-bridge.ps1"),
                       "-Mode", mode, "-Config", str(self.config_path), "-PythonPath", sys.executable]
            if output is not None:
                command += ["-Output", output]
        command += list(extra)
        before = [self.fingerprint(p) for p in (self.config_path, self.state_path)]
        result = subprocess.run(command, capture_output=True, env=self.env, timeout=20)
        after = [self.fingerprint(p) for p in (self.config_path, self.state_path)]
        self.assertEqual(before, after, "query changed config/state bytes, mtime or existence")
        self.assertNotIn(b"STATUS_ACCEPTANCE_FORBIDDEN", result.stderr)
        return result

    def check_json(self, result, counts, running=False):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        # json.loads rejects extra objects or human text; reject duplicate keys too.
        def unique(pairs):
            self.assertEqual(len(pairs), len(dict(pairs)), "duplicate JSON key")
            return dict(pairs)
        data = json.loads(result.stdout.decode("utf-8"), object_pairs_hook=unique)
        self.assertEqual(set(data), {"running", "total", "pending", "synced", "phases"})
        self.assertIs(type(data["running"]), bool)
        self.assertEqual(data["running"], running)
        self.assertEqual(set(data["phases"]), set(PHASES))
        for value in [data[k] for k in ("total", "pending", "synced")] + list(data["phases"].values()):
            self.assertIs(type(value), int)
            self.assertGreaterEqual(value, 0)
        self.assertEqual(data["phases"], dict(zip(PHASES, counts)))
        self.assertEqual(data["total"], sum(counts))
        self.assertEqual(data["synced"], counts[-1])
        self.assertEqual(data["pending"], sum(counts[:-1]))
        self.check_redaction(result)
        return data

    def check_redaction(self, result):
        text = (result.stdout + result.stderr).decode("utf-8", errors="replace")
        for forbidden in FAKE_IDS + [str(self.base), str(self.config_path), SUMMARY, SECRET,
                                      self.config["label"], "invalid.invalid"]:
            self.assertNotIn(forbidden, text)
        self.assertNotRegex(text, r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")
        self.assertNotIn("Traceback", text)

    def check_error(self, result):
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")
        self.assertTrue(result.stderr.strip())
        self.check_redaction(result)

    @contextmanager
    def held_lock(self):
        self.runtime.mkdir(exist_ok=True)
        holder_env = dict(self.env)
        holder_env.pop("PYTHONPATH")
        with subprocess.Popen([sys.executable, "-c", LOCK_HOLDER, str(self.runtime / "process.lock")],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              env=holder_env) as holder:
            try:
                import queue
                import threading
                ready = queue.Queue()
                reader = threading.Thread(target=lambda: ready.put(holder.stdout.readline()), daemon=True)
                reader.start()
                self.assertEqual(ready.get(timeout=10).strip(), b"LOCKED")
                yield
            finally:
                out, err = holder.communicate(input=b"release\n", timeout=10)
                self.assertEqual(holder.returncode, 0, err)


class StatusContract(StatusFixture):
    def test_missing_state_returns_exact_zero_without_creating_runtime(self):
        self.check_json(self.execute(), [0] * 5)
        self.assertFalse(self.runtime.exists())

    def test_existing_runtime_without_state_returns_zero(self):
        self.runtime.mkdir()
        self.check_json(self.execute(), [0] * 5)
        self.assertFalse(self.state_path.exists())

    def test_mixed_phases_and_repeat_queries_are_read_only(self):
        self.save_state(self.state(["created", "created", "assigned", "result_pending", "commented", "synced", "synced"]))
        for _ in range(2):
            self.check_json(self.execute(), [2, 1, 1, 1, 2])

    def test_empty_mapping_and_each_single_phase(self):
        for phases in [()] + [(p,) for p in PHASES]:
            with self.subTest(phases=phases):
                self.save_state(self.state(phases))
                self.check_json(self.execute(), [phases.count(p) for p in PHASES])

    def test_legacy_config_without_squad_or_optional_settings(self):
        del self.config["squad_id"]
        del self.config["cli_path"]
        self.save_config()
        self.save_state(self.state())
        self.check_json(self.execute(), [1] * 5)

    def test_live_os_lock_and_release_ignore_pid_metadata(self):
        self.save_state(self.state())
        (self.runtime / "ready.json").write_text('{"pid":999999999}', encoding="utf-8")
        (self.runtime / "pid").write_text("999999999", encoding="ascii")
        with self.held_lock():
            self.check_json(self.execute(), [1] * 5, running=True)
        # Stale lock/ready/PID files remain, but no OS owner remains.
        self.check_json(self.execute(), [1] * 5, running=False)

    def test_live_lock_without_state_still_reports_running(self):
        with self.held_lock():
            self.check_json(self.execute(), [0] * 5, running=True)
        self.assertFalse(self.state_path.exists())

    def test_default_and_explicit_text_stopped_and_running(self):
        for output in (None, "text"):
            result = self.execute(output=output)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.splitlines(), [b"stopped"])
            self.assertEqual(result.stderr, b"")
        with self.held_lock():
            for output in (None, "text"):
                result = self.execute(output=output)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.splitlines(), [b"running"])
                self.assertEqual(result.stderr, b"")

    def test_corrupt_json_and_encoding_fail_closed_without_reset(self):
        self.runtime.mkdir()
        for payload in (b'{"private":"' + SECRET.encode(), b"\xff\xfe\x00invalid", b""):
            with self.subTest(payload=payload[:4]):
                self.state_path.write_bytes(payload)
                self.check_error(self.execute())

    def test_invalid_state_schema_and_mappings_fail_closed(self):
        base = self.state()
        invalid = [[], None, {}, dict(base, version=2), dict(base, mappings=[])]
        for mutate in (lambda s: s["mappings"].update({"not-a-uuid": next(iter(s["mappings"].values()))}),
                       lambda s: s["mappings"][FAKE_IDS[6]].update(phase="unknown-" + SECRET),
                       lambda s: s["mappings"][FAKE_IDS[6]].update(phase=[]),
                       lambda s: s["mappings"][FAKE_IDS[6]].update(mirror_id="bad-" + SECRET),
                       lambda s: s["mappings"][FAKE_IDS[7]].update(mirror_id=FAKE_IDS[20]),
                       lambda s: s["mappings"][FAKE_IDS[8]].pop("result")):
            value = copy.deepcopy(base)
            mutate(value)
            invalid.append(value)
        for n, value in enumerate(invalid):
            with self.subTest(invalid_case=n):
                self.save_state(value)
                self.check_error(self.execute())

    def test_changed_routing_identity_fails_without_false_zero(self):
        self.save_state(self.state())
        for field in ("team_workspace_id", "private_workspace_id", "member_id", "agent_id", "squad_id", "label"):
            with self.subTest(field=field):
                original = self.config[field]
                self.config[field] = "FAKE-ONLY-changed-label" if field == "label" else FAKE_IDS[39]
                self.save_config()
                self.check_error(self.execute())
                self.config[field] = original
        self.save_config()
        self.check_json(self.execute(), [1] * 5)

    def test_json_rejects_every_other_supported_mode_before_side_effects(self):
        modes = ("dry-run", "once", "run", "start", "stop")
        if self.endpoint == "python":
            modes += ("setup", "_worker")
        for mode in modes:
            with self.subTest(mode=mode):
                result = self.execute(mode=mode)
                self.check_error(result)
                self.assertIn(b"only for status", result.stderr)
                self.assertFalse(self.runtime.exists())

    def test_sensitive_state_values_and_fake_environment_never_appear(self):
        value = self.state()
        value["mappings"][FAKE_IDS[8]]["result"] = SUMMARY + " " + SECRET + " " + str(self.base)
        self.save_state(value)
        self.check_json(self.execute(), [1] * 5)

    def test_invalid_config_reports_redacted_stderr(self):
        for payload in (b'{"token":"' + SECRET.encode(), b"{}", b"[]"):
            with self.subTest(payload=payload[:4]):
                self.config_path.write_bytes(payload)
                self.check_error(self.execute())

    def test_explicit_cli_path_is_ignored_for_local_json_status(self):
        flag = "--cli-path" if self.endpoint == "python" else "-CliPath"
        self.check_json(self.execute(extra=(flag, str(self.base / "missing cli.exe"))), [0] * 5)


class PythonStatusTests(StatusContract, unittest.TestCase):
    endpoint = "python"


class PowerShellStatusTests(StatusContract, unittest.TestCase):
    endpoint = "powershell"


class AcceptanceHarnessTests(StatusFixture, unittest.TestCase):
    def test_guard_is_loaded_and_rejects_network_process_and_state_write(self):
        for statement in ("import socket; socket.socket()",
                          "import subprocess; subprocess.run(['never-execute'])",
                          "open(__import__('os').environ['STATUS_ACCEPTANCE_PROTECTED'].split(__import__('os').pathsep)[0], 'w')"):
            with self.subTest(statement=statement):
                result = subprocess.run([sys.executable, "-c", statement], env=self.env,
                                        capture_output=True, timeout=10)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(b"STATUS_ACCEPTANCE_FORBIDDEN", result.stderr)
        result = subprocess.run([sys.executable, "-c", "import os; print(os.environ['STATUS_ACCEPTANCE_GUARD'])"],
                                env=self.env, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), b"active")
        for source in ("class CLI:\n def __init__(self): pass\nCLI()",
                       "def atomic_json(): pass\natomic_json()"):
            with self.subTest(profile_guard=source.splitlines()[0]):
                code = "exec(compile(%r, %r, 'exec'))" % (source, str(SCRIPT))
                result = subprocess.run([sys.executable, "-c", code], env=self.env,
                                        capture_output=True, timeout=10)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(b"STATUS_ACCEPTANCE_FORBIDDEN", result.stderr)

    def test_bilingual_guides_document_exact_contract_and_modes(self):
        for language in ("zh_CN", "en_US"):
            with self.subTest(language=language):
                text = (ROOT / "docs" / language / "workspace-bridge.md").read_text(encoding="utf-8")
                examples = re.findall(r"```json\s*({[^`]+})\s*```", text)
                self.assertEqual(len(examples), 1)
                fake = subprocess.CompletedProcess([], 0, examples[0].encode(), b"")
                self.check_json(fake, [0] * 5)
                for usage in ("status --output json", "-Mode status -Output json", "--output text", "-Output text"):
                    self.assertIn(usage, text)
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("v0.0.30", changelog)
        self.assertIn("Local status JSON", changelog)


if __name__ == "__main__":
    unittest.main(verbosity=2)
