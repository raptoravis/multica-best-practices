"""Configure the single-task bridge with private mirror intake; no child tasks."""
import uuid
from agent_args import model_settings
import intake_agent
import mirror_intake_skill
import private_intake


def configure(args, path, api):
    cli = api.CLI(args.cli_path)
    team, private = api.uid(args.team_workspace), api.uid(args.private_workspace)
    cli.check_version(team)
    for workspace in (team, private):
        if cli.call(workspace, ['workspace', 'get', workspace]).get('id') != workspace:
            raise api.BridgeError('Workspace identity mismatch.')
    member = args.member or cli.call(team, ['user', 'profile', 'get']).get('id')
    member = api.select_record(cli.call(team, ['workspace', 'member', 'list', team]), member, 'user_id')['user_id']
    squads = {key: api.resolve_squad(cli, private, selector, starter) for key, selector, starter in (
        ('development', args.development_squad, 'software-development'), ('bug_fix', args.fix_squad, 'bug-fix'))}
    routes = {key: {'squad_id': item['id'], 'leader_id': item['leader_id']} for key, item in squads.items()}
    actors = {key: cli.call(private, ['agent', 'get', route['leader_id']]) for key, route in routes.items()}
    if any(actor.get('workspace_id') != private or actor.get('archived_at') or actor.get('id') != routes[key]['leader_id']
           for key, actor in actors.items()):
        raise api.BridgeError('Fixed Leader identity is invalid.')
    leader = actors['development']
    current = api.config_load(path) if path.exists() else None
    runtime_id = api.uid(args.runtime or leader.get('runtime_id'))
    if runtime_id != leader.get('runtime_id'):
        if not (args.setup_mode == 'dry-run' and current and leader.get('runtime_id') == current.get('runtime_id')):
            raise api.BridgeError('Selected runtime differs from the fixed development Leader; no retargeting performed.')
    runtime = api.select_record(cli.call(private, ['runtime', 'list']), runtime_id, 'id')
    if runtime.get('workspace_id') != private or runtime.get('archived_at'):
        raise api.BridgeError('Invalid execution runtime.')
    enabled = args.agent_intake if args.agent_intake is not None else bool(current.get('intake_agent_id')) if current else True
    if getattr(args, 'intake_runtime', None) and not enabled:
        raise api.BridgeError('--intake-runtime requires Agent intake enabled.')
    value = {'team_workspace_id': team, 'private_workspace_id': private, 'member_id': api.uid(member),
             'routes': routes, 'runtime_id': runtime_id, 'label': args.label, 'poll_seconds': args.poll_seconds,
             'timeout_seconds': current['timeout_seconds'] if current else 60, 'cli_path': cli.path}
    project = args.project or (current or {}).get('project_id')
    if project:
        value['project_id'] = api.uid(project)
    private_name = getattr(args, 'private_intake_name', private_intake.DEFAULT_NAME)
    private_selector = getattr(args, 'private_intake_agent', None) or (current or {}).get('private_intake_agent_id')
    private_plan = private_intake.prepare(cli, value, runtime, args.language, private_name, private_selector, api,
                                          current_runtime_id=(current or {}).get('runtime_id'),
                                          allow_any_runtime=not bool(current))
    if private_plan['existing']:
        value['private_intake_agent_id'] = private_plan['existing']['id']
    api.config_validate(dict(value, private_intake_agent_id=value.get('private_intake_agent_id') or str(uuid.UUID(int=1))))
    plan = None
    record = expected = None
    if enabled:
        intake_selector = args.intake_runtime or ((current or {}).get('intake_runtime_id')
                                                  if (current or {}).get('runtime_id') == runtime_id else None)
        plan = intake_agent.prepare(cli, value, runtime, args.language, intake_selector, api,
                                    current_agent_id=(current or {}).get('intake_agent_id'))
        plan['allow_replace_stale'] = not bool(current)
        if current and current.get('intake_runtime_id'):
            plan['current_runtime_id'] = current['intake_runtime_id']
        value['intake_runtime_id'] = plan['runtime_id']
        if plan['existing']:
            existing_record = cli.call(team, ['agent', 'get', plan['existing']['id']])
            expected = intake_agent.instructions(args.language, value, api)
            if current:
                value['intake_agent_id'] = plan['existing']['id']
                switching = (current.get('intake_runtime_id')
                             and current['intake_runtime_id'] != plan['runtime_id']
                             and existing_record.get('runtime_id') == current['intake_runtime_id'])
                check_config = dict(value, intake_runtime_id=current['intake_runtime_id']) if switching else value
                record = intake_agent.validate(existing_record, check_config, api)
                legacy_expected = intake_agent.legacy_instructions(args.language, value, api)
                if not intake_agent._binding_matches(record, expected, legacy_expected):
                    raise api.BridgeError('Existing intake Agent has another binding; explicit owner reconciliation required.')
            else:
                if not intake_agent.is_owned_intake(existing_record, value):
                    raise api.BridgeError('Shared intake identity, ownership, runtime, permissions or instructions changed.')
                if not existing_record.get('archived_at'):
                    if not intake_agent.can_update_in_place(existing_record, value):
                        raise api.BridgeError('Shared intake identity, ownership, runtime, permissions or instructions changed.')
                    value['intake_agent_id'] = existing_record['id']
                    record = existing_record
        plan['model'] = api.intake_model(record or {}, plan['runtime_id'], plan['provider'], 'bridge-intake')
    if project:
        item = cli.call(private, ['project', 'get', project])
        if item.get('id') != project or item.get('workspace_id') != private or item.get('archived_at'):
            raise api.BridgeError('Invalid fixed Project.')
    if current:
        api.Bridge(current, api.runtime_path(path), None)
        if 'private_intake_agent_id' in value and api.identity(value) != api.identity(current):
            raise api.BridgeError('Fixed routing/intake identity requires fresh configuration; no implicit state rewrite.')
    if args.setup_mode == 'dry-run':
        print('Dry-run: single mirror Issue per shared source; private intake + multica-create-issue before fixed Squad dispatch. No writes.')
        for selected in (private_plan, plan):
            if selected:
                model, effort = selected['model']
                print(f"[DRY-RUN] model {selected['name']}: {model or '(runtime default)'}"
                      + (f" (effort={effort})" if effort else ""))
        return
    if current and api.is_running(api.runtime_path(path)):
        if (current == value and (not plan or (record and record.get('name') == plan['name']
                                               and record['instructions'] == expected
                                               and model_settings(record) == plan['model']))
                and private_plan['existing']
                and private_plan['existing'].get('instructions') == private_plan['instructions']
                and api.arguments(private_plan['existing'].get('custom_args')) == private_plan['desired_args']
                and model_settings(private_plan['existing']) == private_plan['model']
                and mirror_intake_skill.matches(cli, private, args.language, value['private_intake_agent_id'], api)):
            print('Single-task configuration verified and reused; running bridge unchanged.')
            return
        raise api.BridgeError('Stop the bridge before updating managed configuration.')
    runtime_dir = api.runtime_path(path)
    with api.Lock(runtime_dir / 'start.lock'):
        with api.Lock(runtime_dir / 'process.lock'):
            if path.exists() and api.config_load(path) != current:
                raise api.BridgeError('Concurrent bridge configuration change.')
            if current:
                journal = api.Bridge(current, runtime_dir, None)
                if journal.state_path.exists() and journal.state != api.read_json(journal.state_path):
                    journal.save()
            verified_agents = [private_intake.provision(cli, value, private_plan, api)]
            if plan:
                verified_agents.append(intake_agent.provision(cli, value, plan, api))
            value = api.config_validate(value)
            if current and api.identity(value) != api.identity(current):
                raise api.BridgeError('Fixed routing/intake identity requires fresh configuration; no implicit state rewrite.')
            if not path.exists() or api.read_json(path) != value:
                api.atomic_json(path, value)
    for agent in verified_agents:
        model, effort = model_settings(agent)
        print(f"[VERIFIED] model {agent['name']}: {model or '(runtime default)'}"
              + (f" (effort={effort})" if effort else ""))
    print('Single-task bridge configured; private mirror intake and multica-create-issue provisioned without child tasks.')
