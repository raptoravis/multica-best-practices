import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts/multica-bridge/bridge.py"
spec = importlib.util.spec_from_file_location("bridge", SCRIPT)
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)
TEAM, PRIVATE, MEMBER, AGENT, SOURCE, MIRROR, COMMENT = [str(bridge.uuid.UUID(int=n)) for n in range(1, 8)]
SQUAD = str(bridge.uuid.UUID(int=8))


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




class UtilityTests(unittest.TestCase):
    def test_lock_is_exclusive_and_recovers(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "process.lock"
            with bridge.Lock(path):
                self.assertTrue(bridge.is_running(Path(folder)))
                with self.assertRaises(bridge.BridgeError):
                    with bridge.Lock(path):
                        pass
            self.assertFalse(bridge.is_running(Path(folder)))

    def test_member_uses_user_id_and_ambiguity_fails(self):
        members = [{"id": MIRROR, "user_id": MEMBER, "name": "Dup"},
                   {"id": COMMENT, "user_id": AGENT, "name": "Dup"}]
        self.assertEqual(bridge.select_record(members, MEMBER, "user_id")["user_id"], MEMBER)
        with self.assertRaises(bridge.BridgeError):
            bridge.select_record(members, "Dup", "user_id")

    def test_lock_exit_closes_stream_and_clears_attribute_even_on_unlock_error(self):
        with tempfile.TemporaryDirectory() as folder:
            lock = bridge.Lock(Path(folder) / "process.lock")
            lock.__enter__()
            stream = lock.stream
            self.assertIsNotNone(stream)
            if os.name == "nt":
                import msvcrt
                patcher = patch.object(msvcrt, "locking", side_effect=OSError("unlock failed"))
            else:
                import fcntl
                patcher = patch.object(fcntl, "flock", side_effect=OSError("unlock failed"))
            with patcher, self.assertRaises(OSError):
                lock.__exit__(None, None, None)
            self.assertIsNone(lock.stream)
            self.assertTrue(stream.closed)

    def test_cli_path_skips_windows_fallback_when_localappdata_unset(self):
        with patch.object(bridge.os, "name", "nt"), \
             patch.dict(os.environ, {}, clear=True), \
             patch.object(bridge.shutil, "which", return_value=None):
            with self.assertRaisesRegex(bridge.BridgeError, "Native Multica CLI not found"):
                bridge.cli_path()

    def test_flush_and_stop_do_not_create_missing_runtime_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            config_path = Path(folder) / "bridge.local.json"
            runtime = bridge.runtime_path(config_path)
            self.assertFalse(runtime.exists())
            with self.assertRaisesRegex(bridge.BridgeError, "not running"):
                bridge.flush(runtime)
            self.assertFalse(runtime.exists())
            config_path.write_text(json.dumps(dict(
                team_workspace_id=TEAM, private_workspace_id=PRIVATE, member_id=MEMBER,
                private_intake_agent_id=AGENT, runtime_id=str(bridge.uuid.UUID(int=31)),
                routes={
                    "development": {"squad_id": SQUAD, "leader_id": AGENT},
                    "bug_fix": {"squad_id": str(bridge.uuid.UUID(int=9)), "leader_id": AGENT},
                },
                label="hand-off",
            )), encoding="utf-8")
            out = io.StringIO()
            with patch("sys.stdout", out):
                rc = bridge.main(["stop", "--config", str(config_path)])
            self.assertEqual(rc, 0)
            self.assertEqual(out.getvalue().strip(), "stopped")
            self.assertFalse(runtime.exists())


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

    def test_only_read_specific_not_found_is_classified_without_raw_output(self):
        client = self.client()
        for args, code, text, expected in [
                (['issue', 'get', SOURCE], 4, b'Error: issue not found secret', bridge.IssueUnavailable),
                (['issue', 'get', SOURCE], 4, b'Forbidden: issue not found secret', bridge.BridgeError),
                (['issue', 'get', SOURCE], 4, b'Unknown failure secret', bridge.BridgeError),
                (['issue', 'get', SOURCE], 5, b'issue not found secret', bridge.BridgeError),
                (['issue', 'update', SOURCE], 4, b'issue not found secret', bridge.BridgeError),
                (['issue', 'list'], 4, b'issue not found secret', bridge.BridgeError)]:
            with self.subTest(args=args, code=code, text=text), patch.object(
                    bridge.subprocess, 'run', return_value=subprocess.CompletedProcess([], code, b'', text)):
                with self.assertRaises(expected) as caught:
                    client.call(TEAM, args)
                self.assertIs(type(caught.exception), expected)
                self.assertNotIn('secret', str(caught.exception))
                if expected is bridge.IssueUnavailable:
                    self.assertEqual((caught.exception.workspace, caught.exception.issue_id), (TEAM, SOURCE))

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


if __name__ == "__main__":
    unittest.main()
