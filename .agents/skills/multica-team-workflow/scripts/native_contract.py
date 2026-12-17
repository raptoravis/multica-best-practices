"""Compile the native Agent's policy. This module is installation/test code, never a scheduler."""

import hashlib
import json
import re

PROTOCOL = 1
DELIVERY_MARKER = "MTW_NATIVE_PRECOMMIT 2"
CI_MARKER = "MTW_NATIVE_CI_POLICY 1"
VERIFY_MERGE = "MTW_VERIFY_MERGE "
CI_MODES = ("configured", "strict", "verify-only")
LABEL_PREFIX = "mtw:"
QA_BUG_SOURCE_LABEL = "mtw:source:qabot"
CI_REPAIR_LABEL = "mtw:type:ci-repair"
BRANCH_CI_MARKER = "MTW_NATIVE_BRANCH_CI 1"
BRANCH_CI_GRANT = "MTW_VERIFY_BRANCH_CI "
CI_DELIVERY = ("deny", "manual", "auto")
CONTROL_LABEL = "mtw:type:dispatch-control"
CONTROL_STATUS = "cancelled"
CONTROL_ALLOWED_STATUSES = frozenset({CONTROL_STATUS, "blocked"})
WORKFLOW_LABELS = frozenset({
    QA_BUG_SOURCE_LABEL, CONTROL_LABEL, CI_REPAIR_LABEL, "mtw:type:bug", "mtw:type:qa-session",
    "mtw:regression", "mtw:need-human", "mtw:quota-retry", "mtw:review:pending",
    "mtw:verify:stage-1", "mtw:verify:deliver", "mtw:verify:ci", "mtw:verify:stage-2",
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
    },
    "stage_inputs": {
        "mtw:review:pending": "mtw_candidate", "mtw:verify:stage-1": "mtw_reviewed",
        "mtw:verify:deliver": "mtw_tested", "mtw:verify:ci": "mtw_published",
        "mtw:verify:stage-2": "mtw_published",
    },
    "managed_labels": sorted(WORKFLOW_LABELS),
    "qa_bug_source_label": QA_BUG_SOURCE_LABEL,
    "failure_budget": 3, "infrastructure_retry_budget": 3,
    "claim_grace_seconds": 120, "claim_absence_reads": 3,
    "uncertain_claim_budget": 3,
    "silent_run_seconds": 2700, "missing_report_grace_seconds": 60,
    "retry_cooldown_seconds": 2700, "rejection_cooldown_seconds": 60,
    "quota_reset_timezone": "Asia/Shanghai", "quota_reset_time": "00:05",
    "max_writes_per_pass": 20,
    "qa_parallel_max_writes_per_pass": 36,
    "ci_repair": {"label": CI_REPAIR_LABEL, "event": "push", "status": "completed",
                  "conclusion": "failure", "origin": "mtw_ci_origin", "intake": "mtw_native_ci_intake"},
    "post_merge": {
        "fast_forward": {"status": "done", "stage": None, "evidence": "mtw_fast_forward"},
        "new_commit": {"status": "in_review", "stage": "mtw:verify:stage-2", "evidence": "mtw_merged"},
    },
    "transitions": {
        "qa:done": {"status": "done", "stage": None, "failure": False},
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


def qa_bug_source_valid(issue, qa_ids, scope, project):
    """Installation/test specification; native workers enforce this with CLI reads."""
    labels = issue.get("labels") or []
    metadata = issue.get("metadata") or {}
    if not isinstance(labels, list) or not isinstance(metadata, dict):
        return False
    if any(not isinstance(label, dict) or not isinstance(label.get("name"), str) for label in labels):
        return False
    names = {label["name"] for label in labels}
    return (issue.get("project_id") == project
            and {"mtw:type:bug", QA_BUG_SOURCE_LABEL}.issubset(names)
            and not names.intersection({"mtw:type:qa-session", CI_REPAIR_LABEL})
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


def post_merge_plan(*, pr_state, base, commit, head, merged, base_is_ancestor, in_target,
                    published_verified, ci_passed):
    """Dispatch decision after a valid awaiting_merge handoff, including recovery."""
    if pr_state == "OPEN":
        return {"action": "wait"}
    shas = (base, commit, head, merged)
    if (pr_state != "MERGED" or any(value is not True for value in
                                    (base_is_ancestor, in_target, published_verified, ci_passed))
            or not all(isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{40}([0-9a-f]{24})?", sha)
                       and sha.strip("0") for sha in shas)
            or len({len(sha) for sha in shas}) != 1 or head != commit or base in (commit, merged)):
        return {"action": "human"}
    kind = "fast_forward" if merged == commit else "new_commit"
    return dict(POLICY["post_merge"][kind], action=kind)


def transition(role, result, attempts=0, *, stage=None, pr_state=None):
    """Executable specification of the policy embedded in the coordinator instructions."""
    if result in {"human", "quota", "retry"}:
        return dict(action=result, attempts=attempts)
    rule = POLICY["transitions"].get(role + ":" + result)
    expected_role = POLICY["stage_roles"].get(stage) if stage is not None else role
    if (rule is None or expected_role != role or (stage is None and role in ("review", "verify"))
            or ("requires" in rule and stage not in rule["requires"])
            or (pr_state is not None and "pr_states" in rule and pr_state not in rule["pr_states"])):
        return dict(action="human", attempts=attempts)
    count = attempts + int(rule["failure"])
    if count >= POLICY["failure_budget"]:
        return dict(action="human", attempts=count)
    return dict(rule, action="wait" if "wait" in rule else "handoff", attempts=count)
