"""Installation/test specification for per-Issue shared worktrees, never a scheduler."""

import re
import uuid
from pathlib import Path

from native_contract import scope_digest

MARKER = "MTW_NATIVE_ISSUE_WORKTREE 1"


def resolve_worktree_root(repo, worktree_root=None):
    repo = Path(repo).resolve()
    if not worktree_root:
        return repo.parent
    raw = Path(worktree_root)
    if not raw.is_absolute():
        raise ValueError("worktree_root must be an absolute path")
    root = raw.resolve()
    if root != raw or (root.exists() and root.is_symlink()):
        raise ValueError("Redirected worktree_root")
    if root == repo or repo in root.parents:
        raise ValueError("worktree_root cannot be inside the target repository")
    return root


def installation_root(repo, previous, requested):
    """Keep existing bootstrap paths and Issue workspace records usable across updates."""
    saved = previous.get("worktree_root")
    root = resolve_worktree_root(repo, requested or saved)
    nodes = previous.get("agents", []) + previous.get("retired_agents", [])
    if requested and (saved or any(n.get("working_directory") or n.get("issue_workspace_policy") for n in nodes)):
        if root != resolve_worktree_root(repo, saved):
            raise ValueError("Cannot change worktree_root on an existing installation. Keep the original root or migrate the worktrees first.")
    return root


def workspace_policy(repo, config, common_dir, worktree_root=None):
    repo = Path(repo).resolve()
    configured = worktree_root or (config.get("worktree_root") if isinstance(config, dict) else None)
    base = resolve_worktree_root(repo, configured)
    return dict(version=1, scope=scope_digest(config),
                root=str(base / ("mtw-issues-" + scope_digest(config))),
                common_dir=str(Path(common_dir).resolve()))


def issue_path(policy, issue_id):
    if not isinstance(issue_id, str) or str(uuid.UUID(issue_id)) != issue_id:
        raise ValueError("Use the canonical full Issue UUID")
    root = Path(policy["root"])
    if not root.is_absolute() or root.resolve() != root:
        raise ValueError("Redirected or relative Issue worktree root")
    path = root / issue_id
    if path.resolve() != path or path.is_symlink():
        raise ValueError("Redirected Issue worktree")
    return path


def validate_record(record, policy, issue_id, daemon_id):
    """Pure identity specification used by tests; native workers use CLI/Git reads."""
    path = issue_path(policy, issue_id)
    if (not isinstance(record, dict) or record.get("version") != 1
            or record.get("scope") != policy["scope"] or record.get("issue") != issue_id
            or record.get("path") != str(path) or record.get("common_dir") != policy["common_dir"]
            or not daemon_id or record.get("daemon_id") != daemon_id
            or not isinstance(record.get("dev_runtime_id"), str) or not record["dev_runtime_id"]
            or record.get("state") not in ("prepared", "ready")
            or not isinstance(record.get("branch"), str)
            or not re.fullmatch(r"mtw/issue-" + re.escape(issue_id) + r"(?:-after-[1-9][0-9]*)?", record["branch"])
            or not isinstance(record.get("base_sha"), str) or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", record["base_sha"])
            or set(record["base_sha"]) == {"0"}):
        raise ValueError("Issue worktree identity does not match this Issue, repository and machine")
    return path
