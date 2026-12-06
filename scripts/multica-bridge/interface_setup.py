"""Owned interface-agent and intake-skill provisioning via native CLI (Python 3.9+)."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import interface_skill
import intake_agent


OWNED_MARKER = "MULTICA_BRIDGE_INTERFACE_V1"


def template_instructions(language, api):
    path = Path(__file__).resolve().parents[2] / "templates" / language / "agents" / "bridge-interface.md"
    try:
        text = path.read_text(encoding="utf-8-sig")
        instructions = text.split("```text\n", 1)[1].split("\n```", 1)[0]
    except (OSError, UnicodeError, IndexError):
        raise api.BridgeError("Cannot load the owned interface-agent template.") from None
    if OWNED_MARKER not in instructions or len(instructions.encode("utf-8")) > 24000:
        raise api.BridgeError("Invalid or oversized interface-agent template.")
    return instructions


def interface_setup(args, path, api=None):
    if api is None:
        import bridge as api
    missing = not all((args.team_workspace, args.private_workspace))
    interactive = args.interactive or (missing and sys.stdin.isatty())
    if missing and not interactive:
        raise api.BridgeError("Supply both workspace UUIDs, or use --interactive to select them.")
    cli = api.CLI(args.cli_path)
    if missing:
        workspaces = cli.call(None, ["workspace", "list"])
        if not isinstance(workspaces, list) or any(not isinstance(x, dict) for x in workspaces):
            raise api.BridgeError("Malformed workspace list.")
        for record in workspaces:
            api.uid(record.get("id"))
        if not args.team_workspace:
            choices = [x for x in workspaces if not args.private_workspace or x["id"] != api.uid(args.private_workspace)]
            args.team_workspace = api.choose_record(choices, "Team workspace / 团队工作区:")["id"]
        if not args.private_workspace:
            choices = [x for x in workspaces if x["id"] != api.uid(args.team_workspace)]
            args.private_workspace = api.choose_record(choices, "Personal workspace / 个人工作区:")["id"]
    team, private = api.uid(args.team_workspace), api.uid(args.private_workspace)
    if team == private or not isinstance(args.label, str) or not args.label.strip():
        raise api.BridgeError("Distinct workspaces and a nonempty opt-in label are required.")
    cli.check_version(team)
    for workspace in (team, private):
        record = cli.call(workspace, ["workspace", "get", workspace])
        if not isinstance(record, dict) or api.uid(record.get("id")) != workspace:
            raise api.BridgeError("Workspace lookup mismatch.")
    selector = args.member
    if not selector:
        profile = cli.call(team, ["user", "profile", "get"])
        selector = api.uid(profile.get("id") if isinstance(profile, dict) else None)
    member = api.select_record(cli.call(team, ["workspace", "member", "list", team]), selector, "user_id")

    selectors = {"development": args.development_squad, "bug_fix": args.fix_squad}
    if interactive and not all(selectors.values()):
        records = cli.call(private, ["squad", "list"])
        if not isinstance(records, list) or any(not isinstance(x, dict) for x in records):
            raise api.BridgeError("Malformed squad list.")
        active = [x for x in records if x.get("workspace_id") == private and not x.get("archived_at")]
        for route, title in (("development", "Development Squad / 开发小队:"), ("bug_fix", "Fix Squad / 修复小队:")):
            if not selectors[route]:
                selectors[route] = api.choose_record(active, title)["id"]
    squads = {}
    for route, starter in (("development", "software-development"), ("bug_fix", "bug-fix")):
        # The existing resolver is the single source of Starter naming. Development
        # also accepts the plain configured repository Squad name.
        if route == "development" and not selectors[route]:
            records = cli.call(private, ["squad", "list"])
            if not isinstance(records, list) or any(not isinstance(x, dict) for x in records):
                raise api.BridgeError("Malformed squad list.")
            base = api.configured_squad_base()
            names = (api.squad_name(base, starter), base)
            valid = [x for x in records if x.get("workspace_id") == private and not x.get("archived_at")]
            matches = [x for x in valid if x.get("name") == names[0]]
            if not matches:
                matches = [x for x in valid if x.get("name") == names[1]]
            if len(matches) != 1:
                raise api.BridgeError("Cannot uniquely resolve development Squad; bootstrap it first or supply --development-squad.")
            selectors[route] = api.uid(matches[0].get("id"))
        squads[route] = api.resolve_squad(cli, private, selectors[route], None if selectors[route] else starter)
    if squads["development"]["id"] == squads["bug_fix"]["id"]:
        raise api.BridgeError("Development and bug-fix must use distinct Squads.")

    agents = cli.call(private, ["agent", "list"])
    if not isinstance(agents, list) or any(not isinstance(x, dict) for x in agents):
        raise api.BridgeError("Malformed agent list.")

    def details(agent_id):
        api.select_record(agents, agent_id, "id")
        value = cli.call(private, ["agent", "get", agent_id])
        if (not isinstance(value, dict) or api.uid(value.get("id")) != agent_id
                or value.get("workspace_id") != private or value.get("archived_at")):
            raise api.BridgeError("Invalid private agent workspace, identity or archived agent.")
        return value

    leaders = {route: details(api.uid(squad["leader_id"])) for route, squad in squads.items()}
    name = args.interface_name
    if not isinstance(name, str) or not name.strip() or len(name) > 200 or any(not x.isprintable() for x in name):
        raise api.BridgeError("A printable interface name of at most 200 characters is required.")
    selected = None
    if args.interface_agent:
        selected = details(api.uid(api.select_record(agents, args.interface_agent, "id")["id"]))
    else:
        matches = [x for x in agents if x.get("name") == name]
        if len(matches) > 1:
            raise api.BridgeError("Interface name matches multiple agents; use an exact --interface-agent selector.")
        if matches:
            selected = details(api.uid(matches[0].get("id")))
    runtime = args.runtime or leaders["development"].get("runtime_id")
    runtime = api.uid(runtime)
    runtimes = cli.call(private, ["runtime", "list"])
    runtime_record = api.select_record(runtimes, runtime, "id")
    if runtime_record.get("archived_at") or (runtime_record.get("workspace_id") not in (None, private)):
        raise api.BridgeError("Runtime is archived or outside the private workspace.")
    desired_args = list(api.CODEX_ARGS) if runtime_record.get('provider') == 'codex' else []
    def validate_owned(candidate):
        instructions = candidate.get("instructions")
        if not isinstance(instructions, str) or OWNED_MARKER not in instructions:
            raise api.BridgeError("Existing interface agent is not owned by this template; choose a different name.")
        if candidate.get("custom_args") not in (None, [], desired_args):
            raise api.BridgeError("Existing interface agent has unmanaged runtime args; choose a separate agent.")
        if candidate.get("permission_mode") != "private" or api.uid(candidate.get("runtime_id")) != runtime:
            raise api.BridgeError("Owned interface agent has different runtime or permission mode; choose a separate agent.")
    if selected:
        validate_owned(selected)
    instructions = template_instructions(args.language, api)
    routes = {route: {"squad_id": api.uid(squad["id"]), "leader_id": api.uid(squad["leader_id"])}
              for route, squad in squads.items()}
    value = dict(version=2, team_workspace_id=team, private_workspace_id=private,
                 member_id=api.uid(member["user_id"]), agent_id=selected["id"] if selected else None,
                 routes=routes, label=args.label, poll_seconds=args.poll_seconds,
                 timeout_seconds=60, cli_path=cli.path)
    value['interface_runtime_id'] = runtime
    current = api.config_load(path) if path.exists() else None
    if current:
        api.Bridge(current, api.runtime_path(path), None)
        value['timeout_seconds'] = current['timeout_seconds']
    intake_choice = getattr(args, 'agent_intake', None)
    intake_enabled = intake_choice if intake_choice is not None else bool((current or {}).get('intake_agent_id'))
    if getattr(args, 'intake_runtime', None) and not intake_enabled:
        raise api.BridgeError('--intake-runtime requires Agent intake enabled.')
    intake_plan = None
    project_id = getattr(args, 'project', None) or (current or {}).get('project_id')
    if project_id:
        project_id = api.uid(project_id)
        project = cli.call(private, ['project', 'get', project_id])
        if (not isinstance(project, dict) or project.get('id') != project_id
                or project.get('workspace_id') != private or project.get('archived_at')):
            raise api.BridgeError('Execution Project is archived or outside the private workspace.')
        value['project_id'] = project_id
    if intake_enabled:
        intake_plan = intake_agent.prepare(cli, value, runtime_record, args.language,
                                          getattr(args, 'intake_runtime', None) or (current or {}).get('intake_runtime_id'), api)
        value['intake_runtime_id'] = intake_plan['runtime_id']
        value['intake_agent_id'] = (intake_plan['existing'] or {}).get('id')
        if intake_plan['existing']:
            candidate = cli.call(team, ['agent', 'get', value['intake_agent_id']])
            intake_agent.validate(candidate, value, api)
            expected = intake_agent.instructions(args.language, value, api)
            if candidate['instructions'].split('MULTICA_BRIDGE_INTAKE_BINDING:')[-1] != expected.split('MULTICA_BRIDGE_INTAKE_BINDING:')[-1]:
                raise api.BridgeError('Shared intake Agent belongs to another bridge binding.')

    def persisted_state():
        state_path = api.runtime_path(path) / 'state.json'
        if not state_path.exists():
            return None
        state = api.read_json(state_path)
        if (not isinstance(state, dict) or state.get('version') != 1
                or not isinstance(state.get('mappings'), dict) or not isinstance(state.get('identity'), str)):
            raise api.BridgeError('Invalid persisted bridge state; Project routing was not changed.')
        return state

    locked = False

    def compatible(previous):
        if api.identity(previous) == api.identity(value):
            return True
        old_mode = {k: previous.get(k) for k in intake_agent.FIELDS}
        new_mode = {k: value.get(k) for k in intake_agent.FIELDS}
        without_old = {k: v for k, v in previous.items() if k not in intake_agent.FIELDS}
        without_new = {k: v for k, v in value.items() if k not in intake_agent.FIELDS}
        if old_mode != new_mode and api.identity(without_old) == api.identity(without_new):
            state = persisted_state()
            return (intake_choice is not None and (locked or not api.is_running(api.runtime_path(path)))
                    and all(x.get('phase') == 'synced' for x in (state or {}).get('mappings', {}).values()))
        # An explicit Project addition can upgrade an idle, empty v2 bridge only.
        if previous.get('version') != 2 or previous.get('project_id') or not value.get('project_id'):
            return False
        without_project = {k: v for k, v in value.items() if k != 'project_id'}
        state = persisted_state()
        return (api.identity(previous) == api.identity(without_project)
                and not (state or {}).get('mappings'))

    # Check before creating anything: a different config must never orphan its mappings.
    if path.exists():
        if not selected or not compatible(current):
            raise api.BridgeError("Config exists with different routing. Use a separate config path; reconcile old mappings manually.")
    if args.setup_mode == "dry-run":
        interface_skill.provision(cli, private, args.language, api, dry_run=True)
        if intake_enabled:
            print('Dry-run: shared intake Agent planned; native assignment replaces member/label enrollment. No writes.')
        print("Dry-run: would %s the private interface agent, fix both Squad routes and save v2 config. No writes performed."
              % ("reuse" if selected else "create"))
        return
    if current and api.is_running(api.runtime_path(path)):
        if (current == value and selected.get('instructions') == instructions
                and api.arguments(selected.get('custom_args')) == desired_args
                and interface_skill.matches(cli, private, args.language, value['agent_id'], api)
                and (not intake_enabled or candidate.get('instructions') == intake_agent.instructions(args.language, value, api))):
            api.Bridge(current, api.runtime_path(path), cli).validate_interface()
            print('Existing bridge/interface configuration verified and reused; running service unchanged.')
            return
        raise api.BridgeError('Stop the bridge before changing managed interface configuration.')
    with api.Lock(api.runtime_path(path) / "process.lock"):
        locked = True
        state = persisted_state()
        if value.get('project_id') and state and state['mappings'] and state['identity'] != api.identity(value) and not (current and compatible(current)):
            raise api.BridgeError('Existing mappings conflict with the execution Project; no configuration writes performed.')
        if not selected:
            # A concurrent setup may have created the owned agent after discovery.
            agents = cli.call(private, ["agent", "list"])
            if not isinstance(agents, list) or any(not isinstance(x, dict) for x in agents):
                raise api.BridgeError("Malformed agent list.")
            matches = [x for x in agents if x.get("name") == name]
            if len(matches) > 1:
                raise api.BridgeError("Interface name became ambiguous during provisioning; no config saved.")
            if matches:
                selected = details(api.uid(matches[0].get("id")))
                validate_owned(selected)
                value["agent_id"] = selected["id"]
        if path.exists() and (not selected or not compatible(api.config_load(path))):
            raise api.BridgeError("Config changed during provisioning. Use a separate config path.")
        skill_id = interface_skill.provision(cli, private, args.language, api)
        if not selected:
            created = cli.call(private, ["agent", "create", "--name", name, "--runtime-id", runtime,
                                        "--instructions", instructions, "--permission-mode", "private",
                                        '--custom-args', json.dumps(desired_args)])
            if not isinstance(created, dict):
                raise api.BridgeError("Invalid interface-agent creation response; retry discovery before writing config.")
            agent_id = api.uid(created.get("id"))
            agents = cli.call(private, ["agent", "list"])
            # Re-read authoritative fields; never save an unvalidated create response.
            selected = details(agent_id)
            if (selected.get("name") != name or selected.get("instructions") != instructions
                    or selected.get("runtime_id") != runtime or selected.get("permission_mode") != "private"
                    or selected.get("custom_args") not in (None, [], desired_args)):
                raise api.BridgeError("Created interface agent does not match the owned template; no config saved.")
            value["agent_id"] = agent_id
        selected = details(api.uid(selected['id']))
        validate_owned(selected)
        if not selected.get('custom_args') and desired_args:
            cli.call(private, ['agent', 'update', selected['id'], '--custom-args', json.dumps(desired_args)])
        selected = details(selected['id'])
        validate_owned(selected)
        if api.arguments(selected.get('custom_args')) != desired_args:
            raise api.BridgeError('Interface custom_args read-back failed; no bridge config saved.')
        if selected.get('instructions') != instructions:
            selected = details(api.uid(selected['id']))
            validate_owned(selected)
            cli.call(private, ['agent', 'update', selected['id'], '--instructions', instructions])
            selected = details(selected['id'])
            if selected.get('instructions') != instructions:
                raise api.BridgeError('Owned interface Instructions update failed read-back; no config saved.')
        interface_skill.bind(cli, private, value['agent_id'], skill_id, api)
        from setup_cleanup import recover_owned_agent
        recover_owned_agent(selected, private)
        if intake_enabled:
            intake_agent.provision(cli, value, intake_plan, api)
        # Revalidate both fixed routes after creation before saving local config.
        for route, squad in squads.items():
            fresh = api.squad_record(cli.call(private, ["squad", "get", squad["id"]]), private, squad["id"])
            if fresh["leader_id"] != routes[route]["leader_id"]:
                raise api.BridgeError("Squad leader changed during provisioning; no config saved.")
        if path.exists() and not compatible(api.config_load(path)):
            raise api.BridgeError("Config changed during provisioning. Use a separate config path.")
        state_path = api.runtime_path(path) / 'state.json'
        state = persisted_state()
        if state is not None and state['identity'] != api.identity(value):
            # Explicit intake transitions preserve completed mappings and all event receipts.
            # Pending work and running workers were rejected before remote provisioning.
            api.atomic_json(api.runtime_path(path) / ('config-transition-' + api.uuid.uuid4().hex + '.json'),
                            dict(config_before=current, state_before=state, config_after=value))
            state['identity'] = api.identity(value)
            api.atomic_json(state_path, state)
        if not path.exists() or api.read_json(path) != value:
            api.atomic_json(path, value)
    print("Local v2 interface bridge config saved; multica-create-issue installed and bound. "
          "No task or Squad was created; no default workspace was changed.")
