"""Install business and internal orchestration views without changing issues."""

from pathlib import Path
from multica_api import cli, load
from resources import Ledger, save
from native_contract import INTERNAL_ISSUE_LABELS

VIEW_LABELS = {
    "mtw:业务看板": INTERNAL_ISSUE_LABELS,
    "mtw:内部调度记录": INTERNAL_ISSUE_LABELS,
}


def rename_view(home, config, entry, name, apply, inventory):
    """Resume only a journaled, exact-ID rename after an uncertain response."""
    home = Path(home).resolve()
    journal = home / "issue-view-rename.json"
    expected = dict(id=entry["id"], old_name=entry["name"], name=name, query=entry["details"]["query"])
    if journal.exists() and load(journal) != expected:
        raise ValueError("Another saved view rename needs recovery")
    if any(v["id"] != entry["id"] and v["name"].casefold() == name.casefold()
           and v.get("scope_id") == config["project"] for v in inventory):
        raise ValueError("Managed view rename target already exists")
    target = dict(entry, name=name)
    fresh = cli("view", "get", entry["id"])
    validate_view(fresh, target if journal.exists() and fresh.get("name") == name else entry, config)
    print("Rename view", entry["id"], entry["name"], "→", name)
    if not apply:
        return
    save(journal, expected)
    if fresh["name"] != name:
        cli("view", "update", entry["id"], "--name", name)
    validate_view(cli("view", "get", entry["id"]), target, config)
    path = home / "resources.json"
    data = load(path)
    matches = [e for e in data["created"] if e["kind"] == "issue_view" and e["id"] == entry["id"]]
    if matches != [entry]:
        raise ValueError("View ledger changed during rename")
    matches[0]["name"] = name
    save(path, data)
    journal.unlink()


def validate_view(view, entry, config):
    if any(view.get(k) != v for k, v in {
        "id": entry["id"], "name": entry["name"],
        "workspace_id": config["workspace"], "owner_id": config["owner"],
        "scope_type": "project", "scope_id": config["project"],
        "visibility": "workspace",
    }.items()) or view.get("query") != entry["details"]["query"]:
        raise ValueError("Managed issue view changed identity or filters; preserve it for review")


def ensure_issue_views(home, config, apply=False):
    home = Path(home).resolve()
    path = home / "resources.json"
    saved = load(path) if path.exists() else {}
    if any(k in saved and saved[k] != config.get(k) for k in ("owner", "workspace", "project", "repository", "repo_dir")):
        raise ValueError("Issue view ledger belongs to another installation")
    entries = saved.get("created", [])
    existing = cli("view", "list")
    if not isinstance(existing, list):
        raise ValueError("Incomplete saved view inventory")
    ledger = Ledger(home, config) if apply else None
    if ledger:
        ledger.require_resolved()
    # Retire only our exact ledger IDs; the combined internal view replaces QA.
    for entry in entries:
        if entry["kind"] != "issue_view" or entry["name"] not in ("QA 探索", "mtw:QA 探索"):
            continue
        present = any(v["id"] == entry["id"] for v in existing)
        if present:
            validate_view(cli("view", "get", entry["id"]), entry, config)
        print("Remove redundant managed view", entry["name"], entry["id"])
        if not apply:
            continue
        if present:
            cli("view", "delete", entry["id"])
        remaining = cli("view", "list")
        if not isinstance(remaining, list) or any(v["id"] == entry["id"] for v in remaining):
            raise ValueError("Redundant QA view deletion not confirmed")
        data = load(path)
        if [e for e in data["created"] if e["kind"] == "issue_view" and e["id"] == entry["id"]] != [entry]:
            raise ValueError("Redundant view ledger changed")
        data["created"].remove(entry)
        save(path, data)
    raw_labels = [x for x in cli("label", "list") if x.get("resource_type", "issue") == "issue"]
    labels = {}
    duplicate_labels = set()
    for row in raw_labels:
        if row["name"] in labels:
            duplicate_labels.add(row["name"])
        labels[row["name"]] = row["id"]
    for name, names in VIEW_LABELS.items():
        tracked = [e for e in entries if e["kind"] == "issue_view" and e["name"] in (name, name.removeprefix("mtw:"))]
        if len(tracked) > 1:
            raise ValueError("Ambiguous managed issue view")
        if tracked:
            if tracked[0]["name"] != name:
                rename_view(home, config, tracked[0], name, apply, existing)
                continue
            view = cli("view", "get", tracked[0]["id"])
            validate_view(view, tracked[0], config)
            print("Unchanged view", name)
            continue
        if any(v["name"].casefold() == name.casefold() and v.get("scope_id") == config["project"] for v in existing):
            raise ValueError("Saved view name already exists without this installation's exact ID")
        print("Create project shared view", name, "exclude" if name == "mtw:业务看板" else "include", ", ".join(names))
        if not apply:
            continue
        if any(n not in labels for n in names):
            raise ValueError("Create workflow labels before installing issue views")
        if any(n in duplicate_labels for n in names):
            raise ValueError("Ambiguous workflow label for issue views")
        query = {"labelFilters": [labels[n] for n in names]}
        args = []
        for n in names:
            args += ["--label", labels[n]]
        if name == "mtw:业务看板":
            query["negatedFilters"] = ["label"]
            args += ["--negate", "label"]
        ledger.begin("issue_view", name, query=query)
        view = cli("view", "create", "--name", name, "--project", config["project"],
                   "--visibility", "workspace", "--view-mode", "board", *args)
        entry = dict(id=view.get("id"), name=name, details=dict(query=query))
        validate_view(view, entry, config)
        ledger.record("issue_view", view["id"], name, query=query)
        validate_view(cli("view", "get", view["id"]), entry, config)
