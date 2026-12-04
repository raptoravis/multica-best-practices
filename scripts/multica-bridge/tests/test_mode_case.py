"""Independent Mode/Language regression: real PowerShell, offline fixtures only.

State queries execute the shipped bridge. Side-effecting modes execute byte-exact
copies of the wrappers beside an argv-only bridge.py, never the implementation.
The existing child-only guard rejects network, CLI construction and subprocesses.
"""
from contextlib import nullcontext
import json
import shutil
import subprocess
import sys
import unittest

from test_status_json import PHASES, ROOT, SCRIPT, StatusFixture


BRIDGE_MODES = ("dry-run", "once", "run", "start", "stop", "status")
INTERFACE_MODES = ("dry-run", "run")
LANGUAGES = {
    "zh_CN": ("zh_CN", "zh_cn", "ZH_CN", "zH_cN"),
    "en_US": ("en_US", "en_us", "EN_US", "En_uS"),
}


def casings(value):
    mixed = "".join(c.upper() if i % 2 else c.lower() for i, c in enumerate(value))
    return tuple(dict.fromkeys((value, value.title(), value.upper(), mixed)))


class WrapperArgvCaseTests(StatusFixture, unittest.TestCase):
    endpoint = "powershell"

    def setUp(self):
        super().setUp()
        self.sandbox = self.base / "argv sandbox"
        self.stub = self.sandbox / "scripts/multica-bridge/bridge.py"
        self.stub.parent.mkdir(parents=True)
        # No implementation import, config access, service calls or process launch.
        self.stub.write_text("import json, sys\nprint(json.dumps(sys.argv))\n", encoding="utf-8")
        for name in ("multica-bridge.ps1", "multica-interface-setup.ps1"):
            shutil.copyfile(ROOT / "scripts/multica-bridge" / name, self.stub.parent / name)
            self.assertEqual((ROOT / "scripts/multica-bridge" / name).read_bytes(), (self.stub.parent / name).read_bytes())

    def invoke(self, name, *options):
        before = self.fingerprint(self.config_path)
        command = [shutil.which("powershell"), "-NoLogo", "-NoProfile", "-NonInteractive",
                   "-ExecutionPolicy", "Bypass", "-File", str(self.stub.parent / name),
                   "-Config", str(self.config_path), "-PythonPath", sys.executable, *options]
        result = subprocess.run(command, env=self.env, capture_output=True, timeout=20)
        self.assertEqual(self.fingerprint(self.config_path), before)
        self.assertFalse(self.runtime.exists(), "argv probe created runtime data")
        self.assertNotIn(b"STATUS_ACCEPTANCE_FORBIDDEN", result.stderr)
        return result

    def assert_argv(self, result, expected):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(json.loads(result.stdout), [str(self.stub), *expected])

    def bridge_args(self, mode):
        return [mode, "--config", str(self.config_path), "--output", "text"]

    def interface_args(self, mode, language):
        return ["interface-setup", "--config", str(self.config_path), "--setup-mode", mode,
                "--language", language, "--interface-name", "BridgeInterface",
                "--label", "private-agent", "--poll-seconds", "15"]

    def test_every_bridge_mode_lower_title_upper_mixed(self):
        for mode in BRIDGE_MODES:
            for spelling in casings(mode):
                with self.subTest(mode=mode, spelling=spelling):
                    self.assert_argv(self.invoke("multica-bridge.ps1", "-Mode", spelling),
                                     self.bridge_args(mode))

    def test_interface_mode_language_cross_product_canonical_argv(self):
        for mode in INTERFACE_MODES:
            for spelling in casings(mode):
                for canonical, variants in LANGUAGES.items():
                    for language in variants:
                        with self.subTest(mode=spelling, language=language):
                            result = self.invoke("multica-interface-setup.ps1", "-Mode", spelling,
                                                 "-Language", language)
                            self.assert_argv(result, self.interface_args(mode, canonical))

    def test_defaults_still_forward_dry_run_and_canonical_chinese(self):
        self.assert_argv(self.invoke("multica-bridge.ps1"), self.bridge_args("dry-run"))
        self.assert_argv(self.invoke("multica-interface-setup.ps1"),
                         self.interface_args("dry-run", "zh_CN"))

    def test_invalid_modes_are_rejected_before_argv_stub(self):
        cases = {
            "multica-bridge.ps1": ("bogus", "setup", "interface-setup", "_worker", "statuss"),
            "multica-interface-setup.ps1": ("bogus", "once", "start", "stop", "status", "setup"),
        }
        for name, modes in cases.items():
            for mode in modes:
                with self.subTest(wrapper=name, mode=mode):
                    self.assert_rejected(self.invoke(name, "-Mode", mode), b"Mode")

    def assert_rejected(self, result, parameter):
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"", "invalid option reached argv stub")
        self.assertIn(parameter, result.stderr)
        self.assertTrue(result.stderr.strip())

    def test_invalid_language_and_output_remain_rejected(self):
        for language in ("en_GB", "zh", "bogus"):
            with self.subTest(language=language):
                self.assert_rejected(self.invoke("multica-interface-setup.ps1", "-Mode", "RUN",
                                                 "-Language", language), b"Language")
        self.assert_rejected(self.invoke("multica-bridge.ps1", "-Mode", "STATUS",
                                         "-Output", "yaml"), b"Output")


class RealStatusModeCaseTests(StatusFixture, unittest.TestCase):
    endpoint = "powershell"

    def execute(self, *args, **kwargs):
        before = self.runtime_files()
        result = super().execute(*args, **kwargs)
        self.assertEqual(self.runtime_files(), before, "unexpected status runtime mutation")
        return result

    def runtime_files(self):
        return {p.relative_to(self.runtime).as_posix(): self.fingerprint(p)
                for p in self.runtime.rglob("*") if p.is_file() and p.name != "process.lock"}

    def test_status_casings_text_and_json_byte_equal_stopped_and_live_lock(self):
        self.save_state(self.state())
        for running in (False, True):
            with self.held_lock() if running else nullcontext():
                expected = {}
                for mode in casings("status"):
                    for output in ("text", "JSON"):
                        with self.subTest(mode=mode, output=output, running=running):
                            result = self.execute(mode, output)
                            if output == "JSON":
                                self.check_json(result, [1] * len(PHASES), running)
                            else:
                                self.assertEqual(result.returncode, 0, result.stderr)
                                self.assertEqual(result.stderr, b"")
                                word = b"running" if running else b"stopped"
                                self.assertEqual(result.stdout.splitlines(), [word])
                            expected.setdefault(output, result.stdout)
                            self.assertEqual(result.stdout, expected[output])

    def test_default_text_and_output_casings_remain_compatible(self):
        for mode in ("status", "Status", "STATUS"):
            for output in (None, "text", "Text", "TEXT"):
                with self.subTest(mode=mode, output=output):
                    result = self.execute(mode, output)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stderr, b"")
                    self.assertEqual(result.stdout.splitlines(), [b"stopped"])
        for output in ("json", "Json", "JSON", "jSoN"):
            with self.subTest(output=output):
                self.check_json(self.execute("STATUS", output), [0] * len(PHASES))
        self.assertFalse(self.runtime.exists())

    def test_real_STATUS_JSON_Pretty_exact_two_space_layout(self):
        self.save_state(self.state())
        compact = self.execute("status", "json")
        data = self.check_json(compact, [1] * len(PHASES))
        expected = (b'{\n  "running": false,\n  "total": 5,\n  "pending": 4,\n'
                    b'  "synced": 1,\n  "phases": {\n    "created": 1,\n'
                    b'    "assigned": 1,\n    "result_pending": 1,\n'
                    b'    "commented": 1,\n    "synced": 1\n  }\n}\n')
        self.assertEqual(len(compact.stdout.splitlines()), 1)
        for mode in ("status", "Status", "STATUS"):
            with self.subTest(mode=mode):
                result = self.execute(mode, "JSON", ("-Pretty",))
                self.assertEqual(self.check_json(result, [1] * len(PHASES)), data)
                self.assertEqual(result.stdout.replace(b"\r\n", b"\n"), expected)

    def test_direct_python_mode_setup_mode_language_output_still_case_sensitive(self):
        cases = []
        for mode in ("Status", "STATUS", "DRY-RUN", "RUN", "INTERFACE-SETUP"):
            cases.append(([mode], b"mode"))
        for mode in ("DRY-RUN", "RUN"):
            cases.append((["interface-setup", "--setup-mode", mode], b"--setup-mode"))
        for language in ("zh_cn", "ZH_CN", "ZH_cn", "en_us", "EN_US", "En_uS"):
            cases.append((["interface-setup", "--language", language], b"--language"))
        cases.append((["status", "--output", "JSON"], b"--output"))
        before = self.fingerprint(self.config_path)
        for options, parameter in cases:
            with self.subTest(options=options):
                result = subprocess.run([sys.executable, str(SCRIPT), *options,
                                         "--config", str(self.config_path)],
                                        env=self.env, capture_output=True, timeout=20)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stdout, b"")
                self.assertIn(b"invalid choice", result.stderr)
                self.assertIn(parameter, result.stderr)
                self.assertNotIn(b"STATUS_ACCEPTANCE_FORBIDDEN", result.stderr)
                self.assertNotIn(b"Traceback", result.stderr)
                self.assertEqual(self.fingerprint(self.config_path), before)
                self.assertFalse(self.runtime.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
