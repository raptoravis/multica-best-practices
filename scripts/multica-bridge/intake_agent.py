"""Optional shared-workspace intake identity; never dispatches implementation."""
import hashlib
import json
from pathlib import Path

MARKER = 'MULTICA_BRIDGE_INTAKE_V1'
FIELDS = ('intake_agent_id', 'intake_runtime_id')


def instructions(language, config, api):
    path = Path(__file__).resolve().parents[2] / 'templates' / language / 'agents/bridge-intake.md'
    try:
        text = path.read_text(encoding='utf-8-sig').split('```text\n', 1)[1].split('\n```', 1)[0]
    except (OSError, UnicodeError, IndexError):
        raise api.BridgeError('Cannot load shared intake Agent instructions.') from None
    binding = {key: config.get(key) for key in
               ('team_workspace_id', 'private_workspace_id', 'member_id', 'agent_id', 'routes', 'project_id')}
    digest = hashlib.sha256(json.dumps(binding, sort_keys=True).encode()).hexdigest()
    return text + '\n\nMULTICA_BRIDGE_INTAKE_BINDING:' + digest


def runtime(cli, team, private_runtime, selector, api):
    values = cli.call(team, ['runtime', 'list'])
    if not isinstance(values, list) or any(not isinstance(x, dict) for x in values):
        raise api.BridgeError('Malformed shared runtime inventory.')
    active = [x for x in values if not x.get('archived_at') and x.get('workspace_id', team) == team]
    if selector:
        selected = api.select_record(active, selector, 'id')
    else:
        daemon = private_runtime.get('daemon_id')
        matches = [x for x in active if daemon and x.get('daemon_id') == daemon
                   and x.get('provider') == private_runtime.get('provider')]
        if len(matches) != 1:
            raise api.BridgeError('Cannot uniquely resolve shared intake runtime; use --intake-runtime.')
        selected = matches[0]
    api.uid(selected.get('id'))
    return selected


def name_for(profile, member, api):
    if not isinstance(profile, dict) or profile.get('id') != member:
        raise api.BridgeError('Shared intake must be owned by the configured current member.')
    name = profile.get('username') or profile.get('name')
    if (not isinstance(name, str) or not name.strip() or len(name + '接单Agent') > 200
            or any(not c.isprintable() for c in name)):
        raise api.BridgeError('Current user has no usable username/name for the intake Agent.')
    return name.strip() + '接单Agent'


def validate(record, config, api, expected=None):
    targets = record.get('invocation_targets') if isinstance(record, dict) else None
    if (not isinstance(record, dict) or record.get('workspace_id') != config['team_workspace_id']
            or (config.get('intake_agent_id') and record.get('id') != config['intake_agent_id'])
            or record.get('archived_at') or record.get('owner_id') != config['member_id']
            or record.get('runtime_id') != config['intake_runtime_id']
            or record.get('permission_mode') != 'public_to' or not isinstance(targets, list)
            or not any(isinstance(x, dict) and x.get('target_type') == 'workspace'
                       and x.get('target_id') == config['team_workspace_id'] for x in targets)
            or record.get('custom_args') not in (None, [])
            or not isinstance(record.get('instructions'), str)
            or MARKER not in record['instructions']
            or (expected is not None and record['instructions'] != expected)):
        raise api.BridgeError('Shared intake identity, ownership, runtime, permissions or instructions changed.')
    api.uid(record.get('id'))
    return record


def prepare(cli, config, private_runtime, language, selector, api):
    team = config['team_workspace_id']
    name = name_for(cli.call(team, ['user', 'profile', 'get']), config['member_id'], api)
    selected_runtime = runtime(cli, team, private_runtime, selector, api)
    values = cli.call(team, ['agent', 'list'])
    if not isinstance(values, list) or any(not isinstance(x, dict) for x in values):
        raise api.BridgeError('Malformed shared Agent inventory.')
    matches = [x for x in values if x.get('name') == name]
    if len(matches) > 1:
        raise api.BridgeError('Shared intake Agent name is ambiguous.')
    return dict(name=name, runtime_id=selected_runtime['id'], existing=matches[0] if matches else None,
                language=language)


def provision(cli, config, plan, api):
    team = config['team_workspace_id']
    expected = instructions(plan['language'], config, api)
    config['intake_runtime_id'] = plan['runtime_id']
    # Discover again after taking the config lock, including recovery of a lost create response.
    matches = [x for x in cli.call(team, ['agent', 'list']) if x.get('name') == plan['name']]
    if len(matches) > 1:
        raise api.BridgeError('Shared intake Agent name became ambiguous.')
    if matches:
        record = cli.call(team, ['agent', 'get', matches[0]['id']])
        validate(record, config, api)
        # A binding mismatch must never retarget an existing shared entry point.
        if record['instructions'].split('MULTICA_BRIDGE_INTAKE_BINDING:')[-1] != expected.split('MULTICA_BRIDGE_INTAKE_BINDING:')[-1]:
            raise api.BridgeError('Shared intake Agent belongs to another bridge binding.')
        if record['instructions'] != expected:
            cli.call(team, ['agent', 'update', record['id'], '--instructions', expected])
    else:
        record = cli.call(team, ['agent', 'create', '--name', plan['name'], '--runtime-id', plan['runtime_id'],
                         '--instructions', expected, '--permission-mode', 'public_to', '--public-to-workspace',
                         '--custom-args', '[]', '--max-concurrent-tasks', '1'])
    config['intake_agent_id'] = api.uid(record.get('id'))
    record = validate(cli.call(team, ['agent', 'get', config['intake_agent_id']]), config, api, expected)
    if record.get('name') != plan['name']:
        raise api.BridgeError('Shared intake Agent name read-back changed.')
    config['intake_agent_id'] = record['id']
    from setup_cleanup import recover_owned_agent
    recover_owned_agent(record, team)
    return record
