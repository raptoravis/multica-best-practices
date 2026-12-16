"""Compile the native Agent's policy. This module is installation/test code, never a scheduler."""

import hashlib
import json

PROTOCOL = 1
QA_BUG_SOURCE_LABEL = "source:qabot"
BOT_PAUSE_MARKER = "MTW_NATIVE_BOT_PAUSE 1"
BOT_PAUSE_PREFIX = "mtw_dispatch_pause."
POLICY = {
    "qa_bug_source_label": QA_BUG_SOURCE_LABEL,
    "failure_budget": 3, "infrastructure_retry_budget": 3,
    "claim_grace_seconds": 120, "claim_absence_reads": 3,
    "uncertain_claim_budget": 3,
    "silent_run_seconds": 2700, "missing_report_grace_seconds": 60,
    "retry_cooldown_seconds": 2700, "rejection_cooldown_seconds": 60,
    "quota_reset_timezone": "Asia/Shanghai", "quota_reset_time": "00:05",
    "max_writes_per_pass": 20,
    "transitions": {
        "qa:done": {"status": "done", "stage": None, "failure": False},
        "dev:review": {"status": "in_review", "stage": "review:pending", "failure": False},
        "dev:fail": {"status": "todo", "stage": None, "failure": True},
        "review:approved": {"status": "in_review", "stage": "verify:stage-1", "failure": False, "evidence": "review"},
        "review:reject": {"status": "todo", "stage": None, "failure": True},
        "review:outdated": {"status": "todo", "stage": None, "failure": False},
        "verify:passed": {"status": "done", "stage": None, "failure": False, "evidence": "verified"},
        "verify:reject": {"status": "todo", "stage": None, "failure": True},
        "verify:regression": {"status": "todo", "stage": None, "failure": True, "add": "regression"},
        "verify:outdated": {"status": "todo", "stage": None, "failure": False},
        "verify:reverify": {"status": "in_review", "stage": "verify:stage-2", "failure": False},
        "verify:awaiting_merge": {"wait": "merge", "failure": False},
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
            and {"type:bug", QA_BUG_SOURCE_LABEL}.issubset(names)
            and "type:qa-session" not in names
            and issue.get("creator_type") == "agent"
            and issue.get("creator_id") in qa_ids
            and metadata.get("mtw_native_scope") == scope)


def transition(role, result, attempts=0):
    """Executable specification of the policy embedded in the coordinator instructions."""
    if result in {"human", "quota", "retry"}:
        return dict(action=result, attempts=attempts)
    rule = POLICY["transitions"].get(role + ":" + result)
    if rule is None:
        return dict(action="human", attempts=attempts)
    count = attempts + int(rule["failure"])
    if count >= POLICY["failure_budget"]:
        return dict(action="human", attempts=count)
    return dict(rule, action="wait" if "wait" in rule else "handoff", attempts=count)
