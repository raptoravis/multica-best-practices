import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from native_contract import (FEATURE_LABEL, ISSUE_BUG_SOURCE_LABEL, QA_BUG_SOURCE_LABEL, QA_OPTIMIZATION_LABEL,
                             issuebot_source_valid, qa_bug_source_valid, qa_finding_source_valid, work_item_source_valid)
from setup_workflow import ROOT


class QaBugSource(unittest.TestCase):
    def setUp(self):
        self.issue = dict(project_id="p", creator_type="agent", creator_id="qa1",
                          labels=[dict(name="mtw:type:bug"), dict(name=QA_BUG_SOURCE_LABEL)],
                          metadata=dict(mtw_native_scope="scope"))

    def valid(self, issue):
        return qa_bug_source_valid(issue, {"qa1", "retired-qa"}, "scope", "p")

    def test_real_qa_source_requires_label_and_scope(self):
        self.assertTrue(self.valid(self.issue))
        for name in ("type:bug", "source:qabot"):
            unscoped = copy.deepcopy(self.issue)
            for label in unscoped["labels"]:
                if label["name"] == "mtw:" + name:
                    label["name"] = name
            self.assertFalse(self.valid(unscoped))
        self.assertTrue(self.valid(dict(self.issue, creator_id="retired-qa")))
        mixed = self.issue["labels"] + [dict(name="mtw:type:ci-repair")]
        self.assertFalse(self.valid(dict(self.issue, labels=mixed)))
        optimization = self.issue["labels"] + [dict(name="mtw:type:optimization")]
        self.assertFalse(self.valid(dict(self.issue, labels=optimization)))
        for labels in ([dict(name="mtw:type:bug")], [dict(name=QA_BUG_SOURCE_LABEL)], []):
            with self.subTest(labels=labels):
                self.assertFalse(self.valid(dict(self.issue, labels=labels)))

    def test_manual_or_other_agent_labels_do_not_grant_entry(self):
        for changes in ({"creator_type":"member"}, {"creator_id":"dev1"}, {"creator_id":None},
                        {"creator_type":None}, {"project_id":"another-project"}):
            with self.subTest(changes=changes):
                self.assertFalse(self.valid(dict(self.issue, **changes)))

    def test_partial_publication_and_label_removal_are_rejected(self):
        for metadata in ({}, {"mtw_native_scope":"wrong"}, "invalid"):
            with self.subTest(metadata=metadata):
                self.assertFalse(self.valid(dict(self.issue, metadata=metadata)))
        changed = copy.deepcopy(self.issue)
        changed["labels"].append(dict(name="mtw:type:qa-session"))
        self.assertFalse(self.valid(changed))
        changed["labels"] = "mtw:type:bug mtw:source:qabot"
        self.assertFalse(self.valid(changed))

    def test_issuebot_origin_accepts_bug_feature_and_optimization_with_strict_pairing(self):
        qa_ids = {"qa1", "retired-qa"}
        issue_ids = {"issue1", "retired-issue"}
        for kind in ("mtw:type:bug", FEATURE_LABEL, QA_OPTIMIZATION_LABEL):
            with self.subTest(kind=kind):
                item = dict(project_id="p", creator_type="agent", creator_id="issue1",
                            labels=[dict(name=kind), dict(name=ISSUE_BUG_SOURCE_LABEL)],
                            metadata=dict(mtw_native_scope="scope"))
                self.assertTrue(issuebot_source_valid(item, issue_ids, "scope", "p"))
                self.assertTrue(work_item_source_valid(item, qa_ids, issue_ids, "scope", "p"))
                self.assertFalse(qa_finding_source_valid(item, qa_ids, "scope", "p"))
                self.assertTrue(issuebot_source_valid(dict(item, creator_id="retired-issue"), issue_ids, "scope", "p"))
        # Cross-role pairing, dual source labels, and QAbot filing features are all rejected.
        bad_cases = [
            dict(project_id="p", creator_type="agent", creator_id="issue1",
                 labels=[dict(name="mtw:type:bug"), dict(name=QA_BUG_SOURCE_LABEL)],
                 metadata=dict(mtw_native_scope="scope")),
            dict(project_id="p", creator_type="agent", creator_id="qa1",
                 labels=[dict(name="mtw:type:bug"), dict(name=ISSUE_BUG_SOURCE_LABEL)],
                 metadata=dict(mtw_native_scope="scope")),
            dict(project_id="p", creator_type="agent", creator_id="qa1",
                 labels=[dict(name=FEATURE_LABEL), dict(name=QA_BUG_SOURCE_LABEL)],
                 metadata=dict(mtw_native_scope="scope")),
            dict(project_id="p", creator_type="agent", creator_id="issue1",
                 labels=[dict(name="mtw:type:bug"), dict(name=ISSUE_BUG_SOURCE_LABEL), dict(name=QA_BUG_SOURCE_LABEL)],
                 metadata=dict(mtw_native_scope="scope")),
            dict(project_id="p", creator_type="agent", creator_id="issue1",
                 labels=[dict(name="mtw:type:bug"), dict(name=FEATURE_LABEL), dict(name=ISSUE_BUG_SOURCE_LABEL)],
                 metadata=dict(mtw_native_scope="scope")),
            dict(project_id="p", creator_type="member", creator_id="issue1",
                 labels=[dict(name="mtw:type:bug"), dict(name=ISSUE_BUG_SOURCE_LABEL)],
                 metadata=dict(mtw_native_scope="scope")),
            dict(project_id="p", creator_type="agent", creator_id="issue1",
                 labels=[dict(name="mtw:type:bug"), dict(name=ISSUE_BUG_SOURCE_LABEL)],
                 metadata=dict(mtw_native_scope="wrong")),
            dict(project_id="p", creator_type="agent", creator_id="issue1",
                 labels=[dict(name="mtw:type:bug"), dict(name=ISSUE_BUG_SOURCE_LABEL), dict(name="mtw:type:ci-repair")],
                 metadata=dict(mtw_native_scope="scope")),
        ]
        for bad in bad_cases:
            with self.subTest(bad=bad):
                self.assertFalse(work_item_source_valid(bad, qa_ids, issue_ids, "scope", "p"))

    def test_qa_reads_current_deployed_head_without_mutating_checkout(self):
        qa = (ROOT / "templates/skills/multica-qabot-runner/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("MTW_NATIVE_QA_READ_ONLY 1", qa.splitlines())
        self.assertIn("git ls-remote --exit-code origin refs/heads/__BRANCH__", qa)
        self.assertIn("/api/deploy-info", qa)
        self.assertIn("重新复现和取证", qa)
        self.assertIn("所有仓库之外", qa)
        self.assertIn("发布新 Bug 或追加证据前", qa)
        self.assertNotIn("fetch 目标分支后检出", qa)
        for required in (".mtw/features/index.json", ".mtw/features/__NATIVE_SCOPE__.json",
                         ".mtw/features/__NATIVE_SCOPE__/", "读取失败或校验不通过时不得回退", "git show <测试SHA>", "gh api",
                         "MTW_NATIVE_QA_FEATURE_DIRS 1", "gameplay/part-dialogue", "跨目录全局唯一",
                         ":(exclude).mtw/features/**", "优先验证", "继续常规关键路径探索"):
            self.assertIn(required, qa)

    def test_native_instructions_enforce_publication_and_execution_gates(self):
        qa=(ROOT/"templates/skills/multica-qabot-runner/SKILL.md").read_text(encoding="utf-8")
        dispatch=(ROOT/"templates/skills/multica-dispatchbot-coordinator/SKILL.md").read_text(encoding="utf-8")
        dev=(ROOT/"templates/skills/multica-devbot-fixer/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("最后添加专用来源标签",qa)
        self.assertIn("提单前分页查重本项目所有未关闭 Issue", dispatch)
        self.assertIn("查重不完整时不新建 Bug", dispatch)
        self.assertIn("creator_id 位于配置 qa_origin_agent_ids",dispatch)
        self.assertIn("creator_id 位于配置 issue_origin_agent_ids",dispatch)
        self.assertIn("mtw:source:issuebot",dispatch)
        self.assertIn("mtw:type:feature",dispatch)
        self.assertIn("实际 assign 前再次检查",dispatch)
        self.assertIn("不能补 scope 来放行",dispatch)
        self.assertIn("不自行补来源标签",dev)
        self.assertIn("__ISSUE_ORIGIN_LABEL__",dev)
        self.assertIn("MTW_NATIVE_ISSUEBOT 1",dev)
        intake=(ROOT/"templates/skills/multica-issuebot-intake/SKILL.md").read_text(encoding="utf-8")
        for marker in ("mtw:type:bug", "mtw:type:feature", "mtw:type:optimization", "mtw:attempt:0", "mtw:source:issuebot", "mtw_native_scope"):
            self.assertIn(marker, intake)
        self.assertIn("mtw_native_maintenance=handoff-only",dispatch)
        self.assertIn("维护模式到此结束",dispatch)
        for marker in ("mtw_native_wait=deploy", "TICKET:awaiting_deploy", "工单描述中的 HEAD SHA 仅为派单时快照"):
            self.assertIn(marker, qa)
        for marker in ("qa:awaiting_deploy", "mtw_native_wait=deploy", "mtw_native_deploy_wait",
                       "qa_deploy_wait_budget", "qa_deploy_wait_seconds"):
            self.assertIn(marker, dispatch)
