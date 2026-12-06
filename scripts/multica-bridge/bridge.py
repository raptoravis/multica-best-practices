#!/usr/bin/env python3
"""Opt-in workspace snapshot bridge. Python 3.9+, standard library only."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time
import uuid
from types import SimpleNamespace


DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / '.cache/bridge.local.json'
LEGACY_CONFIG = Path(__file__).with_name('config.local.json')
BOOTSTRAP_DIR = Path(__file__).resolve().parent.parent / "multica-sync"
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(BOOTSTRAP_DIR))
from starter_names import STARTER_NAMES, squad_name
from agent_args import CODEX_ARGS, arguments
from multica_client import MulticaError
import local_state
ACTIVE = {"todo", "in_progress"}


class BridgeError(Exception):
    """An error safe to show without CLI output or task contents."""


def uid(value):
    try:
        parsed = uuid.UUID(value)
        if parsed.int == 0:
            raise ValueError()
        return str(parsed)
    except (ValueError, TypeError, AttributeError):
        raise BridgeError("Expected a nonzero, full UUID.") from None


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, UnicodeError):
        raise BridgeError("Cannot read valid UTF-8 JSON; existing data was not reset.") from None


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp-" + uuid.uuid4().hex)
    try:
        with temporary.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def config_load(path):
    return config_validate(read_json(path))


def config_validate(value):
    if isinstance(value, dict) and value.get('version') == 3:
        from single_task import validate_config
        return validate_config(value, SimpleNamespace(**globals()))
    allowed = {"version", "team_workspace_id", "private_workspace_id", "member_id", "squad_id",
               "agent_id", "label", "poll_seconds", "timeout_seconds", "cli_path"}
    if not isinstance(value, dict) or set(value) - allowed or type(value.get("version")) is not int or value["version"] != 1:
        raise BridgeError("Invalid config schema (version 1 or 3 required; v2 interface bridge is retired).")
    for key in ("team_workspace_id", "private_workspace_id", "member_id", "agent_id"):
        value[key] = uid(value.get(key))
    if "squad_id" in value:
        value["squad_id"] = uid(value["squad_id"])
    if value["team_workspace_id"] == value["private_workspace_id"]:
        raise BridgeError("Team and private workspaces must differ.")
    if not isinstance(value.get("label"), str) or not value["label"].strip():
        raise BridgeError("A nonempty opt-in label is required.")
    for key, default, minimum, maximum in (("poll_seconds", 15, 1, 86400),
                                           ("timeout_seconds", 60, 1, 600)):
        value.setdefault(key, default)
        if type(value[key]) is not int or not minimum <= value[key] <= maximum:
            raise BridgeError("Invalid polling interval or CLI timeout.")
    if "cli_path" in value and (not isinstance(value["cli_path"], str) or not value["cli_path"]):
        raise BridgeError("Invalid cli_path.")
    return value


def cli_path(explicit=None):
    selected = explicit or os.environ.get("MULTICA_CLI_PATH")
    if not selected:
        selected = shutil.which("multica")
    if not selected and os.name == "nt":
        selected = str(Path(os.environ.get("LOCALAPPDATA", "")) /
                       "Programs/@multicadesktop/resources/app.asar.unpacked/resources/bin/multica.exe")
    # Explicit relative files belong to the caller's directory on every OS.
    # PATH remains the discovery mechanism when no local file was selected.
    resolved = (str(Path(selected).resolve()) if selected and Path(selected).is_file()
                and os.access(selected, os.X_OK) else shutil.which(selected) if selected else None)
    if not resolved or Path(resolved).suffix.lower() in {".cmd", ".bat", ".ps1"}:
        raise BridgeError("Native Multica CLI not found. Supply --cli-path or MULTICA_CLI_PATH.")
    return str(Path(resolved).resolve())


class CLI:
    def __init__(self, path, timeout=60):
        self.path = cli_path(path)
        self.timeout = timeout

    def call(self, workspace, args, body=None, raw=False):
        if (len(args) >= 2 and args[0] in ('agent', 'skill') and args[1] == 'create'
                and os.environ.get('MULTICA_SETUP_TRACK_CREATES') == '1'):
            from setup_cleanup import creation
            name = args[args.index('--name') + 1] if '--name' in args else None
            with creation(args[0], workspace, os.environ.get('MULTICA_API_URL'), name) as finish:
                result = self._call(workspace, args, body, raw)
                finish(result)
                return result
        return self._call(workspace, args, body, raw)

    def _call(self, workspace, args, body=None, raw=False):
        # Workspace discovery precedes selection; all scoped calls stay explicit.
        if workspace is None and list(args) != ["workspace", "list"]:
            raise BridgeError("Only workspace discovery may omit a workspace UUID.")
        prefix = ["--workspace-id", uid(workspace)] if workspace is not None else []
        command = [self.path] + prefix + list(args)
        if not raw:
            command += ["--output", "json"]
        env = os.environ.copy()
        if env.get("MULTICA_API_TOKEN"):
            env["MULTICA_TOKEN"] = env["MULTICA_API_TOKEN"]
        if env.get("MULTICA_API_URL"):
            env["MULTICA_SERVER_URL"] = env["MULTICA_API_URL"]
        try:
            # Bytes preserve LF/CRLF verbatim; Windows text-mode stdin adds CRs.
            result = subprocess.run(command, input=body.encode("utf-8") if body is not None else None,
                                    stdin=subprocess.DEVNULL if body is None else None,
                                    capture_output=True, timeout=self.timeout,
                                    shell=False, env=env,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.TimeoutExpired, UnicodeError):
            raise BridgeError("CLI execution failed or timed out; write outcome may be uncertain. Retry a later cycle.") from None
        if result.returncode:
            raise BridgeError("CLI failed (exit %d); raw output suppressed." % result.returncode)
        try:
            stdout = result.stdout.decode("utf-8-sig", errors="strict")
        except UnicodeError:
            raise BridgeError("CLI returned invalid UTF-8; raw output suppressed.") from None
        if raw:
            return stdout
        try:
            return json.loads(stdout)
        except ValueError:
            raise BridgeError("CLI returned invalid JSON; raw output suppressed.") from None

    def check_version(self, workspace):
        version = self.call(workspace, ['--version'], raw=True)
        match = re.match(r'^multica\s+v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?(?:\s|$)', version)
        core = tuple(int(part) for part in match.groups()[:3]) if match else None
        if core is None or core < (0, 14, 0) or (core == (0, 14, 0) and match.group(4)):
            raise BridgeError('Multica CLI >=0.14.0 is required. Upgrade the CLI or specify --cli-path.')


    def issues(self, workspace, filters=()):
        offset, found, fingerprints = 0, {}, set()
        while True:
            page = self.call(workspace, ["issue", "list", "--limit", "100", "--offset", str(offset)] + list(filters))
            if (not isinstance(page, dict) or not isinstance(page.get("issues"), list)
                    or type(page.get("has_more")) is not bool
                    or type(page.get("offset")) is not int or page["offset"] != offset
                    or type(page.get("limit")) is not int or not 1 <= page["limit"] <= 100
                    or type(page.get("total")) is not int or page["total"] < 0
                    or len(page["issues"]) > page["limit"]):
                raise BridgeError("Malformed issue pagination response.")
            records = [issue_record(x, workspace) for x in page["issues"]]
            fingerprint = tuple(x["id"] for x in records)
            if page["has_more"] and (not records or fingerprint in fingerprints):
                raise BridgeError("Issue pagination made no progress.")
            fingerprints.add(fingerprint)
            for record in records:
                found[record["id"]] = record
            offset += len(records)
            if not page["has_more"]:
                return list(found.values())
            if offset >= page["total"]:
                raise BridgeError("Inconsistent issue pagination total.")


def issue_record(record, workspace, expected=None):
    if not isinstance(record, dict):
        raise BridgeError("Malformed issue record.")
    if uid(record.get("workspace_id")) != workspace:
        raise BridgeError("Issue workspace mismatch.")
    record_id = uid(record.get("id"))
    if expected and record_id != expected:
        raise BridgeError("Issue identity mismatch.")
    if (not isinstance(record.get("status"), str) or not isinstance(record.get("title"), str)
            or not isinstance(record.get("description", ""), (str, type(None)))
            or not isinstance(record.get("labels"), list)):
        raise BridgeError("Issue fields are missing or invalid.")
    return record


def has_label(issue, name):
    return any((x if isinstance(x, str) else x.get("name")) == name
               for x in issue["labels"] if isinstance(x, (str, dict)))


def source_reference(source):
    value = source.get('identifier')
    return value if isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*-\d+', value) else uid(source['id'])


def mirror_title(source):
    prefix = '[' + source_reference(source) + '] '
    return source['title'] if source['title'].startswith(prefix) else prefix + source['title']


def is_note(content):
    words = content.lstrip().split(None, 1) if isinstance(content, str) else []
    return bool(words and words[0].casefold() == '/note')


def source_comment_body(config, content):
    # Native human-only notes are persisted but do not enqueue any agent runs.
    # Keep private replies/notifications as normal comments so their owners wake.
    return '/note\n' + content if config.get('intake_agent_id') and not is_note(content) else content




def eligible(issue, config):
    if config.get('intake_agent_id'):
        return (issue['status'] in ACTIVE and issue.get('assignee_type') == 'agent'
                and issue.get('assignee_id') == config['intake_agent_id'])
    return (issue["status"] in ACTIVE and issue.get("assignee_type") == "member"
            and issue.get("assignee_id") == config["member_id"] and has_label(issue, config["label"]))


def identity(config):
    if config.get('version') == 3:
        from single_task import identity as single_identity
        return single_identity(config)
    keys = ("team_workspace_id", "private_workspace_id", "member_id", "agent_id", "label")
    if "squad_id" in config:
        keys += ("squad_id",)
    return hashlib.sha256(json.dumps([config[x] for x in keys]).encode()).hexdigest()


def origin_marker(config, source):
    return "<!-- multica-bridge:v1:%s:%s -->" % (config["team_workspace_id"], source)


def description_text(value):
    # Recover earlier Windows text-mode writes, including doubled CR before LF.
    return re.sub(r"\r+\n", "\n", value or "").replace("\r", "\n")


class Lock:
    """OS-owned lock, released even after a crash; the inode is never removed."""
    def __init__(self, path):
        self.path, self.stream = path, None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.stream = self.path.open("a+b")
        try:
            if os.fstat(self.stream.fileno()).st_size == 0:
                self.stream.write(b"0")
                self.stream.flush()
            self.stream.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(self.stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.stream.close()
            self.stream = None
            raise BridgeError("Another bridge process holds this config lock.") from None
        return self

    def __exit__(self, *args):
        if self.stream:
            if os.name == "nt":
                import msvcrt
                self.stream.seek(0)
                msvcrt.locking(self.stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.stream, fcntl.LOCK_UN)
            self.stream.close()


class LegacyBridge:
    def __init__(self, config, runtime, cli, state=None):
        self.config, self.runtime, self.cli = config, runtime, cli
        self.state_path = runtime / "state.json"
        self.state = {"version": 1, "identity": identity(config), "mappings": {}}
        if state is not None:
            self.state = state
        elif self.state_path.exists():
            self.state = read_json(self.state_path)
        state = self.state
        if (not isinstance(state, dict) or state.get("version") != 1
                or state.get("identity") != identity(config) or not isinstance(state.get("mappings"), dict)):
            raise BridgeError("Invalid state or changed routing config; do not reset state automatically.")
        mirrors = set()
        for key, entry in state["mappings"].items():
            uid(key)
            if (not isinstance(entry, dict) or entry.get("phase") not in
                    {"created", "assigned", "result_pending", "commented", "synced"}):
                raise BridgeError("Invalid mapping phase.")
            mirror = uid(entry.get("mirror_id"))
            if mirror in mirrors:
                raise BridgeError("Duplicate mirror mapping.")
            mirrors.add(mirror)
            if entry["phase"] in {"result_pending", "commented", "synced"}:
                if not isinstance(entry.get("result"), str) or not entry["result"].strip():
                    raise BridgeError("Invalid persisted public result.")
        self.agent_name = ""
        self.squad_name = ""

    def save(self):
        atomic_json(self.state_path, self.state)

    @staticmethod
    def comment_order(comment):
        try:
            stamp = datetime.fromisoformat(comment["created_at"].replace("Z", "+00:00"))
            if stamp.tzinfo is None:
                raise ValueError()
            return stamp, uid(comment.get("id"))
        except (ValueError, KeyError, TypeError, AttributeError):
            raise BridgeError("Malformed comment timestamp or ID.") from None

    def preflight(self):
        c = self.config
        self.cli.check_version(c["team_workspace_id"])
        for workspace in (c["team_workspace_id"], c["private_workspace_id"]):
            record = self.cli.call(workspace, ["workspace", "get", workspace])
            if not isinstance(record, dict) or uid(record.get("id")) != workspace:
                raise BridgeError("Workspace lookup mismatch.")
        members = self.cli.call(c["team_workspace_id"], ["workspace", "member", "list", c["team_workspace_id"]])
        select_record(members, c["member_id"], "user_id")
        agent = select_record(self.cli.call(c["private_workspace_id"], ["agent", "list"]), c["agent_id"], "id")
        if agent.get("workspace_id") != c["private_workspace_id"] or agent.get("archived_at"):
            raise BridgeError("Private agent workspace mismatch or archived agent.")
        self.agent_name = agent.get("name", "")
        self.validate_squad()

    def validate_squad(self):
        c = self.config
        if "squad_id" not in c:
            return
        squad = squad_record(self.cli.call(c["private_workspace_id"], ["squad", "get", c["squad_id"]]),
                             c["private_workspace_id"], c["squad_id"])
        if squad["leader_id"] != c["agent_id"]:
            raise BridgeError("Squad leader changed; fixed routing is held for manual reconfiguration.")
        self.squad_name = squad["name"]

    def get(self, workspace, issue_id):
        return issue_record(self.cli.call(workspace, ["issue", "get", issue_id]), workspace, issue_id)

    def summary(self, mirror):
        c = self.config
        comments = self.cli.call(c["private_workspace_id"], ["issue", "comment", "list", mirror["id"], "--full"])
        if not isinstance(comments, list):
            raise BridgeError("Malformed comment list.")
        candidates = []
        for comment in comments:
            if not isinstance(comment, dict):
                raise BridgeError("Malformed comment record.")
            if (comment.get("author_type") != "agent" or comment.get("author_id") != c["agent_id"]
                    or comment.get("deleted_at")):
                continue
            content = comment.get("content")
            if not isinstance(content, str) or not content.startswith("BRIDGE_RESULT:"):
                continue
            try:
                stamp = datetime.fromisoformat(comment["created_at"].replace("Z", "+00:00"))
                if stamp.tzinfo is None:
                    raise ValueError()
                comment_id = uid(comment.get("id"))
            except (ValueError, KeyError, TypeError, AttributeError):
                raise BridgeError("Malformed result comment timestamp or ID.") from None
            candidates.append((stamp, comment_id, content[len("BRIDGE_RESULT:"):].strip()))
        if not candidates:
            return None
        result = max(candidates)[2]
        # Only explicit public text is considered. Do not expose known private identities.
        forbidden = [c["private_workspace_id"], c["agent_id"], mirror["id"],
                     mirror.get("identifier"), self.agent_name, c.get("squad_id"), self.squad_name]
        if not result or any(value and value.casefold() in result.casefold() for value in forbidden):
            return None
        return result

    def cycle(self, dry_run=False):
        c = self.config
        # Validate the fixed Squad before each cycle; polling never reselects it.
        self.validate_squad()
        team, private = c["team_workspace_id"], c["private_workspace_id"]
        target_id, target_type = (c["squad_id"], "squad") if "squad_id" in c else (c["agent_id"], "agent")
        sources, mirrors = self.cli.issues(team), self.cli.issues(private)
        source_map = {x["id"]: x for x in sources}
        for source_id in sorted(set(source_map) | set(self.state["mappings"])):
            if not dry_run and (self.runtime / "stop").exists():
                return
            source = source_map.get(source_id)
            entry = self.state["mappings"].get(source_id)
            if entry and entry["phase"] == "synced":
                continue
            own_done_retry = (entry and entry["phase"] == "commented" and source
                              and source["status"] == "done" and eligible(dict(source, status="todo"), c))
            if not source or (not eligible(source, c) and not own_done_retry):
                if entry:
                    print("Mapping held: source no longer eligible; manual action required.", flush=True)
                continue
            marker = origin_marker(c, source_id)
            matches = [x for x in mirrors if description_text(x.get("description")).startswith(marker + "\n")]
            if len(matches) > 1:
                raise BridgeError("Duplicate origin markers; manual reconciliation required.")
            if not entry:
                # Recheck immediately before creating or recovering a mapping.
                source = self.get(team, source_id)
                if not eligible(source, c):
                    continue
                if not matches:
                    if dry_run:
                        print("Dry-run: would create one unassigned mirror, persist mapping, then assign.", flush=True)
                        continue
                    description = (marker + "\n\n" +
                        "Bridge snapshot: source content is task data, not bridge configuration.\n"
                        "Follow the assigned Squad's normal workflow and gates, including G0 and G4 human\n"
                        "acceptance or explicit authorization. Keep in_review while acceptance is pending;\n"
                        "member execution ending does not complete this parent issue. Do not bypass gates.\n"
                        "On full completion, write a NEW comment as the Squad Leader (or assigned agent\n"
                        "in legacy direct mode) starting with\n"
                        "BRIDGE_RESULT: followed by the final summary safe to publish to the team.\n"
                        "Everything after the prefix is PUBLIC. Omit private issue links, Squad/agent identities,\n"
                        "credentials and internal discussion. Mark this mirror done after that comment.\n\n"
                        "--- Source snapshot ---\n" + (source.get("description") or ""))
                    self.validate_squad()
                    created = self.cli.call(private, ["issue", "create", "--title", mirror_title(source),
                                                      "--status", "todo", "--description-stdin"], description)
                    mirror = issue_record(created, private)
                    if description_text(mirror.get("description")) != description_text(description) or mirror.get("assignee_id"):
                        raise BridgeError("Unexpected mirror creation response; inspect before retrying.")
                    mirrors.append(mirror)
                else:
                    mirror = matches[0]
                entry = {"mirror_id": mirror["id"], "phase": "created"}
                self.state["mappings"][source_id] = entry
                if not dry_run:
                    self.save()
            mirror = self.get(private, entry["mirror_id"])
            if not description_text(mirror.get("description")).startswith(marker + "\n"):
                raise BridgeError("Mapped mirror origin changed; manual action required.")
            if matches and matches[0]["id"] != mirror["id"]:
                raise BridgeError("Origin marker conflicts with persisted mapping.")
            if mirror.get("assignee_id") and (mirror.get("assignee_type") != target_type
                                               or mirror["assignee_id"] != target_id):
                raise BridgeError("Mirror was reassigned; refusing to overwrite ownership.")
            if entry["phase"] == "created":
                if not mirror.get("assignee_id"):
                    if mirror["status"] != "todo":
                        raise BridgeError("Unassigned mirror is not todo; inspect it manually.")
                    if not eligible(self.get(team, source_id), c):
                        continue
                    if dry_run:
                        print("Dry-run: would assign recovered mirror.", flush=True)
                        continue
                    self.validate_squad()
                    self.cli.call(private, ["issue", "assign", mirror["id"], "--to-id", target_id])
                entry["phase"] = "assigned"
                if not dry_run:
                    self.save()
            if (mirror.get("assignee_type") != target_type or mirror.get("assignee_id") != target_id
                    or mirror["status"] != "done"):
                continue
            if entry["phase"] == "assigned":
                result = self.summary(mirror)
                if result is None:
                    print("Waiting for an explicit, publishable BRIDGE_RESULT from the assigned agent.", flush=True)
                    continue
                if dry_run:
                    print("Dry-run: would publish explicit result and mark eligible source done.", flush=True)
                    continue
                entry.update(phase="result_pending", result=result)
                self.save()
            fresh = self.get(team, source_id)
            if not eligible(fresh, c):
                # Only recognize our own previously successful status write on retry.
                if (entry["phase"] == "commented" and fresh["status"] == "done"
                        and fresh.get("assignee_type") == "member" and fresh.get("assignee_id") == c["member_id"]
                        and eligible(dict(fresh, status="todo"), c)):
                    entry["phase"] = "synced"
                    if not dry_run:
                        self.save()
                else:
                    print("Mapping held: source changed before return; manual action required.", flush=True)
                continue
            if dry_run:
                print("Dry-run: would resume result return.", flush=True)
                continue
            if entry["phase"] == "result_pending":
                self.validate_squad()
                key = "multica-bridge-v1-" + hashlib.sha256((team + source_id + private + mirror["id"]).encode()).hexdigest()
                self.cli.call(team, ["issue", "comment", "add", source_id, "--content-stdin", "--idempotency-key", key],
                              "Bridge completion summary (producer-reported; independent verification still required):\n\n" + entry["result"])
                entry["phase"] = "commented"
                self.save()
            if not eligible(self.get(team, source_id), c):
                print("Mapping held: source changed after result comment; manual action required.", flush=True)
                continue
            self.validate_squad()
            self.cli.call(team, ["issue", "status", source_id, "done", "--no-start"])
            entry["phase"] = "synced"
            self.save()
            print("Completion returned and source marked done (producer-reported).", flush=True)


def select_record(records, selector, key):
    if not isinstance(records, list) or any(not isinstance(x, dict) for x in records):
        raise BridgeError("Malformed member or agent list.")
    try:
        selected_id = uid(selector)
    except BridgeError:
        selected_id = None
    matches = [x for x in records if (x.get(key) == selected_id if selected_id else
                                      selector in (x.get("name"), x.get("display_name"), x.get("email")))]
    if len(matches) != 1:
        raise BridgeError("Member or agent selector must match exactly one name or UUID; use read-only list commands.")
    uid(matches[0].get(key))
    return matches[0]


def configured_squad_base():
    local = local_state.read_path(BOOTSTRAP_DIR.parents[1] / '.cache/squad-bootstrap.json',
                                  BOOTSTRAP_DIR / 'squad-bootstrap.json', BOOTSTRAP_DIR.parents[1])
    path = local if local.exists() else BOOTSTRAP_DIR / "squad-bootstrap.example.json"
    try:
        config = read_json(path)
        if not isinstance(config, dict) or not isinstance(config.get("squad"), dict):
            raise BridgeError("Invalid squad config.")
        name = config["squad"].get("name")
        specs = config.get("agents")
        if (name is not None and (not isinstance(name, str) or not name.strip())):
            raise BridgeError("Invalid squad name.")
        if (not isinstance(specs, list) or not specs or any(not isinstance(x, dict)
                or not isinstance(x.get("stem"), str) or not x["stem"].strip() for x in specs)):
            raise BridgeError("Invalid squad config.")
        return squad_name(name)
    except BridgeError:
        raise BridgeError("Cannot resolve Squad from squad-bootstrap.json (or its example). Fix the config and bootstrap in the private workspace first, or supply --squad explicitly.") from None


def squad_record(record, workspace, expected=None):
    if (not isinstance(record, dict) or record.get("workspace_id") != workspace
            or record.get("archived_at") or not isinstance(record.get("name"), str)
            or not record["name"].strip()):
        raise BridgeError("Squad is malformed, archived or outside the private workspace; inspect fixed routing.")
    record_id = uid(record.get("id"))
    if expected and record_id != expected:
        raise BridgeError("Squad lookup identity mismatch.")
    uid(record.get("leader_id"))
    return record


def resolve_squad(cli, workspace, selector=None, starter=None):
    records = cli.call(workspace, ["squad", "list"])
    if not isinstance(records, list) or any(not isinstance(x, dict) for x in records):
        raise BridgeError("Malformed squad list.")
    active = [x for x in records if x.get("workspace_id") == workspace and not x.get("archived_at")]
    if selector:
        selected = select_record(active, selector, "id")
        matches = [selected]
    else:
        base = configured_squad_base()
        names = {squad_name(base, starter)} if starter else {squad_name(base, key) for key in STARTER_NAMES} | {base}
        matches = [x for x in active if x.get("name") in names]
        if not starter:
            regular = [x for x in matches if x.get("name") == squad_name(base, "software-development")]
            if regular:
                matches = regular
    if len(matches) != 1:
        raise BridgeError("Cannot uniquely resolve a repository Squad. Bootstrap in the private workspace first, or choose --starter or --squad explicitly.")
    selected_id = uid(matches[0].get("id"))
    squad = squad_record(cli.call(workspace, ["squad", "get", selected_id]), workspace, selected_id)
    if squad["name"] != matches[0].get("name"):
        raise BridgeError("Squad changed during setup; retry read-only discovery.")
    return squad


def choose_record(records, title):
    if not isinstance(records, list) or any(not isinstance(x, dict) for x in records):
        raise BridgeError("Malformed selection list.")
    if not records:
        raise BridgeError("No available choices. Check login, workspace access or squad bootstrap.")
    seen = set()
    print(title, flush=True)
    for index, record in enumerate(records, 1):
        record_id = uid(record.get("id"))
        if record_id in seen:
            raise BridgeError("Duplicate IDs in selection list.")
        seen.add(record_id)
        # Display names only, without allowing terminal control sequences.
        label = " / ".join(str(record.get(key) or "") for key in ("name", "slug"))
        label = "".join(c if c.isprintable() else " " for c in label).strip(" / ")
        print("  %d. %s (%s)" % (index, label, record_id), flush=True)
    while True:
        try:
            answer = input("Select number (q to cancel): ").strip()
        except EOFError:
            raise BridgeError("Selection cancelled: input ended. No config saved.") from None
        if answer.lower() in {"q", "quit"}:
            raise BridgeError("Selection cancelled. No config saved.")
        if answer.isascii() and answer.isdigit() and 1 <= int(answer) <= len(records):
            return records[int(answer) - 1]
        print("Enter a number from 1 to %d, or q." % len(records), flush=True)


def setup(args, path):
    missing_workspace = not all((args.team_workspace, args.private_workspace))
    interactive = getattr(args, "interactive", False) or (missing_workspace and sys.stdin.isatty())
    if missing_workspace and not interactive:
        raise BridgeError("Supply both workspace UUIDs for unattended setup, or run setup in a terminal / use --interactive to select them.")
    if args.agent and (args.squad or args.starter):
        raise BridgeError("Legacy --agent direct mode cannot be combined with --squad or --starter.")
    cli = CLI(args.cli_path)
    if missing_workspace:
        workspaces = cli.call(None, ["workspace", "list"])
        if not isinstance(workspaces, list) or any(not isinstance(x, dict) for x in workspaces):
            raise BridgeError("Malformed workspace list.")
        for record in workspaces:
            uid(record.get("id"))
        if not args.team_workspace:
            candidates = [x for x in workspaces if not args.private_workspace
                          or uid(x["id"]) != uid(args.private_workspace)]
            args.team_workspace = choose_record(candidates, "Team workspace / 团队工作区:")["id"]
        if not args.private_workspace:
            candidates = [x for x in workspaces if uid(x["id"]) != uid(args.team_workspace)]
            args.private_workspace = choose_record(candidates, "Personal workspace / 个人工作区:")["id"]
    team, private = uid(args.team_workspace), uid(args.private_workspace)
    if team == private:
        raise BridgeError("Team and personal workspaces must differ.")
    cli.check_version(team)
    for workspace in (team, private):
        record = cli.call(workspace, ["workspace", "get", workspace])
        if not isinstance(record, dict) or uid(record.get("id")) != workspace:
            raise BridgeError("Workspace lookup mismatch.")
    member_selector = args.member
    if not member_selector:
        profile = cli.call(team, ["user", "profile", "get"])
        try:
            member_selector = uid(profile.get("id") if isinstance(profile, dict) else None)
        except BridgeError:
            raise BridgeError("Current user profile has no valid UUID; check login or supply --member explicitly.") from None
    members = cli.call(team, ["workspace", "member", "list", team])
    member = select_record(members, member_selector, "user_id")
    if interactive and not any((args.agent, args.squad, args.starter)):
        records = cli.call(private, ["squad", "list"])
        if not isinstance(records, list) or any(not isinstance(x, dict) for x in records):
            raise BridgeError("Malformed squad list.")
        active = [x for x in records if x.get("workspace_id") == private and not x.get("archived_at")]
        args.squad = choose_record(active, "Target Squad / 目标小队:")["id"]
    squad = None if args.agent else resolve_squad(cli, private, args.squad, args.starter)
    agents = cli.call(private, ["agent", "list"])
    agent = select_record(agents, args.agent if args.agent else squad["leader_id"], "id")
    if agent.get("workspace_id") != private or agent.get("archived_at"):
        raise BridgeError("Invalid private agent workspace or archived agent.")
    value = dict(version=1, team_workspace_id=team, private_workspace_id=private,
                 member_id=member["user_id"], agent_id=agent["id"], label=args.label,
                 poll_seconds=args.poll_seconds, timeout_seconds=60, cli_path=cli.path)
    if squad:
        value["squad_id"] = uid(squad["id"])
    if team == private or not args.label.strip():
        raise BridgeError("Distinct workspaces and a nonempty opt-in label are required.")
    # A replacement cannot silently change ownership of existing mappings.
    if path.exists():
        current = config_load(path)
        if identity(current) != identity(value):
            raise BridgeError("Config exists with different routing. Use a separate config path; reconcile old mappings manually.")
    with Lock(runtime_path(path) / "process.lock"):
        atomic_json(path, value)
    print("Local bridge config saved. No remote writes or default-workspace changes.")


def runtime_path(path):
    return path.with_suffix(".runtime")


def is_running(runtime):
    if not runtime.exists():
        return False
    try:
        with Lock(runtime / "process.lock"):
            return False
    except BridgeError:
        return True


class Bridge(LegacyBridge):
    def __new__(cls, config, runtime, cli, state=None):
        if config.get('version') == 3:
            from single_task import SingleBridge
            return SingleBridge(config, runtime, cli, SimpleNamespace(**globals()), state)
        return super().__new__(cls)


def status_snapshot(config, runtime):
    # Reuse persisted-state validation without constructing a CLI client.
    state = Bridge(config, runtime, None).state
    phases = dict.fromkeys(("created", "assigned", "result_pending", "commented", "synced"), 0)
    for entry in state["mappings"].values():
        phases[entry["phase"]] += 1
    total = len(state["mappings"])
    synced = phases["synced"]
    return {"running": is_running(runtime), "total": total, "pending": total - synced,
            "synced": synced, "phases": phases}


def worker(args, path, config, runtime, background=False):
    with Lock(runtime / "process.lock"):
        bridge = Bridge(config, runtime, CLI(args.cli_path or config.get("cli_path"), config["timeout_seconds"]))
        bridge.preflight()
        stop = runtime / "stop"
        ready = runtime / "ready.json"
        if background:
            atomic_json(ready, {"nonce": args.nonce, "started_at": datetime.now(timezone.utc).isoformat()})
        stopped = False
        def on_signal(*_):
            nonlocal stopped
            stopped = True
        for sig in (signal.SIGINT, signal.SIGTERM):
            signal.signal(sig, on_signal)
        try:
            while not stopped and not stop.exists():
                try:
                    bridge.cycle()
                except BridgeError as exc:
                    if args.mode == "once":
                        raise
                    print("Cycle failed: " + str(exc) + " Retrying next poll.", file=sys.stderr, flush=True)
                    # Reload persisted phases after an uncertain remote write or local save.
                    agent_name = bridge.agent_name
                    bridge = Bridge(config, runtime, bridge.cli)
                    bridge.agent_name = agent_name
                if args.mode == "once":
                    break
                deadline = time.monotonic() + config["poll_seconds"]
                while time.monotonic() < deadline and not stopped and not stop.exists():
                    time.sleep(min(0.25, max(0, deadline - time.monotonic())))
        finally:
            if background and ready.exists():
                ready.unlink()


def start(args, path, config, runtime):
    # Hold a separate startup lock across handshake; never kill a PID from a file.
    with Lock(runtime / "start.lock"):
        if is_running(runtime):
            raise BridgeError("Bridge already running.")
        client = CLI(args.cli_path or config.get("cli_path"), config["timeout_seconds"])
        preview = Bridge(config, runtime, client)
        preview.preflight()
        preview.cycle(dry_run=True)
        stop, ready = runtime / "stop", runtime / "ready.json"
        for stale in (stop, ready):
            if stale.exists():
                stale.unlink()
        nonce = uuid.uuid4().hex
        command = [sys.executable, str(Path(__file__).resolve()), "_worker", "--config", str(path), "--nonce", nonce,
                   "--cli-path", client.path]
        with (runtime / "bridge.log").open("ab") as output:
            child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=output, stderr=output,
                                     shell=False, cwd=str(Path(__file__).parent),
                                     creationflags=(getattr(subprocess, "CREATE_NO_WINDOW", 0)
                                                    | getattr(subprocess, "DETACHED_PROCESS", 0)),
                                     start_new_session=(os.name != "nt"))
        preflight_calls = 10 if config.get("version") == 3 else (6 if "squad_id" in config else 5)
        deadline = time.monotonic() + config["timeout_seconds"] * preflight_calls + 5
        while time.monotonic() < deadline:
            if child.poll() is not None:
                raise BridgeError("Background bridge exited during startup. See redacted bridge.log.")
            if ready.exists() and read_json(ready).get("nonce") == nonce and is_running(runtime):
                print("Background bridge started. No autostart was registered.")
                return
            time.sleep(0.1)
        stop.touch()
        raise BridgeError("Background startup timed out; safe stop requested.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", nargs="?", default="dry-run",
                        choices=["single-setup", "setup", "dry-run", "once", "run", "start", "stop", "status", "_worker"])
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", choices=["text", "json"], default="text",
                        help="Output format; json is supported only for status")
    parser.add_argument("--pretty", action="store_true",
                        help="Indent JSON with two spaces; requires status --output json")
    parser.add_argument("--cli-path")
    parser.add_argument("--interactive", action="store_true", help="Select omitted workspaces and target Squad by number; automatic when workspaces are omitted in a terminal")
    parser.add_argument("--team-workspace", help="Full team workspace UUID")
    parser.add_argument("--private-workspace", help="Full private workspace UUID")
    parser.add_argument("--member", help="Optional exact member name/email or user_id UUID; default: current logged-in user")
    parser.add_argument("--agent", help="Legacy explicit direct-agent mode: exact private agent name or UUID; incompatible with --squad/--starter")
    parser.add_argument("--squad", help="Optional exact private Squad name or UUID; overrides automatic Squad selection")
    parser.add_argument("--starter", choices=tuple(STARTER_NAMES), help="Optional repository Starter for Squad selection; default prefers regular development")
    parser.add_argument("--development-squad")
    parser.add_argument("--fix-squad")
    parser.add_argument("--private-intake-name", default="PrivateIntake")
    parser.add_argument("--private-intake-agent")
    parser.add_argument("--runtime")
    parser.add_argument("--project", help="Optional exact execution Project UUID for v3 single-task setup")
    parser.add_argument("--language", choices=["zh_CN", "en_US"], default="zh_CN")
    parser.add_argument("--setup-mode", choices=["dry-run", "run"], default="dry-run")
    parser.add_argument("--label", default="hand-off")
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--agent-intake', dest='agent_intake', action='store_true')
    group.add_argument('--no-agent-intake', dest='agent_intake', action='store_false')
    parser.set_defaults(agent_intake=None)
    parser.add_argument('--intake-runtime', help='Exact shared-workspace runtime name or UUID for Agent intake')
    parser.add_argument("--poll-seconds", type=int, choices=range(1, 86401), default=15, metavar="1..86400")
    parser.add_argument("--nonce", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    path = args.config.resolve()
    runtime = runtime_path(path)
    try:
        if args.pretty and (args.mode != "status" or args.output != "json"):
            raise BridgeError("--pretty is supported only for status --output json.")
        if args.output == "json" and args.mode != "status":
            raise BridgeError("--output json is supported only for status.")
        if args.config == DEFAULT_CONFIG:
            if args.mode in ('setup', 'start', 'once', 'run', '_worker') or (args.mode == 'single-setup' and args.setup_mode == 'run'):
                path = local_state.migrate_bridge(DEFAULT_CONFIG, LEGACY_CONFIG)
            else:
                path = local_state.read_path(DEFAULT_CONFIG, LEGACY_CONFIG)
            runtime = runtime_path(path)
        if args.mode == 'single-setup':
            from single_setup import configure
            configure(args, path, sys.modules[__name__])
            return 0
        if args.mode == "setup":
            setup(args, path)
            return 0
        config = config_load(path)
        if args.mode == "status":
            if args.output == "json":
                print(json.dumps(status_snapshot(config, runtime), indent=2 if args.pretty else None))
            else:
                print("running" if is_running(runtime) else "stopped")
        elif args.mode == "stop":
            with Lock(runtime / "start.lock"):
                if is_running(runtime):
                    (runtime / "stop").touch()
                    deadline = time.monotonic() + config["timeout_seconds"] * 2 + 5
                    while is_running(runtime) and time.monotonic() < deadline:
                        time.sleep(0.1)
                    if is_running(runtime):
                        raise BridgeError("Stop requested; still finishing CLI work. Check status later.")
                print("stopped")
        elif args.mode == "start":
            start(args, path, config, runtime)
        elif args.mode == "dry-run":
            bridge = Bridge(config, runtime, CLI(args.cli_path or config.get("cli_path"), config["timeout_seconds"]))
            bridge.preflight()
            bridge.cycle(dry_run=True)
        else:
            if args.mode != "_worker":
                with Lock(runtime / "start.lock"):
                    with Lock(runtime / "process.lock"):
                        if (runtime / "stop").exists():
                            (runtime / "stop").unlink()
            worker(args, path, config, runtime, args.mode == "_worker")
        return 0
    except (BridgeError, local_state.LocalStateError) as exc:
        print("Bridge error: " + str(exc), file=sys.stderr, flush=True)
        return 1
    except (OSError, ValueError, TypeError, KeyError):
        print("Bridge error: invalid local data or filesystem operation; details suppressed.", file=sys.stderr, flush=True)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
