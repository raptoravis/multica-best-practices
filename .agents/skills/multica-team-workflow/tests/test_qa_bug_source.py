import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from native_contract import QA_BUG_SOURCE_LABEL, qa_bug_source_valid
from setup_workflow import ROOT


class QaBugSource(unittest.TestCase):
    def setUp(self):
        self.issue = dict(project_id="p", creator_type="agent", creator_id="qa1",
                          labels=[dict(name="type:bug"), dict(name=QA_BUG_SOURCE_LABEL)],
                          metadata=dict(mtw_native_scope="scope"))

    def valid(self, issue):
        return qa_bug_source_valid(issue, {"qa1", "retired-qa"}, "scope", "p")

    def test_real_qa_source_requires_label_and_scope(self):
        self.assertTrue(self.valid(self.issue))
        self.assertTrue(self.valid(dict(self.issue, creator_id="retired-qa")))
        for labels in ([dict(name="type:bug")], [dict(name=QA_BUG_SOURCE_LABEL)], []):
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
        changed["labels"].append(dict(name="type:qa-session"))
        self.assertFalse(self.valid(changed))
        changed["labels"] = "type:bug source:qabot"
        self.assertFalse(self.valid(changed))

    def test_native_instructions_enforce_publication_and_execution_gates(self):
        qa=(ROOT/"templates/skills/multica-qabot-runner/SKILL.md").read_text(encoding="utf-8")
        dispatch=(ROOT/"templates/skills/multica-dispatchbot-coordinator/SKILL.md").read_text(encoding="utf-8")
        dev=(ROOT/"templates/skills/multica-devbot-fixer/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("最后添加专用来源标签",qa)
        self.assertIn("提单前分页查重本项目所有未关闭 Issue", dispatch)
        self.assertIn("查重不完整时不新建 Bug", dispatch)
        self.assertIn("creator_id 位于配置 qa_origin_agent_ids",dispatch)
        self.assertIn("实际 assign 前再次检查",dispatch)
        self.assertIn("不能补 scope 来放行",dispatch)
        self.assertIn("不自行补来源标签",dev)
        self.assertIn("mtw_native_maintenance=handoff-only",dispatch)
        self.assertIn("维护模式到此结束",dispatch)
