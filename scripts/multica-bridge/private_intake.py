"""Owned private-workspace mirror-intake Agent provisioning and validation."""
import json
from pathlib import Path
from agent_args import model_cli_args, model_settings
import mirror_intake_skill

MARKER = 'MULTICA_PRIVATE_INTAKE'
CONTEXT_FORMAT = 'MULTICA_BRIDGE_CONTEXT_JSON_V1'
DEFAULT_NAME = 'PrivateIntake'


def template_instructions(language, api):
    path = Path(__file__).resolve().parents[2] / 'templates' / language / 'agents' / 'bridge-private-intake.md'
    try:
        text = path.read_text(encoding='utf-8-sig')
        instructions = text.split('```text\n', 1)[1].split('\n```', 1)[0]
    except (OSError, UnicodeError, IndexError):
        raise api.BridgeError('Cannot load the private mirror-intake Agent template.') from None
    if MARKER not in instructions or len(instructions.encode('utf-8')) > 24000:
        raise api.BridgeError('Invalid or oversized private mirror-intake Agent template.')
    return instructions


def _details(cli, private, agent_id, api):
    value = cli.call(private, ['agent', 'get', agent_id])
    if (not isinstance(value, dict) or api.uid(value.get('id')) != agent_id
            or value.get('workspace_id') != private or value.get('archived_at')):
        raise api.BridgeError('Invalid private mirror-intake Agent workspace, identity or archived status.')
    return value


def _validate_owned(candidate, runtime_id, desired_args, api, allowed_runtimes=None, allow_any_runtime=False):
    instructions = candidate.get('instructions')
    if not isinstance(instructions, str) or MARKER not in instructions:
        raise api.BridgeError('Existing private Agent is not owned by the mirror-intake template; choose a different name.')
    current_runtime = api.uid(candidate.get('runtime_id'))
    switching = current_runtime != runtime_id and (allow_any_runtime or current_runtime in set(allowed_runtimes or ()))
    allowed_args = (None, [], desired_args, api.CODEX_ARGS) if switching else (None, [], desired_args)
    if candidate.get('custom_args') not in allowed_args:
        raise api.BridgeError('Existing private mirror-intake Agent has unmanaged runtime args; choose a separate Agent.')
    if candidate.get('permission_mode') != 'private' or (current_runtime != runtime_id and not switching):
        raise api.BridgeError('Owned private mirror-intake Agent has different runtime or permission mode.')


def prepare(cli, config, runtime_record, language, name, agent_selector, api,
            current_runtime_id=None, allow_any_runtime=False):
    private = config['private_workspace_id']
    runtime_id = api.uid(runtime_record.get('id'))
    if not isinstance(name, str) or not name.strip() or len(name) > 200 or any(not x.isprintable() for x in name):
        raise api.BridgeError('A printable private intake Agent name of at most 200 characters is required.')
    agents = cli.call(private, ['agent', 'list'])
    if not isinstance(agents, list) or any(not isinstance(x, dict) for x in agents):
        raise api.BridgeError('Malformed private Agent list.')
    selected = None
    if agent_selector:
        selected = _details(cli, private, api.uid(api.select_record(agents, agent_selector, 'id')['id']), api)
    else:
        matches = [x for x in agents if x.get('name') == name]
        if len(matches) > 1:
            raise api.BridgeError('Private intake name matches multiple Agents; use --private-intake-agent.')
        if matches:
            selected = _details(cli, private, api.uid(matches[0].get('id')), api)
    desired_args = list(api.CODEX_ARGS) if runtime_record.get('provider') == 'codex' else []
    provider = runtime_record.get('provider')
    allowed_runtimes = [current_runtime_id] if current_runtime_id else None
    if selected:
        _validate_owned(selected, runtime_id, desired_args, api,
                        allowed_runtimes=allowed_runtimes, allow_any_runtime=allow_any_runtime)
    instructions = template_instructions(language, api)
    mirror_intake_skill.provision(cli, private, language, api, dry_run=True)
    return dict(name=name, runtime_id=runtime_id, desired_args=desired_args, provider=provider,
                model=api.intake_model(selected or {}, runtime_id, provider, 'bridge-private-intake'),
                instructions=instructions, existing=selected, language=language,
                current_runtime_id=current_runtime_id, allow_any_runtime=allow_any_runtime)


def provision(cli, config, plan, api):
    private = config['private_workspace_id']
    runtime_id = plan['runtime_id']
    desired_args = plan['desired_args']
    instructions = plan['instructions']
    selected = plan['existing']
    allowed_runtimes = [plan['current_runtime_id']] if plan.get('current_runtime_id') else None
    allow_any_runtime = bool(plan.get('allow_any_runtime'))
    if not selected:
        agents = cli.call(private, ['agent', 'list'])
        if not isinstance(agents, list) or any(not isinstance(x, dict) for x in agents):
            raise api.BridgeError('Malformed private Agent list.')
        matches = [x for x in agents if x.get('name') == plan['name']]
        if len(matches) > 1:
            raise api.BridgeError('Private intake name became ambiguous during provisioning; no config saved.')
        if matches:
            selected = _details(cli, private, api.uid(matches[0].get('id')), api)
            _validate_owned(selected, runtime_id, desired_args, api,
                            allowed_runtimes=allowed_runtimes, allow_any_runtime=allow_any_runtime)
    skill_id = mirror_intake_skill.provision(cli, private, plan['language'], api)
    settings = plan['model']
    if not selected:
        created = cli.call(private, ['agent', 'create', '--name', plan['name'], '--runtime-id', runtime_id,
                                     '--instructions', instructions, '--permission-mode', 'private',
                                     '--custom-args', json.dumps(desired_args)] + model_cli_args(settings))
        if not isinstance(created, dict):
            raise api.BridgeError('Invalid private mirror-intake creation response; rediscover before saving config.')
        agent_id = api.uid(created.get('id'))
        selected = _details(cli, private, agent_id, api)
        if (selected.get('name') != plan['name'] or selected.get('instructions') != instructions
                or selected.get('runtime_id') != runtime_id or selected.get('permission_mode') != 'private'
                or selected.get('custom_args') not in (None, [], desired_args)
                or model_settings(selected) != settings):
            raise api.BridgeError('Created private mirror-intake Agent does not match the owned template; no config saved.')
    selected = _details(cli, private, api.uid(selected['id']), api)
    _validate_owned(selected, runtime_id, desired_args, api,
                    allowed_runtimes=allowed_runtimes, allow_any_runtime=allow_any_runtime)
    settings = api.intake_model(selected, runtime_id, plan['provider'], 'bridge-private-intake')
    update_argv = ['agent', 'update', selected['id']]
    if api.uid(selected.get('runtime_id')) != runtime_id:
        update_argv += ['--runtime-id', runtime_id]
    if api.arguments(selected.get('custom_args')) != desired_args:
        update_argv += ['--custom-args', json.dumps(desired_args)]
    if selected.get('instructions') != instructions:
        update_argv += ['--instructions', instructions]
    update_argv += model_cli_args(settings, model_settings(selected))
    if len(update_argv) > 3:
        cli.call(private, update_argv)
        selected = _details(cli, private, selected['id'], api)
        _validate_owned(selected, runtime_id, desired_args, api)
    if (api.uid(selected.get('runtime_id')) != runtime_id or api.arguments(selected.get('custom_args')) != desired_args
            or model_settings(selected) != settings or selected.get('instructions') != instructions):
        raise api.BridgeError('Private mirror-intake settings read-back failed; no bridge config saved.')
    mirror_intake_skill.bind(cli, private, selected['id'], skill_id, api)
    from setup_cleanup import recover_owned_agent
    recover_owned_agent(selected, private)
    config['private_intake_agent_id'] = selected['id']
    return selected


def validate(cli, config, api, allowed_runtimes=()):
    private = config['private_workspace_id']
    agent_id = api.uid(config.get('private_intake_agent_id'))
    agent = cli.call(private, ['agent', 'get', agent_id])
    if (not isinstance(agent, dict) or agent.get('id') != agent_id
            or agent.get('workspace_id') != private or agent.get('archived_at')):
        raise api.BridgeError('Private mirror-intake Agent is archived or outside the private workspace.')
    try:
        argv = api.arguments(agent['custom_args'])
    except (KeyError, api.MulticaError):
        raise api.BridgeError('Private mirror-intake custom_args are unavailable or malformed; writes held.') from None
    valid_runtimes = {config['runtime_id']} | set(allowed_runtimes or ())
    if (not isinstance(agent.get('instructions'), str) or MARKER not in agent['instructions']
            or agent.get('permission_mode') != 'private' or argv not in ([], api.CODEX_ARGS)
            or api.uid(agent.get('runtime_id')) not in valid_runtimes):
        raise api.BridgeError('Private mirror-intake ownership, runtime, permission mode or arguments changed; writes held.')
    bindings = cli.call(private, ['agent', 'skills', 'list', agent_id])
    if not isinstance(bindings, list) or any(not isinstance(x, dict) for x in bindings):
        raise api.BridgeError('Malformed private mirror-intake skill bindings; writes held.')
    matches = [x for x in bindings if x.get('name') == mirror_intake_skill.NAME and x.get('enabled') is not False
               and x.get('workspace_id', private) == private]
    if len(matches) != 1:
        raise api.BridgeError('Private mirror-intake requires one enabled multica-create-issue binding; writes held.')
    identifier = api.uid(matches[0].get('skill_id') or matches[0].get('id'))
    skill = cli.call(private, ['skill', 'get', identifier, '--with-content'])
    if (not isinstance(skill, dict) or skill.get('id') != identifier
            or skill.get('workspace_id') != private or skill.get('archived_at')
            or skill.get('name') != mirror_intake_skill.NAME or not isinstance(skill.get('content'), str)
            or mirror_intake_skill.MARKER not in skill['content']):
        raise api.BridgeError('Private mirror-intake skill package is no longer owned; writes held.')
    if any(CONTEXT_FORMAT not in text or 'bridge_context' not in text or 'doc get' not in text
           for text in (agent['instructions'], skill['content'])):
        raise api.BridgeError('Private mirror-intake instructions/skill need the context-document update; sync both before dispatch.')
    return agent
