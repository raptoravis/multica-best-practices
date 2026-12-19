"""Opt-in, issue-stable trials. Never edit a shared agent or create extra Runs."""

import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
from statistics import median

from check_runtime import _atomic, digest
from dispatch_runtime import _paths


ROLES = ("dev", "review", "deliver", "merge")
GOALS = dict(dev="review", review="approved", deliver="published", merge="merged")
PROTECTED = re.compile(
    r"auth|permission|password|token|billing|payment|migration|schema|deploy|security|"
    r"权限|认证|鉴权|凭据|密钥|支付|计费|迁移|部署|安全|并发|死锁|数据丢失", re.I
)


def validate(policy):
    if (not isinstance(policy, dict) or set(policy) != {"name", "role", "percent", "control", "variant"}
            or not isinstance(policy["name"], str) or not re.fullmatch(r"[\w-]{1,50}", policy["name"])
            or policy["role"] not in ROLES or type(policy["percent"]) is not int
            or not 1 <= policy["percent"] <= 99):
        raise ValueError("Invalid model trial identity, role or allocation")
    for arm in ("control", "variant"):
        conf = policy[arm]
        if (not isinstance(conf, dict) or set(conf) != {"model", "thinking_level"}
                or not isinstance(conf["model"], str)
                or not re.fullmatch(r"[a-zA-Z0-9_./-]{1,100}", conf["model"])
                or conf["thinking_level"] not in ("low", "medium", "high", "xhigh")):
            raise ValueError("Invalid model or effort in trial")
    if policy["control"] == policy["variant"]:
        raise ValueError("Trial arms must differ")
    return policy


def load_policy(path):
    path = Path(path).absolute()
    if path.resolve() != path or not path.is_file():
        raise ValueError("Expected a local, non-redirected model trial file")
    return validate(json.loads(path.read_text(encoding="utf-8-sig")))


def ordinary(item, role):
    labels = {v["name"] for v in item.get("labels", [])}
    if ({k for k in labels if k.startswith("mtw:type:")} != {"mtw:type:bug"}
            or labels.intersection({"mtw:regression", "mtw:need-human", "ai-fix"})
            or any(k.startswith("mtw:attempt:") and k != "mtw:attempt:0" for k in labels)
            or item.get("priority") in ("urgent", "high") or not item.get("title")
            or PROTECTED.search(item["title"])):
        return False
    paths = _paths(item)
    if role != "dev" and not paths:
        return False
    if len(paths) > 10 or any(PROTECTED.search(p) or p.startswith((".github/", "deploy/")) for p in paths):
        return False
    return True


def bucket(policy, scope, issue):
    raw = f"{scope}/{policy['name']}/{issue}".encode()
    return int.from_bytes(hashlib.sha256(raw).digest()[:8], "big") % 100


def choose(policy, scope, item, eligible):
    """Apply preferences *after* all permission, capacity and machine filters."""
    if not eligible:
        return None
    groups = {label: [w for w in eligible if all(w["agent"].get(k) == v for k, v in policy[label].items())]
              for label in ("control", "variant")}
    eligible_bug = ordinary(item, policy["role"])
    arm = "variant" if bucket(policy, scope, item["id"]) < policy["percent"] else "control"
    if not eligible_bug:
        arm = "protected"
    elif not all(groups.values()):
        arm = "unavailable"
    # No treatment-only fallback. A missing baseline leaves the normal queue order intact.
    worker = (groups.get(arm) or groups["control"] or eligible)[0]
    info = dict(name=policy["name"], role=policy["role"], arm=arm, policy=digest(policy),
                model=worker["agent"].get("model"), effort=worker["agent"].get("thinking_level"))
    return worker, info


def observation(claim, run, result):
    trial = claim.get("trial")
    if not isinstance(trial, dict):
        return None
    rows = run.get("usage")
    if not isinstance(rows, list):
        rows = []
    fields = ("input_tokens", "output_tokens", "cache_read_tokens")
    known = bool(rows) and all(isinstance(r, dict) and all(type(r.get(k)) is int and r[k] >= 0
                                                           for k in fields) for r in rows)
    usage = {key: sum(row[key] for row in rows) for key in fields} if known else None
    try:
        elapsed = (datetime.fromisoformat(run["completed_at"].replace("Z", "+00:00"))
                   - datetime.fromisoformat(run["started_at"].replace("Z", "+00:00"))).total_seconds()
    except (KeyError, TypeError, ValueError, AttributeError):
        elapsed = None
    return dict(**trial, ticket=digest(claim["ticket"]), result=result, usage=usage,
                seconds=elapsed if elapsed is not None and elapsed >= 0 else None,
                model_mismatch=any(isinstance(r, dict) and r.get("model") and r["model"] != trial["model"]
                                   for r in rows))


def record(home, policy, item, claim, run, outcome):
    """One idempotent record per ticket. Join first downstream outcome by the exact input chain."""
    root = Path(home) / "trial-results"
    if root.resolve() != root:
        raise ValueError("Redirected trial directory")
    row = observation(claim, run, outcome)
    if row and row["policy"] == digest(policy):
        root.mkdir(parents=True, exist_ok=True)
        path = root / (row["ticket"] + ".json")
        if (not path.exists() or (outcome is not None and path.resolve() == path
                                    and json.loads(path.read_text(encoding="utf8")).get("result") is None)):
            _atomic(path, dict(row, issue=digest(item["id"])))
        return
    parent = {"dev": ("review", "mtw:review:pending"), "review": ("verify", "mtw:verify:stage-1")}
    if parent.get(policy["role"]) != (claim.get("role"), claim.get("stage")) or not claim.get("input"):
        return
    path = root / (digest(claim["input"].split(":", 1)[0]) + ".json")
    if path.is_file() and path.resolve() == path:
        previous = json.loads(path.read_text(encoding="utf8"))
        if (previous.get("policy") == digest(policy) and previous.get("issue") == digest(item["id"])
                and "downstream" not in previous and outcome in ("approved", "tested", "reject")):
            _atomic(path, dict(previous, downstream=outcome))


def confirm_merge(home, policy, item):
    """Join a verified business PR merge to the consumed CI ticket, not a later retry."""
    meta = item["metadata"]
    claim = json.loads(meta.get("mtw_native_claim") or "{}")
    ticket = meta.get("mtw_ticket")
    if (not ticket or ticket != meta.get("mtw_consumed") or ticket != claim.get("ticket")
            or claim.get("stage") != "mtw:verify:ci" or claim.get("merge_role") != "verify"
            or claim.get("input") != meta.get("mtw_published")
            or meta.get("mtw_result") != ticket + ":awaiting_merge"):
        return
    path = Path(home) / "trial-results" / (digest(ticket) + ".json")
    if path.resolve() != path or not path.is_file():
        return
    row = json.loads(path.read_text(encoding="utf8"))
    if (row.get("policy") == digest(policy) and row.get("role") == "merge"
            and row.get("ticket") == path.stem and row.get("issue") == digest(item["id"])
            and row.get("result") == "awaiting_merge" and "downstream" not in row):
        _atomic(path, dict(row, downstream="merged"))


def summarize(policy, rows):
    matching = [r for r in rows if r["policy"] == digest(policy)]
    report = dict(name=policy["name"], role=policy["role"], total=len(matching))
    for arm in ("protected", "unavailable", "control", "variant"):
        group = [r for r in matching if r["arm"] == arm]
        if arm in ("protected", "unavailable"):
            report[arm] = len(group)
            continue
        valid = [r for r in group if not r["model_mismatch"]]
        measured = [r["usage"] for r in valid if r["usage"] is not None]
        seconds = [r["seconds"] for r in valid if r["seconds"] is not None]
        reviewed = [r["downstream"] for r in valid if "downstream" in r]
        report[arm] = dict(
            runs=len(group), model_mismatch=len(group) - len(valid), metered=len(measured),
            median_seconds=median(seconds) if seconds else None,
            medians={k: median(u[k] for u in measured) for k in measured[0]} if measured else None,
            success=sum((r.get("downstream") if policy["role"] == "merge" else r["result"])
                        == GOALS[policy["role"]] for r in valid),
            downstream_checked=len(reviewed), downstream_rejected=reviewed.count("reject"),
        )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--results", type=Path, help="Local trial-results directory")
    mode.add_argument("--inventory", type=Path, help="Local worker manifest (offline preview)")
    args = parser.parse_args()
    policy = load_policy(args.policy)
    if args.results:
        if not args.results.is_dir():
            parser.error("Missing trial-results directory")
        rows = [json.loads(path.read_text(encoding="utf8")) for path in args.results.glob("*.json")]
        result = summarize(policy, rows)
    else:
        agents = json.loads(args.inventory.read_text(encoding="utf-8-sig"))["agents"]
        role = policy["role"] if policy["role"] in ("dev", "review") else "verify"
        result = {arm: sum(n["role"].lower() == role + "bot"
                           and all(n.get(k) == v for k, v in policy[arm].items()) for n in agents)
                  for arm in ("control", "variant")}
        result["both_configured"] = all(result.values())
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
