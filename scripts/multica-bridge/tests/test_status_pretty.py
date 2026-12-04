"""Independent pretty-status acceptance: real scripts, synthetic fixtures only.

Reuse the existing native lock and child-only network/CLI/write guard, without
inheriting its test suite or importing implementation serialization helpers.
"""
import hashlib
import json
import unittest

from test_status_json import FAKE_IDS, PHASES, SECRET, SUMMARY, StatusFixture


class PrettyContract(StatusFixture):
    def setUp(self):
        super().setUp()
        guard = self.base / "guard" / "sitecustomize.py"
        # Prove invalid combinations are rejected before config reads or modes.
        with guard.open("a", encoding="utf-8") as stream:
            stream.write(r'''
def pretty_profile(frame, event, arg):
    profile(frame, event, arg)
    if (event == 'call' and frame.f_code.co_filename.endswith('bridge.py')
            and frame.f_code.co_name in ('worker', 'start', 'setup', 'cycle', 'preflight')):
        forbidden('mode execution')
def pretty_audit(event, args):
    if event == 'open' and os.environ.get('PRETTY_REJECT_CONFIG_READ'):
        if isinstance(args[0], (str, bytes)):
            config = os.environ['STATUS_ACCEPTANCE_PROTECTED'].split(os.pathsep)[0]
            if os.path.normcase(os.path.abspath(args[0])) == os.path.normcase(os.path.abspath(config)):
                forbidden('config read before rejection')
sys.setprofile(pretty_profile)
sys.addaudithook(pretty_audit)
''')

    def execute(self, mode="status", output="json", extra=()):
        before = self.runtime_files()
        result = super().execute(mode, output, extra)
        after = self.runtime_files()
        # Existing status probes may create process.lock, but no other files.
        self.assertEqual(before, after, "unexpected runtime write or creation")
        return result

    def runtime_files(self):
        if not self.runtime.exists():
            return {}
        return {str(p.relative_to(self.runtime)): self.fingerprint(p)
                for p in self.runtime.rglob("*") if p.is_file() and p.name != "process.lock"}

    @property
    def pretty(self):
        return ("--pretty",) if self.endpoint == "python" else ("-Pretty",)

    def use_config(self, version):
        self.config = {k: v for k, v in self.config.items() if k not in ("routes", "squad_id")}
        self.config["version"] = 2 if version == "v2" else 1
        if version == "v1-squad":
            self.config["squad_id"] = FAKE_IDS[4]
        elif version == "v2":
            self.config["routes"] = {
                "development": {"squad_id": FAKE_IDS[4], "leader_id": FAKE_IDS[5]},
                "bug_fix": {"squad_id": FAKE_IDS[36], "leader_id": FAKE_IDS[37]},
            }
        self.save_config()

    def state(self, phases=PHASES):
        value = super().state(phases)
        if self.config["version"] == 2:
            keys = ("version", "team_workspace_id", "private_workspace_id", "member_id",
                    "agent_id", "label", "routes")
            value["identity"] = hashlib.sha256(json.dumps(
                {k: self.config[k] for k in keys}, sort_keys=True).encode()).hexdigest()
            for n, entry in enumerate(value["mappings"].values()):
                if entry["phase"] in ("result_pending", "commented", "synced"):
                    entry.update(route="development", child_id=FAKE_IDS[30 + n],
                                 route_reason=SUMMARY, result_comment_id=FAKE_IDS[38])
                if entry["phase"] in ("commented", "synced"):
                    entry["returned_result_id"] = FAKE_IDS[39]
        return value

    def assert_pair(self, counts, running=False):
        compact = self.execute()
        pretty = self.execute(extra=self.pretty)
        data = self.check_json(compact, counts, running)
        self.assertEqual(self.check_json(pretty, counts, running), data)
        # An independent literal layout oracle catches tabs, 4 spaces, trailing
        # commas, key reorderings, a BOM, prefixes and extra blank lines.
        expected = ["{", '  "running": %s,' % str(running).lower(),
                    '  "total": %d,' % sum(counts),
                    '  "pending": %d,' % sum(counts[:-1]),
                    '  "synced": %d,' % counts[-1], '  "phases": {']
        for i, phase in enumerate(PHASES):
            expected.append('    "%s": %d%s' % (phase, counts[i], "," if i < 4 else ""))
        expected += ["  }", "}", ""]
        self.assertEqual(pretty.stdout.replace(b"\r\n", b"\n"), "\n".join(expected).encode())
        self.assertEqual(compact.stdout.replace(b"\r\n", b"\n"),
                         (json.dumps(data) + "\n").encode())
        self.assertEqual(len(compact.stdout.splitlines()), 1)
        return pretty

    def test_missing_state_exact_two_spaces_and_no_runtime_creation(self):
        for version in ("v1-agent", "v1-squad", "v2"):
            with self.subTest(config=version):
                self.use_config(version)
                self.assert_pair([0] * 5)
                self.assertFalse(self.runtime.exists())

    def test_empty_each_phase_and_mixed_counts_v1_v2(self):
        cases = [(), ("created",), ("assigned",), ("result_pending",),
                 ("commented",), ("synced",),
                 ("created", "created", "assigned", "result_pending", "commented", "synced", "synced")]
        for version in ("v1-agent", "v1-squad", "v2"):
            self.use_config(version)
            for phases in cases:
                with self.subTest(config=version, phases=phases):
                    self.save_state(self.state(phases))
                    self.assert_pair([phases.count(p) for p in PHASES])

    def test_live_lock_then_stale_lock_preserves_types_and_text(self):
        self.save_state(self.state())
        for running in (True, False):
            if running:
                with self.held_lock():
                    self.assert_pair([1] * 5, running=True)
                    self.assert_text("running")
            else:
                self.assert_pair([1] * 5)
                self.assert_text("stopped")

    def assert_text(self, word):
        for output in (None, "text"):
            result = self.execute(output=output)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.replace(b"\r\n", b"\n"), (word + "\n").encode())
            self.assertEqual(result.stderr, b"")

    def test_default_and_explicit_text_v1_v2(self):
        for version in ("v1-agent", "v1-squad", "v2"):
            with self.subTest(config=version):
                self.use_config(version)
                self.assert_text("stopped")

    def test_invalid_combinations_fail_before_config_or_any_mode(self):
        modes = ["status", "dry-run", "once", "run", "start", "stop"]
        if self.endpoint == "python":
            modes += ["setup", "interface-setup", "_worker"]
        self.env["PRETTY_REJECT_CONFIG_READ"] = "1"
        for mode in modes:
            for output in (None, "text", "json"):
                if mode == "status" and output == "json":
                    continue
                with self.subTest(mode=mode, output=output):
                    result = self.execute(mode, output, self.pretty)
                    self.check_error(result)
                    self.assertIn(b"--pretty is supported only for status --output json", result.stderr)
                    self.assertFalse(self.runtime.exists())

    def test_invalid_combination_missing_config_has_no_side_effects(self):
        self.config_path.unlink()
        for mode in ("status", "start", "once", "stop"):
            with self.subTest(mode=mode):
                result = self.execute(mode, "text", self.pretty)
                self.check_error(result)
                self.assertIn(b"--pretty is supported only for status --output json", result.stderr)
                self.assertFalse(self.runtime.exists())
                self.assertFalse(self.config_path.exists())

    def test_sensitive_v2_state_is_redacted_and_repeat_queries_are_read_only(self):
        self.use_config("v2")
        value = self.state()
        entry = value["mappings"][FAKE_IDS[8]]
        entry["result"] = SUMMARY + " " + SECRET + " " + str(self.base)
        entry["outbound"] = {FAKE_IDS[35]: {"content": SUMMARY + SECRET}}
        self.save_state(value)
        digest = value["identity"]
        for _ in range(2):
            result = self.assert_pair([1] * 5)
            self.assertNotIn(digest.encode(), result.stdout + result.stderr)

    def test_corrupt_or_mismatched_state_fails_closed_and_redacted(self):
        self.runtime.mkdir()
        for payload in (b'{"private":"' + SECRET.encode(), b"\xffinvalid", b"{}"):
            with self.subTest(payload=payload[:4]):
                self.state_path.write_bytes(payload)
                self.check_error(self.execute(extra=self.pretty))
        value = self.state()
        value["identity"] = "FAKE-ONLY-wrong-digest"
        self.save_state(value)
        self.check_error(self.execute(extra=self.pretty))

    def test_invalid_config_fails_closed_without_runtime(self):
        for payload in (b'{"secret":"' + SECRET.encode(), b"{}", b"[]"):
            with self.subTest(payload=payload[:4]):
                self.config_path.write_bytes(payload)
                self.check_error(self.execute(extra=self.pretty))
                self.assertFalse(self.runtime.exists())

    def test_explicit_fake_cli_path_is_ignored(self):
        flag = "--cli-path" if self.endpoint == "python" else "-CliPath"
        result = self.execute(extra=self.pretty + (flag, str(self.base / "must never run.exe")))
        self.check_json(result, [0] * 5)
        self.assertFalse(self.runtime.exists())


class PythonPrettyTests(PrettyContract, unittest.TestCase):
    endpoint = "python"


class PowerShellPrettyTests(PrettyContract, unittest.TestCase):
    endpoint = "powershell"


if __name__ == "__main__":
    unittest.main(verbosity=2)
