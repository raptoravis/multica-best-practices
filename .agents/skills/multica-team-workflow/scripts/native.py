"""Install Multica-native orchestration. No code in this module runs as a scheduler."""

import hashlib
import json
import re
from pathlib import Path

from model_settings import select_settings
from codex_binding import device_binding
from engine_switch import switch_target
from runtime_auth import auth_context_message, saved_auth_context, quota_block_message
from multica_api import cli, load
from native_contract import POLICY, PROTOCOL, QA_BUG_SOURCE_LABEL, canonical_text, scope_digest
from native_autopilots import plan_rules, rule_specs, install_rules
from issue_workspace import MARKER as ISSUE_WORKSPACE_MARKER
from naming import chosen_name, local_name, naming_options
from provision import can_invoke, register
from resources import Ledger, save
from setup_workflow import ROOT, ROLES, common, git, machine_name, matches_scope, scope_marker, valid, worktree


def native_state(home):
    file = Path(home) / "native.json"
    if file.is_symlink() or file.resolve() != file:
        raise ValueError("Redirected native configuration")
    return load(file) if file.exists() else {}


def pause_native(home, config):
    """Pause only the pinned native rule before changing worker instructions or the roster."""
    state = native_state(home)
    retire_legacy(Path(home))
    if not state.get("autopilot_id"):
        return
    if any(state.get(k) != config.get(k) for k in ("workspace", "project", "repository", "branch", "owner")):
        raise ValueError("Native dispatcher belongs to another scope")
    plans = plan_rules(home, state, state, cli)
    paused = set(state.get("paused_for_update_ids", []))
    assignees = {state["agents"][0]["agent_id"]}
    for plan in plans.values():
        if not plan["data"]:
            continue
        ap = plan["data"]["autopilot"]
        assignees.add(ap["assignee_id"])
        if ap["status"] == "active":
            paused.add(ap["id"])
            state["paused_for_update_ids"] = sorted(paused)
            save(Path(home) / "native.json", state)
            cli("autopilot", "update", ap["id"], "--status", "paused")
    for id_ in assignees:
        if cli("agent", "get", id_)["status"] != "idle":
            raise ValueError("Native dispatch/QA Run is still active; rules paused, wait for its handoff and retry")


def select_runtime(rows, owner, previous, requested=None):
    candidates = [r for r in rows if r["owner_id"] == owner and r["status"] == "online"]
    old = previous.get("agents", [{}])[0]
    target = requested or previous.get("bindings", {}).get(old.get("agent_name")) or "codex"
    matches = [r for r in candidates if r["id"] == target] or [r for r in candidates if r["provider"].lower() == target.lower()]
    if len(matches) != 1:
        raise ValueError("Native dispatch needs one local online runtime; select --dispatch-engine by runtime UUID or provider")
    return matches[0]


def render_dispatch(config, name, native_config):
    content = (ROOT / "templates" / "skills" / "multica-dispatchbot-coordinator" / "SKILL.md").read_text(encoding="utf-8")
    values = dict(NODE=name, WORKSPACE=config["workspace"], PROJECT=config["project"], TECH_LEAD=config["tech_lead"],
                  SCOPE=scope_digest(config), CONFIG=json.dumps(native_config, ensure_ascii=False, sort_keys=True, indent=2),
                  POLICY=json.dumps(POLICY, ensure_ascii=False, sort_keys=True, indent=2))
    content = re.sub(r"__([A-Z_]+)__", lambda m: values.get(m[1], m[0]), content)
    return content + "\n" + scope_marker(config, name, "dispatch") + "\n"


def activation_decision(old, ap_status, resume=False, recovered=False):
    if old.get("operator_hold"):
        return "paused", False
    if old.get("activation", {}).get("status") == "quota_blocked" and not resume and not recovered:
        return "quota_blocked", False
    if old.get("autopilot_id") and ap_status == "paused" and not old.get("paused_for_update") and not resume:
        return "paused", False
    return "awaiting_run", True


def provision_native(team, home, user, *, member, rows=None, runtime_loader=None, args=None, agents=None, apply=False):
    home = Path(home)
    member=valid(member.strip()).lower()
    old = native_state(home)
    scope = dict(team, owner=user["id"], member=member, machine=machine_name(getattr(args, "machine", None) or old.get("machine") or team.get("machine")))
    for field in ("workspace", "project", "repository", "repo_dir", "owner"):
        if old and old.get(field) != scope[field]:
            raise ValueError("Native configuration belongs to another installation")
    if not all(team.get(role) for role in ROLES):
        raise ValueError("Native dispatcher requires all four worker pools")
    remote = cli("agent", "list") if agents is None else agents
    workers = {a["id"]:a for a in remote}
    for role in ROLES:
        for id_ in team[role]:
            a = workers.get(id_)
            if (not a or "MTW_NATIVE_WORKER 1" not in (a.get("instructions") or "")
                    or (role in ("dev", "review", "verify") and ISSUE_WORKSPACE_MARKER not in (a.get("instructions") or "").splitlines())
                    or not matches_scope(team, a, role) or not can_invoke(a, user["id"])):
                raise ValueError(f"Upgrade/authorize native worker before enabling dispatch: {id_}")
    title = rule_specs(scope)["dev"]["title"]
    created = load(home / "resources.json").get("created", []) if (home / "resources.json").exists() else []
    plans = plan_rules(home, scope, old, cli)
    all_rows = rows if rows is not None else runtime_loader()
    prior = old.get("agents", [{}])[0]
    switched = switch_target(prior, getattr(args, "engine_switches", {})) if prior else None
    if switched and getattr(args, "dispatch_engine", None):
        raise ValueError("Use either --switch-engine for Dispatch or --dispatch-engine, not both")
    runtime = select_runtime(all_rows, user["id"], old,
                             switched or getattr(args, "dispatch_engine", None))
    engine = runtime["provider"].lower()
    auth_context = None
    pinned = device_binding(runtime)
    if engine == "codex":
        auth_context = saved_auth_context(home, old.get("auth_context", {}), runtime["id"])
        if pinned:
            if auth_context.get("expected_runtime", pinned) != pinned:
                raise ValueError("本机固定的 Codex 账户与套件期望账户不符")
            auth_context["expected_runtime"] = pinned
        print(auth_context_message(auth_context))
    prior = old.get("agents", [{}])[0]
    naming_cache=old if old.get("agents") else team
    selector = getattr(args, "postfix_selector", None)
    if selector:
        selector(old, member, scope["machine"], [("dispatch", engine)])
    name = chosen_name("dispatch",member,scope["machine"],engine,args,naming_cache,prior,getattr(args,"set_id",team.get("set_id","default")))
    postfix,overrides,_ = naming_options(args,naming_cache)
    scope.update(postfix=postfix,node_postfix=overrides,set_id=getattr(args,"set_id",old.get("set_id","default")))
    local = prior.get("local_name") or local_name(prior.get("agent_name") or name)
    if not re.fullmatch(r"[A-Za-z0-9_-]+", local):
        raise ValueError("Invalid native worktree identity")
    repo = Path(scope["repo_dir"])
    key = hashlib.sha256(f"{common(repo)}|{scope['workspace']}|{scope['project']}".encode()).hexdigest()[:12]
    directory = repo.parent / f"wt-{key}-{local}"
    if directory.exists():
        worktree(repo, directory, "refs/remotes/origin/" + scope["branch"])
    node = dict(agent_name=name, local_name=local, role="Dispatchbot", engine=engine,
                working_directory=str(directory), skill="multica-dispatchbot-coordinator",
                instructions=str(home / "skills" / local_name(name) / "SKILL.md"))
    if prior and prior.get("engine") != engine:
        node["thinking_level"] = ""
        node["engine_switch_source"] = prior["engine"]
    elif prior.get("engine_switch_source"):
        node["engine_switch_source"] = prior["engine_switch_source"]
    if prior.get("agent_id"):
        node["agent_id"] = prior["agent_id"]
    elif any(a["name"].casefold() == name.casefold() for a in remote):
        raise ValueError("Native Agent ID record is missing; refusing to adopt a same-name Agent")
    model = getattr(args, "dispatch_model", None)
    effort = getattr(args, "dispatch_effort", None)
    select_settings([node], old, f"dispatch={model}" if model else None,
                    f"dispatch={effort}" if effort else None,
                    codex_home=pinned["codex_home"] if pinned else None)
    ledger = Ledger(home, scope) if apply else None
    if ledger:
        ledger.require_resolved()
        ignore = home / ".gitignore"
        if ignore.is_symlink() or ignore.resolve() != ignore:
            raise ValueError("Redirected cache ignore file")
        current_ignore = ignore.read_text(encoding="utf-8") if ignore.exists() else ""
        missing = [line for line in ("native.json", "resources.json") if line not in current_ignore.splitlines()]
        if missing:
            with ignore.open("a", encoding="utf-8") as stream:
                stream.write(("\n" if current_ignore and not current_ignore.endswith("\n") else "") + "\n".join(missing) + "\n")
    controls = [e for e in created if e["kind"] == "control_issue"]
    if len(controls) > 1:
        raise ValueError("Ambiguous native control Issue; review exact installation records")
    marker = "MTW_NATIVE_CONTROL " + scope_digest(scope)
    description = marker + "\nMultica native dispatch state; not a business Bug. Managed by this installation."
    control = old.get("control_issue") or (controls[0]["id"] if controls else None)
    if control:
        item = cli("issue", "get", control)
        if item["project_id"] != scope["project"] or canonical_text(item.get("description")) != canonical_text(description):
            raise ValueError("Native control Issue identity changed")
        metadata = item.get("metadata") or {}
        if (metadata.get("mtw_native_scope") not in (None, scope_digest(scope))
                or metadata.get("mtw_dispatcher_id") not in (None, node.get("agent_id"))):
            raise ValueError("Native control ownership metadata changed")
        if metadata.get("mtw_native_operator_hold"):
            old["operator_hold"] = metadata["mtw_native_operator_hold"]
    elif apply:
        control_title = "MTW native dispatch " + scope["project"]
        ledger.begin("control_issue", control_title, description=description)
        item = cli("issue", "create", "--project", scope["project"], "--status", "blocked",
                   "--title", control_title, "--description-stdin", "--pr-auto-complete", "off", stdin=description)
        control = item["id"]
        ledger.record("control_issue", control, control_title, description=description)
    else:
        control = "PREVIEW_CONTROL"
        print("Create native control Issue", marker)
    if apply:
        labels = [l for l in cli("label", "list") if l["name"] == "type:dispatch-control"]
        if len(labels) != 1:
            raise ValueError("Native control label is missing or ambiguous")
        if labels[0]["id"] not in {l["id"] for l in item.get("labels", [])}:
            cli("issue", "label", "add", control, labels[0]["id"])
    embedded = {k:scope[k] for k in ("workspace", "project", "repository", "branch", "tech_lead")}
    embedded.update(protocol=PROTOCOL, native_scope=scope_digest(scope), control_issue=control,
                    workspace_mode="issue-shared",
                    dispatcher_agent=node.get("agent_id", "PENDING_DISPATCH_ID"), merge_policy="manual",
                    qa_bug_source_label=QA_BUG_SOURCE_LABEL,
                    qa_origin_agent_ids=sorted(set(team["qa"]) | set(old.get("embedded", {}).get("qa_origin_agent_ids", []))
                                              | {a["id"] for a in old.get("embedded", {}).get("pools", {}).get("qa", [])}),
                    excluded_labels=team.get("excluded_labels", ["ai-fix"]),
                    pools={r: [{"id": id_, "runtime_id": workers[id_]["runtime_id"], "name": workers[id_]["name"]}
                               for id_ in team[r]] for r in ROLES})
    if scope.get("profile"):
        embedded["profile"] = scope["profile"]
    instructions = render_dispatch(scope, name, embedded)
    node["preview_instructions"] = instructions
    registration = dict(scope, agents=[node], retired_agents=[], bindings={name:runtime["id"]})
    renames = {name:prior["agent_name"]} if prior.get("agent_name") and prior["agent_name"] != name else {}
    kwargs = dict(owner=user["id"], local_ids={r["id"] for r in all_rows}, renames=renames)
    register(registration, registration["bindings"], False, **kwargs)
    for lane, plan in plans.items():
        print("Native Autopilot", plan["spec"]["title"], plan["spec"]["cron"], "Asia/Shanghai", "Dispatch Agent / max_concurrent_tasks=1")
    if not apply:
        listed_ap = (plans["dev"]["data"] or {}).get("autopilot", {})
        runtime_status, _ = activation_decision(old, listed_ap.get("status"), getattr(args,"resume_native",False))
        if runtime_status == "quota_blocked":
            print(quota_block_message())
        return dict(team, dispatch_backend="multica-native", dispatch=node.get("agent_id", "PREVIEW_DISPATCH"), control_issue=control, runtime_status=runtime_status)
    # Only install-time setup runs locally. All future dispatch state and work run in Multica.
    git(repo, "fetch", "origin", f"refs/heads/{scope['branch']}:refs/remotes/origin/{scope['branch']}")
    worktree(repo, directory, "refs/remotes/origin/" + scope["branch"])
    target = Path(node["instructions"])
    if target.resolve() != target or target.is_symlink():
        raise ValueError("Redirected native instructions")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(instructions, encoding="utf-8")
    state = dict(registration, control_issue=control, dispatch_backend="multica-native")
    if engine == "codex":
        state["auth_context"] = auth_context
    if old.get("activation"):
        state["activation"] = old["activation"]
    for key in ("autopilot_id", "qa_autopilot_id", "paused_for_update", "paused_for_update_ids", "operator_hold"):
        if key in old:
            state[key] = old[key]
    node.pop("preview_instructions")
    if not node.get("agent_id"):
        state["pending_registration"] = True
        save(home / "native.json", state)
    def checkpoint(n, id_):
        n["agent_id"] = id_
        state.pop("pending_registration", None)
        save(home / "native.json", state)
    ids = register(registration, registration["bindings"], True, checkpoint=checkpoint, **kwargs)
    dispatcher = ids[name]
    embedded["dispatcher_agent"] = dispatcher
    final = render_dispatch(scope, name, embedded)
    target.write_text(final, encoding="utf-8")
    # The final instructions embed the real ID and the server control Issue, not a local file path.
    register(registration, registration["bindings"], True, **dict(kwargs, renames={}))
    for key, value in dict(mtw_native_scope=scope_digest(scope), mtw_dispatcher_id=dispatcher, mtw_native_version=str(PROTOCOL)).items():
        if (item.get("metadata") or {}).get(key) != value:
            cli("issue", "metadata", "set", control, "--key", key, "--type", "string", "--value", value)
    retire_legacy(home)
    resume = getattr(args, "resume_native", False)
    blocked = old.get("activation", {}).get("status") == "quota_blocked" and not resume
    state["embedded"] = embedded
    runtime_status = install_rules(home, state, old, plans, dispatcher, ledger, cli, quota_blocked=blocked, resume=resume)
    ap_id = state["autopilot_id"]
    if resume and runtime_status == "awaiting_run":
        state["activation"] = {"status":"awaiting_run"}
        cli("issue","metadata","set",control,"--key","mtw_native_activation","--type","string","--value","awaiting_run")
    save(home / "native.json", state)
    ledger.require_resolved()
    print("Native dispatch configured", dispatcher, ap_id, "control", control, "runtime",runtime_status)
    return dict(team, dispatch_backend="multica-native", dispatch=dispatcher, control_issue=control, dispatch_autopilot=ap_id,
                qa_dispatch_autopilot=state["qa_autopilot_id"], runtime_status=runtime_status)


def retire_legacy(home):
    if (home / "dispatcher-service.json").exists():
        from cleanup import service_control
        service_control(home, apply=True)
        verified = service_control(home)
        if verified["task_exists"] or verified["worker_count"]:
            raise ValueError("Old external dispatch service remains; native activation blocked")
        legacy = load(home / "dispatcher-service.json")
        legacy["status"] = "removed"
        save(home / "dispatcher-service.json", legacy)
        bootstrap = home / "install-dispatcher.ps1"
        if bootstrap.exists():
            bootstrap.write_text("throw 'External dispatcher is retired. Use the native Multica Dispatch Agent and Autopilot.'\n", encoding="utf-8")
