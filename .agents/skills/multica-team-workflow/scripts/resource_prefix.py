"""One-time, exact-ID installation migration for managed resource display names."""

from pathlib import Path
from multica_api import cli, load
from resources import save


def prefixed(name):
    return name if name.startswith("mtw:") else "mtw:" + name.removeprefix("mtw-")


def migrate_resources(home, config, apply=False):
    from native_contract import canonical_text
    home = Path(home).resolve()
    path = home / "resources.json"
    if not path.exists():
        return
    data = load(path)
    for field in ("owner", "workspace", "project", "repository", "repo_dir"):
        if data.get(field) != config.get(field):
            raise ValueError("Resource prefix migration scope changed")
    if apply and data.get("pending"):
        raise ValueError("Unconfirmed resource creation; verify exact IDs before migrating prefixes")
    journal = home / "resource-prefix-pending.json"
    for entry in data["created"]:
        kind, id_, name = entry["kind"], entry["id"], entry["name"]
        # Autopilots are migrated in-place by native_autopilots.install_rules() via TITLES.
        if kind not in {"workflow", "control_issue"} or name.startswith("mtw:"):
            continue
        target = prefixed(name)
        pending = dict(kind=kind, id=id_, old_name=name, name=target)
        if journal.exists() and load(journal) != pending:
            raise ValueError("Another managed resource rename needs recovery")
        def read():
            if kind == "workflow":
                rows = cli("workflow", "list")
                row = next((r for r in rows if r["id"] == id_), None)
                if not row or row.get("owner_id", config["owner"]) != config["owner"] or set(row.get("project_ids", [])) - {config["project"]}:
                    raise ValueError("Managed workflow ownership changed")
                return row, "name"
            row = cli("issue", "get", id_)
            if row.get("project_id") != config["project"] or canonical_text(row.get("description")) != canonical_text(entry["details"]["description"]):
                raise ValueError("Managed control issue changed")
            return row, "title"
        row, key = read()
        if row[key] != name and not (journal.exists() and row[key] == target):
            raise ValueError("Managed resource name changed outside this migration")
        print("Rename managed resource", kind, id_, name, "→", target)
        if not apply:
            continue
        save(journal, pending)
        if row[key] != target:
            if kind == "control_issue":
                cli("issue", "update", id_, "--title", target, "--no-start")
            else:
                cli(kind, "update", id_, "--" + key, target)
        if read()[0][key] != target:
            raise ValueError("Resource rename not confirmed")
        fresh = load(path)
        recorded = [e for e in fresh["created"] if e["kind"] == kind and e["id"] == id_]
        if recorded != [entry]:
            raise ValueError("Resource ledger changed during rename")
        recorded[0]["name"] = target
        save(path, fresh)
        journal.unlink()
    migrate_sessions(home, config, apply)


def migrate_sessions(home, config, apply=False):
    """Only internal sessions created by this installation's pinned Dispatch."""
    from native_contract import scope_digest
    path = Path(home) / "native.json"
    if not path.exists():
        return
    state = load(path)
    if any(state.get(k) != config.get(k) for k in ("workspace", "project", "owner", "repository")):
        raise ValueError("QA session prefix migration scope changed")
    dispatcher = (state.get("agents") or [{}])[0].get("agent_id")
    if not dispatcher:
        return
    rows, seen, offset = [], set(), 0
    while True:
        page = cli("issue", "list", "--project", config["project"], "--include-closed", "--limit", "100", "--offset", str(offset))
        batch = page["issues"]
        if any(i["id"] in seen for i in batch) or (page.get("has_more") and not batch):
            raise ValueError("Incomplete internal session inventory")
        rows.extend(batch)
        seen.update(i["id"] for i in batch)
        if not page.get("has_more"):
            break
        offset += len(batch)
    def owned(item):
        return (item.get("project_id") == config["project"] and item.get("creator_type") == "agent"
                and item.get("creator_id") == dispatcher
                and item.get("metadata", {}).get("mtw_native_scope") == scope_digest(config)
                and any(label["name"] == "mtw:type:qa-session" for label in item.get("labels", [])))
    for item in rows:
        if not item["title"].startswith("[QA Session]") or not owned(item):
            continue
        print("Prefix internal QA session", item["id"], item["title"])
        if apply:
            fresh = cli("issue", "get", item["id"])
            if not owned(fresh) or fresh["title"] != item["title"] or cli("issue", "runs", item["id"], "--active"):
                raise ValueError("Internal session changed or still running; preserve for review")
            cli("issue", "update", item["id"], "--title", "mtw:" + item["title"], "--no-start")
            if cli("issue", "get", item["id"])["title"] != "mtw:" + item["title"]:
                raise ValueError("Internal session rename not confirmed")
