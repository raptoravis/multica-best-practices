import argparse
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import native
import wizard
from native_contract import ci_decision, ci_settings


class CiPolicy(unittest.TestCase):
    team = dict(repository="github.com/example/app", branch="dev")

    def select(self, mode=None, checks=None, old=None, transfer=None, answers=None):
        args = argparse.Namespace(ci_mode=mode, ci_checks=checks)
        with patch("builtins.input", side_effect=answers or []):
            return wizard.select_ci(args, self.team, old or {}, answers is not None, transfer)

    def test_default_and_interactive_choice(self):
        expected = dict(ci_mode="configured", ci_checks=["Build", "Skill validation"])
        self.assertEqual(self.select(checks=["Skill validation", "Build"]), expected)
        self.assertEqual(self.select(answers=["", "Build", "Skill validation", ""]), expected)
        self.assertEqual(self.select(answers=["2"]), dict(ci_mode="strict", ci_checks=[]))
        self.assertEqual(self.select(answers=["3"]), dict(ci_mode="verify-only", ci_checks=[]))
        with self.assertRaises(wizard.ChoiceRequired):
            self.select()

    def test_reuse_transfer_replace_and_switch(self):
        saved = self.select(checks=["Test"])
        self.assertEqual(self.select(old=saved), saved)
        self.assertEqual(self.select(old={"embedded": saved}, answers=["", ""]), saved)
        self.assertEqual(self.select(transfer=saved), saved)
        self.assertEqual(self.select(old=saved, checks=["Build"])["ci_checks"], ["Build"])
        self.assertEqual(self.select("strict", old=saved)["ci_checks"], [])
        with self.assertRaises(wizard.ChoiceRequired):
            self.select("configured", old=self.select("strict"))

    def test_invalid_policy_is_not_downgraded(self):
        for mode, checks in (("configured", []), ("strict", ["Test"]), ("verify-only", ["Test"]),
                             ("other", []), ("configured", ["Test", "Test"]), ("configured", [" "]),
                             ("configured", ["Check\nforged"])):
            with self.subTest(mode=mode, checks=checks), self.assertRaises(ValueError):
                ci_settings(mode, checks)
        with self.assertRaises(ValueError):
            native.saved_ci({"ci_mode": "configured"})

    def test_configured_requires_expected_names_and_every_actual_check(self):
        settings = self.select(checks=["Skill validation"])
        green = dict(name="Skill validation", state="SUCCESS")
        self.assertEqual(ci_decision(settings, [green], current=True, protected=False), "pass")
        self.assertEqual(ci_decision(settings, [green], current=False), "outdated")
        self.assertEqual(ci_decision(settings, None, current=True), "retry")
        for rows in ([], [green, green], [dict(green, name="skill validation")], [dict(green, name="Other")]):
            self.assertEqual(ci_decision(settings, rows, current=True), "human")
        for state, outcome in (("SUCCESS", "pass"), ("PENDING", "retry"), ("IN_PROGRESS", "retry"),
                               ("CANCELLED", "reject"), ("FAILURE", "reject"), ("SKIPPED", "human"),
                               ("NEUTRAL", "human"), ("UNKNOWN", "human")):
            with self.subTest(state=state):
                self.assertEqual(ci_decision(settings, [green, dict(name="Other", state=state)],
                                             current=True), outcome)

    def test_alternative_modes_require_an_explicit_choice(self):
        strict = self.select("strict")
        checks = [dict(name="Test", state="SUCCESS")]
        self.assertEqual(ci_decision(strict, checks, current=True), "human")
        self.assertEqual(ci_decision(strict, [], current=True, protected=True), "human")
        self.assertEqual(ci_decision(strict, checks, current=True, protected=True), "pass")
        local = self.select("verify-only")
        self.assertEqual(ci_decision(local, [], current=True), "not_requested")
        self.assertEqual(ci_decision(local, [], current=False), "outdated")
