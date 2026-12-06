import copy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts/multica-bridge/bridge.py"
spec = importlib.util.spec_from_file_location("bridge", SCRIPT)
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)
TEAM, PRIVATE, MEMBER, AGENT, SOURCE, MIRROR, COMMENT = [str(bridge.uuid.UUID(int=n)) for n in range(1, 8)]
SQUAD = str(bridge.uuid.UUID(int=8))
CONFIG = dict(version=1, team_workspace_id=TEAM, private_workspace_id=PRIVATE,
              member_id=MEMBER, agent_id=AGENT, label="hand-off", poll_seconds=1, timeout_seconds=2)
SQUAD_CONFIG = dict(CONFIG, squad_id=SQUAD)


def issue(issue_id=SOURCE, workspace=TEAM, **values):
    record = dict(id=issue_id, workspace_id=workspace, title="中文任务", description="实现并测试\nSecond line",
                  status="todo", assignee_type="member", assignee_id=MEMBER,
                  labels=[{"name": "hand-off"}], identifier="TASK-1")
    record.update(values)
    return record


class FakeCLI:
    """In-memory server with durable idempotency, invoked through the real bridge logic."""
    def __init__(self):
        self.path = "fake-native-cli"
        self.profile = {"id": MEMBER}
        self.members = [{"id": MIRROR, "user_id": MEMBER, "name": "团队成员"}]
        self.agents = [{"id": AGENT, "name": "PrivateWorker", "workspace_id": PRIVATE}]
        self.squads = [dict(id=SQUAD, name=bridge.squad_name(starter="software-development"),
                            workspace_id=PRIVATE, leader_id=AGENT)]
        self.records = {TEAM: [issue()], PRIVATE: []}
        self.comments, self.keys, self.calls = [], {}, []
        self.fail, self.after_comment, self.after_status, self.create_unrelated = None, False, False, False

    def check_version(self, workspace):
        assert workspace == TEAM

    def issues(self, workspace):
        return copy.deepcopy(self.records[workspace])

    def call(self, workspace, args, body=None, raw=False):
        self.calls.append((workspace, args, body))
        if workspace is None and args == ["workspace", "list"]:
            return [dict(id=TEAM, name="Team", slug="team"), dict(id=PRIVATE, name="Personal", slug="personal")]
        assert workspace in (TEAM, PRIVATE)
        if args[:2] == ["workspace", "get"]:
            return {"id": workspace}
        if args[:3] == ["workspace", "member", "list"]:
            return copy.deepcopy(self.members)
        if args == ["user", "profile", "get"]:
            return copy.deepcopy(self.profile)
        if args[:2] == ["agent", "list"]:
            return copy.deepcopy(self.agents)
        if args[:2] == ['agent', 'get']:
            return copy.deepcopy(next(x for x in self.agents if x['id'] == args[2]))
        if args[:2] == ["squad", "list"]:
            return copy.deepcopy(self.squads)
        if args[:2] == ["squad", "get"]:
            return copy.deepcopy(next(x for x in self.squads if x["id"] == args[2]))
        if args[:3] == ["issue", "comment", "list"]:
            return copy.deepcopy(self.comments)
        if args[:3] == ["issue", "comment", "add"]:
            key = args[args.index("--idempotency-key") + 1]
            self.keys.setdefault(key, body)
            if self.after_comment:
                self.after_comment = False
                raise bridge.BridgeError("Comment response lost")
            return {"id": COMMENT}
        if args[:2] == ["issue", "create"]:
            new = issue(MIRROR, PRIVATE, assignee_id=None, assignee_type=None,
                        title=args[args.index('--title') + 1], description=body, labels=[], identifier="PRIVATE-1")
            if '--project' in args:
                new['project_id'] = args[args.index('--project') + 1]
            self.records[PRIVATE].append(new)
            if self.fail == "create":
                self.fail = None
                raise bridge.BridgeError("Create response lost")
            return issue(MIRROR, PRIVATE) if self.create_unrelated else copy.deepcopy(new)
        record = next(x for x in self.records[workspace] if x["id"] == args[2])
        if args[1] == "get":
            return copy.deepcopy(record)
        if args[1] == "assign":
            target = args[args.index("--to-id") + 1]
            record.update(assignee_id=target, assignee_type="squad" if target == SQUAD else "agent",
                          status="in_progress")
        if args[1] == "status":
            if self.fail == "status":
                self.fail = None
                raise bridge.BridgeError("Status write failed")
            assert "--no-start" in args
            record["status"] = args[3]
            if self.after_status:
                self.after_status = False
                raise bridge.BridgeError("Status response lost")
        return copy.deepcopy(record)

    def finish(self, content="BRIDGE_RESULT: 完成；测试通过", **values):
        self.records[PRIVATE][0]["status"] = "done"
        comment = dict(id=COMMENT, author_type="agent", author_id=AGENT, content=content,
                       created_at="2026-12-04T10:00:00Z", deleted_at=None)
        comment.update(values)
        self.comments.append(comment)


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.runtime = Path(self.temp.name) / "config.local.runtime"
        self.cli = FakeCLI()

    def tearDown(self):
        self.temp.cleanup()

    def make(self):
        b = bridge.Bridge(copy.deepcopy(CONFIG), self.runtime, self.cli)
        b.preflight()
        return b

    def phase(self):
        return bridge.read_json(self.runtime / "state.json")["mappings"][SOURCE]["phase"]

    def test_full_round_trip_and_repeat(self):
        self.make().cycle()
        self.make().cycle()
        self.assertEqual(len(self.cli.records[PRIVATE]), 1)
        self.cli.finish()
        self.cli.comments.append(dict(id=SOURCE, author_type="agent", author_id=AGENT,
                                     content="Private internal discussion", created_at="2026-12-05T10:00:00Z"))
        self.make().cycle()
        self.make().cycle()
        self.assertEqual(self.cli.records[TEAM][0]["status"], "done")
        self.assertEqual(len(self.cli.keys), 1)
        self.assertNotIn("Private", next(iter(self.cli.keys.values())))
        self.assertEqual(self.phase(), "synced")
        writes = [x for x in self.cli.calls if x[1][:2] == ["issue", "assign"]]
        self.assertEqual(len(writes), 1)

    def test_dry_run_does_not_write_any_state_or_remote(self):
        self.make().cycle(dry_run=True)
        self.assertFalse(self.runtime.exists())
        self.assertEqual(self.cli.records[PRIVATE], [])

    def test_filters(self):
        self.cli.records[TEAM] = [issue(str(bridge.uuid.UUID(int=10+i)), **values) for i, values in enumerate([
            dict(assignee_id=AGENT), dict(assignee_type="agent"), dict(labels=[]),
            dict(status="cancelled"), dict(status="done"), dict(status="backlog")])]
        self.make().cycle()
        self.assertFalse(self.runtime.exists())
        self.assertEqual(self.cli.records[PRIVATE], [])

    def test_lost_creation_response_recovers_without_duplicate(self):
        self.cli.fail = "create"
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()
        self.assertFalse((self.runtime / "state.json").exists())
        self.make().cycle()
        self.assertEqual(len(self.cli.records[PRIVATE]), 1)
        self.assertEqual(self.phase(), "assigned")

    def test_windows_crlf_creation_response_and_recovery(self):
        original = self.cli.call
        def call(workspace, args, *rest, **kwargs):
            result = original(workspace, args, *rest, **kwargs)
            if args[:2] == ["issue", "create"]:
                record = self.cli.records[PRIVATE][-1]
                record["description"] = record["description"].replace("\n", "\r\n")
                return copy.deepcopy(record)
            return result
        self.cli.call = call
        self.make().cycle()
        self.assertEqual(self.phase(), "assigned")
        # An older double-CR mirror must remain discoverable after mapping loss.
        (self.runtime / "state.json").unlink()
        self.cli.records[PRIVATE][0]["description"] = self.cli.records[PRIVATE][0]["description"].replace("\r\n", "\r\r\n")
        self.make().cycle()
        self.assertEqual(len(self.cli.records[PRIVATE]), 1)
        self.assertEqual(self.phase(), "assigned")

    def test_mapping_is_saved_before_assignment(self):
        original = self.cli.call
        def call(workspace, args, *rest, **kwargs):
            if args[:2] == ["issue", "assign"]:
                self.assertEqual(self.phase(), "created")
            return original(workspace, args, *rest, **kwargs)
        self.cli.call = call
        self.make().cycle()

    def test_lost_assignment_response_not_repeated(self):
        original = self.cli.call
        lost = [False]
        def call(workspace, args, *rest, **kwargs):
            result = original(workspace, args, *rest, **kwargs)
            if args[:2] == ["issue", "assign"] and not lost[0]:
                lost[0] = True
                raise bridge.BridgeError("Assignment response lost")
            return result
        self.cli.call = call
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()
        self.assertEqual(self.phase(), "created")
        self.make().cycle()
        self.assertEqual(self.phase(), "assigned")
        self.assertEqual(sum(x[1][:2] == ["issue", "assign"] for x in self.cli.calls), 1)

    def test_source_changed_while_reading_summary_not_returned(self):
        self.make().cycle()
        self.cli.finish()
        original = self.cli.call
        def call(workspace, args, *rest, **kwargs):
            if args[:3] == ["issue", "comment", "list"]:
                self.cli.records[TEAM][0]["status"] = "cancelled"
            return original(workspace, args, *rest, **kwargs)
        self.cli.call = call
        self.make().cycle()
        self.assertFalse(self.cli.keys)
        self.assertEqual(self.cli.records[TEAM][0]["status"], "cancelled")

    def test_continuous_worker_retries_cli_failure_next_poll(self):
        attempts = []
        def cycle(instance, dry_run=False):
            attempts.append(1)
            if len(attempts) == 1:
                raise bridge.BridgeError("Temporary CLI failure")
            (self.runtime / "stop").touch()
        args = SimpleNamespace(cli_path=None, mode="run", nonce=None)
        with patch.object(bridge, "CLI", return_value=self.cli), patch.object(bridge.Bridge, "cycle", cycle), \
                patch.object(bridge.signal, "signal"):
            bridge.worker(args, Path(self.temp.name) / "config.local.json", CONFIG, self.runtime)
        self.assertEqual(len(attempts), 2)

    def test_once_worker_cli_failure_is_nonzero(self):
        args = SimpleNamespace(cli_path=None, mode="once", nonce=None)
        with patch.object(bridge, "CLI", return_value=self.cli), \
                patch.object(bridge.Bridge, "cycle", side_effect=bridge.BridgeError("CLI error")), \
                patch.object(bridge.signal, "signal"):
            with self.assertRaises(bridge.BridgeError):
                bridge.worker(args, Path(self.temp.name) / "config.local.json", CONFIG, self.runtime)

    def test_start_checks_existing_mapping_without_writes_or_worker(self):
        self.make().cycle()
        state_path = self.runtime / "state.json"
        saved_state = state_path.read_bytes()
        self.cli.records[PRIVATE][0].update(assignee_id=MEMBER, assignee_type="member")
        before = len(self.cli.calls)
        args = SimpleNamespace(cli_path=None)
        with patch.object(bridge, "CLI", return_value=self.cli), patch.object(bridge.subprocess, "Popen") as spawn:
            with self.assertRaises(bridge.BridgeError):
                bridge.start(args, Path(self.temp.name) / "config.local.json", CONFIG, self.runtime)
            spawn.assert_not_called()
        self.assertEqual(state_path.read_bytes(), saved_state)
        self.assertFalse(any(call[1][:2] in (["issue", "create"], ["issue", "assign"], ["issue", "status"])
                             or call[1][:3] == ["issue", "comment", "add"] for call in self.cli.calls[before:]))

    def test_unrelated_create_response_never_assigned(self):
        self.cli.create_unrelated = True
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()
        self.assertFalse(any(x[1][1] == "assign" for x in self.cli.calls))

    def test_duplicate_marker_refuses_assignment(self):
        self.make().cycle()
        self.cli.records[PRIVATE].append(issue(COMMENT, PRIVATE,
            description=self.cli.records[PRIVATE][0]["description"]))
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()

    def test_reassigned_mirror_not_reclaimed(self):
        self.make().cycle()
        self.cli.records[PRIVATE][0].update(assignee_id=MEMBER, assignee_type="member")
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()
        self.assertEqual(self.cli.records[PRIVATE][0]["assignee_id"], MEMBER)

    def test_explicit_correct_agent_summary_required(self):
        self.make().cycle()
        for content, kwargs in [("internal discussion", {}), ("BRIDGE_RESULT: wrong author", {"author_id": MEMBER}),
                                ("BRIDGE_RESULT: deleted", {"deleted_at": "2026-12-04"}),
                                ("BRIDGE_RESULT: PRIVATE-1", {}), ("BRIDGE_RESULT: PrivateWorker", {})]:
            self.cli.finish(content, **kwargs)
        self.make().cycle()
        self.assertFalse(self.cli.keys)
        self.assertEqual(self.phase(), "assigned")

    def test_latest_explicit_comment_chosen_by_timestamp(self):
        self.make().cycle()
        self.cli.finish("BRIDGE_RESULT: newest", created_at="2026-12-06T10:00:00Z")
        self.cli.finish("BRIDGE_RESULT: older")
        self.make().cycle()
        self.assertIn("newest", next(iter(self.cli.keys.values())))

    def test_source_changes_are_held(self):
        for values in [dict(status="cancelled"), dict(assignee_id=AGENT), dict(labels=[])]:
            with self.subTest(values=values):
                self.cli = FakeCLI()
                self.runtime = Path(self.temp.name) / bridge.uuid.uuid4().hex
                self.make().cycle()
                self.cli.finish()
                self.cli.records[TEAM][0].update(values)
                self.make().cycle()
                self.assertFalse(self.cli.keys)

    def test_comment_and_status_failures_are_idempotent(self):
        self.make().cycle()
        self.cli.finish()
        self.cli.after_comment = True
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()
        self.assertEqual(self.phase(), "result_pending")
        self.cli.finish("BRIDGE_RESULT: changed after failure", created_at="2026-12-05T10:00:00Z")
        self.cli.fail = "status"
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()
        self.assertEqual(self.phase(), "commented")
        self.make().cycle()
        self.assertEqual(len(self.cli.keys), 1)
        self.assertNotIn("changed", next(iter(self.cli.keys.values())))
        self.assertEqual(self.phase(), "synced")

    def test_status_response_lost_recovers(self):
        self.make().cycle()
        self.cli.finish()
        self.cli.after_status = True
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()
        self.assertEqual(self.phase(), "commented")
        self.make().cycle()
        self.assertEqual(self.phase(), "synced")

    def test_corrupt_or_changed_state_not_reset(self):
        self.make().cycle()
        path = self.runtime / "state.json"
        path.write_text("{broken", encoding="utf-8")
        with self.assertRaises(bridge.BridgeError):
            self.make()
        self.assertEqual(path.read_text(), "{broken")

    def test_lock_is_exclusive_and_recovers(self):
        lock = self.runtime / "process.lock"
        with bridge.Lock(lock):
            with self.assertRaises(bridge.BridgeError):
                with bridge.Lock(lock):
                    self.fail("second lock acquired")
        with bridge.Lock(lock):
            pass

    def test_member_uses_user_id_and_ambiguity_fails(self):
        rows = [{"id": MIRROR, "user_id": MEMBER, "name": "member"}]
        self.assertEqual(bridge.select_record(rows, "member", "user_id")["user_id"], MEMBER)
        for selector in [MIRROR, "missing"]:
            with self.assertRaises(bridge.BridgeError):
                bridge.select_record(rows, selector, "user_id")
        with self.assertRaises(bridge.BridgeError):
            bridge.select_record(rows * 2, "member", "user_id")

    def test_config_validation(self):
        path = Path(self.temp.name) / "config.local.json"
        for changes in [dict(member_id="bad"), dict(private_workspace_id=TEAM), dict(label=""),
                        dict(poll_seconds=True), dict(api_token="secret")]:
            bridge.atomic_json(path, dict(CONFIG, **changes))
            with self.assertRaises(bridge.BridgeError):
                bridge.config_load(path)


class SquadBridgeTests(BridgeTests):
    """Run existing recovery/privacy/ownership cases with Squad ownership as well."""
    def make(self):
        b = bridge.Bridge(copy.deepcopy(SQUAD_CONFIG), self.runtime, self.cli)
        b.preflight()
        return b

    def test_actual_squad_assignment_and_parent_completion_contract(self):
        self.make().cycle()
        mirror = self.cli.records[PRIVATE][0]
        self.assertEqual((mirror["assignee_type"], mirror["assignee_id"]), ("squad", SQUAD))
        assign = next(args for _, args, _ in self.cli.calls if args[:2] == ["issue", "assign"])
        self.assertEqual(assign[-1], SQUAD)
        self.assertNotEqual(assign[-1], AGENT)
        self.assertIn("G0 and G4", mirror["description"])
        self.assertIn("in_review", mirror["description"])
        # A member's completed run and result on a child cannot finish the parent.
        self.cli.records[PRIVATE].append(issue(COMMENT, PRIVATE, status="done", assignee_type="agent", assignee_id=MEMBER))
        self.cli.comments.append(dict(id=COMMENT, author_type="agent", author_id=MEMBER,
                                     content="BRIDGE_RESULT: member finished", created_at="2026-12-04T10:00:00Z"))
        for status in ("in_progress", "in_review", "done"):
            mirror["status"] = status
            self.make().cycle()
            self.assertFalse(self.cli.keys)
            self.assertEqual(self.cli.records[TEAM][0]["status"], "todo")
        self.cli.finish("BRIDGE_RESULT: complete with independent verification and acceptance")
        self.make().cycle()
        self.assertEqual(self.phase(), "synced")
        self.assertEqual(self.cli.records[TEAM][0]["status"], "done")
        self.assertEqual(len(self.cli.keys), 1)

    def test_leader_summary_does_not_bypass_in_review(self):
        self.make().cycle()
        self.cli.finish()
        self.cli.records[PRIVATE][0]["status"] = "in_review"
        self.make().cycle()
        self.assertFalse(self.cli.keys)
        self.assertEqual(self.phase(), "assigned")

    def test_squad_changes_stop_cycle_before_any_write(self):
        for changes in (dict(leader_id=MEMBER), dict(archived_at="2026-12-04"), dict(workspace_id=TEAM)):
            with self.subTest(changes=changes):
                self.cli = FakeCLI()
                self.runtime = Path(self.temp.name) / bridge.uuid.uuid4().hex
                b = self.make()
                b.cycle()
                self.cli.finish()
                before = (self.runtime / "state.json").read_bytes()
                self.cli.squads[0].update(changes)
                calls_before = len(self.cli.calls)
                with self.assertRaises(bridge.BridgeError):
                    b.cycle()
                self.assertEqual((self.runtime / "state.json").read_bytes(), before)
                self.assertFalse(self.cli.keys)
                self.assertTrue(all(args[:2] == ["squad", "get"] for _, args, _ in self.cli.calls[calls_before:]))

    def test_leader_change_during_return_blocks_status_write(self):
        self.make().cycle()
        self.cli.finish()
        original = self.cli.call
        def call(workspace, args, *rest, **kwargs):
            result = original(workspace, args, *rest, **kwargs)
            if args[:3] == ["issue", "comment", "add"]:
                self.cli.squads[0]["leader_id"] = MEMBER
            return result
        self.cli.call = call
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()
        self.assertEqual(self.phase(), "commented")
        self.assertEqual(self.cli.records[TEAM][0]["status"], "todo")

    def test_private_squad_name_and_id_are_not_published(self):
        self.make().cycle()
        for content in (SQUAD, self.cli.squads[0]["name"]):
            self.cli.finish("BRIDGE_RESULT: " + content)
            self.make().cycle()
            self.assertFalse(self.cli.keys)
            self.assertEqual(self.phase(), "assigned")

    def test_legacy_identity_is_unchanged_and_squad_identity_is_distinct(self):
        values = [CONFIG[key] for key in ("team_workspace_id", "private_workspace_id", "member_id", "agent_id", "label")]
        expected = bridge.hashlib.sha256(json.dumps(values).encode()).hexdigest()
        self.assertEqual(bridge.identity(CONFIG), expected)
        self.assertNotEqual(bridge.identity(CONFIG), bridge.identity(SQUAD_CONFIG))
        self.make().cycle()
        before = (self.runtime / "state.json").read_bytes()
        with self.assertRaises(bridge.BridgeError):
            bridge.Bridge(CONFIG, self.runtime, self.cli)
        self.assertEqual((self.runtime / "state.json").read_bytes(), before)


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.config = self.folder / "config.local.json"
        self.local = self.folder / "squad-bootstrap.json"
        self.example = self.folder / "squad-bootstrap.example.json"
        self.bootstrap = dict(squad={"leader": "leader"}, agents=[dict(stem="leader", name="Leader")])
        bridge.atomic_json(self.example, self.bootstrap)
        self.cli = FakeCLI()
        self.cli.agents[0]["name"] = "Leader"
        self.args = SimpleNamespace(team_workspace=TEAM, private_workspace=PRIVATE, member=None,
                                    agent=None, squad=None, starter=None, cli_path=None,
                                    label="hand-off", poll_seconds=15)
        self.patch_cli = patch.object(bridge, "CLI", return_value=self.cli)
        self.patch_dir = patch.object(bridge, "BOOTSTRAP_DIR", self.folder)
        self.patch_cli.start()
        self.patch_dir.start()
        self.addCleanup(self.patch_cli.stop)
        self.addCleanup(self.patch_dir.stop)

    def setup(self):
        bridge.setup(self.args, self.config)

    def assert_rejected_without_write(self):
        for exists in (False, True):
            with self.subTest(existing=exists):
                if not exists:
                    self.config.unlink(missing_ok=True)
                if exists:
                    bridge.atomic_json(self.config, CONFIG)
                before = self.config.read_bytes() if exists else None
                runtime = bridge.runtime_path(self.config)
                runtime_before = {str(p.relative_to(runtime)): p.read_bytes()
                                  for p in runtime.rglob("*") if p.is_file()}
                with self.assertRaises(bridge.BridgeError):
                    self.setup()
                self.assertEqual(self.config.read_bytes() if self.config.exists() else None, before)
                self.assertEqual({str(p.relative_to(runtime)): p.read_bytes()
                                  for p in runtime.rglob("*") if p.is_file()}, runtime_before)

    def test_defaults_save_fixed_ids_and_only_read_remote(self):
        self.setup()
        saved = bridge.config_load(self.config)
        self.assertEqual((saved["member_id"], saved["squad_id"], saved["agent_id"]), (MEMBER, SQUAD, AGENT))
        self.assertEqual(saved["version"], 1)
        self.assertIn((TEAM, ["user", "profile", "get"], None), self.cli.calls)
        allowed = (["user", "profile", "get"], ["workspace", "get"],
                   ["workspace", "member", "list"], ["agent", "list"], ["squad", "list"], ["squad", "get"])
        self.assertTrue(all(any(args[:len(prefix)] == prefix for prefix in allowed)
                            for _, args, _ in self.cli.calls))
        # Profile changes after setup cannot change runtime routing.
        self.cli.profile = {"id": SOURCE}
        bridge.Bridge(saved, bridge.runtime_path(self.config), self.cli).preflight()
        self.assertEqual(sum(args == ["user", "profile", "get"] for _, args, _ in self.cli.calls), 1)

    def test_interactive_selects_workspaces_and_squad_with_retry(self):
        self.args.team_workspace = self.args.private_workspace = None
        self.args.interactive = True
        with patch("builtins.input", side_effect=["bad", "0", "1", "1", "1"]):
            self.setup()
        saved = bridge.config_load(self.config)
        self.assertEqual((saved["team_workspace_id"], saved["private_workspace_id"], saved["squad_id"]),
                         (TEAM, PRIVATE, SQUAD))
        self.assertEqual(sum(ws is None for ws, _, _ in self.cli.calls), 1)

    def test_terminal_missing_workspace_enters_selection(self):
        self.args.private_workspace = None
        with patch.object(bridge.sys.stdin, "isatty", return_value=True), patch("builtins.input", side_effect=["1", "1"]):
            self.setup()
        self.assertEqual(bridge.config_load(self.config)["private_workspace_id"], PRIVATE)

    def test_given_personal_workspace_is_excluded_from_team_menu(self):
        self.args.team_workspace = None
        self.args.interactive = True
        # Put the personal workspace first: menu number 1 must still pick Team.
        original = self.cli.call
        def call(workspace, args, *rest, **kwargs):
            records = original(workspace, args, *rest, **kwargs)
            return list(reversed(records)) if args == ["workspace", "list"] else records
        self.cli.call = call
        with patch("builtins.input", side_effect=["1", "1"]):
            self.setup()
        saved = bridge.config_load(self.config)
        self.assertEqual((saved["team_workspace_id"], saved["private_workspace_id"]), (TEAM, PRIVATE))

    def test_interactive_cancel_eof_and_empty_squad_do_not_write(self):
        self.args.interactive = True
        for failure in ("q", EOFError()):
            with self.subTest(failure=repr(failure)), patch("builtins.input", side_effect=([failure] * 2)):
                self.assert_rejected_without_write()
        self.cli.squads = []
        self.assert_rejected_without_write()

    def test_missing_workspaces_without_terminal_fails_before_cli(self):
        self.args.team_workspace = None
        with patch.object(bridge.sys.stdin, "isatty", return_value=False):
            self.assert_rejected_without_write()
        self.assertFalse(self.cli.calls)

    def test_same_workspace_never_proceeds_to_remote_or_write(self):
        self.args.private_workspace = TEAM
        self.assert_rejected_without_write()
        self.assertFalse(self.cli.calls)

    def test_local_squad_config_wins_over_example(self):
        bridge.atomic_json(self.local, dict(squad={"name": "Custom Squad", "leader": "coordinator"},
                                          agents=[dict(stem="coordinator", name="Custom Leader")]))
        self.cli.agents.append(dict(id=COMMENT, name="Custom Leader", workspace_id=PRIVATE))
        self.cli.squads.append(dict(id=SOURCE, name="Custom Squad", workspace_id=PRIVATE, leader_id=COMMENT))
        self.setup()
        self.assertEqual(bridge.config_load(self.config)["agent_id"], COMMENT)
        self.assertEqual(bridge.config_load(self.config)["squad_id"], SOURCE)

    def test_missing_optional_bootstrap_fields_follow_bootstrap_defaults(self):
        bridge.atomic_json(self.local, dict(squad={}, agents=[dict(stem="leader")]))
        self.cli.agents[0]["name"] = "leader"
        self.setup()
        self.assertEqual(bridge.config_load(self.config)["agent_id"], AGENT)

    def test_member_override_skips_profile_but_defaults_squad(self):
        self.args.member = "团队成员"
        self.cli.profile = {"id": "bad"}
        self.setup()
        self.assertFalse(any(args == ["user", "profile", "get"] for _, args, _ in self.cli.calls))
        self.assertEqual(bridge.config_load(self.config)["agent_id"], AGENT)
        self.assertEqual(bridge.config_load(self.config)["squad_id"], SQUAD)

    def test_agent_override_skips_broken_bootstrap_but_defaults_member(self):
        self.local.write_text("{broken", encoding="utf-8")
        self.args.agent = "PrivateWorker"
        self.cli.agents[0]["name"] = "PrivateWorker"
        self.setup()
        self.assertEqual(bridge.config_load(self.config)["member_id"], MEMBER)
        self.assertNotIn("squad_id", bridge.config_load(self.config))
        self.assertTrue(any(args == ["user", "profile", "get"] for _, args, _ in self.cli.calls))

    def test_both_explicit_overrides_preserve_compatibility(self):
        self.args.member, self.args.agent = MEMBER, AGENT
        self.cli.profile = None
        self.local.write_text("{broken", encoding="utf-8")
        self.setup()
        self.assertEqual(bridge.config_load(self.config)["agent_id"], AGENT)
        self.assertNotIn("squad_id", bridge.config_load(self.config))

    def test_invalid_profiles_rejected_without_name_fallback(self):
        for profile in (None, [], {}, {"id": "bad"}, {"id": str(bridge.uuid.UUID(int=0))},
                        {"name": "团队成员"}, {"id": SOURCE}):
            with self.subTest(profile=profile):
                self.cli.profile = profile
                self.assert_rejected_without_write()

    def test_missing_or_duplicate_members_rejected(self):
        for members in ([], self.cli.members * 2, [dict(id=MEMBER, user_id=SOURCE, name="团队成员")]):
            with self.subTest(members=members):
                self.cli.members = members
                self.assert_rejected_without_write()

    def test_invalid_bootstrap_never_falls_back_to_example(self):
        cases = [None, [], {}, dict(squad={}, agents=[]), dict(squad={"name": []}, agents=self.bootstrap["agents"]),
                 dict(squad={}, agents=[None]), dict(squad={}, agents=[dict(stem="")]),
                 dict(squad={"name": " "}, agents=self.bootstrap["agents"])]
        for config in cases:
            with self.subTest(config=config):
                bridge.atomic_json(self.local, config)
                self.assert_rejected_without_write()
        self.local.write_text("{broken", encoding="utf-8")
        self.assert_rejected_without_write()

    def test_no_bootstrap_config_rejected(self):
        self.example.unlink()
        self.assert_rejected_without_write()

    def test_regular_development_preferred_among_multiple_starters(self):
        regular = self.cli.squads[0]
        self.cli.squads = [dict(regular, id=SOURCE, name=bridge.squad_name(starter="bug-fix")),
                           dict(regular, id=COMMENT, name=bridge.squad_name(starter="software-development-reviewed")),
                           regular]
        self.setup()
        self.assertEqual(bridge.config_load(self.config)["squad_id"], SQUAD)

    def test_only_repository_squad_is_fallback_but_multiple_require_starter(self):
        regular = self.cli.squads[0]
        self.cli.squads = [dict(regular, name=bridge.squad_name(starter="bug-fix"))]
        self.setup()
        self.assertEqual(bridge.config_load(self.config)["squad_id"], SQUAD)
        self.config.unlink()
        self.cli.squads.append(dict(regular, id=SOURCE, name=bridge.squad_name(starter="software-development-reviewed")))
        self.assert_rejected_without_write()

    def test_all_starters_and_custom_names_match_shared_bootstrap_names(self):
        original = self.cli.squads[0]
        for base in (None, "My Project"):
            for starter in bridge.STARTER_NAMES:
                with self.subTest(base=base, starter=starter):
                    self.config.unlink(missing_ok=True)
                    bridge.atomic_json(self.local, dict(self.bootstrap, squad={"name": base}))
                    self.args.starter = starter
                    self.cli.squads = [dict(original, name=bridge.squad_name(base, starter))]
                    self.setup()
                    self.assertEqual(bridge.config_load(self.config)["squad_id"], SQUAD)

    def test_explicit_squad_name_and_id_skip_broken_bootstrap(self):
        self.local.write_text("{broken", encoding="utf-8")
        self.cli.squads[0]["name"] = "Explicit Squad"
        for selector in ("Explicit Squad", SQUAD):
            with self.subTest(selector=selector):
                self.args.squad = selector
                self.setup()
                self.assertEqual(bridge.config_load(self.config)["squad_id"], SQUAD)

    def test_squad_target_and_legacy_agent_are_mutually_exclusive(self):
        self.args.agent = AGENT
        for squad, starter in ((SQUAD, None), (None, "bug-fix")):
            with self.subTest(squad=squad, starter=starter):
                self.args.squad, self.args.starter = squad, starter
                self.assert_rejected_without_write()
        self.assertFalse(self.cli.calls)

    def test_invalid_or_ambiguous_squads_rejected(self):
        valid = self.cli.squads[0]
        cases = [[], [dict(valid, name="Unrelated")], [dict(valid, name=valid["name"] + "-other")],
                 [valid, dict(valid, id=COMMENT)], [dict(valid, archived_at="2026-12-04")],
                 [dict(valid, workspace_id=TEAM)], [dict(valid, id="bad")], [None],
                 [dict(valid, leader_id=None)], [dict(valid, leader_id="bad")], [dict(valid, leader_id=MEMBER)]]
        for squads in cases:
            with self.subTest(squads=squads):
                self.cli.squads = squads
                self.assert_rejected_without_write()

    def test_squad_get_validates_identity_workspace_archive_and_leader(self):
        original = self.cli.call
        for changes in (dict(id=COMMENT), dict(workspace_id=TEAM), dict(archived_at="2026-12-04"),
                        dict(leader_id=None), dict(name="renamed")):
            with self.subTest(changes=changes):
                def call(workspace, args, *rest, **kwargs):
                    record = original(workspace, args, *rest, **kwargs)
                    return dict(record, **changes) if args[:2] == ["squad", "get"] else record
                with patch.object(self.cli, "call", side_effect=call):
                    self.assert_rejected_without_write()

    def test_invalid_or_ambiguous_default_agents_rejected(self):
        valid = self.cli.agents[0]
        cases = [[], [dict(valid, id=COMMENT)], [valid, dict(valid, name="duplicate")], [dict(valid, archived_at="2026-12-04")],
                 [dict(valid, workspace_id=TEAM)], [dict(valid, id="bad")], [None]]
        for agents in cases:
            with self.subTest(agents=agents):
                self.cli.agents = agents
                self.assert_rejected_without_write()

    def test_archived_and_cross_workspace_squad_duplicates_are_ignored(self):
        valid = self.cli.squads[0]
        self.cli.squads += [dict(valid, id=SOURCE, workspace_id=TEAM),
                            dict(valid, id=COMMENT, archived_at="2026-12-04")]
        self.setup()
        self.assertEqual(bridge.config_load(self.config)["agent_id"], AGENT)

    def test_explicit_invalid_agent_still_rejected(self):
        self.args.agent = AGENT
        for values in (dict(archived_at="2026-12-04"), dict(workspace_id=TEAM)):
            with self.subTest(values=values):
                self.cli.agents = [dict(dict(id=AGENT, name="Leader", workspace_id=PRIVATE), **values)]
                self.assert_rejected_without_write()

    def test_existing_route_cannot_be_changed_or_state_reset(self):
        bridge.atomic_json(self.config, CONFIG)
        runtime = bridge.runtime_path(self.config)
        state = runtime / "state.json"
        bridge.atomic_json(state, {"unchanged": True})
        before = self.config.read_bytes(), state.read_bytes()
        with self.assertRaises(bridge.BridgeError):
            self.setup()
        self.assertEqual((self.config.read_bytes(), state.read_bytes()), before)

    def test_current_user_failure_main_returns_nonzero(self):
        self.cli.profile = {}
        self.assertEqual(bridge.main(["setup", "--team-workspace", TEAM, "--private-workspace", PRIVATE,
                                      "--config", str(self.config)]), 1)
        self.assertFalse(self.config.exists())


class CLITests(unittest.TestCase):
    def client(self):
        return bridge.CLI(sys.executable, 1)

    def test_pagination_over_100_and_deduplication(self):
        client = self.client()
        rows = [issue(str(bridge.uuid.UUID(int=n + 100))) for n in range(105)]
        pages = [dict(issues=rows[:100], offset=0, limit=100, total=106, has_more=True),
                 dict(issues=[rows[99]] + rows[100:], offset=100, limit=100, total=106, has_more=False)]
        with patch.object(client, "call", side_effect=pages) as call:
            self.assertEqual(len(client.issues(TEAM)), 105)
            self.assertEqual(call.call_args_list[1].args[1][-1], "100")

    def test_malformed_pagination_never_treated_as_empty(self):
        for response in [[], {}, dict(issues=[], has_more=True, offset=0, limit=100, total=10),
                         dict(issues=[], has_more="false", offset=0, limit=100, total=0)]:
            client = self.client()
            with patch.object(client, "call", return_value=response):
                with self.assertRaises(bridge.BridgeError):
                    client.issues(TEAM)

    def test_cli_utf8_no_shell_timeout_and_redaction(self):
        client = self.client()
        completed = subprocess.CompletedProcess([], 0, '{"text":"中文"}'.encode("utf-8"), b"private diagnostics")
        with patch.object(bridge.subprocess, "run", return_value=completed) as run:
            self.assertEqual(client.call(TEAM, ["issue", "get", SOURCE])["text"], "中文")
            self.assertEqual(run.call_args.args[0][1:3], ["--workspace-id", TEAM])
            self.assertFalse(run.call_args.kwargs["shell"])
            self.assertNotIn("text", run.call_args.kwargs)
            self.assertEqual(run.call_args.kwargs["timeout"], 1)
        for returned in [subprocess.CompletedProcess([], 2, b"secret", b"secret"),
                         subprocess.CompletedProcess([], 0, b"secret", b"secret"),
                         subprocess.CompletedProcess([], 0, b"\xff", b"secret")]:
            with patch.object(bridge.subprocess, "run", return_value=returned):
                with self.assertRaises(bridge.BridgeError) as error:
                    client.call(TEAM, ["issue", "get", SOURCE])
                self.assertNotIn("secret", str(error.exception))
        with patch.object(bridge.subprocess, "run", side_effect=subprocess.TimeoutExpired(["secret"], 1)):
            with self.assertRaises(bridge.BridgeError) as error:
                client.call(TEAM, ["issue", "get", SOURCE])
            self.assertNotIn("secret", str(error.exception))

    def test_stdin_keeps_utf8_and_original_newlines_as_bytes(self):
        body = "中文\nsecond\r\nthird"
        with patch.object(bridge.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, b"{}", b"")) as run:
            self.client().call(TEAM, ["issue", "create"], body)
        self.assertEqual(run.call_args.kwargs["input"], body.encode("utf-8"))
        self.assertNotIn("encoding", run.call_args.kwargs)

    def test_version_minimum_is_numeric_and_excludes_floor_prereleases(self):
        client = self.client()
        for version in ('0.14.0', '0.14.1', '0.15.0', '1.0.0', 'v0.14.0+build.7',
                        'v1.0.0-rc.1+build.7', '0.14.1-rc.1'):
            with self.subTest(version=version), patch.object(client, 'call', return_value='multica ' + version):
                client.check_version(TEAM)
        for version in ('0.13.9', 'v0.13.99+build.7', '0.14.0-rc.1', '0.14.0-rc.1+build.7',
                        '0.14', '0.14.0unknown', 'untrusted-data'):
            with self.subTest(version=version), patch.object(client, 'call', return_value='multica ' + version):
                with self.assertRaises(bridge.BridgeError) as caught:
                    client.check_version(TEAM)
                self.assertIn('>=0.14.0', str(caught.exception))
                self.assertNotIn('untrusted-data', str(caught.exception))


# A real native subprocess forwards argv/UTF-8 to a fake CLI. Never contacts Multica.
LAUNCHER = r'''
using System;
using System.Diagnostics;
using System.Text;
class Fake {
 static string Q(string s) { return "\"" + s.Replace("\\", "\\\\").Replace("\"", "\\\"") + "\""; }
 static int Main(string[] args) {
  Console.InputEncoding = new UTF8Encoding(false); Console.OutputEncoding = new UTF8Encoding(false);
  var p = new ProcessStartInfo(Environment.GetEnvironmentVariable("BRIDGE_TEST_PYTHON"));
  p.Arguments = Q(Environment.GetEnvironmentVariable("BRIDGE_TEST_FAKE"));
  foreach(var a in args) p.Arguments += " " + Q(a);
  p.UseShellExecute=false; p.CreateNoWindow=true;
  p.RedirectStandardInput=true; p.RedirectStandardOutput=true; p.RedirectStandardError=true;
  p.StandardOutputEncoding=Encoding.UTF8; p.StandardErrorEncoding=Encoding.UTF8;
  using(var child = Process.Start(p)) {
   var output = child.StandardOutput.ReadToEndAsync(); var errors = child.StandardError.ReadToEndAsync();
   byte[] input=Encoding.UTF8.GetBytes(Console.In.ReadToEnd());
   child.StandardInput.BaseStream.Write(input,0,input.Length); child.StandardInput.Close();
   child.WaitForExit(); Console.Write(output.Result); Console.Error.Write(errors.Result); return child.ExitCode;
  }
 }
}
'''

FAKE_PROCESS = r'''
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
workspace = args[1] if args[0] == '--workspace-id' else None
if workspace: args = args[2:]
root = Path(os.environ['BRIDGE_TEST_DATA'])
with (root/'calls.jsonl').open('a', encoding='utf-8') as f: f.write(json.dumps([workspace,args])+'\n')
if '--version' in args: print('multica 0.14.0'); sys.exit(0)
if os.environ.get('BRIDGE_TEST_BAD'):
 print('DO_NOT_LEAK_PRIVATE_TOKEN', file=sys.stderr); print('{bad'); sys.exit(0)
team, private, member, agent = os.environ['BRIDGE_TEST_IDS'].split(',')
squad = os.environ['BRIDGE_TEST_SQUAD_ID']
squad_record = dict(id=squad, name='DevSquad', workspace_id=private, leader_id=agent)
if args[:2] == ['workspace','list']: value=[{'id':team,'name':'Team','slug':'team'}, {'id':private,'name':'Personal','slug':'personal'}]
elif args[:2] == ['workspace','get']: value={'id':workspace}
elif args[:3] == ['workspace','member','list']: value=[{'user_id':member,'name':'团队成员'}]
elif args[:3] == ['user','profile','get']: value={'id':member}
elif args[:2] == ['agent','list']: value=[{'id':agent,'name':os.environ.get('BRIDGE_TEST_AGENT_NAME','PrivateWorker'),'workspace_id':private}]
elif args[:2] == ['squad','list']: value=[squad_record]
elif args[:2] == ['squad','get']: value=squad_record
elif args[:1] == ['echo-body']: value={'body':sys.stdin.buffer.read().decode('utf-8')}
elif args[:2] == ['issue','list']:
 if os.environ.get('BRIDGE_TEST_BAD_ISSUES') == 'error': sys.exit(7)
 value={'issues':[],'offset':int(args[args.index('--offset')+1]),'limit':100,'total':0,'has_more':False}
 if os.environ.get('BRIDGE_TEST_BAD_ISSUES') == 'malformed': value={'issues':[]}
else: raise RuntimeError('unexpected command')
print(json.dumps(value, ensure_ascii=False))
'''


class ProcessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0,str(ROOT/'scripts'))
        from native_cli_fixture import build_proxy
        cls.build = tempfile.TemporaryDirectory(prefix="bridge-native-")
        cls.native = build_proxy(cls.build.name,LAUNCHER,'BRIDGE_TEST_PYTHON','BRIDGE_TEST_FAKE')
        cls.fake = Path(cls.build.name) / "fake.py"
        cls.fake.write_text(FAKE_PROCESS, encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.build.cleanup()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="bridge-process-")
        self.folder = Path(self.temp.name)
        self.config = self.folder / "config.local.json"
        self.env = dict(os.environ, BRIDGE_TEST_PYTHON=sys.executable, BRIDGE_TEST_FAKE=str(self.fake),
                        BRIDGE_TEST_DATA=str(self.folder), BRIDGE_TEST_IDS=",".join([TEAM,PRIVATE,MEMBER,AGENT]),
                        BRIDGE_TEST_SQUAD_ID=SQUAD,
                        PYTHONIOENCODING="utf-8")
        bridge.atomic_json(self.config, dict(CONFIG, cli_path=str(self.native)))

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT)] + list(args) + ["--config", str(self.config)],
                              env=self.env, cwd=str(self.folder), text=True, encoding="utf-8", capture_output=True, timeout=30)

    def entry(self, mode=None, *args, cwd=None, input_text=None, script=SCRIPT):
        command=[sys.executable,str(script)] + ([mode] if mode else []) + list(args)
        return subprocess.run(command + ["--config",str(self.config)], env=self.env,
                              cwd=str(cwd or self.folder),input=input_text,text=True,encoding="utf-8",capture_output=True,timeout=30)

    def test_interactive_python_selects_without_any_uuid_arguments(self):
        self.config.unlink()
        result = self.entry("setup", "--interactive", "--cli-path", str(self.native), input_text="1\n1\n1\n")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        saved = bridge.config_load(self.config)
        self.assertEqual((saved["team_workspace_id"], saved["private_workspace_id"], saved["member_id"], saved["squad_id"]),
                         (TEAM, PRIVATE, MEMBER, SQUAD))
        self.assertIn("Team workspace", result.stdout)
        self.assertIn("Target Squad", result.stdout)
        calls = [json.loads(x) for x in (self.folder / "calls.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertIn([None, ["workspace", "list", "--output", "json"]], calls)
        self.assertFalse(any(x[1][:2] in (["issue", "create"], ["issue", "assign"], ["issue", "status"]) for x in calls))

    def test_native_cli_preserves_mixed_newlines_and_utf8_stdin(self):
        body = "中文\nLF line\r\nCRLF line\n"
        with patch.dict(os.environ, self.env):
            returned = bridge.CLI(str(self.native), 10).call(TEAM, ["echo-body"], body)
        self.assertEqual(returned["body"], body)

    def tearDown(self):
        # Always stop a worker started by the test before removing its fixture.
        self.run_cli("stop")
        self.temp.cleanup()

    def test_setup_and_default_preview_from_unrelated_directory(self):
        self.config.unlink()
        result = self.entry("setup", "--team-workspace", TEAM, "--private-workspace", PRIVATE,
                         "--member", "团队成员", "--agent", "PrivateWorker", "--cli-path", str(self.native))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(bridge.config_load(self.config)["member_id"], MEMBER)
        result = self.entry()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse((bridge.runtime_path(self.config) / "state.json").exists())
        calls = [json.loads(x) for x in (self.folder / "calls.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertTrue(all(x[0] in (TEAM, PRIVATE) for x in calls))
        self.assertFalse(any("switch" in x[1] or "config" in x[1] for x in calls))

    def test_setup_only_two_workspaces_defaults_to_current_member_and_squad(self):
        self.config.unlink()
        self.env["BRIDGE_TEST_AGENT_NAME"] = "Leader"
        # Isolate script-relative bootstrap discovery from the operator's ignored local config.
        repository = self.folder / "repository"
        bridge_dir = repository / "scripts/multica-bridge"
        bootstrap_dir = repository / "scripts/multica-sync"
        bridge_dir.mkdir(parents=True)
        bootstrap_dir.mkdir(parents=True)
        shutil.copyfile(SCRIPT, bridge_dir / "bridge.py")
        shutil.copyfile(ROOT / "scripts/multica-sync/starter_names.py", bootstrap_dir / "starter_names.py")
        for name in ('agent_args.py', 'multica_client.py', 'local_state.py'):
            shutil.copyfile(ROOT / 'scripts/multica-sync' / name, bootstrap_dir / name)
        bridge.atomic_json(bootstrap_dir / "squad-bootstrap.example.json",
                           dict(squad={"leader": "leader"}, agents=[dict(stem="leader", name="Leader")]))
        result = self.entry("setup", "--team-workspace", TEAM, "--private-workspace", PRIVATE,
                         "--cli-path", str(self.native), script=bridge_dir / "bridge.py")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        saved = bridge.config_load(self.config)
        self.assertEqual((saved["member_id"], saved["squad_id"], saved["agent_id"]), (MEMBER, SQUAD, AGENT))
        result = self.entry()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse((bridge.runtime_path(self.config) / "state.json").exists())
        calls = [json.loads(x)[1] for x in (self.folder / "calls.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertIn(["user", "profile", "get", "--output", "json"], calls)
        self.assertIn(["squad", "get", SQUAD, "--output", "json"], calls)
        self.assertFalse(any(x[:2] in (["issue", "create"], ["issue", "assign"], ["issue", "status"])
                             or x[:3] == ["issue", "comment", "add"] for x in calls))

    def test_background_start_duplicate_status_stop(self):
        result = self.entry( "start")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("running", self.run_cli("status").stdout)
        self.assertNotEqual(self.run_cli("start").returncode, 0)
        result = self.entry( "stop")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("stopped", self.run_cli("status").stdout)
        self.assertNotIn("DO_NOT_LEAK", (bridge.runtime_path(self.config) / "bridge.log").read_text())

    def test_relative_native_cli_setup_cross_directory_and_background_override(self):
        relative_cli = Path("relative-cli.exe")
        shutil.copy2(self.native, self.folder / relative_cli)
        self.config.unlink()
        result = self.entry("setup", "--team-workspace", TEAM, "--private-workspace", PRIVATE,
                         "--member", MEMBER, "--agent", AGENT, "--cli-path", str(Path(".") / relative_cli))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        saved_cli = bridge.config_load(self.config)["cli_path"]
        self.assertTrue(Path(saved_cli).is_absolute())
        self.assertEqual(Path(saved_cli), (self.folder / relative_cli).resolve())
        # A different caller directory must still use setup's resolved CLI path.
        result = self.entry( "start", cwd=self.build.name)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("running", self.run_cli("status").stdout)
        self.assertEqual(self.run_cli("stop").returncode, 0)
        # The override is relative to the caller; the worker changes its own cwd.
        result = self.entry( "start", "--cli-path", str(Path(".") / relative_cli))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("running", self.run_cli("status").stdout)
        self.assertEqual(self.run_cli("stop").returncode, 0)

    def test_issue_only_startup_failure_leaves_no_worker_or_writes(self):
        for failure in ("error", "malformed"):
            with self.subTest(failure=failure):
                self.env["BRIDGE_TEST_BAD_ISSUES"] = failure
                result = self.entry( "start")
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("stopped", self.run_cli("status").stdout)
                runtime = bridge.runtime_path(self.config)
                self.assertFalse((runtime / "bridge.log").exists())
                self.assertFalse((runtime / "state.json").exists())
                calls = [json.loads(x)[1] for x in (self.folder / "calls.jsonl").read_text(encoding="utf-8").splitlines()]
                self.assertTrue(any(x[:2] == ["agent", "list"] for x in calls))
                self.assertTrue(any(x[:2] == ["issue", "list"] for x in calls))
                self.assertFalse(any(x[:2] in (["issue", "create"], ["issue", "assign"], ["issue", "status"])
                                     or x[:3] == ["issue", "comment", "add"] for x in calls))

    def test_invalid_response_missing_config_and_parameter_exit(self):
        self.env["BRIDGE_TEST_BAD"] = "1"
        result = self.entry( "start")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("DO_NOT_LEAK", result.stdout + result.stderr)
        self.assertIn("stopped", self.run_cli("status").stdout)
        self.config.unlink()
        self.assertNotEqual(self.entry().returncode, 0)
        self.assertNotEqual(self.entry("setup").returncode, 0)
        self.assertNotEqual(self.entry( "invalid").returncode, 0)


if __name__ == "__main__":
    unittest.main()
