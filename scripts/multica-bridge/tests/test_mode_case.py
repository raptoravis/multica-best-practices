"""Independent Python Mode/Language regression, offline fixtures only.

Invalid modes and selectors are rejected before side effects.
The existing child-only guard rejects network, CLI construction and subprocesses.
"""
import subprocess
import sys
import unittest

from test_status_json import SCRIPT, StatusFixture


class PythonModeCaseTests(StatusFixture, unittest.TestCase):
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
