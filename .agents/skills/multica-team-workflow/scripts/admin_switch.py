"""One-shot administrator handover. Each machine acts only as its logged-in owner."""

import hashlib
import json
import re
import uuid
from collections import Counter
from pathlib import Path

from cleanup import node_paths
from installation_sets import complete_set, descriptor, host_name, select_set
from local_tools import ensure_local_tools
from multica_api import check_scope, cli, load, profile
from native import (bootstrap_scan_if_needed, check_admin, merge_policy, native_agents, native_state,
                    print_scan_bootstrap, provision_native, saved_ci, testbot_enabled_for_install, testbot_options_requested)
from native_autopilots import TERMINAL, execution_history, plan_rules, rule_specs
from native_contract import (BRANCH_CI_MARKER, CI_MARKER, DELIVERY_MARKER, ISSUE_BUG_SOURCE_LABEL, LABEL_PREFIX, matches_control,
                             QA_BUG_SOURCE_LABEL, TEST_BUG_SOURCE_LABEL, WORKFLOW_LABELS, MERGE_SLOT_KEY, MERGE_SLOT_MARKER, WORK_WINDOW_KEY,
                             branch_ci_grant, canonical_text, parse_work_window, scope_digest, valid_concurrency,
                             verify_merge_grant, worker_concurrency_matches)
from issue_workspace import MARKER as ISSUE_WORKSPACE_MARKER
from provision import WORKSPACE_ACCESS, can_invoke, permission_args, permission_targets, permissions_need_update, team
from resources import SCOPE, save
from setup_workflow import ROLES, git, matches_scope, repository_id
from naming import local_name

KEY = "mtw_admin_transfer"
JOURNAL = "admin-switch.json"


def encode(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def receipt(plan):
    return plan["control"] + "." + hashlib.sha256(encode(plan).encode()).hexdigest()


def marker(plan, phase):
    return encode(dict(phase=phase, plan=plan))


def validate_control(item, plan, dispatcher):
    meta = item.get("metadata") or {}
    if (not matches_control(item, plan["control"], plan["project"], plan["scope"])
            or meta.get("mtw_native_scope") != plan["scope"]
            or not dispatcher or meta.get("mtw_dispatcher_id") != dispatcher):
        raise ValueError("CONTROL identity changed during admin transfer")
    return meta


def verify_transfer(item, plan, dispatcher=None, *, require_new=False):
    current = (item.get("metadata") or {}).get("mtw_dispatcher_id")
    expected = dispatcher if require_new or current == dispatcher else plan["dispatch"]
    meta = validate_control(item, plan, expected)
    if meta.get(KEY) != marker(plan, "ready"):
        raise ValueError("管理员切换记录已变化或未交出")


def project_issues(config, api):
    seen = set()
    while True:
        page = api("issue", "list", "--project", config["project"], "--include-closed", "--limit", "100", "--offset", str(len(seen)),
                   "--fields", "id,project_id,metadata,assignee_id,status")
        for issue in page["issues"]:
            if issue["id"] in seen or issue["project_id"] != config["project"]:
                raise ValueError("Invalid project issue inventory")
            seen.add(issue["id"])
            yield issue
        if not page["has_more"]:
            break
        if not page["issues"]:
            raise ValueError("Incomplete project issue inventory")


def check_available(config, api):
    # No schedules exist between release and acceptance. Do not create a second controller.
    if any((item.get("metadata") or {}).get(KEY) for item in project_issues(config, api)):
        raise ValueError("该项目正在切换管理员，请使用 --switch-admin accept")


def check_idle(plan):
    ids = {agent for pool in plan["pools"].values() for agent in pool} | set(plan["admins"])
    for issue in project_issues(plan, cli):
        meta = issue.get("metadata") or {}
        if issue["id"] == plan["control"] and (meta.get("mtw_native_maintenance") or meta.get("mtw_native_qa_session")
                                              or meta.get("mtw_native_ci_intake") or MERGE_SLOT_KEY in meta):
            raise ValueError("请先完成维护、会话交接或自动合并")
        if issue.get("status") in {"done", "cancelled"}:
            continue
        if issue.get("assignee_id") in ids:
            raise ValueError("仍有节点持有工单 " + issue["id"])
        if meta.get("mtw_native_scope") != plan["scope"]:
            continue
        claim = meta.get("mtw_native_claim")
        if isinstance(claim, str) and claim:
            claim = json.loads(claim)
        if (meta.get("mtw_native_handoff")
                or claim and (not isinstance(claim, dict) or not claim.get("ticket") or claim["ticket"] != meta.get("mtw_consumed"))
                or meta.get("mtw_ticket") and meta["mtw_ticket"] != meta.get("mtw_consumed")):
            raise ValueError("仍有未消费的领取或交接 " + issue["id"])


def grants(agent):
    mode = agent.get("permission_mode") or agent.get("visibility")
    if mode == "private":
        return set()
    targets = permission_targets(agent)
    if mode != "public_to" or not targets or any(k != "member" for k, _ in targets):
        raise ValueError("请先核实非成员名单式权限，不能自动覆盖 " + agent["name"])
    return {value for _, value in targets}


def regrant(config, path, plan, apply):
    """Replace the old account only. Keep other explicit grants and all worker identities."""
    owner = config["owner"]
    if plan["from"] == plan["to"]:
        return
    changes = []
    for node in config["agents"]:
        role = node["role"][:-3].lower()
        id_ = node["agent_id"]
        if id_ not in plan["pools"].get(role, []):
            raise ValueError("请先同步本机节点与管理员队列 " + node["agent_name"])
        agent = cli("agent", "get", id_)
        if (agent["id"] != id_ or agent["owner_id"] != owner or agent["name"] != node["agent_name"]
                or agent["runtime_id"] != config["bindings"][node["agent_name"]]
                or agent.get("status") != "idle" or agent.get("archived_at") or not matches_scope(config, agent, role)):
            raise ValueError("Worker busy or identity changed: " + id_)
        members = grants(agent)
        allowed, flags = permission_args((members - {plan["from"]}) | {plan["to"]}, owner)
        changes.append((agent, allowed, flags))
    if len({tuple(a) for _, a, _ in changes}) != 1:
        raise ValueError("节点授权名单不一致，保留人工设置，请先核实")
    for agent, allowed, flags in changes:
        if permissions_need_update(agent, allowed):
            print("换权", agent["name"], "→", allowed or "仅本人")
            if apply:
                fresh = cli("agent", "get", agent["id"])
                if (any(fresh.get(k) != agent.get(k) for k in ("id", "runtime_id", "owner_id", "name", "status", "instructions"))
                        or grants(fresh) != grants(agent)):
                    raise ValueError("Worker changed during handover")
                cli("agent", "update", agent["id"], *flags)
                if permissions_need_update(cli("agent", "get", agent["id"]), allowed):
                    raise ValueError("Worker permission change not confirmed")
    if apply:
        config.pop("automatic_dispatcher", None)
        config["allow_dispatchers"] = changes[0][1]
        save(path, config)


def source_agents(state, allow_archived=False):
    nodes = native_agents(state)
    if not nodes or not all(n.get("agent_id") for n in nodes) or len({n["agent_id"] for n in nodes}) != len(nodes):
        raise ValueError("管理员节点 ID 缺失或重复")
    remote = {a["id"]:a for a in cli("agent", "list", "--include-archived")}
    result = []
    for node in nodes:
        agent = remote.get(node["agent_id"])
        role = node.get("role", "Dispatchbot")[:-3].lower()
        if (not agent or agent["owner_id"] != state["owner"] or agent["name"] != node["agent_name"]
                or agent["runtime_id"] != state["bindings"][node["agent_name"]]
                or not matches_scope(state, agent, role)):
            raise ValueError("管理节点身份变化 " + node["agent_name"])
        if agent.get("archived_at"):
            if not allow_archived or permissions_need_update(agent, []):
                raise ValueError("归档节点状态不符")
        elif agent["status"] != "idle" or any(
                task["status"] not in TERMINAL for task in cli("agent", "tasks", agent["id"], "--limit", "200")):
            raise ValueError("管理节点仍有任务 " + agent["name"])
        result.append(agent)
    return result


def check_rule(plan, lane, detail, *, paused=False):
    spec = rule_specs(plan)[lane]
    rule, triggers = detail["autopilot"], detail["triggers"]
    # Handoffs begun before the mtw- prefix pinned the former Chinese titles.
    title = plan.get("rule_titles", {}).get(lane, spec["title"].removeprefix("mtw:"))
    from native_autopilots import known_titles
    if title not in known_titles(lane, plan["project"]):
        raise ValueError("自动化名称不匹配 " + lane)
    expected = dict(id=plan["rules"][lane], title=title, project_id=plan["project"],
                    description=spec["prompt"], execution_mode="run_only", created_by_type="member",
                    created_by_id=plan["from"], assignee_id=plan["admins"][3 if lane == "test" else 2 if lane == "scan" else 0])
    if (any(rule.get(k) != v for k, v in expected.items()) or rule.get("assignee_type", "agent") != "agent"
            or rule.get("status") not in (("paused",) if paused else ("active", "paused"))
            or len(triggers) != 1 or not triggers[0].get("id") or triggers[0]["id"] != plan["triggers"][lane]
            or triggers[0].get("created_by_type", "member") != "member"
            or triggers[0].get("created_by_id", plan["from"]) != plan["from"]
            or triggers[0].get("kind", "schedule") != "schedule" or not triggers[0].get("enabled")
            or triggers[0].get("cron_expression") != spec["cron"] or triggers[0].get("timezone") != "Asia/Shanghai"):
        raise ValueError("自动化或触发器身份发生变化 " + lane)
    if any(r.get("status") not in TERMINAL for r in execution_history(cli, rule["id"])):
        raise ValueError("仍有未结束自动化 Run " + lane)


def prepare(home, config, args, choose, interactive):
    state = native_state(home)
    if (not state or state.get("installation_mode") != "admin" or state.get("pending_registration")
            or state.get("pending_runtime_updates") or state.get("paused_for_update_ids") or state.get("activation_rollback_pending")
            or any(state.get(k) != config[k] for k in (*SCOPE, "branch"))):
        raise ValueError("请使用原管理员的完整套件并先完成在途更新")
    admins = source_agents(state)
    if state.get("embedded", {}).get("dispatcher_agent") != admins[0]["id"]:
        raise ValueError("管理员缓存的 Dispatch 身份不一致")
    ledger = load(home / "resources.json")
    if ledger.get("pending") or ledger.get("legacy_untracked") or any(ledger.get(k) != config[k] for k in SCOPE):
        raise ValueError("Unverified resource ledger")
    rules = plan_rules(home, state, state, cli)
    if not rules["ci"]["id"]:
        del rules["ci"]
    if len(admins) < 3 and not rules["scan"]["id"]:
        del rules["scan"]
    if "test" in rules and len(admins) < 4 and not rules["test"]["id"]:
        del rules["test"]
    if not all(r["data"] and r["record"] and len(r["data"]["triggers"]) == 1 for r in rules.values()):
        raise ValueError("需要有完整创建账本及单一定时触发器的原生自动化")
    workers = {a["id"]: a for a in cli("agent", "list")}
    candidates = []
    local_ids = {n["agent_id"] for n in config["agents"]}
    for role in ROLES:
        for id_ in state[role]:
            a = workers.get(id_)
            if not a or not matches_scope(state, a, role) or a.get("status") != "idle":
                raise ValueError("请先核实队列节点身份与空闲状态 " + id_)
            lines = a["instructions"].splitlines()
            if role == "verify":
                verify_merge_grant(lines)
                if lines.count(BRANCH_CI_MARKER) == 1:
                    branch_ci_grant(lines)
            if ("MTW_NATIVE_WORKER 1" not in lines or lines.count("MTW_NATIVE_LABEL_PREFIX mtw:") != 1
                    or (role == "verify" and (lines.count(CI_MARKER) != 1 or lines.count(MERGE_SLOT_MARKER) != 1))
                    or not worker_concurrency_matches(role, a) or (role != "qa" and (
                        ISSUE_WORKSPACE_MARKER not in lines or lines.count(DELIVERY_MARKER) != 1))):
                raise ValueError("请先更新执行节点协议再交出管理员 " + id_)
            if a["runtime_id"] not in state["bindings"].values() and a["owner_id"] and a["id"] not in local_ids:
                candidates.append(a)
    if args.to_admin:
        members = [dict(m, id=m["user_id"]) for m in cli("workspace", "member", "list")]
        target = choose("to-admin", "接管成员", members, "name", args.to_admin, interactive=interactive)["id"]
        candidates = [a for a in candidates if a["owner_id"] == target]
    if not args.to_node and not args.to_admin:
        raise ValueError("指定 --to-admin 或 --to-node 选择新管理员机器上的执行节点")
    target = choose("to-node", "新机器上的执行节点", candidates, "name", args.to_node, interactive=interactive)
    check_admin(state, target["owner_id"])
    activation = state.get("activation", {})
    quota_ids = set(activation.get("paused_qa_autopilot_ids", []))
    quota_ids.update(activation.get(k) for k in ("paused_dispatch_autopilot_id", "paused_scan_autopilot_id", "paused_test_autopilot_id", "paused_ci_autopilot_id"))
    if activation.get("status") == "quota_blocked" and "paused_dispatch_autopilot_id" not in activation:
        quota_ids.add(state.get("autopilot_id"))
    held_ids = state.get("pause_protection", {}).get("paused_here", [])
    issue_workspace = len(admins) > 1 and not permissions_need_update(admins[1], WORKSPACE_ACCESS)
    issue_concurrency = None
    if len(admins) > 1:
        live_concurrency = admins[1].get("max_concurrent_tasks")
        saved_concurrency = state.get("issue_concurrency")
        if not valid_concurrency("issue", live_concurrency):
            raise ValueError("Issuebot 并行上限无效，请先核实再交出管理员")
        if saved_concurrency is not None and not valid_concurrency("issue", saved_concurrency):
            raise ValueError("缓存中的 Issuebot 并行上限无效，请先核实再交出管理员")
        if saved_concurrency is not None or live_concurrency != 1:
            issue_concurrency = live_concurrency
    plan = dict(merge_policy=merge_policy(state), scope=scope_digest(state), project=state["project"], workspace=state["workspace"],
                branch=state["branch"], repository=state["repository"], nonce=uuid.uuid4().hex,
                control=state["control_issue"], dispatch=admins[0]["id"], admins=[a["id"] for a in admins],
                to=target["owner_id"], target=target["id"], runtime=target["runtime_id"],
                pools={role:state[role] for role in ROLES}, tech_lead=state["tech_lead"],
                excluded=state.get("excluded_labels", ["ai-fix"]), qa_history=state["embedded"]["qa_origin_agent_ids"],
                issue_history=sorted(set(state["embedded"].get("issue_origin_agent_ids", []))
                                     | ({admins[1]["id"]} if len(admins) > 1 else set())),
                test_history=sorted(set(state["embedded"].get("test_origin_agent_ids", []))
                                    | ({admins[3]["id"]} if len(admins) > 3 else set())),
                test_enabled=len(admins) > 3,
                test_config=(state.get("test_git_authorization") or {}).get("scope") if len(admins) > 3 else None,
                issue_workspace=issue_workspace, issue_concurrency=issue_concurrency,
                issue_members=sorted(grants(admins[1]) - {target["owner_id"]}) if len(admins) > 1 and not issue_workspace else [],
                active=[k for k, r in rules.items() if r["data"]["autopilot"]["status"] == "active"],
                rules={k:r["id"] for k,r in rules.items()}, triggers={k:r["data"]["triggers"][0]["id"] for k,r in rules.items()},
                rule_titles={k:r["record"]["name"] for k,r in rules.items()},
                quota=activation.get("status") == "quota_blocked", hold=state.get("operator_hold"),
                quota_paused=[k for k,r in rules.items() if r["id"] in quota_ids],
                held_lanes=[k for k,r in rules.items() if r["id"] in held_ids],
                shared=[r for r in ledger["created"] if r["kind"] in (
                    ("control_issue", "label", "workflow", "issue_view")
                    if target["owner_id"] == state["owner"]
                    else ("control_issue", "label", "workflow")
                )])
    retire_views = [r for r in ledger["created"] if r["kind"] == "issue_view"] if target["owner_id"] != state["owner"] else []
    if retire_views:
        plan["retire_views"] = retire_views
    plan.update(saved_ci(state))
    plan["from"] = state["owner"]
    if "scan" not in rules and plan["active"]:
        plan["active"].append("scan")
    if "ci" not in rules and "dev" in plan["active"]:
        plan["active"].append("ci")
    if {r["id"] for r in ledger["created"] if r["kind"] == "autopilot"} != set(plan["rules"].values()):
        raise ValueError("Unexpected automation in resource ledger")
    for lane, rule in rules.items():
        check_rule(plan, lane, rule["data"])
    meta = validate_control(cli("issue", "get", plan["control"]), plan, plan["dispatch"])
    if meta.get(KEY):
        raise ValueError("已有切换记录，不能重复交出")
    plan["hold"] = meta.get("mtw_native_operator_hold") or plan["hold"]
    if meta.get(WORK_WINDOW_KEY):
        try:
            win = parse_work_window(meta[WORK_WINDOW_KEY])
            if win and win.get("state") == "paused":
                win_lanes = [k for k, r in rules.items() if r["id"] in set(win.get("paused_autopilot_ids") or [])]
                plan["held_lanes"] = sorted(set(plan["held_lanes"]) | set(win_lanes))
        except ValueError:
            pass
    if len(meta) >= 50 or len(encode(dict(meta, **{KEY:marker(plan, "releasing")})).encode()) > 8192:
        raise ValueError("CONTROL 没有足够空间保存交接记录，尚未暂停或移除任何资源")
    print("接管成员", plan["to"], "目标节点", target["name"], "原管理员转为普通成员")
    return plan, state


def set_phase(plan, phase):
    value = marker(plan, phase)
    cli("issue", "metadata", "set", plan["control"], "--key", KEY, "--type", "string", "--value", value)
    meta = validate_control(cli("issue", "get", plan["control"]), plan, plan["dispatch"])
    if meta.get(KEY) != value:
        raise ValueError("管理员切换标记写入未确认")


def inventory():
    result = cli("autopilot", "list")
    rows = result["autopilots"]
    if result.get("total", len(rows)) != len(rows):
        raise ValueError("Incomplete automation inventory")
    return {a["id"] for a in rows if a.get("status") != "archived"}


def check_shared(plan):
    rows = [row for row in cli("label", "list") if row.get("resource_type", "issue") == "issue"]
    labels = {row["id"]:row["name"] for row in rows}
    counts = Counter(labels.values())
    legacy = [entry["name"] for entry in plan["shared"]
              if entry["kind"] == "label" and LABEL_PREFIX + entry["name"] in WORKFLOW_LABELS]
    invalid = [name for name in WORKFLOW_LABELS if counts[name] != 1]
    if legacy or invalid or len(labels) != len(rows):
        raise ValueError("工作流标签未完成迁移或存在冲突，请先核实原套件及标签 ID " + ", ".join(sorted(legacy + invalid)))
    for entry in plan["shared"]:
        if entry["kind"] == "label" and labels.get(entry["id"]) == entry["name"]:
            continue
        if entry["kind"] == "control_issue" and entry["id"] == plan["control"]:
            continue
        if entry["kind"] == "workflow":
            binding = cli("project", "workflow", "get", plan["project"]).get("workflow") or {}
            if binding.get("id") == entry["id"] and binding.get("name") == entry["name"]:
                continue
        if entry["kind"] == "issue_view":
            from issue_views import validate_view
            validate_view(cli("view", "get", entry["id"]), entry,
                          dict(workspace=plan["workspace"], project=plan["project"], owner=plan["from"]))
            continue
        raise ValueError("共享资源身份发生变化 " + entry["id"])


def check_releasing(plan):
    meta = validate_control(cli("issue", "get", plan["control"]), plan, plan["dispatch"])
    if meta.get(KEY) != marker(plan, "releasing"):
        raise ValueError("管理员交出记录变化，停止移除资源")


def release(home, config, path, args, choose, interactive, journal):
    if journal:
        plan, state = journal["plan"], journal["source"]
        if plan["from"] != config["owner"] or plan["scope"] != scope_digest(config):
            raise ValueError("切换记录与当前套件不符")
        if args.to_admin and args.to_admin not in (plan["to"], journal["to_admin"]):
            raise ValueError("不能更换交出记录中的接管账号")
        if args.to_node and args.to_node not in (plan["target"], journal["to_node"]):
            raise ValueError("不能更换已选定的接管机器")
    else:
        plan, state = prepare(home, config, args, choose, interactive)
        journal = dict(action="release", plan=plan, source=state, to_admin=args.to_admin, to_node=args.to_node)
    check_admin(state, plan["to"])
    if (state.get("embedded", {}).get("qa_bug_source_label") not in (None, QA_BUG_SOURCE_LABEL)
            or state.get("embedded", {}).get("issue_bug_source_label") not in (None, ISSUE_BUG_SOURCE_LABEL)
            or state.get("embedded", {}).get("test_bug_source_label") not in (None, TEST_BUG_SOURCE_LABEL)):
        raise ValueError("请先在原管理员套件完成工作流标签迁移")
    check_shared(plan)
    check_idle(plan)
    if plan.get("retire_views"):
        from issue_views import validate_view
        existing_views = cli("view", "list")
        if not isinstance(existing_views, list):
            raise ValueError("Incomplete saved view inventory")
        view_scope = dict(workspace=plan["workspace"], project=plan["project"], owner=plan["from"])
        for entry in plan["retire_views"]:
            if any(v["id"] == entry["id"] for v in existing_views):
                validate_view(cli("view", "get", entry["id"]), entry, view_scope)
    paths, branches = node_paths(config, state["agents"])
    occupied = {Path(n["working_directory"]).resolve() for n in config["agents"] + config.get("retired_agents", [])
                if n.get("working_directory")}
    if occupied.intersection(paths):
        raise ValueError("管理工作树仍由普通执行节点使用，禁止移除")
    if branches:
        raise ValueError("管理节点仍有本地分支，保留现场")
    print("移除旧规则", plan["rules"], "撤销权限并归档", plan["admins"], "保留 CONTROL", plan["control"])
    print("清理专属工作树", *paths)
    regrant(config, path, plan, False)
    meta = validate_control(cli("issue", "get", plan["control"]), plan, plan["dispatch"])
    if meta.get(KEY) not in (None, marker(plan, "releasing"), marker(plan, "ready")):
        raise ValueError("另一个管理员切换正在进行")
    if not args.apply:
        print("仅预览。确认接管机器、本机未发布变更及飞书绑定后追加 --apply。")
        return
    save_journal(home, journal)
    if not meta.get(KEY):
        set_phase(plan, "releasing")
    if meta.get(KEY) != marker(plan, "ready"):
        # A retry after a lost delete/archive response only touches surviving exact IDs.
        for lane, id_ in plan["rules"].items():
            if id_ in inventory():
                data = cli("autopilot", "get", id_)
                check_rule(plan, lane, data)
                if data["autopilot"]["status"] == "active":
                    cli("autopilot", "update", id_, "--status", "paused")
                check_rule(plan, lane, cli("autopilot", "get", id_), paused=True)
        source_agents(state, True)
        check_idle(plan)
        check_shared(plan)
        check_releasing(plan)
        regrant(config, path, plan, True)
        for lane, id_ in plan["rules"].items():
            if id_ in inventory():
                check_releasing(plan)
                check_rule(plan, lane, cli("autopilot", "get", id_), paused=True)
                cli("autopilot", "delete", id_, json_output=False)
                if id_ in inventory():
                    raise ValueError("旧自动化移除未确认 " + id_)
        if plan.get("retire_views"):
            from issue_views import validate_view
            view_scope = dict(workspace=plan["workspace"], project=plan["project"], owner=plan["from"])
            for entry in plan["retire_views"]:
                existing_views = cli("view", "list")
                if not isinstance(existing_views, list):
                    raise ValueError("Incomplete saved view inventory")
                if any(v["id"] == entry["id"] for v in existing_views):
                    check_releasing(plan)
                    validate_view(cli("view", "get", entry["id"]), entry, view_scope)
                    cli("view", "delete", entry["id"])
                    remaining = cli("view", "list")
                    if not isinstance(remaining, list) or any(v["id"] == entry["id"] for v in remaining):
                        raise ValueError("旧管理员视图移除未确认 " + entry["id"])
        for id_ in plan["admins"]:
            check_releasing(plan)
            current = next(a for a in source_agents(state, True) if a["id"] == id_)
            if not current.get("archived_at"):
                cli("agent", "update", id_, "--permission-mode", "private")
                fresh = next(a for a in source_agents(state, True) if a["id"] == id_)
                if permissions_need_update(fresh, []):
                    raise ValueError("撤销旧节点权限失败 " + id_)
                cli("agent", "archive", id_)
        archived = source_agents(state, True)
        if not all(a.get("archived_at") for a in archived):
            raise ValueError("旧管理员节点归档未确认")
        check_releasing(plan)
        for directory in node_paths(config, state["agents"])[0]:
            git(config["repo_dir"], "worktree", "remove", str(directory))
        for agent in archived:
            skill = home / "skills" / local_name(agent["name"]) / "SKILL.md"
            if skill.exists() and skill.resolve() == skill and not skill.is_symlink():
                if skill.read_text(encoding="utf-8").strip() == canonical_text(agent["instructions"]).strip():
                    skill.unlink()
                    if not any(skill.parent.iterdir()):
                        skill.parent.rmdir()
        # Only remove the admin manifests (including immutable dispatch-config.json). Portable data is pinned on CONTROL.
        for filename in ("native.json", "team.json", "resources.json", "dispatch-config.json"):
            file = home / filename
            if file.exists():
                if file.is_symlink() or file.resolve() != file:
                    raise ValueError("管理员缓存路径异常，请保留并核实")
                cached = load(file)
                keys = ("workspace", "project", "repository") if filename == "dispatch-config.json" else ("workspace", "project", "repo_dir", "repository")
                if any(cached.get(k) != config[k] for k in keys):
                    raise ValueError("管理员缓存归属变化，请保留并核实")
                file.unlink()
        save(path, dict(config, installation_mode="member"))
        complete_set(home, "member")
        set_phase(plan, "ready")
    print("管理员已交出。其他成员执行 --switch-admin grant，新机器执行 --switch-admin accept。")
    print("--handoff", receipt(plan))
    print("若旧 Issuebot 已连接飞书，须解除旧绑定并在新 Issuebot 的消息渠道重新扫码。")
    (home / JOURNAL).unlink()


def save_journal(home, journal):
    ignore = home / ".gitignore"
    if not ignore.exists() or JOURNAL not in ignore.read_text(encoding="utf-8").splitlines():
        with ignore.open("a", encoding="utf-8") as stream:
            stream.write("\n" + JOURNAL + "\n")
    save(home / JOURNAL, journal)


def read_plan(code, config):
    control, _, digest = (code or "").partition(".")
    if not re.fullmatch(r"[A-Za-z0-9-]+", control) or not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("需要原管理员 release 返回的 --handoff 校验码")
    item = cli("issue", "get", control)
    raw = (item.get("metadata") or {}).get(KEY)
    if not isinstance(raw, str):
        raise ValueError("该切换校验码已使用或不存在")
    plan = json.loads(raw).get("plan")
    if (not isinstance(plan, dict) or receipt(plan) != code or plan.get("scope") != scope_digest(config)
            or any(plan.get(k) != config[k] for k in ("workspace", "project", "repository", "branch"))):
        raise ValueError("切换校验码或项目范围不符")
    return item, plan


def check_pool_permissions(plan, agents, pending_local=()):
    """Only this machine's incoming workers can defer revocation until regrant."""
    by_id = {a["id"]:a for a in agents}
    for pool in plan["pools"].values():
        for id_ in pool:
            worker = by_id.get(id_)
            if not worker or not can_invoke(worker, plan["to"]):
                raise ValueError("请由执行节点所有者先运行 --switch-admin grant，缺少授权 " + id_)
            # Owners always retain access to their own agents.
            if (plan["from"] != plan["to"] and worker["owner_id"] != plan["from"]
                    and id_ not in pending_local and can_invoke(worker, plan["from"])):
                raise ValueError("执行节点仍授权旧管理员，请由节点所有者完成 grant " + id_)
    target = by_id[plan["target"]]
    if target["runtime_id"] != plan["runtime"] or target["owner_id"] != plan["to"]:
        raise ValueError("目标设备绑定变化")


def accept(home, config, path, args, plan, rows, members, choose, select_admin_options, interactive, journal):
    owner = config["owner"]
    local_ids = {n["agent_id"] for n in config["agents"]}
    if owner != plan["to"] or plan["target"] not in local_ids:
        raise ValueError("仅指定的接管账号和本机套件可以接管")
    if not any(r["id"] == plan["runtime"] and r["status"] == "online" for r in rows):
        raise ValueError("请在选定的接管设备上使用在线 Runtime")
    if not journal and any((home / name).exists() for name in ("native.json", "resources.json", "team.json", "dispatch-config.json")):
        raise ValueError("目标缓存已有管理员资源，禁止覆盖")
    if set(plan["rules"].values()) & inventory():
        raise ValueError("原管理员的自动化尚未移除")
    if plan.get("retire_views"):
        existing_views = cli("view", "list")
        if not isinstance(existing_views, list):
            raise ValueError("Incomplete saved view inventory")
        if {v["id"] for v in existing_views} & {e["id"] for e in plan["retire_views"]}:
            raise ValueError("原管理员的共享视图尚未移除")
    check_shared(plan)
    data = {k:config[k] for k in ("workspace", "project", "branch", "repository", "repo_dir", "workflow_version",
                                 "profile", "set_id", "member", "machine", "postfix", "node_postfix",
                                 "managed_task_environment", "worktree_root") if k in config}
    data.update(plan["pools"], installation_mode="admin", tech_lead=plan["tech_lead"], excluded_labels=plan["excluded"])
    saved = native_state(home)
    if plan.get("test_enabled"):
        test_cfg = plan.get("test_config") or {}
        if getattr(args, "playwright_root", None) is None and test_cfg.get("playwright_root") is not None:
            args.playwright_root = test_cfg["playwright_root"]
        if getattr(args, "playwright_test_dir", None) is None and test_cfg.get("playwright_test_dir") is not None:
            args.playwright_test_dir = test_cfg["playwright_test_dir"]
    select_admin_options(args, data, owner, saved, interactive, transfer=plan)
    if args.issue_concurrency is None:
        args.issue_concurrency = saved.get("issue_concurrency", plan.get("issue_concurrency"))
    if not args.issue_private and not args.allow_issue_member and not args.issue_workspace:
        args.issue_workspace = plan.get("issue_workspace") is True
    args.issue_members = None if args.issue_workspace else ([] if args.issue_private else plan["issue_members"])
    if args.allow_issue_member:
        args.issue_members = sorted({choose("allow-issue-member", "Issuebot 调用成员", members, "name", m,
                                            interactive=interactive)["id"] for m in args.allow_issue_member})
    if set(args.issue_members or []) - {m["id"] for m in members}:
        raise ValueError("Issuebot 原名单含离开工作区的成员，请明确新名单或 --issue-private")
    remote = cli("agent", "list")
    check_pool_permissions(plan, remote, pending_local=local_ids)
    regrant(config, path, plan, False)
    check_idle(plan)
    team(data, False, caller=owner, agents=remote)
    if plan.get("retire_views"):
        from issue_views import ensure_issue_views
        ensure_issue_views(home, dict(data, owner=owner), False)
    options = dict(member=config["member"], rows=rows, args=args, transfer=plan)
    provision_native(data, home, {"id":owner}, agents=remote, apply=False, **options)
    print("接管原 CONTROL", plan["control"], "按原启停状态重建自动化", plan["active"],
          "hold", plan["hold"], "quota_blocked", plan["quota"])
    if not args.apply:
        print("仅预览，未修改配置或节点。")
        return
    ledger_path = home / "resources.json"
    if not journal:
        journal = dict(action="accept", plan=plan)
        save_journal(home, journal)
    if not ledger_path.exists():
        save(ledger_path, dict({k:config[k] for k in SCOPE}, created=plan["shared"], pending=[]))
    ledger = load(ledger_path)
    if ledger.get("pending") or [r for r in ledger["created"] if r["kind"] not in ("autopilot", "issue_view")] != [r for r in plan["shared"] if r["kind"] != "issue_view"]:
        raise ValueError("共享资源账本有变化或创建请求待核实")
    if any(r not in ledger["created"] for r in plan["shared"] if r["kind"] == "issue_view"):
        raise ValueError("共享资源账本有变化或创建请求待核实")
    regrant(config, path, plan, True)
    check_pool_permissions(plan, cli("agent", "list"))
    result = provision_native(data, home, {"id":owner}, apply=True, trigger_scan=False, **options)
    if plan.get("retire_views"):
        from issue_views import ensure_issue_views
        ensure_issue_views(home, dict(data, owner=owner), True)
    current = native_state(home)
    current_plans = plan_rules(home, current, current, cli)
    if "test" in current_plans and not any(n.get("role") == "Testbot" for n in native_agents(current)) and not current_plans["test"]["id"]:
        del current_plans["test"]
    for lane, rule in current_plans.items():
        ap = rule["data"]["autopilot"]
        expected = "active" if lane in plan["active"] and not (plan["quota"] or current.get("operator_hold")) else "paused"
        if ap["status"] != expected or ap["created_by_id"] != owner:
            raise ValueError("接管自动化状态未确认 " + lane)
    check_pool_permissions(plan, cli("agent", "list"))
    save(home / "team.json", result)
    save(path, dict(config, installation_mode="admin", tech_lead=data["tech_lead"]))
    complete_set(home, "admin")
    verify_transfer(cli("issue", "get", plan["control"]), plan, result["dispatch"], require_new=True)
    save(home / JOURNAL, dict(journal, finished=result["dispatch"]))
    cli("issue", "metadata", "delete", plan["control"], "--key", KEY)
    meta = validate_control(cli("issue", "get", plan["control"]), plan, result["dispatch"])
    if KEY in meta:
        raise ValueError("切换标记清除未确认，原命令可重试")
    finish_accept(home, plan, result["dispatch"], meta)


def finish_accept(home, plan, dispatcher, meta):
    """Complete the deferred scan even if the transfer marker deletion lost its response."""
    result = load(home / "team.json")
    current = native_state(home)
    if (current.get("owner") != plan["to"] or scope_digest(current) != plan["scope"]
            or current.get("control_issue") != plan["control"] or result.get("dispatch") != dispatcher
            or current["agents"][0].get("agent_id") != dispatcher):
        raise ValueError("管理员接管缓存与已确认的 CONTROL 不一致")
    scan = result.get("scan_bootstrap") or {}
    if scan.get("action") in ("deferred", "deferred_transfer"):
        scan = bootstrap_scan_if_needed(current, cli, control_metadata=meta, apply=True)
        result["scan_bootstrap"] = scan
        save(home / "team.json", result)
    (home / JOURNAL).unlink()
    if scan:
        print_scan_bootstrap(scan)
    from feishu_notify import setup_guidance
    print(setup_guidance(home)["summary_line"])
    print("新管理员接管完成。请核对新 Issuebot 的飞书绑定，并等待已启用的自动化自然运行。")


def switch_admin(args, choose, local_runtimes, select_admin_options, interactive):
    if (args.mode or args.team or args.new_set or args.roles or args.switch_engine or args.resume_native
            or args.private or args.allow_dispatcher or args.verify_commit or args.verify_push
            or args.verify_merge or args.verify_ci_branch or getattr(args, "worktree_root", None)
            or any(getattr(args, "verify_optimization_" + k, None) for k in ("commit", "push", "merge"))):
        raise ValueError("--switch-admin 使用已有套件，不能与安装、清理或其他角色变更合用")
    if args.switch_admin != "release" and (args.to_admin or args.to_node):
        raise ValueError("--to-admin 和 --to-node 仅用于 release")
    if args.switch_admin != "accept" and (args.issue_private or args.allow_issue_member or args.issue_workspace
                                          or args.issue_concurrency is not None or args.scan_publish
                                          or testbot_options_requested(args)
                                          or args.merge_policy or args.ci_mode or args.ci_checks):
        raise ValueError("CI 模式、合并策略、Issuebot、Scanbot 和 Testbot 的权限选项仅用于 accept")
    args.reuse = True
    repo = Path(git(args.repo_dir, "rev-parse", "--show-toplevel")).resolve()
    home = select_set(args, repo, choose, interactive)
    from contextlib import nullcontext
    from installation_lock import installation_lock
    with installation_lock(home, f"admin switch {args.switch_admin}") if args.apply else nullcontext():
        return _switch_admin_locked(args, home, repo, choose, local_runtimes, select_admin_options, interactive)


def _switch_admin_locked(args, home, repo, choose, local_runtimes, select_admin_options, interactive):
    files = list(home.glob("local-node-*.json"))
    if len(files) != 1 or list(home.glob("local-node-*.json.new")) or (home / "cleanup-state.json").exists():
        raise ValueError("请先在当前机器完成一套成员节点安装或结束未完成的变更")
    path = files[0]
    for file in (path, home / JOURNAL, home / "resources.json", home / "team.json", home / ".gitignore"):
        if file.is_symlink() or file.resolve() != file:
            raise ValueError("Redirected transfer path")
    config = load(path)
    desc = descriptor(home)
    if (not config.get("agents") or config.get("repo_dir") != str(repo) or config["repository"] != repository_id(repo)
            or desc.get("hostname", host_name()) != host_name() or desc.get("provisioning")
            or any(desc.get(k, config[k]) != config[k] for k in ("workspace", "project", "owner", "repo_dir"))):
        raise ValueError("管理员切换的本机、账号或仓库归属不符")
    for field in ("profile", "workspace", "project", "branch", "member", "machine"):
        if getattr(args, field) and getattr(args, field) != config.get(field):
            raise ValueError("切换时不能变更原套件范围 " + field)
    profile.set(config.get("profile") or None)
    check_scope(config)
    if cli("user", "profile", "get")["id"] != config["owner"]:
        raise ValueError("请使用当前套件所属账号")
    journal = load(home / JOURNAL) if (home / JOURNAL).exists() else None
    if journal and journal["action"] != args.switch_admin:
        raise ValueError("请先完成原切换步骤 " + journal["action"])
    if args.switch_admin == "release":
        return release(home, config, path, args, choose, interactive, journal)
    if journal and journal.get("finished") and receipt(journal["plan"]) == args.handoff:
        plan = journal["plan"]
        item = cli("issue", "get", plan["control"])
        meta = validate_control(item, plan, journal["finished"])
        if KEY not in meta:
            if args.apply:
                check_admin(dict(config, installation_mode="admin"), plan["to"])
                ensure_local_tools()
                finish_accept(home, plan, journal["finished"], meta)
            else:
                print("已确认移交标记清除，应用后将完成剩余接管步骤。")
            return
    item, plan = read_plan(args.handoff, config)
    if journal and journal["plan"] != plan:
        raise ValueError("切换记录不一致")
    cached = native_state(home)
    verify_transfer(item, plan, (cached.get("agents") or [{}])[0].get("agent_id") if journal else None)
    check_admin(dict(config, installation_mode="admin"), plan["to"])
    if args.switch_admin == "grant":
        if cached:
            raise ValueError("只允许成员套件更新调用权限")
        return regrant(config, path, plan, args.apply)
    if testbot_enabled_for_install(cached, args, plan):
        test_cfg = plan.get("test_config") or {}
        tools_report = ensure_local_tools(
            include_playwright=True,
            repo_dir=str(repo),
            playwright_root=(args.playwright_root if getattr(args, "playwright_root", None) is not None else test_cfg.get("playwright_root", "")),
            test_engine=getattr(args, "test_engine", None) or getattr(args, "dispatch_engine", None),
        )
    else:
        tools_report = ensure_local_tools()
    for tool in (tools_report or {}).get("tools", []):
        if tool.get("note"):
            print("提示：", tool["note"])
    rows = local_runtimes(config["owner"], config["workspace"], args.start_daemon, args.device, interactive)
    members = [dict(m, id=m["user_id"]) for m in cli("workspace", "member", "list")]
    return accept(home, config, path, args, plan, rows, members, choose, select_admin_options, interactive, journal)
