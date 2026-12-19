import copy
import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import admin_switch as switch
import native
import provision
import setup_workflow as setup
import test_native
import wizard
from issue_workspace import workspace_policy
from native_contract import CONTROL_LABEL, WORKFLOW_LABELS
from resources import save


class AdministratorTransfer(unittest.TestCase):
    def setUp(self):
        case = self.case = test_native.NativeInstallation()
        case.setUp()
        self.addCleanup(case.doCleanups)
        self.account = "owner"
        self.homes = {"owner":case.home, "new":case.root / "new" / ".multica", "third":case.root / "third" / ".multica"}
        self.repos = {"owner":case.repo}
        self.fail = None
        self.tasks = {}
        self.labels = [dict(id="control-label" if name == CONTROL_LABEL else name, name=name)
                       for name in sorted(WORKFLOW_LABELS)]
        for module in (switch, native, provision, wizard):
            self.enterContext(patch.object(module, "cli", side_effect=self.api))
        self.enterContext(patch.object(switch, "check_scope"))
        self.enterContext(patch.object(switch, "team"))
        self.enterContext(patch.object(switch, "ensure_local_tools", return_value={"ok": True, "tools": []}))
        self.enterContext(patch.object(wizard, "local_runtimes", side_effect=lambda user,*a,**kw:
                                       [r for r in case.rows if r["owner_id"] == user]))
        for owner, role in (("new", "qa"), ("third", "dev")):
            repo = case.root / owner / "repo"
            repo.parent.mkdir()
            setup.git(case.repo, "clone", "--no-local", "--depth", "1",
                      setup.git(case.repo, "remote", "get-url", "origin"), str(repo))
            self.repos[owner] = repo
            case.rows.append(dict(case.rows[0], id="runtime-" + owner, owner_id=owner))
            worker = next(a for a in case.agents if a["id"] == role)
            worker.update(owner_id=owner, runtime_id="runtime-" + owner, permission_mode="public_to",
                          public_to_member_ids=["owner", "extra"])
        for owner, home in self.homes.items():
            setup.initialize_home(home)
            workers = [a for a in case.agents if a["owner_id"] == owner]
            data = dict(case.team, owner=owner, repo_dir=str(self.repos[owner]), set_id="default", machine=owner,
                        member=owner, installation_mode="admin" if owner == "owner" else "member",
                        agents=[dict(agent_id=a["id"], agent_name=a["name"], role=a["id"].title() + "bot",
                                     engine="codex") for a in workers],
                        bindings={a["name"]:a["runtime_id"] for a in workers})
            save(home / ("local-node-" + owner + ".json"), data)
        case.args.issue_members = ["third"]
        save(case.home / "team.json", case.install())
        case.autos["qa-ap"]["status"] = "paused"
        self.meta = case.issues["control"]["metadata"]
        self.meta["mtw_dispatch_pause.dev"] = "paused"

    def api(self, *a, **kw):
        case = self.case
        if a == ("label", "list"):
            return copy.deepcopy(self.labels)
        if a == ("workspace", "member", "list"):
            return [dict(user_id=u, name=u, role="admin" if u in ("owner", "new") else "member")
                    for u in ("owner", "new", "third", "lead", "extra")]
        if a == ("user", "profile", "get"):
            return {"id":self.account}
        if a[:2] == ("agent", "tasks"):
            return self.tasks.get(a[2], [])
        if a[:2] == ("autopilot", "runs"):
            return {"runs":[], "total":0}
        if a[:3] == ("issue", "metadata", "delete"):
            self.meta.pop(a[a.index("--key")+1])
            return {}
        if a == ("agent", "list"):
            return copy.deepcopy([x for x in case.agents if not x.get("archived_at")])
        result = case.remote(*a, **kw)
        if a[:2] == ("agent", "create") and self.account == "new":
            case.agents[-1].update(id="new-" + result["id"], owner_id="new")
            result = copy.deepcopy(case.agents[-1])
        if a[:2] == ("autopilot", "create"):
            old = result["autopilot"]["id"]
            ap = case.autos.pop(old)
            ap.update(id=("new-" if self.account == "new" else "") + old, created_by_id=self.account,
                      created_by_type="member", assignee_type="agent")
            case.autos[ap["id"]] = ap
            case.triggers[ap["id"]] = case.triggers.pop(old)
            result = dict(autopilot=copy.deepcopy(ap))
        if self.fail and a[:len(self.fail)] == self.fail:
            self.fail = None
            raise RuntimeError("response lost")
        return result

    def run_step(self, who, phase, *extra, apply=True):
        self.account = who
        args = ["--switch-admin", phase, "--repo-dir", str(self.repos[who]),
                "--state-dir", str(self.homes[who]), "--non-interactive"]
        if phase == "release":
            args.extend(["--to-admin", "new"])
        else:
            args.extend(["--handoff", self.code])
        if phase == "accept":
            args.extend(["--scan-publish", "deny"])
        if apply:
            args.append("--apply")
        out = io.StringIO()
        with redirect_stdout(out):
            wizard.main(args + list(extra))
        if phase == "release" and apply:
            self.code = out.getvalue().split("--handoff ")[-1].splitlines()[0]
        return out.getvalue()

    def test_end_to_end_on_three_machines_and_replay_refusal(self):
        before = copy.deepcopy(self.case.agents)
        policy = native.native_state(self.case.home)["merge_policy"]
        self.run_step("owner", "release", apply=False)
        self.assertEqual(before, self.case.agents)
        self.assertNotIn(switch.KEY, self.meta)
        self.run_step("owner", "release")
        self.assertFalse(self.case.autos)
        self.assertEqual({a["id"] for a in self.case.agents if a.get("archived_at")}, {"issuebot","scanbot","dispatch"})
        self.assertFalse((self.case.home/"native.json").exists())
        self.assertEqual(switch.load(self.case.home/"local-node-owner.json")["installation_mode"], "member")
        with self.assertRaisesRegex(ValueError, "正在切换"):
            switch.check_available(self.case.team, self.api)
        with self.assertRaises(SystemExit):
            self.run_step("new", "accept")
        self.assertFalse((self.homes["new"] / "resources.json").exists())
        self.run_step("third", "grant")
        self.run_step("third", "grant")
        self.run_step("new", "accept", apply=False)
        self.assertFalse(self.case.autos)
        self.run_step("new", "accept")
        state = native.native_state(self.homes["new"])
        self.assertEqual(state["owner"], "new")
        self.assertEqual(state["embedded"]["merge_policy"], "auto")
        self.assertEqual(state["embedded"]["issue_bug_source_label"], "mtw:source:issuebot")
        self.assertEqual(state["embedded"]["issue_origin_agent_ids"], ["issuebot", "new-issuebot"])
        self.assertEqual(state["ci_mode"], "configured")
        self.assertEqual(state["embedded"]["ci_checks"], ["Skill validation"])
        self.assertEqual(state["merge_policy"], policy)
        self.assertEqual(set(state["bindings"].values()), {"runtime-new"})
        self.assertEqual(state["scan_git_authorization"]["publish"], "deny")
        self.assertEqual(self.meta["mtw_dispatcher_id"], "new-dispatch")
        self.assertEqual(self.meta["mtw_dispatch_pause.dev"], "paused")
        self.assertNotIn(switch.KEY, self.meta)
        self.assertEqual(self.case.autos["new-qa-ap"]["status"], "paused")
        self.assertEqual(self.case.autos["new-native-ap"]["status"], "active")
        self.assertEqual(self.case.autos["new-scan-ap"]["assignee_id"], "new-scanbot")
        self.assertEqual({r["created_by_id"] for r in self.case.autos.values()}, {"new"})
        self.assertEqual(switch.grants(self.api("agent", "get", "new-issuebot")), {"third"})
        self.assertEqual(switch.grants(self.api("agent", "get", "dev")), {"new", "extra"})
        self.assertEqual(switch.grants(self.api("agent", "get", "qa")), {"extra"})
        self.assertEqual(switch.grants(self.api("agent", "get", "verify")), {"new"})
        self.assertEqual(set(self.case.issues), {"control"})
        with self.assertRaises(SystemExit):
            self.run_step("new", "accept")

    def test_workspace_issuebot_transfers_concurrency_and_invocation_scope(self):
        issue = next(a for a in self.case.agents if a["id"]=="issuebot")
        issue.update(permission_mode="public_to", public_to_workspace=True, public_to_member_ids=[],
                     max_concurrent_tasks=4)
        state = native.native_state(self.case.home)
        state.update(issue_concurrency=4, issue_public_to_workspace=True)
        save(self.case.home / "native.json", state)
        self.run_step("owner","release")
        self.run_step("third","grant")
        self.run_step("new","accept")
        current = self.api("agent","get","new-issuebot")
        self.assertTrue(provision.can_invoke(current,"lead"))
        self.assertEqual(current["max_concurrent_tasks"],4)
        self.assertFalse(provision.can_invoke(self.api("agent","get","new-dispatch"),"lead"))

    def test_switch_admin_rejects_verify_ci_branch_and_invalid_branch_ci_marker(self):
        before = copy.deepcopy(self.case.autos)
        with self.assertRaises(SystemExit):
            self.run_step("owner", "release", "--verify-ci-branch", "auto")
        verify = next(a for a in self.case.agents if a["id"] == "verify")
        verify["instructions"] += "\nMTW_NATIVE_BRANCH_CI 1\nMTW_VERIFY_BRANCH_CI auto\nMTW_VERIFY_BRANCH_CI deny"
        with self.assertRaises(SystemExit):
            self.run_step("owner", "release")
        self.assertEqual(self.case.autos, before)
        self.assertNotIn(switch.KEY, self.meta)

    def test_release_validates_and_follows_live_issue_concurrency(self):
        issue = next(a for a in self.case.agents if a["id"] == "issuebot")
        state = native.native_state(self.case.home)
        state["issue_concurrency"] = 99
        save(self.case.home / "native.json", state)
        with self.assertRaises(SystemExit):
            self.run_step("owner", "release")
        state["issue_concurrency"] = 4
        save(self.case.home / "native.json", state)
        issue["max_concurrent_tasks"] = 0
        with self.assertRaises(SystemExit):
            self.run_step("owner", "release")
        issue["max_concurrent_tasks"] = 2
        self.run_step("owner", "release")
        self.run_step("third", "grant")
        self.run_step("new", "accept")
        self.assertEqual(self.api("agent", "get", "new-issuebot")["max_concurrent_tasks"], 2)

    def test_release_recognizes_recorded_unprefixed_rules(self):
        path = self.case.home / "resources.json"
        ledger = switch.load(path)
        for entry in ledger["created"]:
            if entry["kind"] == "autopilot":
                ap = self.case.autos[entry["id"]]
                if entry["id"] != "ci-ap":
                    entry["name"] = ap["title"] = ap["title"].removeprefix("mtw-")
        save(path, ledger)
        before = copy.deepcopy(self.case.autos)
        self.run_step("owner", "release", apply=False)
        self.assertEqual(before, self.case.autos)

    def test_label_migration_required_before_release(self):
        before = copy.deepcopy(self.case.autos)
        control = next(row for row in self.labels if row["name"] == CONTROL_LABEL)
        control["name"] = "type:dispatch-control"
        ledger = self.case.home / "resources.json"
        data = switch.load(ledger)
        data["created"].append(dict(kind="label", **control))
        save(ledger, data)
        for apply in (False, True):
            with self.assertRaises(SystemExit):
                self.run_step("owner", "release", apply=apply)
        # A separately created prefixed label cannot replace the ledger's ID.
        self.labels.append(dict(id="other", name=CONTROL_LABEL))
        with self.assertRaises(SystemExit):
            self.run_step("owner", "release")
        self.assertEqual(self.case.autos, before)
        self.assertNotIn(switch.KEY, self.meta)
        self.assertFalse((self.case.home / switch.JOURNAL).exists())

    def test_release_checks_catalog_even_for_labels_not_created_by_this_set(self):
        stage = next(row for row in self.labels if row["name"] == "mtw:verify:ci")
        self.labels.remove(stage)
        with self.assertRaises(SystemExit):
            self.run_step("owner", "release")
        self.labels.extend([stage, dict(stage, id="other")])
        with self.assertRaises(SystemExit):
            self.run_step("owner", "release")
        self.labels.pop()
        state = native.native_state(self.case.home)
        state["embedded"]["qa_bug_source_label"] = "source:qabot"
        save(self.case.home / "native.json", state)
        with self.assertRaises(SystemExit):
            self.run_step("owner", "release")
        self.assertNotIn(switch.KEY, self.meta)
        self.assertEqual(len(self.case.autos), 4)

    def test_release_keeps_completed_issue_worktree_and_local_changes(self):
        repo = self.case.repo
        policy = workspace_policy(repo, self.case.team, setup.common(repo))
        issue = "f47ac10b-58cc-4372-a567-0e02b2c3d479"
        path = Path(policy["root"]) / issue
        setup.git(repo, "worktree", "add", "-b", "mtw/issue-" + issue, str(path), "HEAD")
        self.case.issues[issue] = dict(id=issue, project_id="project", status="done",
                                       metadata=dict(mtw_native_scope=policy["scope"]))
        evidence = path / "local-evidence.txt"
        evidence.write_text("retain", encoding="utf-8")
        admins = native.native_state(self.case.home)["agents"]
        self.run_step("owner", "release", apply=False)
        self.run_step("owner", "release")
        self.assertTrue(all(not Path(n["working_directory"]).exists() for n in admins))
        self.assertEqual(evidence.read_text(encoding="utf-8"), "retain")
        self.assertEqual(setup.git(path, "branch", "--show-current"), "mtw/issue-" + issue)

    def test_incoming_admin_must_revoke_old_access_on_other_sets(self):
        case = self.case
        other = copy.deepcopy(next(a for a in case.agents if a["id"] == "qa"))
        name = other["name"] + "-other"
        other.update(id="qa-other", runtime_id="other-runtime", name=name,
                     instructions=other["instructions"].replace(other["name"], name))
        case.agents.append(other)
        state = native.native_state(case.home)
        state["qa"].append(other["id"])
        state["embedded"]["pools"]["qa"].append(dict(id=other["id"], name=name, runtime_id="other-runtime"))
        save(case.home / "native.json", state)
        self.run_step("owner", "release", "--to-node", "qa")
        self.run_step("third", "grant")
        for apply in (False, True):
            with self.assertRaises(SystemExit):
                self.run_step("new", "accept", apply=apply)
        self.assertIn(switch.KEY, self.meta)
        self.assertFalse(case.autos)
        self.assertFalse((self.homes["new"] / switch.JOURNAL).exists())
        other_home = self.repos["new"] / ".multica-other"
        setup.initialize_home(other_home)
        manifest = switch.load(self.homes["new"] / "local-node-new.json")
        manifest["agents"][0].update(agent_id=other["id"], agent_name=name)
        manifest["bindings"] = {name:other["runtime_id"]}
        save(other_home / "local-node-new.json", manifest)
        self.run_step("new", "grant", "--state-dir", str(other_home))
        self.run_step("new", "accept")
        self.assertNotIn(switch.KEY, self.meta)
        self.assertFalse(provision.can_invoke(other, "owner"))
        self.assertTrue(provision.can_invoke(other, "extra"))

    def test_accept_rechecks_revocation_before_clearing_transfer(self):
        self.run_step("owner", "release")
        self.run_step("third", "grant")
        worker = next(a for a in self.case.agents if a["id"] == "qa")

        def drift(*args, **kwargs):
            result = native.provision_native(*args, **kwargs)
            if kwargs["apply"]:
                worker["public_to_member_ids"].append("owner")
            return result

        with patch.object(switch, "provision_native", side_effect=drift), self.assertRaises(SystemExit):
            self.run_step("new", "accept")
        self.assertIn(switch.KEY, self.meta)
        self.assertTrue((self.homes["new"] / switch.JOURNAL).exists())
        self.run_step("new", "accept")
        self.assertNotIn(switch.KEY, self.meta)
        self.assertFalse(provision.can_invoke(worker, "owner"))

    def test_refuses_inflight_chat_ticket_and_wrong_account_before_writes(self):
        self.tasks["issuebot"] = [dict(status="queued")]
        with self.assertRaises(SystemExit):
            self.run_step("owner", "release")
        self.tasks.clear()
        self.case.issues["bug"] = dict(id="bug", project_id="project",
            metadata=dict(mtw_native_scope=self.meta["mtw_native_scope"], mtw_ticket="pending"))
        with self.assertRaises(SystemExit):
            self.run_step("owner", "release")
        self.assertNotIn(switch.KEY, self.meta)
        self.assertEqual(len(self.case.autos), 4)

    def test_changed_rule_or_unverified_target_blocks_release_before_writes(self):
        with self.assertRaises(SystemExit):
            self.run_step("owner", "release", "--to-admin", "third")
        self.case.autos["scan-ap"]["created_by_id"] = "another"
        with self.assertRaises(SystemExit):
            self.run_step("owner", "release")
        self.assertNotIn(switch.KEY, self.meta)
        self.assertTrue(all(not a.get("archived_at") for a in self.case.agents))

    def test_legacy_dispatch_only_can_be_handed_over(self):
        state = native.native_state(self.case.home)
        del state["merge_policy"]
        state["embedded"]["merge_policy"] = "manual"
        self.case.remove_scan(state)
        del state["bindings"][state["agents"].pop()["agent_name"]]
        self.case.agents = [a for a in self.case.agents if a["id"] != "issuebot"]
        save(self.case.home / "native.json", state)
        self.run_step("owner", "release")
        self.run_step("third", "grant")
        self.run_step("new", "accept")
        self.assertEqual(len(self.case.autos), 4)
        self.assertEqual(self.case.autos["new-scan-ap"]["status"], "active")
        self.assertEqual(native.native_state(self.homes["new"])["embedded"]["merge_policy"], "manual")
        self.assertEqual(native.native_state(self.homes["new"])["merge_policy"], "manual")
        self.assertEqual(switch.grants(self.api("agent", "get", "new-issuebot")), set())

    def test_old_admin_cache_is_not_cleaned_by_unrelated_actions_mid_transfer(self):
        self.fail = ("autopilot", "delete", "native-ap")
        with self.assertRaises(SystemExit):
            self.run_step("owner", "release")
        for mode in ("cleanup", "admin"):
            with self.assertRaises(SystemExit):
                wizard.main(["--repo-dir", str(self.case.repo), "--state-dir", str(self.case.home),
                             "--mode", mode, "--reuse", "--non-interactive", "--apply"])
        self.assertTrue((self.case.home / "native.json").exists())
        self.run_step("owner", "release")
        self.assertFalse(self.case.autos)

    def test_lost_archive_response_retries_without_deleting_workers(self):
        self.fail = ("agent","archive","issuebot")
        with self.assertRaises(SystemExit):
            self.run_step("owner", "release")
        self.assertTrue((self.case.home / switch.JOURNAL).exists())
        self.run_step("owner", "release")
        self.assertEqual({a["id"] for a in self.api("agent", "list")}, set(setup.ROLES))
        with self.assertRaises(SystemExit):
            self.run_step("third", "accept")
        self.code = self.code.split(".")[0] + "." + "0"*64
        with self.assertRaises(SystemExit):
            self.run_step("third", "grant")
        self.assertEqual(switch.grants(self.api("agent", "get", "dev")), {"owner","extra"})

    def test_accept_recovery_preserves_hold_and_quota(self):
        self.meta["mtw_native_operator_hold"] = "protection"
        state = native.native_state(self.case.home)
        state["activation"] = dict(status="quota_blocked", paused_scan_autopilot_id="scan-ap")
        save(self.case.home / "native.json", state)
        self.run_step("owner", "release")
        self.run_step("third", "grant")
        self.fail = ("autopilot", "trigger-add", "new-qa-ap")
        with self.assertRaises(SystemExit):
            self.run_step("new", "accept")
        self.run_step("new", "accept")
        state = native.native_state(self.homes["new"])
        self.assertEqual(state["operator_hold"], "protection")
        self.assertEqual(state["activation"]["paused_scan_autopilot_id"], "new-scan-ap")
        self.assertEqual(len(self.case.autos), 4)
        self.assertEqual({a["status"] for a in self.case.autos.values()}, {"paused"})

    def test_accept_preserves_local_root_and_remaps_held_rules(self):
        path = self.homes["new"] / "local-node-new.json"
        root = self.case.root / "custom"
        config = dict(switch.load(path), worktree_root=str(root))
        save(path, config)
        state = native.native_state(self.case.home)
        self.meta["mtw_native_operator_hold"] = "optimization"
        state["pause_protection"] = {"paused_here": ["native-ap", "scan-ap", "ci-ap"]}
        save(self.case.home / "native.json", state)
        for rule in self.case.autos.values():
            rule["status"] = "paused"
        self.run_step("owner", "release")
        self.run_step("third", "grant")
        self.run_step("new", "accept")
        state = native.native_state(self.homes["new"])
        self.assertEqual(state["worktree_root"], str(root))
        paths, _ = switch.node_paths(config, state["agents"])
        self.assertEqual(len(paths), 3)
        self.assertTrue(all(p.parent == root for p in paths))
        self.assertEqual(set(state["pause_protection"]["paused_here"]), {"new-native-ap", "new-scan-ap", "new-ci-ap"})

    def test_handover_detects_cancelled_control_and_accepts_legacy_blocked(self):
        self.assertEqual(self.case.issues["control"]["status"], "cancelled")
        self.run_step("owner", "release")
        with self.assertRaisesRegex(ValueError, "--switch-admin accept"):
            switch.check_available(self.case.team, self.api)
        self.case.issues["stale-cancelled"] = dict(
            id="stale-cancelled", project_id="project", status="cancelled", assignee_id="dev",
            metadata={"mtw_native_scope": native.scope_digest(self.case.team), "mtw_native_handoff": "old"})
        self.case.issues["stale-done"] = dict(
            id="stale-done", project_id="project", status="done", assignee_id="dev",
            metadata={"mtw_native_scope": native.scope_digest(self.case.team), "mtw_ticket": "1.n.dev.dev",
                      "mtw_native_handoff": "old"})
        self.run_step("third", "grant")
        self.run_step("new", "accept")
        self.assertEqual(self.case.issues["control"]["status"], "cancelled")
        self.case.issues["control"]["status"] = "todo"
        with self.assertRaisesRegex(ValueError, "CONTROL identity changed"):
            switch.validate_control(self.case.issues["control"],
                                    dict(control="control", project="project",
                                         scope=native.scope_digest(self.case.team)),
                                    self.case.issues["control"]["metadata"]["mtw_dispatcher_id"])

    def test_accept_triggers_bootstrap_scan_after_clearing_transfer_when_authorized(self):
        self.run_step("owner", "release")
        self.run_step("third", "grant")
        self.case.calls.clear()
        self.run_step("new", "accept", "--scan-publish", "split")
        triggers = [a for a in self.case.calls if a[:2] == ("autopilot", "trigger")]
        self.assertEqual(triggers, [("autopilot", "trigger", "new-scan-ap")])
        team_data = switch.load(self.homes["new"] / "team.json")
        self.assertEqual(team_data["scan_bootstrap"]["action"], "triggered")
        self.assertEqual(team_data["scan_bootstrap"]["autopilot_id"], "new-scan-ap")

    def test_accept_resumes_deferred_scan_after_lost_marker_deletion_response(self):
        self.run_step("owner", "release")
        self.run_step("third", "grant")
        self.case.calls.clear()
        home = self.homes["new"]
        def lost(*a, **kw):
            result = self.api(*a, **kw)
            if a[:3] == ("issue", "metadata", "delete"):
                raise RuntimeError("lost marker deletion response")
            return result
        with patch.object(switch, "cli", side_effect=lost), self.assertRaises(SystemExit):
            self.run_step("new", "accept", "--scan-publish", "split")
        self.assertNotIn(switch.KEY, self.meta)
        self.assertTrue((home / switch.JOURNAL).exists())
        self.run_step("new", "accept", "--scan-publish", "split", apply=False)
        self.assertFalse(any(a[:2] == ("autopilot", "trigger") for a in self.case.calls))
        with patch.object(switch, "bootstrap_scan_if_needed", side_effect=RuntimeError("cannot read runs")), self.assertRaises(SystemExit):
            self.run_step("new", "accept", "--scan-publish", "split")
        self.assertTrue((home / switch.JOURNAL).exists())
        self.run_step("new", "accept", "--scan-publish", "split")
        self.assertFalse((home / switch.JOURNAL).exists())
        self.assertEqual([a for a in self.case.calls if a[:2] == ("autopilot", "trigger")],
                         [("autopilot", "trigger", "new-scan-ap")])
        self.assertEqual(switch.load(home / "team.json")["scan_bootstrap"]["action"], "triggered")

    def test_accept_requires_local_tools_while_release_and_grant_do_not(self):
        with patch.object(switch, "ensure_local_tools", side_effect=AssertionError("release/grant must not require local tools")):
            self.run_step("owner", "release")
            self.run_step("third", "grant")
        stderr = io.StringIO()
        with (
            patch.object(switch, "ensure_local_tools", side_effect=RuntimeError("缺少 ego-browser 和 cua-driver")) as check,
            patch("sys.stderr", stderr),
            self.assertRaises(SystemExit) as error,
        ):
            self.run_step("new", "accept")
        self.assertEqual(error.exception.code, 1)
        self.assertIn("ego-browser", stderr.getvalue())
        self.assertIn("cua-driver", stderr.getvalue())
        check.assert_called_once()

    def test_accept_preflights_playwright_for_individual_testbot_options(self):
        self.run_step("owner", "release")
        self.run_step("third", "grant")
        for flag, value in (
            ("--test-model", "gpt-5.4"), ("--test-effort", "high"),
            ("--playwright-root", "frontend"), ("--playwright-test-dir", "e2e"),
        ):
            with (
                self.subTest(flag=flag),
                patch.object(switch, "ensure_local_tools", side_effect=RuntimeError("missing Playwright")) as check,
                patch("sys.stderr", io.StringIO()),
            ):
                with self.assertRaises(SystemExit):
                    self.run_step("new", "accept", flag, value, apply=False)
                check.assert_called_once()
                self.assertTrue(check.call_args.kwargs["include_playwright"])
                self.assertEqual(check.call_args.kwargs["repo_dir"], str(self.repos["new"]))
                self.assertEqual(check.call_args.kwargs["playwright_root"], value if flag == "--playwright-root" else "")

    def test_switch_admin_rejects_verify_optimization_flags(self):
        for flag in ("--verify-optimization-commit", "--verify-optimization-push", "--verify-optimization-merge"):
            with self.subTest(flag=flag), self.assertRaises(SystemExit):
                self.run_step("owner", "release", flag, "allow", apply=False)

    def test_handover_retires_old_admin_views_and_installs_new_admin_views(self):
        import issue_views
        remote_views = []
        base_api = self.api
        def api_with_views(*a, **kw):
            if a[:2] == ("view", "list"):
                return copy.deepcopy(remote_views)
            if a[:2] == ("view", "get"):
                return copy.deepcopy(next(v for v in remote_views if v["id"] == a[2]))
            if a[:2] == ("view", "delete"):
                remote_views[:] = [v for v in remote_views if v["id"] != a[2]]
                return {}
            if a[:2] == ("view", "create"):
                ids = [a[i + 1] for i, x in enumerate(a) if x == "--label"]
                query = dict(labelFilters=ids)
                if "--negate" in a:
                    query["negatedFilters"] = ["label"]
                view = dict(
                    id=f"view-{self.account}-{len(remote_views)}",
                    name=a[a.index("--name") + 1],
                    workspace_id=self.case.team["workspace"],
                    owner_id=self.account,
                    scope_type="project",
                    scope_id=self.case.team["project"],
                    visibility="workspace",
                    query=query,
                )
                remote_views.append(view)
                return copy.deepcopy(view)
            return base_api(*a, **kw)
        with patch.object(switch, "cli", side_effect=api_with_views), patch.object(issue_views, "cli", side_effect=api_with_views):
            self.account = "owner"
            issue_views.ensure_issue_views(self.homes["owner"], dict(self.case.team, owner="owner", repo_dir=str(self.repos["owner"])), True)
            self.assertEqual({v["owner_id"] for v in remote_views}, {"owner"})
            self.run_step("owner", "release")
            self.assertEqual(remote_views, [])
            self.run_step("third", "grant")
            self.run_step("new", "accept")
            self.assertEqual(len(remote_views), 2)
            self.assertEqual({v["owner_id"] for v in remote_views}, {"new"})
            new_ledger = switch.load(self.homes["new"] / "resources.json")["created"]
            self.assertEqual({e["id"] for e in new_ledger if e["kind"] == "issue_view"}, {v["id"] for v in remote_views})
