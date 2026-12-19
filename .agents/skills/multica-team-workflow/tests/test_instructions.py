import itertools
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import instructions
import native_contract as contract
from setup_workflow import ROLES

ROOT = Path(__file__).resolve().parents[1]


class InstructionContracts(unittest.TestCase):
    def test_runtime_templates_are_not_discoverable_skills(self):
        self.assertEqual(list(ROOT.rglob("SKILL.md")), [ROOT / "SKILL.md"])
        self.assertLessEqual((ROOT / "SKILL.md").stat().st_size, 1536)
        self.assertLessEqual(sum(p.stat().st_size for p in instructions.TEMPLATES.glob("*.tmpl")), 28000)

    def test_publishers_bind_one_trigger_and_one_publication_checker(self):
        for name, trigger, checker in (
            ("multica-scanbot-catalog", "SCAN", "feature_catalog.py"),
            ("multica-testbot-suite", "TEST", "playwright_agents.py"),
        ):
            with self.subTest(name=name):
                body = instructions.template(name)
                values = {k: k.lower() for k in instructions.TOKEN.findall(body)}
                values.update(NODE="agent", WORKSPACE="ws", PROJECT="project")
                rendered = instructions.render(body, values)
                self.assertEqual(rendered.count(f"MTW_NATIVE_{trigger} scope"), 1)
                self.assertEqual(rendered.count("MTW_NATIVE_CONTROL scope"), 1)
                self.assertEqual(rendered.count(checker), 1)
                self.assertIn("--committed", rendered)
                self.assertLess(rendered.index(checker), rendered.index("git commit"))
                self.assertLess(rendered.index("git commit"), rendered.index("push origin"))

    def test_rendered_verify_grants_do_not_expand_partial_permissions(self):
        from setup_workflow import verify_git_instructions

        for commit, push, merge in itertools.product(("allow", "deny"), repeat=3):
            decision = dict(scope=dict(owner="owner", set_id="set"), commit=commit, push=push, merge=merge)
            lines = verify_git_instructions(decision).splitlines()
            self.assertEqual("MTW_VERIFY_DELIVERY allow" in lines, commit == push == "allow")
            self.assertEqual(contract.verify_merge_grant(lines), merge == "allow")
            self.assertEqual(contract.branch_ci_grant(lines), "deny")
            self.assertEqual(set(contract.optimization_grant(lines).values()), {"deny"})

    def test_missing_fields_and_duplicate_markers_stop_installation(self):
        values = dict(NODE="test", PROJECT="p", WORKSPACE="ws")
        for text in ("__UNKNOWN__", "__IDENTITY__", "MTW_SCOPE []",
                     "MTW_VERIFY_MERGE allow\nMTW_VERIFY_MERGE deny"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                instructions.render("__IDENTITY__\n" + text, values)

    def test_all_roles_have_the_registration_identity(self):
        for path in instructions.TEMPLATES.glob("multica-*.tmpl"):
            content = instructions.template(path.stem)
            fields = {k: k.lower() for k in instructions.TOKEN.findall(content)}
            fields.update(NODE="agent", PROJECT="p", WORKSPACE="ws")
            result = instructions.render(content, fields)
            self.assertEqual(result.count("节点 `agent`，Workspace `ws`，Project `p`"), 1)
            self.assertIsNone(instructions.TOKEN.search(result))

    def test_source_matrix_drives_admission_and_worker_output(self):
        for role in ("dev", "review"):
            content = instructions.worker_template("multica-" + ROLES[role], role)
            matrix, = [json.loads(line) for line in content.splitlines() if line.startswith('{"mtw:source:')]
            self.assertEqual(matrix, {k: sorted(v) for k, v in contract.SOURCE_TYPES.items()})
        types = {kind for kinds in contract.SOURCE_TYPES.values() for kind in kinds}
        for source, kind, extra in itertools.product(
            contract.SOURCE_TYPES, types, ("", "mtw:type:other", "mtw:source:other")
        ):
            with self.subTest(source=source, kind=kind, extra=extra):
                issue = dict(project_id="p", creator_type="agent", creator_id=source,
                             metadata={"mtw_native_scope": "s"},
                             labels=[{"name": name} for name in (source, kind, extra) if name])
                self.assertEqual(contract.work_item_source_valid(
                    issue, {contract.QA_BUG_SOURCE_LABEL}, {contract.ISSUE_BUG_SOURCE_LABEL},
                    "s", "p", {contract.TEST_BUG_SOURCE_LABEL}
                ), not extra and kind in contract.SOURCE_TYPES[source])

    def test_each_budget_reserves_time_and_calls_for_handoff(self):
        for mode, budget in contract.QA_BUDGETS.items():
            self.assertTrue(0 < budget.stop_minutes < budget.minutes, mode)
            self.assertTrue(0 < budget.stop_calls < budget.calls, mode)
            self.assertTrue(0 < budget.screenshots <= budget.stop_calls, mode)

    def test_worker_protocol_is_role_scoped_and_uses_dispatcher_result_codes(self):
        from native_dispatch import terminal_result

        for role, suffix in ROLES.items():
            content = instructions.worker_template("multica-" + suffix, role)
            codes, = [json.loads(line.split(" ", 1)[1]) for line in content.splitlines()
                      if line.startswith("MTW_PROVIDER_RESULTS ")]
            self.assertEqual(codes, contract.PROVIDER_RESULTS)
            for code in codes:
                self.assertEqual(terminal_result("t", "t:" + code, {}), "quota")
            self.assertEqual("state:prepared" in content, role == "dev")
            self.assertEqual("mtw_consumed=TICKET" in content, role == "qa")
            self.assertEqual("issue status ISSUE done" in content, role == "qa")

    def test_verify_gets_only_role_text_and_installation_markers(self):
        skill = "multica-" + ROLES["verify"]
        body = instructions.worker_template(skill, "verify")
        role = instructions.template(skill)
        self.assertIn("--action report-failure --ticket TICKET --outcome RESULT", role)
        for result in ("reject", "regression", "human"):
            self.assertIn(result, role)
        self.assertTrue(body.startswith(role))
        extra = body[len(role):].strip().splitlines()
        self.assertTrue(all(line.startswith("MTW_") for line in extra))
        for marker in ("MTW_NATIVE_WORKER 1", "MTW_NATIVE_LABEL_PREFIX mtw:",
                       "MTW_NATIVE_QA_FINDINGS 1", contract.DELIVERY_MARKER,
                       contract.BRANCH_CI_MARKER, contract.VERIFY_PY_MARKER,
                       contract.CI_MARKER, contract.MERGE_SLOT_MARKER):
            self.assertEqual(extra.count(marker), 1)
        self.assertEqual(extra.count("MTW_ISSUE_WORKSPACE __ISSUE_WORKSPACE_POLICY__"), 1)
