import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from runtime_auth import auth_context_message, codex_auth_context, quota_block_message


class RuntimeAuth(unittest.TestCase):
    def test_account_specific_home_does_not_attest_daemon_identity(self):
        selected = Path.home() / "orca-test-accounts" / "selected" / "home"
        # Auth inspection must never open auth.json or read a token.
        with patch.object(Path, "read_text", side_effect=AssertionError("credentials must not be read")):
            context = codex_auth_context({"CODEX_HOME": str(selected)}, Path.home())
        self.assertEqual(Path(context["installer_home"]), selected.resolve())
        self.assertFalse(context["installer_uses_default_home"])
        self.assertFalse(context["runtime_account_verified"])
        self.assertIn("不一定使用此账户", auth_context_message(context))

    def test_default_home_is_also_not_proof_of_runtime_account(self):
        context = codex_auth_context({}, Path.home())
        self.assertTrue(context["installer_uses_default_home"])
        self.assertFalse(context["runtime_account_verified"])
        self.assertIn("尚未核对", auth_context_message(context))

    def test_historical_quota_error_does_not_label_current_account(self):
        message = quota_block_message()
        self.assertIn("历史 Run", message)
        self.assertIn("不代表当前所选账户没有额度", message)
        self.assertIn("--resume-native", message)
