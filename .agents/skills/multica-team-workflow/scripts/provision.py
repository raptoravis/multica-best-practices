"""Register this machine, or initialize one project's shared queue."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from setup_workflow import INACTIVE, matches_scope
from multica_api import check_scope, cli, issues, labels, load, profile

LABELS = {
    "type:dispatch-control",
    "type:bug",
    "type:qa-session",
    "regression",
    "need-human",
    "quota-retry",
    "review:pending",
    "verify:stage-1",
    "verify:stage-2",
    *(f"attempt:{n}" for n in range(4)),
}


def unique(rows, key, value):
    matches = [row for row in rows if (row[key].casefold() == value.casefold() if key == "name" else row[key] == value)]
    if len(matches) > 1:
        raise ValueError(f"Ambiguous {key}: {value}")
    return matches[0] if matches else None


def permission_args(allow_members, owner=None):
    allowed = sorted({m for m in (allow_members or []) if m and m != owner})
    if not allowed:
        return [], [] if allow_members is None else ["--permission-mode", "private"]
    flags = ["--permission-mode", "public_to", "--public-to-workspace=false"]
    for member_id in allowed:
        flags.extend(["--public-to-member", member_id])
    return allowed, flags


def permission_targets(agent):
    for field in ("public_to_member_ids", "allowed_member_ids", "permission_member_ids"):
        if isinstance(agent.get(field), list):
            return set(agent[field])
    return None


def can_invoke(agent, caller):
    if not caller or agent.get("owner_id") == caller:
        return True
    mode = agent.get("permission_mode") or agent.get("visibility")
    if mode == "workspace":
        return True
    if mode != "public_to":
        return False
    if agent.get("public_to_workspace"):
        return True
    return caller in (permission_targets(agent) or set())


def permissions_need_update(current, allowed):
    if allowed is None:
        return False
    mode = current.get("permission_mode") or current.get("visibility")
    if not allowed:
        return mode != "private"
    return (
        mode != "public_to"
        or bool(current.get("public_to_workspace"))
        or (current.get("visibility") == "workspace" and "public_to_workspace" not in current)
        or permission_targets(current) != set(allowed)
    )


def ensure_released(project, agents):
    if not agents:
        return
    for issue in issues(project, "backlog,todo,in_progress,in_review,blocked"):
        if issue.get("assignee_id") in agents:
            raise ValueError(f"节点仍有未完成的派单或交接 {issue['id']}，请等待调度器释放")


def check_identity(name, expected_id, current):
    if expected_id and (not current or current.get("id") != expected_id):
        raise ValueError(f"节点 {name} 的 Agent ID 已变化或记录缺失，请核对原节点再继续")


def register(
    config,
    bindings,
    apply,
    *,
    owner=None,
    renames=None,
    local_ids=None,
    allow_members=None,
    checkpoint=None,
):
    existing = cli("agent", "list")
    runtimes = cli("runtime", "list")
    allowed, perm_flags = permission_args(allow_members, owner)
    ids = {}
    for node in config["agents"]:
        name = node["agent_name"]
        runtime = unique(runtimes, "id", bindings[name])
        if not runtime or runtime["provider"].lower() != node["engine"].lower():
            raise ValueError(f"Wrong runtime for {name}")
        if owner and runtime["owner_id"] != owner:
            raise ValueError(f"Runtime ownership changed for {name}")
        instructions = node.get("preview_instructions") or Path(node["instructions"]).read_text(
            encoding="utf-8"
        )
        model_flags = []
        for field, flag in (("model", "--model"), ("thinking_level", "--thinking-level")):
            if field in node:
                model_flags.extend([flag, node[field]])
        if "workflow_version" in config and not matches_scope(
            config, {"name": name, "instructions": instructions}, node["role"][:-3].lower()
        ):
            raise ValueError(f"节点 {name} 的注册信息与清单不匹配")
        current = unique(existing, "name", name)
        original = (renames or {}).get(name)
        if original:
            source = unique(existing, "name", original)
            if current and source and current["id"] != source["id"]:
                raise ValueError(f"节点名 {name} 已被占用，请使用 --machine 指定其他机器名")
            current = source or current
        check_identity(name, node.get("agent_id"), current)
        if current:
            if owner and not node.get("agent_id"):
                raise ValueError(f"Bot name {name} is already in use; choose a different postfix, never adopt another set by name")
            if local_ids is not None and current["runtime_id"] not in local_ids:
                raise ValueError(f"{name} 已绑定其他设备，请使用 --machine 指定其他机器名")
            previous = current.get("instructions") or ""
            if owner and (
                current["owner_id"] != owner
                or f"节点 `{current['name']}`" not in previous
                or f"Project `{config['project']}`" not in previous
            ):
                raise ValueError(f"Refusing to take over unrelated agent {name}")
            if (
                current["name"] != name
                or current["runtime_id"] != runtime["id"]
                or previous.strip() != instructions.strip()
                or current["max_concurrent_tasks"] != 1
                or any((current.get(k) or "") != (node[k] or "") for k in ("model", "thinking_level") if k in node)
                or permissions_need_update(current, allowed if allow_members is not None else None)
            ):
                if not owner or current["status"] != "idle":
                    raise ValueError(f"{name} is busy or unmanaged. Cannot update.")
                ensure_released(config["project"], {current["id"]})
                print(
                    "Rename " + current["name"] + " ->" if current["name"] != name else "Update",
                    name,
                )
                if apply:
                    cli(
                        "agent",
                        "update",
                        current["id"],
                        "--name",
                        name,
                        "--runtime-id",
                        runtime["id"],
                        "--max-concurrent-tasks",
                        "1",
                        "--instructions",
                        instructions,
                        *model_flags,
                        *perm_flags,
                    )
            else:
                print("Unchanged", name)
            if current.get("id"):
                ids[name] = current["id"]
                if apply and checkpoint:
                    checkpoint(node, ids[name])
            continue
        print("Register", name)
        if apply:
            created = cli(
                "agent",
                "create",
                "--name",
                name,
                "--runtime-id",
                runtime["id"],
                "--max-concurrent-tasks",
                "1",
                "--instructions",
                instructions,
                *model_flags,
                *perm_flags,
            )
            if isinstance(created, dict) and created.get("id"):
                ids[name] = created["id"]
            elif owner:
                # Some CLI versions acknowledge creation without returning its ID.
                confirmed = unique(cli("agent", "list"), "name", name)
                if (
                    not confirmed
                    or not confirmed.get("id")
                    or confirmed.get("owner_id") != owner
                    or confirmed.get("runtime_id") != runtime["id"]
                    or (confirmed.get("instructions") or "").strip() != instructions.strip()
                ):
                    raise ValueError(f"无法确认新节点 {name} 的身份，请核对后重试")
                ids[name] = confirmed["id"]
            if checkpoint and name in ids:
                checkpoint(node, ids[name])
    return ids


def retire(names, config, owner, apply, *, local_ids=None):
    if not names:
        return
    agents = cli("agent", "list")
    known = {n["agent_name"]: n.get("agent_id") for n in config.get("retired_agents", [])}
    ensure_released(config["project"], {a["id"] for a in agents if a["name"] in names})
    for name in sorted(names):
        agent = unique(agents, "name", name)
        check_identity(name, known.get(name), agent)
        if not agent:
            continue
        previous = agent.get("instructions") or ""
        if (
            agent["owner_id"] != owner
            or (local_ids is not None and agent["runtime_id"] not in local_ids)
            or f"节点 `{name}`" not in previous
            or f"Project `{config['project']}`" not in previous
            or agent["status"] != "idle"
        ):
            raise ValueError(f"不能停用其他人、忙碌或非托管节点 {name}")
        inactive = previous.startswith(INACTIVE)
        if not inactive or permissions_need_update(agent, []):
            print("Pause", name)
            if apply:
                cli(
                    "agent",
                    "update",
                    agent["id"],
                    "--instructions",
                    previous if inactive else INACTIVE + "\n" + previous,
                    "--permission-mode",
                    "private",
                )


def workflow(project, apply, *, resource_log=None, resource_begin=None):
    name = "QA-Dev-Verify " + project
    current = cli("project", "workflow", "get", project)
    if not current["uses_default"] and current["workflow"]["name"] != name:
        # Reuse a compatible custom workflow without replacing or renaming it.
        if not current["workflow"].get("id"):
            raise ValueError("Cannot validate existing custom workflow")
        detail = cli("workflow", "get", current["workflow"]["id"])
        steps = detail["steps"]
        if not {"todo", "in_progress", "in_review", "done"}.issubset(
            {s["status_key"] for s in steps}
        ) or any((s.get("handler") or {}).get("type", "none") != "none" for s in steps):
            raise ValueError("Custom workflow conflicts with dispatcher; preserve it for manual review")
        print("Reuse workflow", current["workflow"]["name"])
        return
    item = unique(cli("workflow", "list"), "name", name)
    if not item:
        print("Create workflow", name)
        if not apply:
            return
        with TemporaryDirectory() as directory:
            file = Path(directory) / "steps.json"
            file.write_text(
                json.dumps(
                    [
                        {"status_key": k}
                        for k in (
                            "backlog",
                            "todo",
                            "in_progress",
                            "in_review",
                            "blocked",
                            "done",
                            "cancelled",
                        )
                    ]
                ),
                encoding="utf-8",
            )
            if resource_begin:
                resource_begin("workflow", name, restore="default")
            item = cli("workflow", "create", "--name", name, "--steps-file", str(file))
            if resource_log:
                resource_log("workflow", item.get("id"), name, restore="default")
    detail = cli("workflow", "get", item["id"])
    steps = detail["steps"]
    if not {"todo", "in_progress", "in_review", "done"}.issubset(
        {s["status_key"] for s in steps}
    ) or any((s.get("handler") or {}).get("type", "none") != "none" for s in steps):
        raise ValueError("Workflow steps conflict with dispatcher")
    if current["uses_default"]:
        print("Bind workflow", name)
        cmd = ("project", "workflow", "set", project, item["id"])
        cli(*cmd, "--dry-run")
        if apply:
            cli(*cmd)


def autopilot(project, agent, apply, *, resource_log=None, resource_begin=None):
    title = "QA intake " + project
    item = unique(cli("autopilot", "list")["autopilots"], "title", title)
    prompt = f"MTW_QA_INTAKE {project} 仅执行本节点说明中的 QA 排队命令，禁止直接探索。"
    if not item:
        print("Create autopilot", title)
        if not apply:
            return
        if resource_begin:
            resource_begin("autopilot", title, assignee_id=agent, description=prompt, execution_mode="run_only")
        item = cli(
            "autopilot",
            "create",
            "--title",
            title,
            "--project",
            project,
            "--mode",
            "run_only",
            "--agent",
            agent,
            "--description",
            prompt,
        )
        item = item.get("autopilot", item)
        if resource_log:
            resource_log("autopilot", item.get("id"), title, assignee_id=agent,
                         description=prompt, execution_mode="run_only")
    data = cli("autopilot", "get", item["id"])
    ap = data["autopilot"]
    if (
        ap["project_id"] != project
        or ap["execution_mode"] != "run_only"
        or ap["description"] != prompt
        or ap["status"] not in {"active", "paused"}
    ):
        raise ValueError("Review existing QA autopilot")
    if ap["status"] == "paused":
        print("QA intake remains paused", title)
    if ap["assignee_id"] != agent:
        print("Update QA intake agent", title)
        if apply:
            cli("autopilot", "update", item["id"], "--agent", agent)
    if not data["triggers"]:
        print("Schedule every two hours")
        if apply:
            cli(
                "autopilot",
                "trigger-add",
                item["id"],
                "--kind",
                "schedule",
                "--cron",
                "0 */2 * * *",
                "--timezone",
                "Asia/Shanghai",
            )
    elif (
        len(data["triggers"]) != 1
        or not data["triggers"][0]["enabled"]
        or data["triggers"][0]["cron_expression"] != "0 */2 * * *"
    ):
        raise ValueError("Review existing triggers")


def team(config, apply, *, caller=None, agents=None, resource_log=None, resource_begin=None):
    project = config["project"]
    if not unique(cli("workspace", "member", "list"), "user_id", config["tech_lead"]):
        raise ValueError("Use the human lead's user_id")
    agents = cli("agent", "list") if agents is None else agents
    selected = []
    for role in ("qa", "dev", "review", "verify"):
        if not config[role]:
            raise ValueError(f"Missing {role}")
        for id_ in config[role]:
            agent = unique(agents, "id", id_)
            if (
                not agent
                or (agent.get("instructions") or "").startswith(INACTIVE)
                or agent["max_concurrent_tasks"] != 1
                or not agent["name"].lower().startswith(role + "-")
                or not matches_scope(config, agent, role)
                or id_ in selected
            ):
                raise ValueError(f"Invalid or duplicate {role} agent {id_}")
            if caller and not can_invoke(agent, caller):
                raise ValueError(
                    f"节点 {agent['name']} 归属其他账号且未向当前调度账号开放调用权限，"
                    f"请由节点归属者使用 --allow-dispatcher {caller} 更新权限。"
                )
            selected.append(id_)
    workflow(project, apply, resource_log=resource_log, resource_begin=resource_begin)
    for name in sorted(LABELS - labels().keys()):
        print("Create label", name)
        if apply:
            if resource_begin:
                resource_begin("label", name)
            created = cli("label", "create", "--name", name, "--color", "#4768B2")
            if resource_log:
                resource_log("label", (created or {}).get("id"), name)
    autopilot(project, config["qa"][0], apply, resource_log=resource_log, resource_begin=resource_begin)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config")
    parser.add_argument("--bindings", help="Local agent name to runtime UUID JSON")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--profile", help="Multica CLI profile name")
    args = parser.parse_args()
    if args.profile:
        profile.set(args.profile)
    data = load(args.config)
    check_scope(data)
    if args.bindings:
        register(data, load(args.bindings), args.apply)
    else:
        team(data, args.apply)
