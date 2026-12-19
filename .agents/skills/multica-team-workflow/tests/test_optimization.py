import argparse
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import native_contract as contract
import setup_workflow
import wizard


class Optimization(unittest.TestCase):
    def test_source_is_real_qa_and_types_are_mutually_exclusive(self):
        issue = dict(project_id="p", creator_type="agent", creator_id="qa", metadata=dict(mtw_native_scope="s"), labels=[dict(name=contract.QA_OPTIMIZATION_LABEL), dict(name=contract.QA_BUG_SOURCE_LABEL)])
        self.assertTrue(contract.qa_finding_source_valid(issue, {"qa"}, "s", "p"))
        self.assertFalse(contract.qa_bug_source_valid(issue, {"qa"}, "s", "p"))
        self.assertFalse(contract.qa_finding_source_valid(dict(issue, creator_type="member"), {"qa"}, "s", "p"))
        self.assertFalse(contract.qa_finding_source_valid(dict(issue, labels=issue["labels"] + [dict(name="mtw:type:bug")]), {"qa"}, "s", "p"))
        self.assertIn(contract.QA_OPTIMIZATION_LABEL, contract.WORKFLOW_LABELS)
        self.assertNotIn(contract.QA_OPTIMIZATION_LABEL, contract.INTERNAL_ISSUE_LABELS)

    def test_git_grants_do_not_inherit_from_bug_or_ci(self):
        base = dict(scope=dict(owner="owner", set_id="default"), commit="allow", push="allow", merge="allow", ci_branch="auto")
        lines = setup_workflow.verify_git_instructions(base).splitlines()
        self.assertEqual(contract.optimization_grant(lines), dict(commit="deny", push="deny", merge="deny"))
        allowed = dict(commit="allow", push="allow", merge="allow")
        lines = setup_workflow.verify_git_instructions(dict(base, optimization=allowed)).splitlines()
        self.assertEqual(contract.optimization_grant(lines), allowed)
        with self.assertRaises(ValueError):
            contract.optimization_grant(lines + [next(line for line in lines if line.startswith(contract.OPTIMIZATION_GRANT))])

    def test_choices_persist_only_with_matching_scope(self):
        scope = dict(owner="o", workspace="w", project="p", repository="r", branch="dev", set_id="default")
        saved = dict(scope=scope, commit="allow", push="allow", merge="allow", ci_branch="deny")
        args = argparse.Namespace(verify_commit=None, verify_push=None, verify_merge=None, verify_ci_branch=None,
                                 verify_optimization_commit="allow", verify_optimization_push="allow", verify_optimization_merge="allow")
        result = wizard.select_verify_git(args, dict(verify_git_authorization=saved), scope)
        self.assertEqual(result["optimization"], dict(commit="allow", push="allow", merge="allow"))
        for k in ("commit", "push", "merge"):
            setattr(args, "verify_optimization_" + k, None)
        self.assertEqual(wizard.select_verify_git(args, dict(verify_git_authorization=result), scope), result)

    def test_auto_flow_principle_present_in_skill_and_templates(self):
        root = Path(__file__).resolve().parents[1]
        for rel in (
            "SKILL.md",
            "templates/native-worker.md",
            "templates/skills/multica-dispatchbot-coordinator/SKILL.md",
        ):
            text = (root / rel).read_text(encoding="utf-8")
            self.assertIn("自动流转优先", text, rel)
            self.assertIn("高风险", text, rel)

    def test_optimization_only_merge_includes_auto_merge_template_and_renders_all_placeholders(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            origin = root / "origin.git"
            repo = root / "repo"
            subprocess.run(["git", "init", "--bare", str(origin)], check=True, capture_output=True)
            subprocess.run(["git", "init", str(repo)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@e"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "t"], check=True)
            subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", str(origin)], check=True)
            (repo / "a.txt").write_text("hi\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "a.txt"], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], check=True, capture_output=True)
            branch = subprocess.run(["git", "-C", str(repo), "branch", "--show-current"], check=True, capture_output=True, text=True).stdout.strip()
            subprocess.run(["git", "-C", str(repo), "push", "-u", "origin", branch], check=True, capture_output=True)
            state = root / "state"
            state.mkdir()
            (state / "checks.json").write_text('{"executor":"host","commands":[["python","-m","unittest"]]}', encoding="utf-8")
            args = argparse.Namespace(
                repo_dir=repo, state_dir=state, worktree_root=None, mode="member",
                workspace="ws", project="proj", member="alice", machine="home", tech_lead="lead",
                branch=branch, postfix="-{machine}-{engine}", node_postfix=[], set_id="default",
                qa_engines="", dev_engines="", review_engines="", verify_engines="codex",
                verify_git_authorization=dict(
                    scope=dict(
                        workspace="ws", project="proj", repository=setup_workflow.repository_id(repo),
                        branch=branch, member="alice", set_id="default", owner="o",
                    ),
                    commit="deny", push="deny", merge="deny", ci_branch="deny",
                    optimization=dict(commit="allow", push="allow", merge="allow"),
                ),
            )
            agent = setup_workflow.install(args, preview=True)["agents"][0]
            text = agent["preview_instructions"]
            self.assertIn("gh pr merge PR --repo OWNER/REPO --merge --match-head-commit COMMIT", text)
            self.assertIsNone(re.search(r"__[A-Z_]+__", text))

    def test_refactoring_opportunity_contract_present_across_qa_dev_review_verify(self):
        root = Path(__file__).resolve().parents[1]
        qa = (root / "templates/skills/multica-qabot-runner/SKILL.md").read_text(encoding="utf-8")
        dev = (root / "templates/skills/multica-devbot-fixer/SKILL.md").read_text(encoding="utf-8")
        review = (root / "templates/skills/multica-reviewbot-reviewer/SKILL.md").read_text(encoding="utf-8")
        verify = (root / "templates/skills/multica-verifybot-gatekeeper/SKILL.md").read_text(encoding="utf-8")
        for marker in (
            "MTW_NATIVE_QA_REFACTOR 1",
            "qa_mode=refactor",
            "重构优化",
            "多套系统并存",
            "遗留代码",
            "内存占用",
            "无需等待或核对线上网页部署",
            "mtw:type:optimization",
            "MTW_VERIFY_OPTIMIZATION",
        ):
            self.assertIn(marker, qa)
        for marker in ("重构优化", "外部功能完全等价", "多套并行系统", "动态导入"):
            self.assertIn(marker, dev)
        for marker in ("重构类变更", "外部功能等价", "动态/配置/导出引用"):
            self.assertIn(marker, review)
        for marker in ("重构优化", "零功能回退", "MTW_VERIFY_OPTIMIZATION"):
            self.assertIn(marker, verify)


if __name__ == "__main__":
    unittest.main()
