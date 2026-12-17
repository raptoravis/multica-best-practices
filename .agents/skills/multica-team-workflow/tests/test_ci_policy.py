import argparse
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import native
import wizard
from native_contract import branch_ci_failures, branch_ci_grant, ci_decision, ci_settings, transition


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
        for state, outcome in (("SUCCESS", "pass"), ("PENDING", "awaiting_ci"), ("IN_PROGRESS", "awaiting_ci"),
                               ("CANCELLED", "reject"), ("FAILURE", "reject"), ("SKIPPED", "human"),
                               ("NEUTRAL", "human"), ("UNKNOWN", "human")):
            with self.subTest(state=state):
                self.assertEqual(ci_decision(settings, [green, dict(name="Other", state=state)],
                                             current=True), outcome)

    def test_branch_failure_is_scoped_deduplicated_and_superseded_by_reruns(self):
        tip = "a" * 40
        repo = {"full_name":"example/app"}
        run = dict(id=1, workflow_id=5, run_number=9, run_attempt=1, head_branch="dev", head_sha=tip,
                   repository=repo, head_repository=repo, event="push", status="completed", conclusion="failure")
        def failed(*rows, known=()):
            return branch_ci_failures(self.team, tip, list(rows), complete=True, known_heads=known)
        self.assertEqual(failed(run,run), [run])
        self.assertEqual(failed(run, known=[tip]), [])
        for change in (dict(event="pull_request"),dict(event="pull_request_target"),dict(event="workflow_dispatch"),
                       dict(head_branch="other"),dict(head_sha="b"*40),dict(head_repository={"full_name":"fork/app"}),
                       dict(conclusion="cancelled"),dict(conclusion="timed_out"),dict(status="queued")):
            self.assertFalse(failed(dict(run, **change)))
        green = dict(run, run_attempt=2, conclusion="success")
        self.assertFalse(failed(green,run))
        self.assertFalse(failed(run,dict(green,status="in_progress")))
        self.assertFalse(failed(run,dict(green,run_number=10,id=2,run_attempt=1)))
        with self.assertRaises(ValueError):
            failed(run,dict(run,conclusion="success"))
        with self.assertRaises(ValueError):
            branch_ci_failures(self.team,tip,[run],complete=False)

    def test_branch_delivery_is_separate_from_qa(self):
        self.assertEqual(branch_ci_grant(["MTW_VERIFY_MERGE allow"]), "deny")
        self.assertEqual(branch_ci_grant(["MTW_VERIFY_BRANCH_CI auto"]), "auto")
        with self.assertRaises(ValueError):
            branch_ci_grant(["MTW_VERIFY_BRANCH_CI auto","MTW_VERIFY_BRANCH_CI deny"])

    def test_repair_pr_still_requires_review_verification_and_ci(self):
        policy = self.select(checks=["Build"])
        failure = dict(name="Build",state="FAILURE")
        self.assertEqual(ci_decision(policy, [dict(failure,state="PENDING")], current=True), "awaiting_ci")
        stage = None
        for role, outcome, expected in (("dev","review","mtw:review:pending"),
                                        ("review","approved","mtw:verify:stage-1"),
                                        ("verify","tested","mtw:verify:deliver"),
                                        ("verify","published","mtw:verify:ci")):
            stage = transition(role, outcome, 1, stage=stage)["stage"]
            self.assertEqual(stage, expected)
        failure_result = ci_decision(policy, [failure], current=True)
        self.assertEqual(transition("verify",failure_result,1,stage=stage)["status"], "todo")
        self.assertEqual(transition("verify",failure_result,2,stage=stage)["action"], "human")
        self.assertEqual(transition("verify","awaiting_merge",1,stage=stage)["action"], "wait")

    def test_alternative_modes_require_an_explicit_choice(self):
        strict = self.select("strict")
        checks = [dict(name="Test", state="SUCCESS")]
        self.assertEqual(ci_decision(strict, checks, current=True), "human")
        self.assertEqual(ci_decision(strict, [], current=True, protected=True), "human")
        self.assertEqual(ci_decision(strict, checks, current=True, protected=True), "pass")
        local = self.select("verify-only")
        self.assertEqual(ci_decision(local, [], current=True), "not_requested")
        self.assertEqual(ci_decision(local, [], current=False), "outdated")
