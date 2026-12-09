#!/usr/bin/env python3
"""Opt-in workspace snapshot bridge. Python 3.9+, standard library only."""
import argparse
import contextlib
from datetime import datetime, timezone
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time
from urllib.parse import urlsplit
import uuid
from types import SimpleNamespace


DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / '.cache/bridge.local.json'
LEGACY_CONFIG = Path(__file__).with_name('config.local.json')
BOOTSTRAP_DIR = Path(__file__).resolve().parent.parent / "multica-sync"
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(BOOTSTRAP_DIR))
from starter_names import STARTER_NAMES, squad_name
from agent_args import CODEX_ARGS as CODEX_ARGS, ROLE_MODELS, arguments, default_model, model_settings, target_model
from multica_client import MulticaClient, MulticaError
import local_state
ACTIVE = {"todo", "in_progress"}


class BridgeError(Exception):
    """An error safe to show without CLI output or task contents."""


class IssueUnavailable(BridgeError):
    """A read reported not-found; this does not prove deletion or acceptance."""
    def __init__(self, workspace, issue_id):
        super().__init__('Issue read returned not-found; check existence and access. Raw output suppressed.')
        self.workspace, self.issue_id = workspace, issue_id


def intake_model(agent, runtime_id, provider, role):
    current = model_settings(agent)
    previous_defaults = {default_model(previous, role) for previous in ROLE_MODELS}
    stale_default = current in previous_defaults and current != default_model(provider, role)
    try:
        return target_model(agent, provider, role,
                            custom_args=arguments(agent.get('custom_args')),
                            switching_provider=bool(agent) and (
                                agent.get('runtime_id') != runtime_id or stale_default))
    except MulticaError as exc:
        raise BridgeError(str(exc)) from None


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
    from single_task import validate_config
    return validate_config(value, SimpleNamespace(**globals()))


def cli_path(explicit=None):
    selected = explicit or os.environ.get("MULTICA_CLI_PATH")
    if not selected:
        selected = shutil.which("multica")
    if not selected and os.name == "nt":
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            selected = str(Path(local_app_data) /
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
        # Workspace discovery and daemon status sit outside workspace scope; all other calls stay explicit.
        if workspace is None and list(args) not in (["workspace", "list"], ["daemon", "status"]):
            raise BridgeError("Only workspace discovery or daemon status may omit a workspace UUID.")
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
            # Recognize only the read-specific not-found response. Never infer this
            # from an exit code alone, a list result, or an uncertain mutation.
            diagnostic = result.stderr.decode('utf-8', errors='replace')
            if (result.returncode == 4 and len(args) == 3 and args[:2] == ['issue', 'get']
                    and body is None and re.search(r'\bnot found\b', diagnostic, re.I)
                    and not re.search(r'\b(?:unauthorized|forbidden|authentication|permission|timeout|token|credential|login)\b', diagnostic, re.I)):
                raise IssueUnavailable(workspace, uid(args[2]))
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

    def api_client(self):
        # Match this CLI's default login; never expose credentials in argv/logs.
        root = Path(os.environ['MULTICA_TASK_CONFIG_ROOT']) if os.environ.get('MULTICA_TASK_CONFIG_ROOT') else Path.home() / '.multica'
        path = root / 'config.json'
        settings = read_json(path) if path.exists() else {}
        if not isinstance(settings, dict):
            raise BridgeError('Invalid native CLI connection settings.')
        env_url = (os.environ.get('MULTICA_API_URL') or os.environ.get('MULTICA_SERVER_URL') or '').strip()
        file_url = settings.get('server_url').strip() if isinstance(settings.get('server_url'), str) else ''
        url = env_url or file_url
        env_token = (os.environ.get('MULTICA_API_TOKEN') or os.environ.get('MULTICA_TOKEN') or '').strip()
        file_token = settings.get('token').strip() if isinstance(settings.get('token'), str) else ''
        if env_token:
            token = env_token
        elif not env_url:
            token = file_token
        else:
            env_parts, file_parts = urlsplit(env_url), urlsplit(file_url) if file_url else None
            same_origin = (file_parts is not None
                           and env_parts.scheme.lower() == file_parts.scheme.lower()
                           and env_parts.netloc.lower() == file_parts.netloc.lower())
            token = file_token if same_origin else ''
        if not url or not token:
            raise BridgeError('Bridge API access requires native CLI server/token settings or MULTICA_API_URL/MULTICA_API_TOKEN.')
        return MulticaClient(url, token=token, timeout=self.timeout)

    def attachment_source(self, source):
        # Native CLI can return relative authenticated download_url values.
        # REST provides the signed CDN URLs needed by cross-workspace images.
        try:
            row, _ = self.api_client()._request('GET', '/api/issues/' + uid(source['id']),
                                               workspace=uid(source['workspace_id']))
        except (MulticaError, http.client.HTTPException, OSError, ValueError, UnicodeError):
            raise BridgeError('Cannot read signed source attachment URLs; writes held.') from None
        row = issue_record(row, source['workspace_id'], source['id'])
        if description_text(row.get('description')) != description_text(source.get('description')):
            raise BridgeError('Source changed while reading attachments; writes held.')
        return dict(source, attachments=row.get('attachments', []))

    def public_comment(self, workspace, issue, content, key, suppressed):
        client = self.api_client()
        client._headers['Idempotency-Key'] = key
        try:
            row, _ = client._request('POST', '/api/issues/%s/comments' % uid(issue),
                                     workspace=uid(workspace), body={
                                         'content': content,
                                         'suppress_agent_ids': [uid(x) for x in suppressed],
                                     })
        except (MulticaError, http.client.HTTPException, OSError, ValueError, UnicodeError):
            raise BridgeError('Silent public comment failed; retry the same persisted key. Raw details suppressed.') from None
        if not isinstance(row, dict):
            raise BridgeError('Invalid public comment response; retry the same persisted key.')
        return row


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


def eligible(issue, config):
    if config.get('intake_agent_id'):
        return (issue['status'] in ACTIVE and issue.get('assignee_type') == 'agent'
                and issue.get('assignee_id') == config['intake_agent_id'])
    return (issue["status"] in ACTIVE and issue.get("assignee_type") == "member"
            and issue.get("assignee_id") == config["member_id"] and has_label(issue, config["label"]))


def identity(config):
    from single_task import identity as single_identity
    return single_identity(config)


def comment_order(comment):
    try:
        stamp = datetime.fromisoformat(comment["created_at"].replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            raise ValueError()
        return stamp, uid(comment.get("id"))
    except (ValueError, KeyError, TypeError, AttributeError):
        raise BridgeError("Malformed comment timestamp or ID.") from None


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
        stream = self.stream
        if stream:
            self.stream = None
            try:
                if os.name == "nt":
                    import msvcrt
                    stream.seek(0)
                    msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(stream, fcntl.LOCK_UN)
            finally:
                stream.close()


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
        raise BridgeError("Cannot resolve Squad from squad-bootstrap.json (or its example). Fix the config and bootstrap in the private workspace first, or supply --development-squad / --fix-squad explicitly.") from None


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
        raise BridgeError("Cannot uniquely resolve a repository Squad. Bootstrap in the private workspace first, or choose --development-squad / --fix-squad explicitly.")
    selected_id = uid(matches[0].get("id"))
    squad = squad_record(cli.call(workspace, ["squad", "get", selected_id]), workspace, selected_id)
    if squad["name"] != matches[0].get("name"):
        raise BridgeError("Squad changed during setup; retry read-only discovery.")
    return squad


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


class Bridge:
    def __new__(cls, config, runtime, cli, state=None):
        from single_task import SingleBridge
        return SingleBridge(config, runtime, cli, SimpleNamespace(**globals()), state)


def health_path(runtime):
    return runtime / "health.json"


def sanitize_health_text(text):
    if not isinstance(text, str):
        return None
    cleaned = re.sub(r"\b[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}\b", "[id]", text)
    cleaned = " ".join(cleaned.split())
    cleaned = "".join(ch for ch in cleaned[:240] if ch.isprintable())
    return cleaned or None


def read_health(runtime):
    path = health_path(runtime)
    if not path.exists():
        return None
    try:
        data = read_json(path)
    except (BridgeError, OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def write_health(runtime, data):
    try:
        atomic_json(health_path(runtime), data)
    except OSError:
        pass


_NOTIFY_PROCS = []


def _reap_notify_procs():
    alive = []
    for proc in _NOTIFY_PROCS:
        try:
            if proc.poll() is None:
                alive.append(proc)
        except OSError:
            pass
    _NOTIFY_PROCS[:] = alive


def notify_user(title, message):
    _reap_notify_procs()
    if os.environ.get("MULTICA_BRIDGE_NO_NOTIFY"):
        return
    safe_title = sanitize_health_text(title) or "Multica Bridge"
    safe_message = sanitize_health_text(message) or "Bridge status changed."
    try:
        if os.name == "nt":
            env = os.environ.copy()
            env["MULTICA_NOTIFY_TITLE"] = safe_title
            env["MULTICA_NOTIFY_MESSAGE"] = safe_message
            script = (
                "Add-Type -AssemblyName System.Windows.Forms; "
                "$n = New-Object System.Windows.Forms.NotifyIcon; "
                "$n.Icon = [System.Drawing.SystemIcons]::Warning; "
                "$n.Visible = $true; "
                "$n.ShowBalloonTip(8000, $env:MULTICA_NOTIFY_TITLE, $env:MULTICA_NOTIFY_MESSAGE, "
                "[System.Windows.Forms.ToolTipIcon]::Warning); "
                "Start-Sleep -Seconds 9; $n.Dispose()"
            )
            proc = subprocess.Popen(
                ["powershell.exe", "-NoProfile", "-WindowStyle", "Hidden", "-Command", script],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                env=env,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0),
            )
        elif sys.platform == "darwin":
            proc = subprocess.Popen(
                ["osascript", "-e",
                 "on run argv\ndisplay notification (item 2 of argv) with title (item 1 of argv)\nend run",
                 safe_title, safe_message],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        else:
            proc = subprocess.Popen(
                ["notify-send", safe_title, safe_message],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        _NOTIFY_PROCS.append(proc)
    except OSError:
        pass


def _mapping_counts(bridge):
    mappings = (getattr(bridge, "state", None) or {}).get("mappings") or {}
    synced = sum(1 for entry in mappings.values() if isinstance(entry, dict) and entry.get("phase") == "synced")
    total = len(mappings)
    return total - synced, synced


def _heartbeat_stamp():
    return datetime.now().strftime("%H:%M:%S")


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


def worker(args, path, config, runtime, background=False, clear_stop=False):
    foreground = args.mode == "run"
    persistent = args.mode != "once"
    started_at = datetime.now(timezone.utc).isoformat()
    health = {
        "mode": "background" if background else "foreground",
        "started_at": started_at,
        "last_heartbeat_at": started_at,
        "last_ok_at": None,
        "status": "starting",
        "consecutive_failures": 0,
        "last_error": None,
        "last_error_at": None,
        "stopped_at": None,
    }
    notified_error = None
    notified_warning = False
    with contextlib.ExitStack() as stack:
        if clear_stop:
            with Lock(runtime / "start.lock"):
                stack.enter_context(Lock(runtime / "process.lock"))
                stop_marker = runtime / "stop"
                if stop_marker.exists():
                    stop_marker.unlink()
        else:
            stack.enter_context(Lock(runtime / "process.lock"))
        bridge = Bridge(config, runtime, CLI(args.cli_path or config.get("cli_path"), config["timeout_seconds"]))
        bridge.preflight()
        stop = runtime / "stop"
        ready = runtime / "ready.json"
        if background:
            atomic_json(ready, {"nonce": args.nonce, "started_at": started_at})
        if persistent:
            health["status"] = "ok"
            write_health(runtime, health)
        if foreground:
            print(f"[{_heartbeat_stamp()}] Bridge started in foreground (poll={config['poll_seconds']}s; press Ctrl+C to stop).", flush=True)
        stopped = False
        def on_signal(*_):
            nonlocal stopped
            stopped = True
        for sig in (signal.SIGINT, signal.SIGTERM):
            signal.signal(sig, on_signal)
        crashed = False
        try:
            while not stopped and not stop.exists():
                # Consume before the cycle so requests arriving during remote work
                # remain pending and trigger a further, serialized cycle.
                flush_path = runtime / "flush"
                if flush_path.exists():
                    try:
                        flush_path.unlink()
                    except FileNotFoundError:
                        pass
                    except OSError:
                        bridge.invalidate_change_probe()
                    else:
                        bridge.invalidate_change_probe()
                now_iso = datetime.now(timezone.utc).isoformat()
                try:
                    bridge.cycle()
                    warnings = getattr(bridge, 'task_warnings', None)
                    warning_count = warnings.get('count', 0) if isinstance(warnings, dict) else 0
                    was_failing = health["consecutive_failures"] > 0
                    health["last_heartbeat_at"] = now_iso
                    health["last_ok_at"] = now_iso
                    health["status"] = "degraded" if warning_count else "ok"
                    health["task_warnings"] = warning_count
                    health["warning"] = ('Some task Issues are unavailable; journals retained, other tasks continue. '
                                         'Check existence/access; automatic read retry in five minutes or flush now.'
                                         if warning_count else None)
                    health["consecutive_failures"] = 0
                    health["last_error"] = None
                    if persistent:
                        write_health(runtime, health)
                    if foreground:
                        pending, synced = _mapping_counts(bridge)
                        label = "DEGRADED" if warning_count else "RECOVERED" if was_failing else "OK"
                        print(f"[{_heartbeat_stamp()}] {label} | pending={pending} synced={synced} held={warning_count}", flush=True)
                    if background and warning_count and not notified_warning:
                        notify_user('Multica Bridge Attention', health['warning'])
                        notified_warning = True
                    if background and not warning_count and (notified_error is not None or notified_warning):
                        notify_user("Multica Bridge", "Bridge recovered and resumed normal polling.")
                        notified_warning = False
                        notified_error = None
                except BridgeError as exc:
                    if args.mode == "once":
                        raise
                    err_text = sanitize_health_text(str(exc)) or "Bridge cycle failed."
                    health["last_heartbeat_at"] = now_iso
                    health["status"] = "error"
                    health["consecutive_failures"] += 1
                    health["last_error"] = err_text
                    health["last_error_at"] = now_iso
                    write_health(runtime, health)
                    if foreground:
                        print(f"[{_heartbeat_stamp()}] ERROR (x{health['consecutive_failures']}): {err_text} (retrying in {config['poll_seconds']}s)",
                              file=sys.stderr, flush=True)
                    else:
                        print("Cycle failed: " + str(exc) + " Retrying next poll.", file=sys.stderr, flush=True)
                    if background and health["consecutive_failures"] >= 2 and notified_error != err_text:
                        notify_user("Multica Bridge Error", f"Bridge failing (x{health['consecutive_failures']}): {err_text}")
                        notified_error = err_text
                    # Reload persisted phases after an uncertain remote write or local save.
                    bridge = Bridge(config, runtime, bridge.cli)
                if args.mode == "once":
                    break
                deadline = time.monotonic() + config["poll_seconds"]
                while time.monotonic() < deadline and not stopped and not stop.exists():
                    if (runtime / "flush").exists():
                        break
                    time.sleep(min(0.25, max(0, deadline - time.monotonic())))
        except Exception as exc:
            crashed = True
            crash_iso = datetime.now(timezone.utc).isoformat()
            crash_msg = sanitize_health_text(type(exc).__name__) or "UnexpectedError"
            health["last_heartbeat_at"] = crash_iso
            health["status"] = "crashed"
            health["consecutive_failures"] += 1
            health["last_error"] = f"Crashed ({crash_msg})"
            health["last_error_at"] = crash_iso
            health["stopped_at"] = crash_iso
            if persistent:
                write_health(runtime, health)
            if foreground:
                print(f"[{_heartbeat_stamp()}] CRASHED: {crash_msg}", file=sys.stderr, flush=True)
            if background:
                notify_user("Multica Bridge Crashed", f"Background bridge exited unexpectedly ({crash_msg}).")
            raise
        finally:
            if persistent and not crashed:
                stop_iso = datetime.now(timezone.utc).isoformat()
                health["status"] = "stopped"
                health["stopped_at"] = stop_iso
                write_health(runtime, health)
                if foreground:
                    print(f"[{_heartbeat_stamp()}] STOPPED", flush=True)
            if background and ready.exists():
                ready.unlink()
            _reap_notify_procs()


def start(args, path, config, runtime):
    # Hold a separate startup lock across handshake; never kill a PID from a file.
    with Lock(runtime / "start.lock"):
        if is_running(runtime):
            raise BridgeError("Bridge already running.")
        client = CLI(args.cli_path or config.get("cli_path"), config["timeout_seconds"])
        # The worker validates persisted state and remote bindings before publishing
        # ready.json. Repeating preflight and a task scan here adds network latency
        # without protecting any writes: the first real cycle validates them again.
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
        preflight_calls = 10
        deadline = time.monotonic() + config["timeout_seconds"] * preflight_calls + 5
        while time.monotonic() < deadline:
            if child.poll() is not None:
                raise BridgeError("Background bridge exited during startup. See redacted bridge.log.")
            if ready.exists():
                try:
                    ready_data = read_json(ready)
                except BridgeError:
                    ready_data = None
                if isinstance(ready_data, dict) and ready_data.get("nonce") == nonce and is_running(runtime):
                    print("Background bridge started. No autostart was registered.")
                    return
            time.sleep(0.1)
        stop.touch()
        raise BridgeError("Background startup timed out; safe stop requested.")


def flush(runtime):
    if not runtime.exists():
        raise BridgeError("Bridge is not running; start it before flush.")
    with Lock(runtime / "start.lock"):
        if not is_running(runtime):
            raise BridgeError("Bridge is not running; start it before flush.")
        if (runtime / "stop").exists():
            raise BridgeError("Bridge is stopping; flush was not requested.")
        (runtime / "flush").touch()
    print("Bridge sync requested; the running worker will sync without waiting for the next poll.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", nargs="?", default="dry-run",
                        choices=["single-setup", "dry-run", "once", "run", "start", "stop", "status", "flush", "_worker"])
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", choices=["text", "json"], default="text",
                        help="Output format; json is supported only for status")
    parser.add_argument("--pretty", action="store_true",
                        help="Indent JSON with two spaces; requires status --output json")
    parser.add_argument("--cli-path")
    parser.add_argument("--team-workspace", help="Full team workspace UUID")
    parser.add_argument("--private-workspace", help="Full private workspace UUID")
    parser.add_argument("--member", help="Optional exact member name/email or user_id UUID; default: current logged-in user")
    parser.add_argument("--development-squad")
    parser.add_argument("--fix-squad")
    parser.add_argument("--private-intake-name", default="PrivateIntake")
    parser.add_argument("--private-intake-agent")
    parser.add_argument("--runtime")
    parser.add_argument("--project", help="Optional exact execution Project UUID for single-task setup")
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
            if args.mode in ('start', 'once', 'run', '_worker') or (args.mode == 'single-setup' and args.setup_mode == 'run'):
                path = local_state.migrate_bridge(DEFAULT_CONFIG, LEGACY_CONFIG)
            else:
                path = local_state.read_path(DEFAULT_CONFIG, LEGACY_CONFIG)
            runtime = runtime_path(path)
        if args.mode == 'single-setup':
            from single_setup import configure
            configure(args, path, sys.modules[__name__])
            return 0
        config = config_load(path)
        if args.mode == "status":
            if args.output == "json":
                print(json.dumps(status_snapshot(config, runtime), indent=2 if args.pretty else None))
            else:
                print("running" if is_running(runtime) else "stopped")
        elif args.mode == "stop":
            if runtime.exists():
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
        elif args.mode == "flush":
            flush(runtime)
        elif args.mode == "dry-run":
            bridge = Bridge(config, runtime, CLI(args.cli_path or config.get("cli_path"), config["timeout_seconds"]))
            bridge.preflight()
            bridge.cycle(dry_run=True)
        else:
            worker(args, path, config, runtime, args.mode == "_worker", clear_stop=args.mode != "_worker")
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
