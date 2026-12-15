"""Verify an exact GitHub PR revision, then verify the published result."""

import json
import re
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.parse import urlparse

from checks import run_checks
from multica_api import cli, labels, meta, put, tags
from setup_workflow import git


def clean(repo):
    if git(repo, "status", "--porcelain"):
        raise ValueError("Dirty worktree. Preserve changes and resolve manually.")


def sync(repo, branch, remote=None):
    clean(repo)
    git(repo, "fetch", "origin", f"+refs/heads/{branch}:refs/remotes/origin/{branch}")
    if remote:
        if git(repo, "ls-remote", "--heads", "origin", f"refs/heads/{remote}"):
            git(repo, "fetch", "origin", f"+refs/heads/{remote}:refs/remotes/origin/{remote}")
        elif git(repo, "for-each-ref", "--format=%(refname)", f"refs/remotes/origin/{remote}"):
            git(repo, "update-ref", "-d", f"refs/remotes/origin/{remote}")
    return git(repo, "rev-parse", "--verify", f"refs/remotes/origin/{branch}")


def prepare(repo, branch, remote=None, name=None):
    base = sync(repo, branch, remote)
    if not remote:
        git(repo, "checkout", "--detach", base)
        return
    local = f"mtw/{name}/{remote}"
    upstream = f"refs/remotes/origin/{remote}"
    refs = git(
        repo, "for-each-ref", "--format=%(refname)", upstream, "refs/heads/" + local
    ).splitlines()
    if "refs/heads/" + local in refs:
        git(repo, "switch", local)
        if upstream in refs:
            git(repo, "merge", "--ff-only", upstream)
    else:
        git(repo, "switch", "--no-track", "-c", local, upstream if upstream in refs else base)
    print("Remote PR branch:", remote)


def github(repo, *args):
    return subprocess.check_output(["gh", *args], cwd=repo, encoding="utf-8", timeout=120)


def parse_repo_url(url):
    text = url.strip()
    scp = re.fullmatch(r"(?:[^@]+@)?([^:/]+):(.+)", text)
    if scp and "://" not in text:
        host, path = scp.group(1), scp.group(2)
    else:
        parsed = urlparse(text)
        host, path = parsed.hostname or "", parsed.path
    path = path.strip("/")
    if path.endswith(".git"):
        path = path[:-4]
    if not host or path.count("/") != 1:
        raise ValueError(f"Unsupported GitHub remote URL: {url!r}")
    return host.lower(), path.lower()


def verify_github_origin(repo):
    origin = parse_repo_url(git(repo, "remote", "get-url", "origin"))
    gh_repo = json.loads(github(repo, "repo", "view", "--json", "url"))
    if parse_repo_url(gh_repo["url"]) != origin:
        raise ValueError("gh target repository does not match git origin")


def required_checks(repo, pr):
    # gh may return non-zero with structured results for failed or pending checks.
    try:
        raw = github(repo, "pr", "checks", pr, "--required", "--json", "bucket")
    except subprocess.CalledProcessError as error:
        if error.returncode not in (1, 8) or not error.output:
            raise
        try:
            checks = json.loads(error.output)
        except json.JSONDecodeError:
            raise error from None
        if any(c.get("bucket") in ("fail", "cancel") for c in checks):
            return False
        raise
    checks = json.loads(raw)
    if any(c.get("bucket") in ("fail", "cancel") for c in checks):
        return False
    if not checks or any(c.get("bucket") != "pass" for c in checks):
        raise ValueError("Required CI is missing or not green")
    return True


def view(repo, pr, branch, remote):
    verify_github_origin(repo)
    item = json.loads(
        github(
            repo,
            "pr",
            "view",
            pr,
            "--json",
            "baseRefName,headRefName,headRefOid,isCrossRepository,state,mergeCommit,isDraft",
        )
    )
    if (
        item["baseRefName"] != branch
        or item["headRefName"] != remote
        or item["isCrossRepository"]
        or item["isDraft"]
    ):
        raise ValueError("Expected a ready same-repository issue PR targeting the configured base")
    return item


def test_revision(repo, sha, commands, check_owner):
    clean(repo)
    tree = git(repo, "rev-parse", sha + "^{tree}")
    with tempfile.TemporaryDirectory() as tmp:
        snapshot = Path(tmp).resolve()
        git(snapshot, "init", "--quiet")
        git(snapshot, "fetch", "--no-tags", "--depth=1", str(Path(repo).resolve()), sha)
        # The checkout will be materialized on Linux even if the host uses Windows.
        for option, value in (("autocrlf", "false"), ("symlinks", "true"), ("filemode", "true")):
            git(snapshot, "config", "core." + option, value)
        if git(snapshot, "rev-parse", "FETCH_HEAD") != sha:
            raise ValueError("Unexpected snapshot revision")
        if not run_checks(snapshot / ".git", sha, commands, check_owner):
            return None
    return tree


def review_revision(repo, branch, item, remote):
    info = view(repo, meta(item, "pr"), branch, remote)
    if info["state"] != "OPEN":
        raise ValueError("Review requires an open PR")
    base = sync(repo, branch, remote)
    head = info["headRefOid"]
    if git(repo, "rev-parse", f"refs/remotes/origin/{remote}") != head:
        raise ValueError("PR moved during review fetch")
    if view(repo, meta(item, "pr"), branch, remote) != info:
        raise ValueError("PR changed during review")
    return f"{meta(item, 'ticket')}:{meta(item, 'pr')}:{base}:{head}", head


def verify(repo, branch, item, remote, commands, check_owner, merge):
    key, pr = item["id"], meta(item, "pr")
    if not pr.isdigit():
        raise ValueError("Missing PR number")
    info = view(repo, pr, branch, remote)
    base = sync(repo, branch, remote if info["state"] == "OPEN" else None)
    head = info["headRefOid"]
    reviewed = meta(item, "reviewed").split(":")
    if len(reviewed) != 4 or reviewed[1] != pr or reviewed[3] != head:
        if info["state"] == "OPEN":
            return "outdated"
        raise ValueError("Missing Reviewbot approval for merged PR revision")
    if info["state"] == "OPEN" and reviewed[2] != base:
        return "outdated"
    tested = None
    if info["state"] == "OPEN":
        if "verify:stage-2" in tags(item):
            raise ValueError("Unexpected open PR during post-merge recovery")
        if git(repo, "rev-parse", f"refs/remotes/origin/{remote}") != head:
            raise ValueError("PR moved during fetch")
        if git(repo, "merge-base", head, base) != base:
            print("Update PR with current base before review")
            return "outdated"
        tested = test_revision(repo, head, commands, check_owner)
        if not tested:
            return "reject"
        if not required_checks(repo, pr):
            return "reject"
        if sync(repo, branch, remote) != base or view(repo, pr, branch, remote) != info:
            raise ValueError("Base or PR changed. Revalidate.")
        check_owner()
        put(key, "tested", f"{pr}:{base}:{head}:{tested}")
        if not merge:
            print("Stage 1 passed. Explicit --merge required to publish.")
            return None
        check_owner()
        github(repo, "pr", "merge", pr, "--merge", "--match-head-commit", head)
        for delay in (0, 1, 2):
            if delay:
                time.sleep(delay)
            info = view(repo, pr, branch, remote)
            if info["state"] == "MERGED" and info.get("mergeCommit"):
                break
    if info["state"] != "MERGED" or not info.get("mergeCommit"):
        raise ValueError("Merge not confirmed. Leave issue open.")
    if info["headRefOid"] != head:
        print("Merged head differs from the reviewed revision. Manual review required.")
        return "human"
    merged = info["mergeCommit"]["oid"]
    tip = sync(repo, branch)
    if git(repo, "merge-base", merged, tip) != merged:
        raise ValueError("Merge is not on target branch")
    check_owner()
    put(key, "merged", f"{pr}:{merged}")
    published = git(repo, "rev-parse", merged + "^{tree}")
    if not tested or published != tested or tip != merged:
        catalog = labels()
        if "verify:stage-2" not in tags(item):
            cli("issue", "label", "add", key, catalog["verify:stage-2"])
        if "verify:stage-1" in tags(item):
            cli("issue", "label", "remove", key, catalog["verify:stage-1"])
        # Test both the actual merge and the newest integration if main advanced.
        for sha in dict.fromkeys([merged, tip]):
            if not test_revision(repo, sha, commands, check_owner):
                return "regression"
    if sync(repo, branch) != tip:
        raise ValueError("Base moved during post-merge tests. Re-run verification.")
    check_owner()
    put(key, "verified", f"{meta(item, 'ticket')}:{pr}:{merged}:{tip}:{published}")
    return "passed"
