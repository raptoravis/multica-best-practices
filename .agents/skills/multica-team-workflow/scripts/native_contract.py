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
CONTROL_LABEL = "mtw:type:dispatch-control"
WORKFLOW_LABELS = frozenset({
    QA_BUG_SOURCE_LABEL, CONTROL_LABEL, "mtw:type:bug", "mtw:type:qa-session",
    "mtw:regression", "mtw:need-human", "mtw:quota-retry", "mtw:review:pending",
    "mtw:verify:stage-1", "mtw:verify:deliver", "mtw:verify:ci", "mtw:verify:stage-2",
    *(f"mtw:attempt:{n}" for n in range(4)),
})
BOT_PAUSE_MARKER = "MTW_NATIVE_BOT_PAUSE 1"
BOT_PAUSE_PREFIX = "mtw_dispatch_pause."
POLICY = {
    "delivery_marker": DELIVERY_MARKER,
    "ci_marker": CI_MARKER,
    "merge_role": "verify",
    "merge_stage": "mtw:verify:ci",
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
            and "mtw:type:qa-session" not in names
            and issue.get("creator_type") == "agent"
            and issue.get("creator_id") in qa_ids
            and metadata.get("mtw_native_scope") == scope)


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
        return "retry"
    return "pass" if states == {"SUCCESS"} else "human"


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
