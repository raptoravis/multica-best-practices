"""Build runtime instructions from the same contracts used by the dispatcher."""

import json
import re
from pathlib import Path

import native_contract as contract
from issue_workspace import MARKER as WORKTREE_MARKER


TEMPLATES = Path(__file__).resolve().parents[1] / "templates"
TOKEN = re.compile(r"__([A-Z][A-Z0-9_]*)__")


def template(name: str) -> str:
    if not re.fullmatch("[a-z-]+", name):
        raise ValueError(f"Invalid template name: {name}")
    content = (TEMPLATES / (name + ".tmpl")).read_text(encoding="utf-8")
    triggers = {"multica-scanbot-catalog": "MTW_NATIVE_SCAN", "multica-testbot-suite": "MTW_NATIVE_TEST"}
    if name in triggers:
        guard = template("publisher").replace("__TRIGGER__", triggers[name])
        policy = dict(allowed_status=sorted(contract.CONTROL_ALLOWED_STATUSES), stop_if_set=contract.CONTROL_HOLDS)
        if name == "multica-scanbot-catalog":
            policy.update(format=contract.CATALOG_FORMAT, browser="ego-browser skill")
        guard += "MTW_PUBLISH_POLICY " + json.dumps(policy, separators=(",", ":"))
        content = content.replace("__PUBLISHER__", guard.strip())
    return content


def render(content: str, values: dict) -> str:
    # Registration, resume and retirement also recognize this legacy identity.
    if content.count("__IDENTITY__") != 1:
        raise ValueError("Expected one installation identity")
    identity = "节点 `{NODE}`，Workspace `{WORKSPACE}`，Project `{PROJECT}`".format_map(values)

    def substitute(match):
        key = match[1]
        if key == "GIT_IDENTITY":
            return template("git-identity").strip()
        if key == "IDENTITY":
            return identity
        if key not in values:
            raise ValueError(f"Unknown instruction field: {key}")
        return str(values[key])

    result = TOKEN.sub(substitute, content)
    markers = set()
    for line in result.splitlines():
        if line.startswith(("MTW_NATIVE_", "MTW_VERIFY_", "MTW_PUBLISH_POLICY ", "MTW_PROVIDER_RESULTS ", "MTW_ISSUE_WORKSPACE ", "MTW_SCOPE ")):
            key = line.split()[0]
            if key == "MTW_SCOPE" or key in markers:
                raise ValueError(f"Duplicate or reserved instruction marker: {key}")
            markers.add(key)
    return result


def worker_template(skill: str, role: str) -> str:
    parts = [
        template(skill),
        "MTW_NATIVE_WORKER 1",
        "MTW_NATIVE_QA_FINDINGS 1",
        "MTW_NATIVE_PREFLIGHT 1",
        f"MTW_NATIVE_LABEL_PREFIX {contract.LABEL_PREFIX}",
        "MTW_PROVIDER_RESULTS " + json.dumps(contract.PROVIDER_RESULTS, separators=(",", ":")),
    ]
    if role != "verify":
        parts.append(template("native-worker"))
    if role in ("dev", "review", "verify"):
        parts.extend([
            WORKTREE_MARKER, contract.DELIVERY_MARKER, contract.BRANCH_CI_MARKER,
            "MTW_ISSUE_WORKSPACE __ISSUE_WORKSPACE_POLICY__",
        ])
    if role in ("dev", "review"):
        parts.extend([template("issue-workspace"), json.dumps(
            {key: sorted(types) for key, types in contract.SOURCE_TYPES.items()}, sort_keys=True, separators=(",", ":")
        )])
    if role == "verify":
        parts.extend([contract.VERIFY_PY_MARKER, contract.CI_MARKER, contract.MERGE_SLOT_MARKER])
    if role == "qa":
        parts.extend(contract.budget_line(mode) for mode in contract.QA_BUDGETS)
    return "\n".join(parts) + "\n"
