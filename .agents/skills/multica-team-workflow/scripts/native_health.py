"""One-shot native health inspection and explicit pause protection; never a poller."""

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from multica_api import check_scope, cli
from native import native_agents, native_state
from feature_catalog import catalog_summary
from native_autopilots import plan_rules
from native_contract import MERGE_SLOT_KEY, canonical_text, scope_digest
from resources import save
from setup_workflow import matches_scope

TERMINAL = {"completed", "failed", "skipped", "cancelled", "canceled", "timed_out"}


def quota_failure(reason):
    return any(word in (reason or "").lower() for word in ("usage limit", "resource_exhausted", "quota exceeded"))


def health_summary(state, plans, histories, metadata, now=None):
    now = now or datetime.now(timezone.utc)
    result = dict(observed_at=now.isoformat(), operator_hold=state.get("operator_hold") or metadata.get("mtw_native_operator_hold"),
                  merge_slot_held=MERGE_SLOT_KEY in metadata, lanes={})
    pending = dispatch_pending = 0
    blockers = []
    for lane, plan in plans.items():
        ap = plan["data"]["autopilot"]
        rows = histories[lane]
        latest = max(rows, key=lambda row: (row["created_at"], row["id"])) if rows else None
        # Skipped/cancelled runs do not prove that a provider accepted work.
        terminal = [row for row in rows if row["status"] in {"completed", "failed"}]
        settled = max(terminal, key=lambda row: (row["created_at"], row["id"])) if terminal else None
        outstanding = sum(row["status"] not in TERMINAL for row in rows)
        pending += outstanding
        if lane != "scan":
            dispatch_pending += outstanding
        heartbeat = metadata.get("mtw_native_heartbeat" if lane == "dev" else f"mtw_native_{lane}_heartbeat")
        # CONTROL survives handover. Only runs of this exact rule can establish
        # when its own heartbeats could have started.
        first_completed = min((row["created_at"] for row in terminal if row["status"] == "completed"), default=None)
        age = None
        if isinstance(heartbeat, str) and first_completed:
            try:
                stamp = datetime.fromisoformat(heartbeat.replace("Z", "+00:00"))
                start = datetime.fromisoformat(first_completed.replace("Z", "+00:00"))
                if start <= stamp <= now:
                    age = (now - stamp).total_seconds()
            except (ValueError, TypeError):
                pass
        error = settled.get("failure_reason") if settled and settled["status"] == "failed" else None
        if error:
            blockers.append("provider_quota:" + lane if quota_failure(error) else "latest_run_failed:" + lane)
        read_only = lane == "scan" and state.get("scan_git_authorization", {}).get("publish") == "deny"
        if ap["status"] == "active" and not first_completed:
            blockers.append("awaiting_completed_run:" + lane)
        stale_after = {"dev": 900, "ci": 1800}.get(lane, 5400)
        if ap["status"] == "active" and not read_only and (age is None or age > stale_after):
            blockers.append("missing_or_stale_heartbeat:" + lane)
        result["lanes"][lane] = dict(status=ap["status"], runs=len(rows), pending_or_running=outstanding,
            latest_status=latest["status"] if latest else None, latest_error=error,
            latest_terminal_status=settled["status"] if settled else None,
            latest_run_id=latest["id"] if latest else None, heartbeat=heartbeat, heartbeat_age_seconds=age)
    if dispatch_pending > 2:
        blockers.append("dispatch_backlog")
    result.update(pending_or_running=pending, blockers=blockers,
        status="paused" if all(p["data"]["autopilot"]["status"] == "paused" for p in plans.values()) else "degraded" if blockers or result["operator_hold"] else "active")
    return result


def inspect(home, *, hold=False, protect=False, apply=False):
    home = Path(home).expanduser().resolve()
    if apply and (home / "admin-switch.json").exists():
        raise ValueError("管理员切换中，不能修改自动化")
    if (home / "cleanup-state.json").exists():
        raise ValueError("Cleanup is in progress")
    state = native_state(home)
    check_scope(state)
    user = cli("user", "profile", "get")
    if user["id"] != state.get("owner"):
        raise ValueError("Use the original administrator's native cache and account")
    nodes = native_agents(state)
    node = nodes[0]
    scan = next((n for n in nodes if n.get("role") == "Scanbot"), None)

    def identity():
        agent = cli("agent", "get", node["agent_id"])
        if (agent.get("id") != node["agent_id"] or agent.get("name") != node["agent_name"]
                or agent.get("owner_id") != user["id"] or agent.get("runtime_id") != state["bindings"][node["agent_name"]]
                or not matches_scope(state, agent, "dispatch")):
            raise ValueError("Native Dispatch identity changed")
        if scan:
            current = cli("agent", "get", scan["agent_id"])
            if (current.get("id") != scan["agent_id"] or current.get("name") != scan["agent_name"]
                    or current.get("owner_id") != user["id"] or current.get("runtime_id") != state["bindings"][scan["agent_name"]]
                    or not matches_scope(state, current, "scan")):
                raise ValueError("Native Scanbot identity changed")
        item = cli("issue", "get", state["control_issue"])
        metadata = item.get("metadata") or {}
        description = "MTW_NATIVE_CONTROL " + scope_digest(state) + "\nMultica native dispatch state; not a business Bug. Managed by this installation."
        if (item.get("id") != state["control_issue"] or item.get("project_id") != state["project"]
                or canonical_text(item.get("description")) != description
                or metadata.get("mtw_native_scope") != scope_digest(state) or metadata.get("mtw_dispatcher_id") != node["agent_id"]):
            raise ValueError("Native control identity changed")
        return metadata

    metadata = identity()
    dispatch = cli("agent", "get", node["agent_id"])
    runtime_guard = "MTW_NATIVE_DISPATCH_GUARDS 1" in (dispatch.get("instructions") or "").splitlines()
    plans = plan_rules(home, state, state, cli)
    if not plans["ci"]["id"] and not state.get("ci_autopilot_id"):
        del plans["ci"]  # Older installations have no CI repair lane.
    if not scan and not plans["scan"]["id"]:
        del plans["scan"]  # Preserve read-only inspection and holds for older installations.
    histories = {}
    for lane, plan in plans.items():
        if not plan["data"]:
            raise ValueError(f"Missing native automation: {lane}")
        rows = []
        while True:
            page = cli("autopilot", "runs", plan["id"], "--limit", "100", "--offset", str(len(rows)))
            batch = page["runs"]
            if (any(row.get("autopilot_id") != plan["id"] for row in batch)
                    or (not batch and len(rows) < page["total"])):
                raise ValueError("Incomplete or mismatched native execution history")
            rows.extend(batch)
            if len({row["id"] for row in rows}) != len(rows):
                raise ValueError("Duplicate native execution history page")
            if len(rows) >= page["total"]:
                break
        histories[lane] = rows
    summary = health_summary(state, plans, histories, metadata)
    if scan:
        try:
            catalog = catalog_summary(state)
        except (ValueError, OSError, RuntimeError, subprocess.TimeoutExpired):
            catalog = dict(status="unverified")
        lane = summary["lanes"]["scan"]
        lane["catalog"] = catalog
        lane["publish"] = state.get("scan_git_authorization", {}).get("publish")
        if catalog["status"] != "valid" and lane["status"] == "active" and lane["publish"] != "deny":
            summary["blockers"].append("scan_catalog:" + catalog["status"])
            summary["status"] = "degraded"
    summary.update(runtime_guard_installed=runtime_guard,
                   queue_protection="read_on_next_guarded_run" if runtime_guard else "requires_dispatch_instruction_upgrade")
    reasons = [b for b in summary["blockers"] if b.startswith("provider_quota:") or b == "dispatch_backlog"]
    should_pause = hold or bool(protect and reasons)
    summary.update(pause_requested=should_pause, apply=apply)
    if should_pause and apply:
        identity()
        hold_value = "optimization" if hold else state.get("operator_hold") or metadata.get("mtw_native_operator_hold") or "protection"
        state["operator_hold"] = hold_value
        save(home / "native.json", state)  # Persist intent before a request can lose its response.
        cli("issue", "metadata", "set", state["control_issue"], "--key", "mtw_native_operator_hold", "--type", "string", "--value", hold_value)
        if identity().get("mtw_native_operator_hold") != hold_value:
            raise ValueError("Operator hold was not confirmed; pause intent remains in the cache")
        paused_here = []
        for lane, plan in plans.items():
            fresh = plan_rules(home, state, state, cli)[lane]["data"]["autopilot"]
            identity()
            if fresh["status"] == "active":
                cli("autopilot", "update", fresh["id"], "--status", "paused")
                paused_here.append(fresh["id"])
            if cli("autopilot", "get", fresh["id"])["autopilot"]["status"] != "paused":
                raise ValueError("Autopilot pause not confirmed; re-inspect before proceeding")
        cli("issue", "metadata", "set", state["control_issue"], "--key", "mtw_native_activation", "--type", "string", "--value", "paused")
        # Keep historical Run evidence; observed pause is not a new execution heartbeat.
        activation = dict(state.get("activation", {}))
        activation["status"] = "quota_blocked" if (not hold and any(r.startswith("provider_quota:") for r in reasons)) or activation.get("status") == "quota_blocked" else "paused"
        if activation["status"] == "quota_blocked":
            if plans["dev"]["id"] in paused_here:
                activation["paused_dispatch_autopilot_id"] = plans["dev"]["id"]
            if scan and plans["scan"]["id"] in paused_here:
                activation["paused_scan_autopilot_id"] = plans["scan"]["id"]
            if "ci" in plans and plans["ci"]["id"] in paused_here:
                activation["paused_ci_autopilot_id"] = plans["ci"]["id"]
            activation["paused_qa_autopilot_ids"] = sorted(set(activation.get("paused_qa_autopilot_ids", [])) | {p for p in paused_here if p == plans["qa"]["id"]})
        state["activation"] = activation
        state.pop("paused_for_update_ids", None)
        state.pop("paused_for_update", None)
        state["pause_protection"] = dict(observed_at=summary["observed_at"], reasons=reasons, paused_here=paused_here)
        save(home / "native.json", state)
        summary["status"] = "paused"
        summary["operator_hold"] = state.get("operator_hold")
        for data in summary["lanes"].values():
            data["status"] = "paused"
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", required=True)
    parser.add_argument("--hold", action="store_true", help="Keep managed automations paused for optimization")
    parser.add_argument("--protect", action="store_true", help="Pause managed rules on observed quota failures or >2 outstanding dispatch runs")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(inspect(args.state_dir, hold=args.hold, protect=args.protect, apply=args.apply), ensure_ascii=False, indent=2))
    except (ValueError, RuntimeError, OSError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
