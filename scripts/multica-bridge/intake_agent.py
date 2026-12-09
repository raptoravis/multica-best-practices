"""Optional shared-workspace intake identity; never dispatches implementation."""
import hashlib
import json
import socket
from pathlib import Path
from agent_args import model_cli_args, model_settings

MARKER = 'MULTICA_BRIDGE_INTAKE'
FIELDS = ('intake_agent_id', 'intake_runtime_id')


BINDING_KEYS = ('team_workspace_id', 'private_workspace_id', 'member_id', 'private_intake_agent_id', 'routes', 'project_id')
LEGACY_BINDING_KEYS = ('team_workspace_id', 'private_workspace_id', 'member_id', 'agent_id', 'routes', 'project_id')


def _instructions_for(language, keys, config, api):
    path = Path(__file__).resolve().parents[2] / 'templates' / language / 'agents/bridge-intake.md'
    try:
        text = path.read_text(encoding='utf-8-sig').split('```text\n', 1)[1].split('\n```', 1)[0]
    except (OSError, UnicodeError, IndexError):
        raise api.BridgeError('Cannot load shared intake Agent instructions.') from None
    binding = {key: config.get(key) for key in keys}
    digest = hashlib.sha256(json.dumps(binding, sort_keys=True).encode()).hexdigest()
    return text + '\n\nMULTICA_BRIDGE_INTAKE_BINDING:' + digest


def instructions(language, config, api):
    return _instructions_for(language, BINDING_KEYS, config, api)


def legacy_instructions(language, config, api):
    """Previous binding digest before private_intake_agent_id was bound."""
    return _instructions_for(language, LEGACY_BINDING_KEYS, config, api)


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
    if (not isinstance(name, str) or not name.strip()
            or any(not c.isprintable() for c in name)):
        raise api.BridgeError('Current user has no usable username/name for the intake Agent.')
    try:
        host = socket.gethostname()
    except OSError:
        raise api.BridgeError('Cannot resolve the local machine name for the intake Agent.') from None
    if (not host or not host.strip() or any(not c.isprintable() or c in '[]' for c in host)):
        raise api.BridgeError('No usable local machine name for the intake Agent.')
    result = f'{name.strip()}[{host.strip()}]接单'
    if len(result) > 200:
        raise api.BridgeError('Shared intake Agent name exceeds 200 characters.')
    return result


def is_owned_intake(record, config):
    return (isinstance(record, dict)
            and record.get('workspace_id') == config['team_workspace_id']
            and record.get('owner_id') == config['member_id']
            and isinstance(record.get('instructions'), str)
            and MARKER in record['instructions'])


def _binding_matches(record, expected, legacy=None):
    text = record.get('instructions') if isinstance(record, dict) else None
    if not isinstance(text, str) or 'MULTICA_BRIDGE_INTAKE_BINDING:' not in text:
        return False
    actual = text.split('MULTICA_BRIDGE_INTAKE_BINDING:')[-1]
    allowed = {expected.split('MULTICA_BRIDGE_INTAKE_BINDING:')[-1]}
    if legacy is not None:
        allowed.add(legacy.split('MULTICA_BRIDGE_INTAKE_BINDING:')[-1])
    return actual in allowed


def can_update_in_place(record, config):
    targets = record.get('invocation_targets') if isinstance(record, dict) else None
    return (is_owned_intake(record, config)
            and not record.get('archived_at')
            and record.get('permission_mode') == 'public_to'
            and isinstance(targets, list)
            and any(isinstance(x, dict) and x.get('target_type') == 'workspace'
                    and x.get('target_id') == config['team_workspace_id'] for x in targets)
            and record.get('custom_args') in (None, []))


def _update_in_place(cli, team, record, runtime_id, expected, settings, name):
    argv = ['agent', 'update', record['id']]
    if record.get('name') != name:
        argv += ['--name', name]
    if record.get('runtime_id') != runtime_id:
        argv += ['--runtime-id', runtime_id]
    if record.get('instructions') != expected:
        argv += ['--instructions', expected]
    argv += model_cli_args(settings, model_settings(record))
    if len(argv) > 3:
        cli.call(team, argv)


def _retire_stale(cli, team, record, name, api):
    """Archive and rename an owned stale shared intake Agent so the exact name is freed."""
    aid = api.uid(record.get('id'))
    if not record.get('archived_at'):
        cli.call(team, ['agent', 'archive', aid])
    suffix = '-archived-' + aid[:8]
    archived_name = name[:200 - len(suffix)] + suffix
    cli.call(team, ['agent', 'update', aid, '--name', archived_name])
    after = cli.call(team, ['agent', 'get', aid])
    if not isinstance(after, dict) or not after.get('archived_at') or after.get('name') == name:
        raise api.BridgeError('Failed to archive and rename stale shared intake Agent.')


def validate(record, config, api, expected=None, allowed_runtimes=()):
    targets = record.get('invocation_targets') if isinstance(record, dict) else None
    valid_runtimes = {config['intake_runtime_id']} | set(allowed_runtimes or ())
    if (not isinstance(record, dict) or record.get('workspace_id') != config['team_workspace_id']
            or (config.get('intake_agent_id') and record.get('id') != config['intake_agent_id'])
            or record.get('archived_at') or record.get('owner_id') != config['member_id']
            or record.get('runtime_id') not in valid_runtimes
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


def prepare(cli, config, private_runtime, language, selector, api, current_agent_id=None):
    team = config['team_workspace_id']
    profile = cli.call(team, ['user', 'profile', 'get'])
    name = name_for(profile, config['member_id'], api)
    legacy_name = (profile.get('username') or profile.get('name')).strip() + '接单Agent'
    selected_runtime = runtime(cli, team, private_runtime, selector, api)
    values = cli.call(team, ['agent', 'list', '--include-archived'])
    if not isinstance(values, list) or any(not isinstance(x, dict) for x in values):
        raise api.BridgeError('Malformed shared Agent inventory.')
    matches = [x for x in values if x.get('name') == name]
    if len(matches) > 1:
        raise api.BridgeError('Shared intake Agent name is ambiguous.')
    existing = matches[0] if matches else None
    if current_agent_id:
        saved = cli.call(team, ['agent', 'get', current_agent_id])
        if (not isinstance(saved, dict) or saved.get('id') != current_agent_id
                or saved.get('name') not in (name, legacy_name)
                or (existing and existing.get('id') != current_agent_id)):
            raise api.BridgeError('Shared intake Agent name or saved identity changed; no retargeting performed.')
        existing = saved
    return dict(name=name, runtime_id=selected_runtime['id'], provider=selected_runtime.get('provider'),
                existing=existing, language=language, current_agent_id=current_agent_id, legacy_name=legacy_name)


def provision(cli, config, plan, api):
    team = config['team_workspace_id']
    expected = instructions(plan['language'], config, api)
    legacy_expected = legacy_instructions(plan['language'], config, api)
    config['intake_runtime_id'] = plan['runtime_id']
    # Discover again after taking the config lock, including recovery of a lost create response.
    values = cli.call(team, ['agent', 'list', '--include-archived'])
    if not isinstance(values, list) or any(not isinstance(x, dict) for x in values):
        raise api.BridgeError('Malformed shared Agent inventory.')
    matches = [x for x in values if x.get('name') == plan['name']]
    if len(matches) > 1:
        raise api.BridgeError('Shared intake Agent name became ambiguous.')
    if plan.get('current_agent_id'):
        saved = cli.call(team, ['agent', 'get', plan['current_agent_id']])
        if (not isinstance(saved, dict) or saved.get('id') != plan['current_agent_id']
                or saved.get('name') not in (plan['existing']['name'], plan['name'])
                or (matches and matches[0].get('id') != saved['id'])):
            raise api.BridgeError('Shared intake Agent name or saved identity changed; no retargeting performed.')
        matches = [saved]
    create_new = not matches
    if matches:
        record = cli.call(team, ['agent', 'get', matches[0]['id']])
        if not isinstance(record, dict):
            raise api.BridgeError('Malformed shared intake Agent record.')
        if plan.get('allow_replace_stale'):
            if not is_owned_intake(record, config):
                raise api.BridgeError('Shared intake identity, ownership, runtime, permissions or instructions changed.')
            if not record.get('archived_at'):
                if not can_update_in_place(record, config):
                    raise api.BridgeError('Shared intake identity, ownership, runtime, permissions or instructions changed.')
            else:
                _retire_stale(cli, team, record, plan['name'], api)
                create_new = True
        else:
            current_runtime = plan.get('current_runtime_id')
            switching = (current_runtime and current_runtime != plan['runtime_id']
                         and record.get('runtime_id') == current_runtime)
            check_config = dict(config, intake_runtime_id=current_runtime) if switching else config
            validate(record, check_config, api)
            # A binding mismatch must never retarget an existing shared entry point.
            if not _binding_matches(record, expected, legacy_expected):
                raise api.BridgeError('Shared intake Agent belongs to another bridge binding.')
    settings = api.intake_model({} if create_new else record, plan['runtime_id'], plan['provider'], 'bridge-intake')
    if create_new:
        record = cli.call(team, ['agent', 'create', '--name', plan['name'], '--runtime-id', plan['runtime_id'],
                         '--instructions', expected, '--permission-mode', 'public_to', '--public-to-workspace',
                         '--custom-args', '[]', '--max-concurrent-tasks', '1'] + model_cli_args(settings))
        if not isinstance(record, dict):
            raise api.BridgeError('Invalid shared intake Agent creation response.')
    else:
        _update_in_place(cli, team, record, plan['runtime_id'], expected, settings, plan['name'])
    config['intake_agent_id'] = api.uid(record.get('id'))
    record = validate(cli.call(team, ['agent', 'get', config['intake_agent_id']]), config, api, expected)
    if record.get('name') != plan['name']:
        raise api.BridgeError('Shared intake Agent name read-back changed.')
    if model_settings(record) != settings:
        raise api.BridgeError('Shared intake Agent model read-back failed; no bridge config saved.')
    config['intake_agent_id'] = record['id']
    from setup_cleanup import recover_owned_agent, rename_owned_agent_receipt
    if plan.get('current_agent_id'):
        rename_owned_agent_receipt(record, team, plan['legacy_name'])
    recover_owned_agent(record, team)
    return record
