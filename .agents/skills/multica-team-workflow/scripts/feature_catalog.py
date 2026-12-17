"""Read-only checks on Scanbot's committed catalog for native health reports."""

import json
import re

from native_contract import scope_digest
from setup_workflow import git, repository_id


PART_KEY = re.compile(r"(?:(?P<area>[a-z][a-z0-9-]{0,47})/)?(?P<part>part-[a-z0-9][a-z0-9-]{0,47})")
RESERVED_AREA = re.compile(r"con|prn|aux|nul|com[1-9]|lpt[1-9]")


def catalog_path(config):
    return ".mtw/features/" + scope_digest(config) + ".json"


def part_path(index_path, key):
    """Rebuild a literal Git path from validated components, never an arbitrary path."""
    match = PART_KEY.fullmatch(key)
    if not match or RESERVED_AREA.fullmatch(match["area"] or ""):
        raise ValueError("Invalid Scanbot part key")
    directory = index_path.removesuffix(".json")
    if match["area"]:
        directory += "/" + match["area"]
    return f"{directory}/{match['part']}.json"


def part_patterns(index_path):
    return index_path.removesuffix(".json") + "/[<area>/]part-<slug>.json"


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate catalog key")
        result[key] = value
    return result


def read_catalog_file(repo, tip, path):
    if not git(repo, "ls-tree", tip, "--", path).startswith("100644 blob "):
        raise ValueError("Missing or unexpected Scanbot catalog file mode")
    return json.loads(git(repo, "show", f"{tip}:{path}"), object_pairs_hook=unique_keys)


def split_categories(repo, tip, path, data):
    parts = data.get("parts")
    if not isinstance(parts, dict) or not parts or "categories" in data:
        raise ValueError("Invalid Scanbot index")
    groups = {}
    for key, category in parts.items():
        if not isinstance(category, str) or not category.strip() or category in groups:
            raise ValueError("Invalid Scanbot category")
        part = read_catalog_file(repo, tip, part_path(path, key))
        if (not isinstance(part, dict) or part.get("format") != "mtw-features-part-v1"
                or part.get("scope") != data["scope"] or part.get("category") != category):
            raise ValueError("Scanbot part identity mismatch")
        groups[category] = part.get("features")
    return groups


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
    data = read_catalog_file(repo, tip, path)
    if (not isinstance(data, dict) or data.get("format") not in ("mtw-features-v1", "mtw-features-v2")
            or data.get("scope") != scope_digest(config)
            or any(data.get(k) != config[k] for k in ("repository", "branch"))):
        raise ValueError("Scanbot catalog identity mismatch")

    def sha(value):
        return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", value)

    groups = (split_categories(repo, tip, path, data)
              if data["format"] == "mtw-features-v2" else data.get("categories"))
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
