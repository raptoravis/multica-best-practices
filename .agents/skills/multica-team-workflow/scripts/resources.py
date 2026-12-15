"""Persist exact IDs of resources created by this installation, never inferred by name."""

import json
import os
import tempfile
from pathlib import Path

from multica_api import load

SCOPE = ("workspace", "project", "repository", "repo_dir", "owner")


def save(path, data):
    path = Path(path)
    if path.is_symlink() or path.resolve() != path:
        raise ValueError("Redirected resource record")
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


class Ledger:
    def __init__(self, home, config):
        self.path = Path(home) / "resources.json"
        self.scope = {k: config[k] for k in SCOPE}
        if self.path.is_symlink() or self.path.resolve() != self.path:
            raise ValueError("Redirected resource ledger")
        if self.path.exists():
            existing = load(self.path)
            if any(existing.get(k) != v for k, v in self.scope.items()):
                raise ValueError("Resource ledger belongs to another installation")
        if not self.path.exists():
            save(self.path, dict(**self.scope, created=[], legacy_untracked=(Path(home) / "team.json").exists()))

    def require_resolved(self):
        if load(self.path).get("pending"):
            raise ValueError("Unconfirmed resource creation; verify exact IDs before applying or cleaning up")

    def begin(self, kind, name, **details):
        data = load(self.path)
        pending = dict(kind=kind, name=name, details=details)
        if pending not in data.setdefault("pending", []):
            data["pending"].append(pending)
            save(self.path, data)

    def record(self, kind, id_, name, **details):
        if not id_:
            raise ValueError(f"Created {kind} but its ID was not returned; preserve cache for review")
        data = load(self.path) if self.path.exists() else dict(**self.scope, created=[])
        if any(data.get(k) != value for k, value in self.scope.items()):
            raise ValueError("Resource ledger belongs to another installation")
        entry = dict(kind=kind, id=id_, name=name, details=details)
        prior = next((e for e in data["created"] if (e["kind"], e["id"]) == (kind, id_)), None)
        if prior is not None and prior != entry:
            raise ValueError("Created resource identity changed")
        if prior is None:
            data["created"].append(entry)
        data["pending"] = [e for e in data.get("pending", []) if (e["kind"], e["name"]) != (kind, name)]
        save(self.path, data)
