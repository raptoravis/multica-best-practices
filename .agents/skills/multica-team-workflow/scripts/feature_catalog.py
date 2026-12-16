"""Read-only checks on Scanbot's committed catalog for native health reports."""

import json
import re

from native_contract import scope_digest
from setup_workflow import git, repository_id


def catalog_path(config):
    return ".mtw/features/" + scope_digest(config) + ".json"


def catalog_summary(config):
    repo = config["repo_dir"]
    if repository_id(repo) != config["repository"]:
        raise ValueError("Scanbot repository identity changed")
    path = catalog_path(config)
    # A dirty checkout or an unpushed local commit is never publication evidence.
    ref = "refs/heads/" + config["branch"]
    remote = git(repo, "ls-remote", "--exit-code", "origin", ref, timeout=30).split()
    if len(remote) != 2 or remote[1] != ref or not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", remote[0]):
        raise ValueError("Cannot verify Scanbot target ref")
    tip = remote[0]
    entry = git(repo, "ls-tree", tip, "--", path)
    if not entry:
        return dict(status="missing", path=path, tip=tip)
    if not entry.startswith("100644 blob "):
        raise ValueError("Unexpected Scanbot catalog file mode")
    data = json.loads(git(repo, "show", f"{tip}:{path}"))
    if (not isinstance(data, dict) or data.get("format") != "mtw-features-v1"
            or data.get("scope") != scope_digest(config)
            or any(data.get(k) != config[k] for k in ("repository", "branch"))):
        raise ValueError("Scanbot catalog identity mismatch")

    def sha(value):
        return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", value)

    groups = data.get("categories")
    if not sha(data.get("head")) or not isinstance(groups, dict):
        raise ValueError("Invalid Scanbot catalog header")
    ids = set()
    for category, items in groups.items():
        if not category.strip() or not isinstance(items, list) or not items:
            raise ValueError("Invalid Scanbot category")
        for item in items:
            if (not isinstance(item, dict) or not sha(item.get("commit"))
                    or not all(isinstance(item.get(k), str) and item[k].strip() for k in ("id", "name", "change", "focus"))
                    or item["id"] in ids):
                raise ValueError("Invalid or duplicate Scanbot feature")
            ids.add(item["id"])
    git(repo, "merge-base", "--is-ancestor", data["head"], tip)
    changed = git(repo, "diff", "--no-ext-diff", "--name-only", data["head"], tip,
                  "--", ".", ":(exclude).mtw/features/**")
    return dict(status="behind" if changed else "valid", path=path, tip=tip,
                head=data["head"], categories=len(groups), features=len(ids))
