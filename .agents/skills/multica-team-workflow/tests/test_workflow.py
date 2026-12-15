import argparse
import copy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dispatcher as d
import gate
import multica_api as api
import node
import provision
import setup_workflow as setup

ROOT = Path(__file__).resolve().parents[1]
git = setup.git


class Isolation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.repo = self.root / "repo with space"
        git(
            ROOT,
            "clone",
            "--no-local",
            "--depth",
            "2",
            "--single-branch",
            str(Path(git(ROOT, "rev-parse", "--show-toplevel"))),
            str(self.repo),
        )
        self.branch = git(self.repo, "branch", "--show-current")
        self.args = argparse.Namespace(
            repo_dir=self.repo,
            workspace="ws",
            member="demo",
            project="id",
            tech_lead="@lead",
            branch=self.branch,
            qa_engines="claude",
            dev_engines="codex,claude,Codex",
            review_engines="claude",
            verify_engines="codex",
        )

    def test_install_and_resume(self):
        preflight = patch.object(setup, "load_checks")
        preflight.start()
        self.addCleanup(preflight.stop)
        data = setup.install(self.args)
        paths = [Path(x["working_directory"]) for x in data["agents"]]
        self.assertEqual(len(set(paths)), 5)
        for agent in data["agents"]:
            instructions = Path(agent["instructions"]).read_text(encoding="utf-8")
            self.assertIn(agent["working_directory"], instructions)
            self.assertNotIn("__TECH_LEAD__", instructions)
        _, dev, _, review, verify = paths
        self.assertEqual(git(review, "branch", "--show-current"), "")
        gate.prepare(dev, self.branch, "fix/sample", "Dev1")
        git(dev, "reset", "--soft", "HEAD~1")
        with self.assertRaises(ValueError):
            gate.prepare(dev, self.branch, "fix/sample", "Dev1")
        self.assertEqual(data, setup.install(self.args))
        self.assertEqual(git(dev, "rev-parse", "HEAD"), git(self.repo, "rev-parse", "HEAD~1"))
        self.assertEqual(git(verify, "branch", "--show-current"), "")
        self.assertEqual(git(self.repo, "branch", "--show-current"), self.branch)
        sha = git(self.repo, "rev-parse", "HEAD")
        with patch.object(gate, "run_checks", return_value=True) as runner:
            self.assertEqual(
                gate.test_revision(verify, sha, ("image", [["python", "-V"]]), lambda: None),
                git(self.repo, "rev-parse", "HEAD^{tree}"),
            )
            self.assertFalse(runner.call_args.args[0].exists())

    def test_shared_legacy_directory_is_preserved_but_split(self):
        self.args.verify_engines = ""
        self.args.qa_engines = ""
        self.args.review_engines = ""
        legacy = self.repo.parent / "wt-dev"
        git(self.repo, "worktree", "add", "--detach", str(legacy), "HEAD")
        marker = legacy / "work.txt"
        marker.write_text("draft")
        self.args.previous = dict(
            agents=[
                dict(
                    role="Devbot",
                    engine=engine,
                    agent_name="Dev-Demo-" + engine,
                    working_directory=str(legacy),
                )
                for engine in ("codex", "claude")
            ]
        )
        paths = {Path(a["working_directory"]) for a in setup.install(self.args)["agents"]}
        self.assertEqual(len(paths), 2)
        self.assertNotIn(legacy, paths)
        self.assertEqual(marker.read_text(), "draft")

    def test_reject_other_directory(self):
        foreign = self.root / "foreign"
        foreign.mkdir()
        with self.assertRaises(ValueError):
            setup.worktree(self.repo, foreign, "HEAD")
        with self.assertRaises(ValueError):
            setup.valid("../member")

    def test_verify_requires_valid_config_before_writes(self):
        with self.assertRaisesRegex(ValueError, "checks.json"):
            setup.install(self.args)
        self.assertFalse((self.repo / ".multica").exists())
        self.assertFalse(list(self.root.glob("wt-*")))

    def test_no_fallback(self):
        self.args.verify_engines = ""
        self.args.branch = "absent-branch-for-test"
        with self.assertRaises(RuntimeError):
            setup.install(self.args)


def issue(status="in_progress", owner="dev", count=0):
    return dict(
        id="00000000-0000-0000-0000-000000000001",
        assignee_id=owner,
        project_id="project",
        status=status,
        updated_at="1970-01-01T00:01:40Z",
        created_at="1970-01-01T00:00:00Z",
        labels=[{"name": "type:bug"}, {"name": f"attempt:{count}"}],
        metadata={"mtw_ticket": "100.nonce.dev"},
    )


class Policy(unittest.TestCase):
    def test_budget(self):
        for role, reason in [
            ("dev", "fail"),
            ("review", "reject"),
            ("verify", "reject"),
            ("verify", "regression"),
        ]:
            self.assertIn("need-human", d.transition(issue(count=2), role, reason)["add"])
            plan = d.transition(issue(count=1), role, reason)
            self.assertIn("attempt:2", plan["add"])
            self.assertEqual(plan["status"], "todo")
        self.assertIn("attempt:2", d.transition(issue(count=2), "dev", "quota")["add"])
        outdated = d.transition(issue(count=2), "verify", "outdated")
        self.assertEqual(outdated["status"], "todo")
        self.assertIn("attempt:2", outdated["add"])
        self.assertNotIn("need-human", outdated["add"])

    def test_quota_and_stale(self):
        item = issue()
        run = dict(
            agent_id="dev", created_at=item["updated_at"], status="failed", error="429 quota"
        )
        self.assertEqual(d.outcome(item, "dev", [run], 101), "quota")
        run["status"] = "running"
        self.assertIsNone(d.outcome(item, "dev", [run], 5000))
        self.assertEqual(d.outcome(item, "dev", [], 5000), "retry")
        item["metadata"]["mtw_result"] = "old:fail"
        self.assertIsNone(d.outcome(item, "dev", [], 120))
        item["metadata"]["mtw_result"] = "100.nonce.dev:review"
        self.assertEqual(d.outcome(item, "dev", [], 120), "review")
        # Run cursor matches even when server clock lags behind dispatcher clock.
        item["metadata"].pop("mtw_result")
        skewed_run = dict(
            id="new-run",
            agent_id="dev",
            created_at="1970-01-01T00:01:00Z",
            completed_at="1970-01-01T00:01:30Z",
            status="completed",
        )
        self.assertEqual(d.outcome(item, "dev", [skewed_run], 200, seen_runs={"old-run"}), "retry")
        self.assertIsNone(d.outcome(item, "dev", [skewed_run], 120, seen_runs={"old-run"}))

    def test_choice(self):
        agents = {a: dict(status="idle", runtime_id="r", max_concurrent_tasks=1) for a in "ab"}
        cooled = {"a": {"quota": 300}}
        self.assertEqual(d.choose("ab", agents, {"r"}, set(), cooled, 100), "b")
        self.assertIsNone(d.choose("ab", agents, {"r"}, {"b"}, cooled, 100))
        self.assertEqual(d.choose("ab", agents, {"r"}, set(), cooled, 301), "a")
        self.assertEqual(d.choose("a", agents, {"r"}, set(), cooled, 100), "human")
        self.assertIsNone(d.choose("ab", agents, set(), set(), {}, 100))
        agents["b"]["instructions"] = provision.INACTIVE
        self.assertEqual(d.choose("ab", agents, {"r"}, set(), cooled, 100), "human")

    def test_enqueue_uses_stdin(self):
        with (
            patch.object(api, "cli", side_effect=[{"id": "iss"}, None, None]) as call,
            patch.object(api, "labels", return_value={"attempt:0": "l0", "type:bug": "lb"}),
        ):
            api.enqueue("project", False, "bug", "line1\nline2")
            first = call.call_args_list[0]
            self.assertIn("--description-stdin", first.args)
            self.assertNotIn("--description", first.args)
            self.assertEqual(first.kwargs["stdin"], "line1\nline2")

    def test_load_checks_rejects_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "local-node-a.json"
            manifest.write_text("{}", encoding="utf-8")
            with self.assertRaises(ValueError):
                node.load_checks(manifest)

    def test_pagination(self):
        with patch.object(
            api,
            "cli",
            side_effect=[dict(issues=[issue()], has_more=True), dict(issues=[], has_more=False)],
        ) as call:
            self.assertEqual(len(list(api.issues("project"))), 1)
            self.assertEqual(call.call_args.args[-1], "1")

    def test_rework_branch(self):
        item = issue()
        original = node.fix_branch(item)
        item["metadata"]["mtw_merged"] = "72:sha"
        self.assertEqual(node.fix_branch(item), original + "-after-72")

    def test_qa_cap(self):
        with (
            patch.object(api, "cli") as call,
            patch.object(api, "labels", return_value={}),
            patch.object(api, "issues", return_value=[issue()] * 15),
        ):
            api.enqueue("project", True, "session", "")
            call.assert_not_called()

    def test_registration(self):
        config = {
            "agents": [dict(agent_name="QA-A", engine="codex", instructions=str(ROOT / "SKILL.md"))]
        }
        with patch.object(
            provision, "cli", side_effect=[[], [dict(id="r", provider="codex")], {}]
        ) as call:
            provision.register(config, {"QA-A": "r"}, True)
            self.assertIn("--instructions", call.call_args.args)
            self.assertIn("--max-concurrent-tasks", call.call_args.args)

    def test_workflow_and_schedule(self):
        steps = [
            {"status_key": key, "handler": {"type": "none"}}
            for key in ("todo", "in_progress", "in_review", "done")
        ]

        def remote(*args):
            if args[:3] == ("project", "workflow", "get"):
                return {"uses_default": True}
            if args[:2] == ("workflow", "list"):
                return []
            if args[:2] == ("workflow", "create"):
                self.assertTrue({"status_key": "in_review"} in api.load(args[-1]))
                return {"id": "w"}
            if args[:2] == ("workflow", "get"):
                return {"steps": steps}
            if args[:2] == ("autopilot", "list"):
                return {"autopilots": []}
            if args[:2] == ("autopilot", "create"):
                self.prompt = args[args.index("--description") + 1]
                return {"autopilot": {"id": "auto"}}
            if args[:2] == ("autopilot", "get"):
                return {
                    "autopilot": dict(
                        assignee_id="qa",
                        project_id="project",
                        execution_mode="run_only",
                        description=self.prompt,
                        status="active",
                    ),
                    "triggers": [],
                }
            if args[:3] == ("project", "workflow", "set") or args[:2] == (
                "autopilot",
                "trigger-add",
            ):
                return {}
            raise AssertionError(args)

        with patch.object(provision, "cli", side_effect=remote) as call:
            provision.workflow("project", True)
            provision.autopilot("project", "qa", True)
            self.assertIn("0 */2 * * *", call.call_args.args)

    def test_custom_workflow_preserved(self):
        with patch.object(
            provision, "cli", return_value={"uses_default": False, "workflow": {"name": "Existing"}}
        ) as call:
            with self.assertRaises(ValueError):
                provision.workflow("project", True)
            self.assertEqual(call.call_count, 1)


class Queue(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "state.json"
        self.cfg = dict(
            workspace="ws",
            repository="github.com/org/repo",
            branch="main",
            workflow_version=setup.WORKFLOW_VERSION,
            qa=["qa"],
            dev=["dev"],
            review=["review"],
            verify=["verify"],
            project="project",
            tech_lead="lead",
        )
        self.items = [issue("todo", None)]
        self.agents = [
            dict(
                id=a,
                name=a,
                instructions=setup.scope_marker(self.cfg, a, a),
                status="idle",
                runtime_id="r",
                max_concurrent_tasks=1,
            )
            for a in ("qa", "dev", "verify", "review")
        ]
        self.active = []
        self.calls = []
        self.history = []
        for name, fn in dict(
            cli=self.cli,
            issues=lambda p: copy.deepcopy(self.items),
            check_scope=lambda c: None,
            labels=lambda: {x: x for x in provision.LABELS},
            put=self.put,
        ).items():
            mocked = patch.object(d, name, fn)
            mocked.start()
            self.addCleanup(mocked.stop)

    def put(self, key, name, value):
        next(x for x in self.items if x["id"] == key)["metadata"]["mtw_" + name] = value

    def cli(self, *args):
        self.calls.append(args)
        if args[:2] == ("agent", "list"):
            return self.agents
        if args[:2] == ("runtime", "list"):
            return [dict(id="r", status="online")]
        if args[1] == "runs":
            return self.active if "--active" in args else self.history
        if args[1] == "cancel-task":
            return
        target = next(x for x in self.items if x["id"] == args[3 if args[1] == "label" else 2])
        if args[1] == "get":
            return copy.deepcopy(target)
        if args[1] == "label":
            if args[2] == "add":
                target["labels"].append({"name": args[4]})
            else:
                target["labels"].remove({"name": args[4]})
        elif args[1] == "update":
            target["status"] = args[args.index("--status") + 1]
            if "--assignee-id" in args:
                target["assignee_id"] = args[args.index("--assignee-id") + 1]
        elif args[1] == "assign":
            target["assignee_id"] = None
        else:
            raise AssertionError(args)

    def tick(self):
        for agent in self.agents:
            agent.setdefault("name", agent["id"])
            for role in ("dev", "review", "verify", "qa"):
                if agent["id"] in self.cfg.get(role, []):
                    agent.setdefault(
                        "instructions", setup.scope_marker(self.cfg, agent["name"], role)
                    )
        d.Dispatcher(self.cfg, self.path, True).tick()

    def report(self, value):
        item = self.items[0]
        item["metadata"]["mtw_result"] = api.meta(item, "ticket") + ":" + value
        self.tick()

    def approve(self):
        item = self.items[0]
        item["metadata"]["mtw_reviewed"] = api.meta(item, "ticket") + ":42:base:head"
        self.report("approved")
        self.tick()

    def test_end_to_end(self):
        item = self.items[0]
        self.agents[1]["status"] = "working"
        self.tick()
        self.assertIsNone(item["assignee_id"])
        self.agents[1]["status"] = "idle"
        self.tick()
        self.assertEqual(item["assignee_id"], "dev")
        self.report("review")
        self.tick()
        self.assertEqual(item["assignee_id"], "review")
        self.report("reject")
        self.tick()
        self.assertEqual(item["assignee_id"], "dev")
        self.report("review")
        self.tick()
        self.approve()
        self.assertEqual(item["assignee_id"], "verify")
        self.report("reject")
        self.tick()
        self.assertEqual(d.attempts(item), 2)
        self.report("review")
        self.tick()
        self.assertEqual(item["assignee_id"], "review")
        self.approve()
        item["metadata"]["mtw_verified"] = api.meta(item, "ticket") + ":42:merged:tip:tree"
        self.report("passed")
        self.assertEqual(item["status"], "done")

    def test_manual_reassignment_does_not_repeat_failure(self):
        self.tick()
        self.report("fail")
        item = self.items[0]
        self.assertEqual(api.meta(item, "consumed"), api.meta(item, "ticket"))
        item.update(status="in_progress", assignee_id="dev")
        self.tick()
        self.assertEqual(d.attempts(item), 1)
        self.assertEqual(item["assignee_id"], "dev")
        self.assertEqual(item["status"], "in_progress")

    def test_reopened_issue_retains_manual_assignment(self):
        self.items = [issue("in_review", None)]
        item = self.items[0]
        item["metadata"]["mtw_reviewed"] = "review-ticket:42:base:head"
        self.tick()
        item["metadata"]["mtw_verified"] = api.meta(item, "ticket") + ":42:m:t:tree"
        self.report("passed")
        self.assertEqual(item["status"], "done")
        item["status"] = "in_review"
        self.tick()
        self.assertEqual(item["status"], "in_review")

    def test_legacy_ticket_is_consumed_even_without_cursor(self):
        self.items = [issue()]
        self.report("fail")
        self.items[0].update(status="in_progress", assignee_id="dev")
        self.tick()
        self.assertEqual(d.attempts(self.items[0]), 1)

    def test_consumed_ticket_resumes_pending_status_update(self):
        self.tick()
        item = self.items[0]
        original = self.cli

        def interrupted(*args):
            if args[:2] == ("issue", "update"):
                raise RuntimeError("interrupted")
            return original(*args)

        with patch.object(d, "cli", interrupted):
            self.report("fail")
        self.assertIn(item["id"], api.load(self.path)["pending"])
        self.assertEqual(api.meta(item, "consumed"), api.meta(item, "ticket"))
        self.tick()
        self.assertEqual(item["status"], "todo")
        self.assertIsNone(item["assignee_id"])
        self.assertEqual(d.attempts(item), 1)

    def test_dispatch_skips_drifted_agent(self):
        for field, value in (("branch", "next"), ("repository", "github.com/other/repo")):
            self.agents[1]["instructions"] = setup.scope_marker(
                dict(self.cfg, **{field: value}), "dev", "dev"
            )
            self.tick()
            self.assertIsNone(self.items[0]["assignee_id"])

    def test_old_team_config_refused(self):
        del self.cfg["workflow_version"]
        with self.assertRaisesRegex(ValueError, "team.json"):
            d.Dispatcher(self.cfg, self.path, True).tick()
        self.assertFalse(self.calls)

    def test_failed_claim_backoff_survives_restart(self):
        original = self.cli

        def denied(*args):
            if args[:2] == ("issue", "update"):
                raise RuntimeError("denied")
            return original(*args)

        key = self.items[0]["id"]
        with (
            patch.object(d, "cli", side_effect=denied) as calls,
            patch.object(d.time, "time", return_value=100) as now,
        ):
            self.tick()
            self.tick()
            self.assertEqual(
                sum(c.args[:2] == ("issue", "update") for c in calls.call_args_list), 1
            )
            now.return_value = 161
            self.tick()
            state = api.load(self.path)
            self.assertEqual(state["seen_runs"], {})
            self.assertEqual(state["claims"], {key: {"failures": 2, "until": 281}})
        self.tick()
        self.assertEqual(api.load(self.path)["claims"], {})
        self.assertEqual(self.items[0]["assignee_id"], "dev")

    def test_closed_issue_drops_uncertain_claim(self):
        item = self.items[0]
        disp = d.Dispatcher(self.cfg, self.path, True)
        disp.claims[item["id"]] = dict(ticket="t", agent="dev", prior=["r"], until=123, failures=1)
        disp.save()
        item["status"] = "done"
        with patch.object(d, "issues", return_value=[]):
            self.tick()
        state = api.load(self.path)
        self.assertEqual(state["claims"], {})
        self.assertEqual(state["seen_runs"], {})

    def test_lost_assignment_response_and_read_recover_after_restart(self):
        original = self.cli
        self.history = [dict(id="previous", agent_id="dev", status="failed")]

        def timeout(*args):
            if self.items[0]["assignee_id"] and args[:2] == ("issue", "get"):
                raise RuntimeError("unavailable")
            result = original(*args)
            if args[:2] == ("issue", "update"):
                raise RuntimeError("lost response")
            return result

        with patch.object(d, "cli", timeout):
            self.tick()
        item = self.items[0]
        self.assertIn(item["id"], api.load(self.path)["claims"])
        item["updated_at"] = "2099-01-01T00:00:00Z"
        self.tick()
        state = api.load(self.path)
        self.assertEqual(state["claims"], {})
        self.assertEqual(state["seen_runs"][api.meta(item, "ticket")], ["previous"])
        self.assertEqual(sum(c[:2] == ("issue", "update") for c in self.calls), 1)
        self.report("review")
        self.assertEqual(item["status"], "in_review")

    def test_no_double_booking(self):
        self.items.append(dict(issue("todo", None), id="other"))
        self.tick()
        self.assertIsNone(self.items[1]["assignee_id"])
        self.report("quota")
        self.assertEqual(self.items[1]["assignee_id"], "lead")

    def test_serial_verify(self):
        self.cfg["verify"].append("spare")
        self.agents.append(dict(id="spare", status="idle", runtime_id="r", max_concurrent_tasks=1))
        self.items = [issue("in_review", None), dict(issue("in_review", None), id="other")]
        for item in self.items:
            item["labels"].append({"name": "verify:stage-1"})
            item["metadata"]["mtw_reviewed"] = "review-ticket:42:base:head"
        self.tick()
        self.assertEqual(self.items[0]["assignee_id"], "verify")
        self.assertIsNone(self.items[1]["assignee_id"])

    def test_unsigned_result(self):
        self.tick()
        self.report("review")
        self.tick()
        self.approve()
        self.report("passed")
        self.assertEqual(self.items[0]["assignee_id"], "lead")

    def test_unsigned_approval(self):
        self.tick()
        self.report("review")
        self.tick()
        self.report("approved")
        self.assertEqual(self.items[0]["assignee_id"], "lead")

    def test_review_retry_and_quota_preserve_stage(self):
        self.tick()
        self.report("review")
        self.tick()
        item = self.items[0]
        for result in ("retry", "quota"):
            plan = d.transition(item, "review", result)
            self.assertEqual(plan["status"], "in_review")
            self.assertIn("review:pending", plan["add"])
            self.assertNotIn("verify:stage-1", plan["add"])
        self.cfg["review"].append("spare")
        self.agents.append(dict(id="spare", status="idle", runtime_id="r", max_concurrent_tasks=1))
        self.report("quota")
        self.tick()
        self.assertEqual(item["assignee_id"], "spare")
        self.assertEqual(d.role_of(item), "review")

    def test_missing_review_pool_waits(self):
        del self.cfg["review"]
        self.tick()
        self.report("review")
        self.tick()
        self.assertIsNone(self.items[0]["assignee_id"])

    def test_legacy_unreviewed_pr_enters_review(self):
        self.items = [issue("in_review", None)]
        self.items[0]["labels"].append({"name": "verify:stage-1"})
        self.tick()
        self.assertEqual(self.items[0]["assignee_id"], "review")

        self.approve()
        self.assertEqual(self.items[0]["assignee_id"], "verify")
        self.items[0]["metadata"]["mtw_verified"] = (
            api.meta(self.items[0], "ticket") + ":42:m:t:tree"
        )
        self.report("passed")
        self.assertEqual(self.items[0]["status"], "done")

    def test_legacy_ticket_already_approved(self):
        item = issue("in_review", "review")
        item["metadata"] = dict(
            mtw_ticket="100.nonce.review",
            mtw_reviewed="100.nonce.review:42:b:h",
            mtw_result="100.nonce.review:approved",
        )
        self.items = [item]
        self.tick()
        self.tick()
        self.assertEqual(item["assignee_id"], "verify")

    def test_bad_metadata_does_not_block_healthy_issue(self):
        self.items = [issue(), dict(issue("todo", None), id="other")]
        self.items[0]["metadata"]["mtw_ticket"] = 123
        self.items.append(dict(issue("in_review", None), id="bad", metadata=["broken"]))
        self.cfg["dev"].append("spare")
        self.agents.append(dict(id="spare", status="idle", runtime_id="r", max_concurrent_tasks=1))
        self.tick()
        self.assertEqual(self.items[1]["assignee_id"], "spare")
        self.assertEqual(self.items[0]["assignee_id"], "dev")
        self.assertIsNone(self.items[2]["assignee_id"])

    def test_third_failure_and_restart(self):
        self.items = [issue("todo", None, 2)]
        self.tick()
        self.report("fail")
        self.tick()
        self.assertEqual(d.attempts(self.items[0]), 3)
        self.assertEqual(self.items[0]["assignee_id"], "lead")
        self.assertIn("need-human", api.tags(self.items[0]))

    def test_failed_run_releases_without_self_report(self):
        self.items = [issue()]
        self.history = [
            dict(
                agent_id="dev",
                status="failed",
                created_at=self.items[0]["created_at"].replace("00:00:00", "00:02:00"),
                error="429",
            )
        ]
        self.tick()
        self.assertIsNone(self.items[0]["assignee_id"])
        self.assertIn("dev", api.load(self.path)["cooldown"])

    def test_preview_does_not_mutate(self):
        before = copy.deepcopy(self.items)
        d.Dispatcher(self.cfg, self.path, False).tick()
        self.assertEqual(self.items, before)
        self.assertFalse(self.path.exists())

    def test_no_reclaim(self):
        self.items = [issue(owner="lead"), dict(issue(), id="other")]
        self.items[1]["labels"].append({"name": "need-human"})
        self.tick()
        self.assertFalse(any(call[0] == "issue" for call in self.calls))

    def test_cancel_wait(self):
        self.items = [issue()]
        self.active = [
            dict(agent_id="dev", id="run", created_at=self.items[0]["created_at"], status="running")
        ]
        self.tick()
        self.assertNotIn("cancel-task", [x[1] for x in self.calls])
        self.active[0]["status"] = "queued"
        self.tick()
        self.assertIn("cancel-task", [x[1] for x in self.calls])
        self.assertEqual(self.items[0]["assignee_id"], "dev")

    def test_replay(self):
        self.items = [issue(count=1)]
        disp = d.Dispatcher(self.cfg, self.path, True)
        disp.pending[self.items[0]["id"]] = d.transition(self.items[0], "dev", "fail")
        disp.save()
        self.items[0]["labels"].append({"name": "attempt:2"})
        self.tick()
        self.assertEqual(d.attempts(self.items[0]), 2)
        self.assertNotIn("attempt:1", api.tags(self.items[0]))

    def test_cooldown_merge_and_retry_reset(self):
        item = issue()
        disp = d.Dispatcher(self.cfg, self.path, True)
        disp.catalog = {x: x for x in provision.LABELS}
        self.items = [copy.deepcopy(item)]
        disp.finish(self.items[0], "dev", "quota")
        quota_until = disp.cooldown["dev"]["quota"]
        self.items = [copy.deepcopy(item)]
        disp.finish(self.items[0], "dev", "retry")
        self.assertEqual(disp.cooldown["dev"]["quota"], quota_until)
        self.assertIn("retry", disp.cooldown["dev"])
        self.items = [copy.deepcopy(item)]
        disp.finish(self.items[0], "dev", "retry")
        self.items = [copy.deepcopy(item)]
        disp.finish(self.items[0], "dev", "retry")
        self.assertEqual(self.items[0]["assignee_id"], "lead")
        self.assertNotIn(item["id"], disp.state["retries"])

    def test_error_isolation_and_404_pending_drop(self):
        self.items = [issue("todo", None), dict(issue("todo", None), id="second")]
        self.cfg["dev"].append("dev2")
        self.agents.append(dict(id="dev2", status="idle", runtime_id="r", max_concurrent_tasks=1))
        disp = d.Dispatcher(self.cfg, self.path, True)
        disp.pending["deleted-issue"] = d.transition(issue(), "dev", "fail")
        disp.save()
        base_cli = self.cli

        def flaky(*args):
            if args[:3] == ("issue", "get", "deleted-issue"):
                raise RuntimeError("404 not found")
            if args[:3] == ("issue", "update", self.items[0]["id"]):
                raise RuntimeError("permission denied")
            return base_cli(*args)

        with patch.object(d, "cli", flaky):
            self.tick()
        self.assertNotIn("deleted-issue", api.load(self.path)["pending"])
        self.assertEqual(self.items[1]["assignee_id"], "dev2")

    def test_preview_does_not_create_lock_file(self):
        cfg_file = self.path.parent / "team.json"
        cfg_file.write_text(
            '{"project": "00000000-0000-0000-0000-000000000099", "qa": ["qa"], "dev": ["dev"], "review": ["review"], "verify": ["verify"], "tech_lead": "lead"}',
            encoding="utf-8",
        )
        with (
            patch.object(sys, "argv", ["dispatcher.py", str(cfg_file)]),
            patch.object(d.Dispatcher, "tick"),
        ):
            d.main()
        self.assertFalse(
            (self.path.parent / "dispatch-00000000-0000-0000-0000-000000000099.lock").exists()
        )


if __name__ == "__main__":
    unittest.main()
