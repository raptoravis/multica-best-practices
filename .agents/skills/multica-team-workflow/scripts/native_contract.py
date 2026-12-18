"""Compile the native Agent's policy. This module is installation/test code, never a scheduler."""

import hashlib
import json
import re

PROTOCOL = 1
DELIVERY_MARKER = "MTW_NATIVE_PRECOMMIT 2"
CI_MARKER = "MTW_NATIVE_CI_POLICY 1"
VERIFY_PY_MARKER = "MTW_NATIVE_PY_VERIFY 1"
MTW_METADATA_PREFIX = ".mtw/"
VERIFY_MERGE = "MTW_VERIFY_MERGE "
CI_MODES = ("configured", "strict", "verify-only")
LABEL_PREFIX = "mtw:"
QA_BUG_SOURCE_LABEL = "mtw:source:qabot"
ISSUE_BUG_SOURCE_LABEL = "mtw:source:issuebot"
FEATURE_LABEL = "mtw:type:feature"
QA_OPTIMIZATION_LABEL = "mtw:type:optimization"
QA_FINDING_TYPES = frozenset({"mtw:type:bug", QA_OPTIMIZATION_LABEL})
ISSUEBOT_TYPES = frozenset({"mtw:type:bug", FEATURE_LABEL, QA_OPTIMIZATION_LABEL})
SOURCE_LABELS = frozenset({QA_BUG_SOURCE_LABEL, ISSUE_BUG_SOURCE_LABEL})
OPTIMIZATION_GRANT = "MTW_VERIFY_OPTIMIZATION "
CI_REPAIR_LABEL = "mtw:type:ci-repair"
BRANCH_CI_MARKER = "MTW_NATIVE_BRANCH_CI 1"
BRANCH_CI_GRANT = "MTW_VERIFY_BRANCH_CI "
CI_DELIVERY = ("deny", "manual", "auto")
CONTROL_LABEL = "mtw:type:dispatch-control"
PR_MERGE_LABEL = "mtw:type:pr"
PR_MERGE_MARKER = "MTW_PR_REQUEST "
PR_MERGE_STAGE = "mtw:merge:pending"
PR_MERGE_INPUT = "mtw_pr_request"
PR_TYPE_LABELS = frozenset({
    "mtw:type:bug", FEATURE_LABEL, QA_OPTIMIZATION_LABEL, CI_REPAIR_LABEL,
    PR_MERGE_LABEL, "mtw:type:qa-session", CONTROL_LABEL,
})
# Pure orchestration records, shared by installation views and their tests.
# Bugs and CI repair issues carry real work and must remain on business boards.
INTERNAL_ISSUE_LABELS = ("mtw:type:qa-session", CONTROL_LABEL)
CONTROL_STATUS = "cancelled"
CONTROL_ALLOWED_STATUSES = frozenset({CONTROL_STATUS, "blocked"})
WORKFLOW_LABELS = frozenset({
    QA_BUG_SOURCE_LABEL, ISSUE_BUG_SOURCE_LABEL, FEATURE_LABEL, QA_OPTIMIZATION_LABEL, CONTROL_LABEL, CI_REPAIR_LABEL, "mtw:type:bug", "mtw:type:qa-session", PR_MERGE_LABEL,
    "mtw:regression", "mtw:need-human", "mtw:quota-retry", "mtw:review:pending",
    "mtw:verify:stage-1", "mtw:verify:deliver", "mtw:verify:ci", "mtw:verify:stage-2", PR_MERGE_STAGE,
    *(f"mtw:attempt:{n}" for n in range(4)),
})
BOT_PAUSE_MARKER = "MTW_NATIVE_BOT_PAUSE 1"
BOT_PAUSE_PREFIX = "mtw_dispatch_pause."
DEV_FOLLOWERS = ("review", "verify")
PARALLEL_ROLES = ("qa", "dev", *DEV_FOLLOWERS)
MERGE_SLOT_KEY = "mtw_native_merge_slot"
MERGE_SLOT_MARKER = "MTW_NATIVE_MERGE_SLOT 1"
DEFAULT_CONCURRENCY = 3
DEFAULT_ISSUE_CONCURRENCY = 3
MAX_CONCURRENCY = 50
CONCURRENCY_MARKER = "MTW_NATIVE_CONCURRENCY "


def valid_concurrency(role, value):
    maximum = MAX_CONCURRENCY if role in (*PARALLEL_ROLES, "issue") else 1
    return type(value) is int and 1 <= value <= maximum


def worker_concurrency_matches(role, agent):
    """Older workers are safe only at one task. Reject stale limits before dispatch."""
    limit = agent.get("max_concurrent_tasks")
    markers = [line for line in (agent.get("instructions") or "").splitlines()
               if line.startswith(CONCURRENCY_MARKER)]
    return valid_concurrency(role, limit) and (
        markers == [CONCURRENCY_MARKER + str(limit)] or (not markers and limit == 1))


POLICY = {
    "delivery_marker": DELIVERY_MARKER,
    "ci_marker": CI_MARKER,
    "merge_role": "verify",
    "merge_stage": "mtw:verify:ci",
    "merge_slot": {"key": MERGE_SLOT_KEY, "limit": 1, "writer": "dispatch", "marker": MERGE_SLOT_MARKER},
    "stage_roles": {
        "mtw:review:pending": "review", "mtw:verify:stage-1": "verify",
        "mtw:verify:deliver": "verify", "mtw:verify:ci": "verify", "mtw:verify:stage-2": "verify",
        PR_MERGE_STAGE: "verify",
    },
    "stage_inputs": {
        "mtw:review:pending": "mtw_candidate", "mtw:verify:stage-1": "mtw_reviewed",
        "mtw:verify:deliver": "mtw_tested", "mtw:verify:ci": "mtw_published",
        "mtw:verify:stage-2": "mtw_published", PR_MERGE_STAGE: PR_MERGE_INPUT,
    },
    "managed_labels": sorted(WORKFLOW_LABELS),
    "qa_bug_source_label": QA_BUG_SOURCE_LABEL,
    "issue_bug_source_label": ISSUE_BUG_SOURCE_LABEL,
    "failure_budget": 3, "infrastructure_retry_budget": 3,
    "claim_grace_seconds": 120, "claim_absence_reads": 3,
    "uncertain_claim_budget": 3,
    "silent_run_seconds": 2700, "missing_report_grace_seconds": 60,
    "retry_cooldown_seconds": 2700, "rejection_cooldown_seconds": 60,
    "qa_deploy_wait_seconds": 5400, "qa_deploy_wait_budget": 3,
    "quota_reset_timezone": "Asia/Shanghai", "quota_reset_time": "00:05",
    "max_writes_per_pass": 20,
    "dev_parallel_max_writes_per_pass": 48,
    "qa_parallel_max_writes_per_pass": 36,
    "ci_repair": {"label": CI_REPAIR_LABEL, "event": "push", "status": "completed",
                  "conclusion": "failure", "origin": "mtw_ci_origin", "intake": "mtw_native_ci_intake"},
    "post_merge": {
        "fast_forward": {"status": "done", "stage": None, "evidence": "mtw_fast_forward"},
        "new_commit": {"status": "in_review", "stage": "mtw:verify:stage-2", "evidence": "mtw_merged"},
    },
    "transitions": {
        "qa:done": {"status": "done", "stage": None, "failure": False},
        "qa:awaiting_deploy": {"wait": "deploy", "failure": False},
        "dev:review": {"status": "in_review", "stage": "mtw:review:pending", "failure": False, "evidence": "candidate"},
        "dev:fail": {"status": "todo", "stage": None, "failure": True},
        "review:approved": {"status": "in_review", "stage": "mtw:verify:stage-1", "failure": False, "evidence": "review"},
        "review:reject": {"status": "todo", "stage": None, "failure": True},
        "review:outdated": {"status": "todo", "stage": None, "failure": False},
        "verify:tested": {"status": "in_review", "stage": "mtw:verify:deliver", "failure": False,
                          "requires": ["mtw:verify:stage-1"], "evidence": "tested"},
        "verify:published": {"status": "in_review", "stage": "mtw:verify:ci", "failure": False,
                             "requires": ["mtw:verify:deliver"], "evidence": "published", "pr_states": ["OPEN", "MERGED"]},
        "verify:passed": {"status": "done", "stage": None, "failure": False,
                          "requires": ["mtw:verify:stage-2"], "evidence": "verified", "pr_states": ["MERGED"]},
        "verify:reject": {"status": "todo", "stage": None, "failure": True,
                          "requires": ["mtw:verify:stage-1", "mtw:verify:ci"]},
        "verify:regression": {"status": "todo", "stage": None, "failure": True,
                              "requires": ["mtw:verify:stage-2"], "add": "mtw:regression"},
        "verify:outdated": {"status": "todo", "stage": None, "failure": False,
                            "requires": ["mtw:verify:stage-1", "mtw:verify:deliver", "mtw:verify:ci"]},
        "verify:reverify": {"status": "in_review", "stage": "mtw:verify:stage-2", "failure": False,
                            "requires": ["mtw:verify:stage-2"]},
        "verify:awaiting_ci": {"wait": "ci", "failure": False,
                               "requires": ["mtw:verify:ci"], "evidence": "published", "pr_states": ["OPEN"]},
        "verify:awaiting_merge": {"wait": "merge", "failure": False,
                                  "requires": ["mtw:verify:ci"], "evidence": "published", "pr_states": ["OPEN", "MERGED"]},
    },
}


def scope_digest(config):
    values = [config[k] for k in ("workspace", "project", "repository", "branch")]
    return hashlib.sha256(json.dumps(values, separators=(",", ":")).encode()).hexdigest()[:16]


def canonical_text(value):
    """Windows CLI stdin may store CRLF; that is not an ownership or content change."""
    return value.replace("\r\n", "\n") if isinstance(value, str) else value


def control_description(scope):
    return f"MTW_NATIVE_CONTROL {scope}\nMultica native dispatch state; not a business Bug. Managed by this installation."


def matches_control(item, control, project, scope):
    return (item.get("id") == control and item.get("project_id") == project
            and canonical_text(item.get("description")) == control_description(scope)
            and item.get("status") in CONTROL_ALLOWED_STATUSES and not item.get("assignee_id"))


def _label_names(issue):
    labels = issue.get("labels") or []
    metadata = issue.get("metadata") or {}
    if not isinstance(labels, list) or not isinstance(metadata, dict):
        return None, None
    if any(not isinstance(label, dict) or not isinstance(label.get("name"), str) for label in labels):
        return None, None
    return {label["name"] for label in labels}, metadata


def qa_bug_source_valid(issue, qa_ids, scope, project):
    """Installation/test specification; native workers enforce this with CLI reads."""
    names, metadata = _label_names(issue)
    if names is None:
        return False
    return (issue.get("project_id") == project
            and {"mtw:type:bug", QA_BUG_SOURCE_LABEL}.issubset(names)
            and not names.intersection({"mtw:type:qa-session", CI_REPAIR_LABEL, CONTROL_LABEL, QA_OPTIMIZATION_LABEL, FEATURE_LABEL, PR_MERGE_LABEL, ISSUE_BUG_SOURCE_LABEL})
            and issue.get("creator_type") == "agent"
            and issue.get("creator_id") in qa_ids
            and metadata.get("mtw_native_scope") == scope)


def branch_ci_grant(lines):
    markers = [line.removeprefix(BRANCH_CI_GRANT) for line in lines if line.startswith(BRANCH_CI_GRANT)]
    if not markers:
        return "deny"
    if len(markers) != 1 or markers[0] not in CI_DELIVERY:
        raise ValueError("Invalid Verify branch CI authorization")
    return markers[0]


def optimization_grant(lines):
    values = [line.removeprefix(OPTIMIZATION_GRANT) for line in lines if line.startswith(OPTIMIZATION_GRANT)]
    deny = dict(commit="deny", push="deny", merge="deny")
    if not values:
        return deny
    if len(values) != 1:
        raise ValueError("Conflicting optimization authorization")
    value = json.loads(values[0])
    if not isinstance(value, dict) or set(value) != set(deny) or any(v not in ("allow", "deny") for v in value.values()):
        raise ValueError("Invalid optimization authorization")
    return value


def qa_finding_source_valid(issue, qa_ids, scope, project):
    names, metadata = _label_names(issue)
    if names is None:
        return False
    return (issue.get("project_id") == project
            and len(names.intersection(QA_FINDING_TYPES)) == 1
            and QA_BUG_SOURCE_LABEL in names
            and not names.intersection({"mtw:type:qa-session", CI_REPAIR_LABEL, CONTROL_LABEL, FEATURE_LABEL, PR_MERGE_LABEL, ISSUE_BUG_SOURCE_LABEL})
            and issue.get("creator_type") == "agent"
            and issue.get("creator_id") in qa_ids
            and metadata.get("mtw_native_scope") == scope)


def issuebot_source_valid(issue, issue_ids, scope, project):
    """Validate an Issuebot-created work item (bug, feature, or optimization) with mtw:source:issuebot."""
    names, metadata = _label_names(issue)
    if names is None:
        return False
    return (issue.get("project_id") == project
            and len(names.intersection(ISSUEBOT_TYPES)) == 1
            and ISSUE_BUG_SOURCE_LABEL in names
            and not names.intersection({"mtw:type:qa-session", CI_REPAIR_LABEL, CONTROL_LABEL, PR_MERGE_LABEL, QA_BUG_SOURCE_LABEL})
            and issue.get("creator_type") == "agent"
            and issue.get("creator_id") in issue_ids
            and metadata.get("mtw_native_scope") == scope)


def work_item_source_valid(issue, qa_ids, issue_ids, scope, project):
    """Accept strictly paired QAbot or Issuebot origins for automated Dev->Review->Verify intake."""
    return (qa_finding_source_valid(issue, qa_ids, scope, project)
            or issuebot_source_valid(issue, issue_ids, scope, project))


def branch_ci_failures(config, tip, runs, *, complete, known_heads=()):
    """Read-only specification for a fully paginated GitHub snapshot, before job triage."""
    if not complete or not isinstance(runs, list) or not isinstance(tip, str) or not re.fullmatch(r"[0-9a-f]{40}", tip):
        raise ValueError("Incomplete branch CI snapshot")
    repo = config["repository"].removeprefix("github.com/").lower()
    rule = POLICY["ci_repair"]
    latest = {}
    for run in runs:
        if not isinstance(run, dict):
            raise ValueError("Invalid branch CI run")
        if (run.get("event") != rule["event"] or run.get("head_branch") != config["branch"]
                or run.get("head_sha") != tip):
            continue
        for key in ("repository", "head_repository"):
            source = run.get(key)
            if not isinstance(source, dict) or not isinstance(source.get("full_name"), str):
                raise ValueError("Missing branch CI repository")
        if any(run[k]["full_name"].lower() != repo for k in ("repository", "head_repository")):
            continue
        if not all(type(run.get(k)) is int and run[k] > 0 for k in ("workflow_id","id","run_number","run_attempt")):
            raise ValueError("Invalid branch CI identity")
        key = run["workflow_id"]
        order = (run["run_number"], run["run_attempt"])
        prior = latest.get(key)
        if prior and prior[0] == order and prior[1] != run:
            raise ValueError("Conflicting branch CI attempt")
        if not prior or order > prior[0]:
            latest[key] = (order, run)
    if tip in known_heads or any(run.get("status") != rule["status"] for _, run in latest.values()):
        return []
    return [run for _,run in latest.values() if run.get("conclusion") == rule["conclusion"]]


def verify_merge_grant(lines):
    markers = [line for line in lines if line.startswith(VERIFY_MERGE)]
    if markers not in ([VERIFY_MERGE + "allow"], [VERIFY_MERGE + "deny"]):
        raise ValueError("Upgrade/authorize Verify merge policy before dispatch")
    return markers[0] == VERIFY_MERGE + "allow"


def ci_settings(mode, checks):
    """Validate the administrator's exact check names before embedding the policy."""
    if mode not in CI_MODES or not isinstance(checks, list):
        raise ValueError("Invalid --ci-mode or --ci-check list")
    if (mode == "configured") != bool(checks):
        raise ValueError("仅 configured 模式需要至少一个 --ci-check 检查名")
    if any(not isinstance(name, str) or not name or not name.isprintable() or name != name.strip()
           for name in checks) or len(set(checks)) != len(checks):
        raise ValueError("--ci-check 须为不重复的完整检查名，不能含控制字符或首尾空格")
    return dict(ci_mode=mode, ci_checks=sorted(checks))


def base_drift_action(ci_mode, *, same_base, base_is_ancestor, clean_merge=None,
                      mergeable=None, merge_state=None, is_ci_repair=False):
    """Spec for deciding whether a target-branch advance invalidates a candidate or PR.

    - Any non-ancestor base means history rewrite -> human.
    - ci-repair before first publish pins exact failing SHA -> human on advance.
    - strict mode requires target TIP == BASE -> outdated on advance.
    - configured / verify-only allow clean fast-forward advance when no merge conflict
      or GitHub BEHIND/DIRTY block exists; post-merge stage-2 verifies MERGED and TIP.
    """
    if base_is_ancestor is not True:
        return "human"
    if same_base is True:
        return "ok"
    if is_ci_repair is True:
        return "human"
    if ci_mode == "strict":
        return "outdated"
    if ci_mode not in ("configured", "verify-only"):
        return "human"
    if mergeable is not None or merge_state is not None:
        if mergeable == "UNKNOWN" or merge_state == "UNKNOWN":
            return "wait"
        if mergeable == "CONFLICTING" or merge_state in ("DIRTY", "BEHIND"):
            return "outdated"
        if mergeable != "MERGEABLE":
            return "human"
        return "outdated" if clean_merge is False else "ok"
    if clean_merge is True:
        return "ok"
    if clean_merge is False:
        return "outdated"
    return "human"


def ci_decision(settings, rows, *, current, protected=False):
    """Spec for a complete, current PR check snapshot. Strict rows are required checks only."""
    mode = settings["ci_mode"]
    expected = ci_settings(mode, settings["ci_checks"])["ci_checks"]
    if current is not True:
        return "outdated"
    if mode == "verify-only":
        return "not_requested"
    if mode == "strict" and protected is not True:
        return "human"
    if rows is None:
        return "retry"
    if not isinstance(rows, list) or not rows or any(
            not isinstance(row, dict) or not isinstance(row.get("name"), str) or not row["name"]
            or not isinstance(row.get("state"), str) for row in rows):
        return "human"
    names = [row["name"] for row in rows]
    if any(names.count(name) != 1 for name in expected):
        return "human"
    states = {row.get("state") for row in rows}
    if states & {"FAILURE", "ERROR", "CANCELLED", "TIMED_OUT", "ACTION_REQUIRED", "STARTUP_FAILURE"}:
        return "reject"
    if states & {"PENDING", "QUEUED", "IN_PROGRESS", "WAITING", "REQUESTED"}:
        return "awaiting_ci"
    return "pass" if states == {"SUCCESS"} else "human"


def merge_slot_action(metadata, candidate, *, ready=False, terminal=False, settled=False):
    """Specification for Dispatch's single-writer CONTROL protocol, not a runtime scheduler.

    ready includes all CI, approval, policy and live version checks. settled means
    the exact merge is confirmed or the ticket was consumed without a request.
    """
    fields = {"scope", "issue", "pr", "commit", "base", "ticket", "verify"}
    if (not isinstance(metadata, dict) or not isinstance(candidate, dict) or set(candidate) != fields
            or type(candidate["pr"]) is not int or candidate["pr"] < 1
            or any(not isinstance(candidate[k], str) or not candidate[k].strip() for k in fields - {"pr"})
            or candidate["scope"] != metadata.get("mtw_native_scope")):
        return "hold"
    if MERGE_SLOT_KEY not in metadata:
        return "reserve" if ready is True and not terminal and not settled else "wait"
    raw = metadata[MERGE_SLOT_KEY]
    try:
        current = json.loads(raw) if isinstance(raw, str) else None
    except ValueError:
        return "hold"
    if current != candidate or type(current["pr"]) is not int:
        return "hold"
    if terminal is True and settled is True:
        return "release"
    return "resume" if ready is True and not terminal and not settled else "hold"


def qa_deploy_action(*, available, matched, deploy_state="unknown", wait_count=0, elapsed_seconds=0):
    """Spec for QA/Dispatch deploy-sync gating before or during a QA session."""
    if available is not True:
        return "human"
    if matched is True:
        return "ready"
    if (deploy_state in {"pending", "queued", "in_progress", "waiting", "requested", "rolling"}
            and type(wait_count) is int and 0 <= wait_count < POLICY["qa_deploy_wait_budget"]
            and isinstance(elapsed_seconds, (int, float)) and type(elapsed_seconds) is not bool
            and 0 <= elapsed_seconds < POLICY["qa_deploy_wait_seconds"]):
        return "awaiting_deploy"
    return "human"


def is_metadata_only_paths(paths):
    """Return True when paths is a non-empty list of repo-relative paths strictly inside .mtw/."""
    if not isinstance(paths, (list, tuple)) or not paths:
        return False
    for raw in paths:
        if not isinstance(raw, str) or not raw.strip():
            return False
        norm = raw.replace("\\", "/")
        if norm.startswith("/") or (len(norm) >= 2 and norm[1] == ":"):
            return False
        while norm.startswith("./"):
            norm = norm[2:]
        parts = [p for p in norm.split("/") if p]
        if len(parts) < 2 or parts[0] != ".mtw" or ".." in parts:
            return False
    return True


def post_merge_plan(*, pr_state, base, commit, head, merged, base_is_ancestor, in_target,
                    published_verified, ci_passed, commit_tree=None, merged_tree=None):
    """Dispatch decision after a valid awaiting_merge handoff, including recovery.

    When a merge commit preserves the exact tree SHA of the already-verified head commit
    (e.g. `gh pr merge --merge` onto an unchanged base), it settles directly as fast_forward
    instead of scheduling a redundant stage-2 re-verification run.
    """
    if pr_state == "OPEN":
        return {"action": "wait"}
    shas = (base, commit, head, merged)
    if (pr_state != "MERGED" or any(value is not True for value in
                                    (base_is_ancestor, in_target, published_verified, ci_passed))
            or not all(isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{40}([0-9a-f]{24})?", sha)
                       and sha.strip("0") for sha in shas)
            or len({len(sha) for sha in shas}) != 1 or head != commit or base in (commit, merged)):
        return {"action": "human"}
    same_tree = False
    if commit_tree is not None or merged_tree is not None:
        trees = (commit_tree, merged_tree)
        if (not all(isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{40}([0-9a-f]{24})?", sha)
                    and sha.strip("0") for sha in trees)
                or len({len(sha) for sha in (*shas, *trees)}) != 1):
            return {"action": "human"}
        same_tree = merged_tree == commit_tree
    kind = "fast_forward" if (merged == commit or same_tree) else "new_commit"
    result = dict(POLICY["post_merge"][kind], action=kind)
    if same_tree and merged != commit:
        result["same_tree"] = True
    return result


MERGE_TRANSITIONS = {
    "verify:merged": {"status": "done", "stage": None, "failure": False,
                      "requires": [PR_MERGE_STAGE], "evidence": "merged", "pr_states": ["MERGED"]},
    "verify:outdated": {"status": "todo", "stage": None, "failure": False,
                       "requires": [PR_MERGE_STAGE]},
    "verify:awaiting_ci": {"wait": "ci", "failure": False, "requires": [PR_MERGE_STAGE],
                          "evidence": "pr_request", "pr_states": ["OPEN"]},
    "verify:awaiting_merge": {"wait": "merge", "failure": False, "requires": [PR_MERGE_STAGE],
                             "evidence": "pr_request", "pr_states": ["OPEN", "MERGED"]},
    "verify:reject": {"status": "todo", "stage": None, "failure": True,
                     "requires": [PR_MERGE_STAGE]},
}


PR_REQUEST_RE = re.compile(
    r"^MTW_PR_REQUEST\s+(?P<repo>[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)#(?P<number>[1-9][0-9]*)\s+"
    r"(?P<base>\S+)\s+(?P<head>[0-9a-f]{40})\s+(?P<nonce>\S+)\s*$",
    re.MULTILINE,
)


def parse_pr_request(description):
    """Parse the unique machine-readable MTW_PR_REQUEST line, or return None."""
    if not isinstance(description, str):
        return None
    matches = list(PR_REQUEST_RE.finditer(description))
    return matches[0].groupdict() if len(matches) == 1 else None


def pr_merge_request_valid(issue, *, tech_lead_id, scope, project, repository, branch):
    """Specification for a human tech-lead merge-request ticket; not a scheduler."""
    names, metadata = _label_names(issue)
    if names is None or issue.get("project_id") != project:
        return False
    if names & (SOURCE_LABELS | {CONTROL_LABEL, "mtw:type:qa-session"}):
        return False
    if (names & PR_TYPE_LABELS) != {PR_MERGE_LABEL}:
        return False
    if issue.get("creator_type") != "member" or issue.get("creator_id") != tech_lead_id:
        return False
    if metadata.get("mtw_native_scope") != scope:
        return False
    if issue.get("blocked_count") or "mtw:need-human" in names:
        return False
    request = parse_pr_request(issue.get("description") or "")
    if not request or not isinstance(repository, str):
        return False
    expected_repo = repository.removeprefix("github.com/").lower()
    return bool(request["repo"].lower() == expected_repo
                and request["base"] == branch
                and re.fullmatch(r"[0-9a-f]{40}", request["head"]) is not None
                and request["head"].strip("0"))


def transition(role, result, attempts=0, *, stage=None, pr_state=None):
    """Executable specification of the policy embedded in the coordinator instructions."""
    if result in {"human", "quota", "retry"}:
        return dict(action=result, attempts=attempts)
    table = MERGE_TRANSITIONS if stage == PR_MERGE_STAGE else POLICY["transitions"]
    rule = table.get(role + ":" + result)
    expected_role = POLICY["stage_roles"].get(stage) if stage is not None else role
    if (rule is None or expected_role != role or (stage is None and role in ("review", "verify"))
            or ("requires" in rule and stage not in rule["requires"])
            or (pr_state is not None and "pr_states" in rule and pr_state not in rule["pr_states"])):
        return dict(action="human", attempts=attempts)
    count = attempts + int(rule["failure"])
    if count >= POLICY["failure_budget"]:
        return dict(action="human", attempts=count)
    return dict(rule, action="wait" if "wait" in rule else "handoff", attempts=count)
