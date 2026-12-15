"""One supervised dispatcher per project. Keep state on durable local storage."""

import argparse
import json
import re
import subprocess
import sys
import time
import uuid
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

from multica_api import check_scope, cli, issues, labels, load, meta, profile, put, tags
from provision import INACTIVE
from setup_workflow import matches_scope, WORKFLOW_VERSION

TERMINAL = {"failed", "completed", "cancelled", "canceled", "timed_out"}
OUTCOMES = {
    "qa": {"done"},
    "dev": {"review", "fail"},
    "review": {"approved", "reject", "outdated"},
    "verify": {"passed", "reject", "regression", "outdated"},
}
QUOTA = re.compile(
    r"\b429\b|quota[ _-]?(?:exceeded|exhausted)|insufficient[ _-]balance|rate[ _-]limit|usage limit",
    re.I,
)
NOT_FOUND = re.compile(r"\b404\b|not found", re.I)


def role_of(item):
    if {"type:qa-session", "type:bug"} <= tags(item):
        return None
    if "type:qa-session" in tags(item):
        return "qa"
    if "type:bug" in tags(item):
        if "review:pending" in tags(item):
            return "review"
        if item["status"] == "in_review":
            owner = item.get("assignee_id")
            ticket = meta(item, "ticket")
            reviewed = meta(item, "reviewed")
            if owner and ticket.endswith("." + owner):
                # Approval can arrive before the run finishes, including on migrated issues.
                parts = ticket.split(".")
                if len(parts) == 4 and parts[2] in ("review", "verify"):
                    return parts[2]
                if reviewed.startswith(ticket + ":"):
                    return "review"  # old three-part ticket
            return "verify" if reviewed else "review"
        return "dev"


def attempts(item):
    values = [int(tag[8:]) for tag in tags(item) if re.fullmatch(r"attempt:\d+", tag)]
    return max(values, default=0)


def transition(item, role, result):
    count = attempts(item) + (result in {"fail", "reject", "regression"})
    status = "in_review" if role in {"review", "verify"} else "todo"
    add, remove = set(), {"quota-retry"}
    if result in {"done", "passed"}:
        status = "done"
    elif result in {"review", "approved"}:
        status = "in_review"
    elif result in {"fail", "reject", "regression", "outdated"}:
        status = "todo"
        if result == "regression":
            add.add("regression")
    elif result == "quota":
        add.add("quota-retry")
    if count >= 3 or result == "human":
        status = "in_progress"
        add.add("need-human")
    if role != "qa":
        add.add(f"attempt:{min(count, 3)}")
        remove.update(f"attempt:{n}" for n in range(4))
        remove.update({"verify:stage-1", "verify:stage-2"})
        remove.add("review:pending")
        if status == "in_review":
            if result == "review" or (role == "review" and result != "approved"):
                add.add("review:pending")
            else:
                add.add("verify:stage-2" if "verify:stage-2" in tags(item) else "verify:stage-1")
    return dict(
        status=status,
        add=sorted(add),
        remove=sorted(remove - add),
        result=result,
        owner=item.get("assignee_id"),
        original=item["status"],
        ticket=meta(item, "ticket"),
    )


def timestamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


def outcome(item, role, history, now, seen_runs=None):
    ticket = meta(item, "ticket")
    try:
        start = int(ticket.split(".")[0])
    except ValueError:
        return "human"
    if seen_runs is not None:
        run = next(
            (
                r
                for r in history
                if r["agent_id"] == item["assignee_id"] and r.get("id") not in seen_runs
            ),
            None,
        )
    else:
        run = next(
            (
                r
                for r in history
                if r["agent_id"] == item["assignee_id"] and timestamp(r["created_at"]) >= start
            ),
            None,
        )
    if run and run["status"] not in TERMINAL:
        return None
    report = meta(item, "result")
    if report.startswith(ticket + ":"):
        result = report[len(ticket) + 1 :]
        if result == "passed" and not meta(item, "verified").startswith(ticket + ":"):
            return "human"
        if result == "approved" and not meta(item, "reviewed").startswith(ticket + ":"):
            return "human"
        return result if result in OUTCOMES[role] | {"quota", "human"} else "human"
    if run and QUOTA.search(str(run.get("error") or "")):
        return "quota"
    if run and run["status"] in {"failed", "timed_out", "cancelled", "canceled"}:
        return "retry"
    if run and run["status"] == "completed":
        finished = timestamp(run.get("completed_at") or run.get("updated_at") or run["created_at"])
        return "retry" if now - finished >= 60 else None
    last = max(start, timestamp(item["updated_at"]))
    return "retry" if now - last >= 2700 else None


def choose(pool, agents, online, busy, cooldown, now):
    active = [
        a
        for a in pool
        if (agent := agents.get(a))
        and not (agent.get("instructions") or "").startswith(INACTIVE)
        and agent["max_concurrent_tasks"] == 1
    ]
    if active and all(cooldown.get(a, {}).get("quota", 0) > now for a in active):
        return "human"
    for a in active:
        agent = agents[a]
        if (
            agent["status"] == "idle"
            and agent["runtime_id"] in online
            and a not in busy
            and max(cooldown.get(a, {}).values(), default=0) <= now
        ):
            return a


class Dispatcher:
    def __init__(self, config, file, apply):
        self.cfg, self.file, self.apply = config, file, apply
        self.state = (
            load(file)
            if file.exists()
            else {"cooldown": {}, "pending": {}, "retries": {}, "seen_runs": {}}
        )
        self.state.setdefault("cooldown", {})
        self.state.setdefault("pending", {})
        self.state.setdefault("retries", {})
        self.state.setdefault("seen_runs", {})
        self.claims = self.state.setdefault("claims", {})
        self.pending = self.state["pending"]
        self.cooldown = self.state["cooldown"]
        self.seen_runs = self.state["seen_runs"]
        self.now = time.time()

    def save(self):
        if self.apply:
            for owner in list(self.cooldown):
                live = {k: v for k, v in self.cooldown[owner].items() if v > self.now}
                if live:
                    self.cooldown[owner] = live
                else:
                    del self.cooldown[owner]
            temp = self.file.with_suffix(".tmp")
            temp.write_text(json.dumps(self.state, indent=2), encoding="utf-8")
            temp.replace(self.file)

    def finish(self, item, role, result):
        owner, key = item.get("assignee_id"), item["id"]
        if result == "quota" and owner:
            reset = datetime.fromtimestamp(self.now).replace(
                hour=0, minute=5, second=0, microsecond=0
            )
            if reset.timestamp() <= self.now:
                reset += timedelta(days=1)
            self.cooldown.setdefault(owner, {})["quota"] = reset.timestamp()
        if result == "retry":
            if owner:
                self.cooldown.setdefault(owner, {})["retry"] = self.now + 2700
            retry = self.state["retries"].get(key, 0) + 1
            if retry >= 3:
                self.state["retries"].pop(key, None)
                result = "human"
            else:
                self.state["retries"][key] = retry
        else:
            self.state["retries"].pop(key, None)
        ticket = meta(item, "ticket")
        if ticket:
            self.seen_runs.pop(ticket, None)
        self.pending[key] = transition(item, role, result)
        self.save()
        self.settle(item)

    def settle(self, item):
        key = item["id"]
        plan = self.pending[key]
        print(key, plan["result"], "->", plan["status"], plan["add"], flush=True)
        if not self.apply:
            return
        try:
            fresh = cli("issue", "get", key)
        except RuntimeError as error:
            if NOT_FOUND.search(str(error)):
                print(key, "issue no longer exists, dropping pending action", file=sys.stderr)
                del self.pending[key]
                self.save()
                return
            raise
        owner = fresh.get("assignee_id")
        human = "need-human" in plan["add"]
        if (
            fresh["project_id"] != self.cfg["project"]
            or meta(fresh, "ticket") != plan["ticket"]
            or owner != plan["owner"]
            or fresh["status"] not in (plan["original"], plan["status"])
            or ("need-human" in tags(fresh) and not human)
        ):
            print(key, "ownership changed, dropping pending action")
        elif cli("issue", "runs", key, "--active"):
            return
        else:
            for tag in set(plan["add"]) - tags(fresh):
                if tag not in self.catalog:
                    raise RuntimeError(f"Missing required label {tag!r}")
                cli("issue", "label", "add", key, self.catalog[tag])
            for tag in set(plan["remove"]) & tags(fresh):
                if tag not in self.catalog:
                    continue
                cli("issue", "label", "remove", key, self.catalog[tag])
            current = cli("issue", "get", key)
            if (
                current.get("assignee_id") != owner
                or current["status"] != fresh["status"]
                or meta(current, "ticket") != plan["ticket"]
                or cli("issue", "runs", key, "--active")
            ):
                return
            # The saved pending plan can resume after a crash. Never consume the
            # same report again when a human later reopens or reassigns the issue.
            if plan["ticket"] and meta(current, "consumed") != plan["ticket"]:
                put(key, "consumed", plan["ticket"])
            cmd = ["issue", "update", key, "--status", plan["status"], "--no-start"]
            if human:
                cmd.extend(["--assignee-id", self.cfg["tech_lead"]])
            cli(*cmd)
            if not human and plan["status"] != "done" and owner:
                if cli("issue", "get", key).get("assignee_id") == owner:
                    cli("issue", "assign", key, "--unassign", "--no-start")
        del self.pending[key]
        self.save()

    def inspect(self, item, role):
        key, owner = item["id"], item.get("assignee_id")
        if owner not in self.cfg.get(role, []) or item["status"] not in (
            "in_progress",
            "in_review",
        ):
            return
        ticket = meta(item, "ticket")
        if (
            not ticket
            or ticket.split(".")[-1] != owner
            or meta(item, "consumed") == ticket
            or (len(ticket.split(".")) == 4 and ticket not in self.seen_runs)
        ):
            return  # Only legacy three-part tickets predate the durable run cursor.
        active = cli("issue", "runs", key, "--active")
        if active:
            for run in active:
                if (
                    run["agent_id"] == owner
                    and run["status"] in ("queued", "waiting_local_directory")
                    and self.now - timestamp(run["created_at"]) > 2700
                    and self.now - timestamp(item["updated_at"]) > 2700
                ):
                    print(key, "cancel stale queue entry", run["id"])
                    if self.apply:
                        cli("issue", "cancel-task", run["id"], "--issue", key)
            return  # wait for a terminal run before releasing
        history = cli("issue", "runs", key) or []
        fresh = cli("issue", "get", key)
        if (
            fresh.get("assignee_id") != owner
            or meta(fresh, "ticket") != ticket
            or meta(fresh, "consumed") == ticket
            or fresh["status"] != item["status"]
            or "need-human" in tags(fresh)
        ):
            return
        seen = set(self.seen_runs[ticket]) if ticket in self.seen_runs else None
        result = outcome(fresh, role, history, self.now, seen)
        if result:
            self.finish(fresh, role, result)

    def reconcile_claim(self, item):
        """Resolve a lost response from the remote assignment, including after restart."""
        key = item["id"]
        attempt = self.claims[key]
        ticket = attempt.get("ticket")
        if not ticket:
            return
        if meta(item, "ticket") == ticket and item.get("assignee_id") == attempt["agent"]:
            self.seen_runs[ticket] = attempt["prior"]
            del self.claims[key]
        else:
            # Keep only bounded backoff data, never the full history of failed claims.
            self.claims[key] = {k: attempt[k] for k in ("failures", "until")}
        self.save()

    def claim(self, item, role, agent):
        key = item["id"]
        fresh = cli("issue", "get", key)
        if (
            fresh["project_id"] != self.cfg["project"]
            or fresh.get("assignee_id")
            or fresh["status"] != item["status"]
            or tags(fresh) != tags(item)
            or fresh.get("blocked_count")
            or cli("issue", "runs", key, "--active")
        ):
            return
        if agent == "human" or attempts(fresh) >= 3:
            self.finish(fresh, role, "human")
            return
        print(key, "->", agent, flush=True)
        if self.apply:
            prior = [r["id"] for r in (cli("issue", "runs", key) or []) if r.get("id")]
            ticket = f"{int(time.time())}.{uuid.uuid4().hex}.{role}.{agent}"
            # A previously failed dispatch from older versions may still have a cursor.
            self.seen_runs.pop(meta(fresh, "ticket"), None)
            failures = min(6, self.claims.get(key, {}).get("failures", 0) + 1)
            self.claims[key] = dict(
                ticket=ticket,
                agent=agent,
                prior=prior,
                failures=failures,
                until=time.time() + min(1800, 60 * 2 ** (failures - 1)),
            )
            self.save()
            try:
                put(key, "ticket", ticket)
                fresh = cli("issue", "get", key)
                if (
                    fresh.get("assignee_id")
                    or meta(fresh, "ticket") != ticket
                    or fresh["status"] != item["status"]
                    or tags(fresh) != tags(item)
                    or fresh.get("blocked_count")
                    or cli("issue", "runs", key, "--active")
                ):
                    return
                cli(
                    "issue",
                    "update",
                    key,
                    "--status",
                    "in_review" if role in {"review", "verify"} else "in_progress",
                    "--assignee-id",
                    agent,
                    "--pr-auto-complete",
                    "off",
                )
            finally:
                # If this read fails the durable attempt remains for the next tick.
                self.reconcile_claim(cli("issue", "get", key))

    def tick(self):
        if self.cfg.get("workflow_version") != WORKFLOW_VERSION:
            raise ValueError("请更新节点并重新生成 team.json")
        check_scope(self.cfg)
        self.now = time.time()
        self.catalog = labels()
        agents = {x["id"]: x for x in cli("agent", "list")}
        online = {r["id"] for r in cli("runtime", "list") if r["status"] == "online"}
        queue = {i["id"]: i for i in issues(self.cfg["project"])}
        # An uncertain claim can disappear from the queue after a manual close.
        # Confirm via get before discarding its cursor (list pagination can race).
        for key in self.claims.keys() - queue.keys():
            if self.claims[key].get("ticket"):
                try:
                    current = cli("issue", "get", key)
                    if current["project_id"] == self.cfg["project"] and current["status"] not in (
                        "done",
                        "cancelled",
                    ):
                        self.reconcile_claim(current)
                        continue
                except (
                    RuntimeError,
                    ValueError,
                    KeyError,
                    OSError,
                    subprocess.TimeoutExpired,
                ) as error:
                    if not NOT_FOUND.search(str(error)):
                        print(f"reconcile {key}: {error}", file=sys.stderr)
                        continue
            del self.claims[key]
            self.save()
        roles = {}
        for key, item in queue.items():
            try:
                if key in self.claims and self.claims[key].get("ticket"):
                    self.reconcile_claim(item)
                role = role_of(item)
                if role:
                    for field in (
                        "ticket",
                        "consumed",
                        "reviewed",
                        "verified",
                        "result",
                        "pr",
                        "remote",
                        "merged",
                    ):
                        meta(item, field)
                    attempts(item)
                    roles[key] = role
            except (ValueError, KeyError, TypeError) as error:
                print(f"skip {key}: {error}", file=sys.stderr)
        summary = Counter(queue[k]["status"] for k in roles)
        summary["human"] = sum("need-human" in tags(queue[k]) for k in roles)
        summary["cooling"] = sum(
            max(v.values(), default=0) > self.now for v in self.cooldown.values()
        )
        print(json.dumps({"time": int(self.now), "queue": dict(summary)}), flush=True)
        busy = {i.get("assignee_id") for i in queue.values()}
        handled = set(self.pending)
        for key in list(self.pending):
            try:
                self.settle({"id": key})
            except (
                RuntimeError,
                ValueError,
                KeyError,
                OSError,
                subprocess.TimeoutExpired,
            ) as error:
                print(f"settle {key}: {error}", file=sys.stderr)
        candidates = []
        for key, item in queue.items():
            role = roles.get(key)
            if key in handled or not role or "need-human" in tags(item):
                continue
            if item.get("assignee_id"):
                try:
                    self.inspect(item, role)
                except (
                    RuntimeError,
                    ValueError,
                    KeyError,
                    OSError,
                    subprocess.TimeoutExpired,
                ) as error:
                    print(f"inspect {key}: {error}", file=sys.stderr)
            elif not item.get("blocked_count") and (
                item["status"] == "todo"
                or (item["status"] == "in_review" and role in {"review", "verify"})
            ):
                candidates.append((item, role))
        pools = {}
        for role in OUTCOMES:
            pools[role] = []
            for agent_id in self.cfg.get(role, []):
                if agent_id in agents and matches_scope(self.cfg, agents[agent_id], role):
                    pools[role].append(agent_id)
                else:
                    print(
                        f"skip {role} agent {agent_id}: missing or scope mismatch", file=sys.stderr
                    )
        for item, role in sorted(candidates, key=lambda pair: pair[0]["created_at"]):
            if self.claims.get(item["id"], {}).get("until", 0) > self.now:
                continue
            # Serialize verification across machines. Other verifiers are failover capacity.
            if role == "verify" and busy.intersection(self.cfg["verify"]):
                continue
            agent = (
                "human"
                if attempts(item) >= 3
                else choose(
                    pools[role],
                    agents,
                    online,
                    busy,
                    self.cooldown,
                    self.now,
                )
            )
            if agent:
                if agent != "human":
                    busy.add(agent)
                try:
                    self.claim(item, role, agent)
                except (
                    RuntimeError,
                    ValueError,
                    KeyError,
                    OSError,
                    subprocess.TimeoutExpired,
                ) as error:
                    print(f"claim {item['id']}: {error}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--interval", type=int, default=0, help="Seconds, zero runs once")
    parser.add_argument("--profile", help="Multica CLI profile name")
    args = parser.parse_args()
    if args.profile:
        profile.set(args.profile)
    config = load(args.config)
    name = str(uuid.UUID(config["project"]))
    file = args.config.resolve().parent / f"dispatch-{name}.json"
    lock = None
    if args.apply:
        import sqlite3

        lock = sqlite3.connect(file.with_suffix(".lock"), timeout=0, isolation_level=None)
        lock.execute("BEGIN EXCLUSIVE")
    try:
        while True:
            try:
                Dispatcher(config, file, args.apply).tick()
            except (
                RuntimeError,
                ValueError,
                KeyError,
                OSError,
                subprocess.TimeoutExpired,
            ) as error:
                if args.interval <= 0:
                    raise
                print(error, file=sys.stderr)
            if args.interval <= 0:
                break
            time.sleep(args.interval)
    finally:
        if lock is not None:
            lock.close()


if __name__ == "__main__":
    main()
