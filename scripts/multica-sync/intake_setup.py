#!/usr/bin/env python3
"""Provision the workspace-visible personal Intake bot (<prefix>-Intake)."""
import json
import re
from pathlib import Path

from agent_args import (
    arguments,
    default_args_for_provider,
    managed_args_for_transition,
    model_cli_args,
    model_settings,
    target_model,
)
from multica_client import MulticaError
from starter_names import prefixed_name
import setup_versions

MARKER = 'MULTICA_PERSONAL_INTAKE'


def intake_name(name_prefix):
    """Return the prefixed name for the personal single-entry Intake bot."""
    return prefixed_name('Intake', name_prefix)


def template_instructions(root, language):
    """Extract the copyable ```text block from templates/<lang>/agents/intake.md."""
    path = Path(root) / 'templates' / language / 'agents/intake.md'
    try:
        text = path.read_text(encoding='utf-8-sig')
    except OSError:
        return None
    match = re.search(r'```text\s*\n(.*?)```', text, re.DOTALL)
    return match.group(1).strip() if match else None


def render_instructions(root, language, dev_name, dev_id, fix_name, fix_id):
    """Render deterministic Intake instructions bound to exact target Squads."""
    body = template_instructions(root, language)
    if not body or MARKER not in body:
        raise ValueError('Cannot load Intake agent template instructions.')
    return (
        body.replace('<PREFIX>-DevSquad', dev_name)
            .replace('<DEV_SQUAD_ID>', dev_id)
            .replace('<PREFIX>-BugfixSquad', fix_name)
            .replace('<FIX_SQUAD_ID>', fix_id)
    )


def is_workspace_public(record, workspace):
    """Return True when the read-back Agent is workspace-visible and usable."""
    if not isinstance(record, dict):
        return False
    mode = record.get('permission_mode')
    if mode == 'public_to':
        targets = record.get('invocation_targets')
        if targets is None:
            return True
        if not isinstance(targets, list):
            return False
        return any(
            isinstance(item, dict)
            and item.get('target_type') == 'workspace'
            and item.get('target_id') in (None, '', workspace)
            for item in targets
        )
    if mode is None:
        return record.get('visibility') == 'workspace'
    return False


def _resolve_squad(wizard, workspace, name, squads=None):
    from setup_wizard import SetupError, records, uid
    source = squads if squads is not None else records(wizard.cli.call(workspace, ['squad', 'list']))
    matches = [
        item for item in source
        if item.get('name') == name and not item.get('archived_at')
    ]
    if len(matches) != 1 or matches[0].get('workspace_id') != workspace:
        raise SetupError('Intake target Squad is missing or ambiguous; no Intake bot written.')
    return uid(matches[0].get('id'))


def _provider_map(wizard, workspace, runtimes=None):
    from setup_wizard import records
    items = runtimes if runtimes is not None else records(wizard.cli.call(workspace, ['runtime', 'list']))
    return {
        item['id']: item.get('provider')
        for item in items
        if isinstance(item, dict) and item.get('id') and not item.get('archived_at')
    }


def _compute_plan(snapshot, runtime_id, provider, old_provider):
    """Compute target custom_args and (model, thinking_level) for Intake."""
    default_args = default_args_for_provider(provider)
    current_runtime = snapshot.get('runtime_id') if snapshot else None
    switching = bool(snapshot) and current_runtime != runtime_id
    if not snapshot:
        desired_args = default_args
    elif switching:
        desired_args = managed_args_for_transition(
            snapshot.get('custom_args'), old_provider, provider, default_args
        )
    else:
        desired_args = arguments(snapshot.get('custom_args')) or default_args
    settings = target_model(
        snapshot or {},
        provider,
        'intake',
        old_provider=old_provider,
        custom_args=desired_args,
        switching_provider=switching and old_provider != provider,
    )
    return desired_args, settings, switching


def _verify_readback(saved, agent_id, name, workspace, runtime_id, desired_args, settings, expected_instructions):
    from setup_wizard import SetupError
    if (not isinstance(saved, dict)
            or saved.get('id') != agent_id
            or saved.get('name') != name
            or saved.get('workspace_id') != workspace
            or saved.get('archived_at')
            or saved.get('runtime_id') != runtime_id):
        raise SetupError('Intake agent read-back identity mismatch; later stages stopped.')
    if not is_workspace_public(saved, workspace):
        raise SetupError('Intake agent workspace visibility read-back verification failed.')
    if saved.get('instructions') != expected_instructions:
        raise SetupError('Intake agent instructions read-back verification failed.')
    if arguments(saved.get('custom_args')) != desired_args or model_settings(saved) != settings:
        raise SetupError('Intake agent runtime settings read-back verification failed.')


def ensure_intake(wizard, workspace, runtime_id, provider, name_prefix, language, dev_name, fix_name,
                  dry_run=False, *, agents=None, squads=None, runtimes=None, out_meta=None):
    """Preview or create/update the workspace-visible <prefix>-Intake bot."""
    from setup_wizard import SetupError, records, uid
    import setup_cleanup

    name = intake_name(name_prefix)
    agent_list = agents if agents is not None else records(wizard.cli.call(workspace, ['agent', 'list']))
    existing_list = [
        item for item in agent_list
        if item.get('name') == name and not item.get('archived_at')
    ]
    if len(existing_list) > 1:
        raise SetupError('Duplicate target agent names; no bootstrap or connection-settings writes started.')
    existing = existing_list[0] if existing_list else None
    if existing and existing.get('workspace_id') != workspace:
        raise SetupError('Bootstrap target workspace mismatch; no setup writes started.')

    snapshot = None
    old_provider = None
    list_complete = (
        existing is not None
        and bool(existing.get('id'))
        and existing.get('workspace_id') == workspace
        and existing.get('name') == name
        and setup_versions.agent_record_complete(existing)
    )
    if existing:
        existing_id = uid(existing.get('id'))
        if list_complete and not dry_run:
            snapshot = existing
        else:
            snapshot = wizard.cli.call(workspace, ['agent', 'get', existing_id])
            if (not isinstance(snapshot, dict)
                    or snapshot.get('id') != existing_id
                    or snapshot.get('workspace_id') != workspace
                    or snapshot.get('name') != name
                    or snapshot.get('archived_at')):
                raise SetupError('Intake agent read-back identity mismatch; later stages stopped.')
        providers = _provider_map(wizard, workspace, runtimes=runtimes)
        old_provider = providers.get(snapshot.get('runtime_id'))

    try:
        desired_args, settings, switching = _compute_plan(snapshot, runtime_id, provider, old_provider)
    except MulticaError:
        raise SetupError('Intake agent has unmanaged custom_args or model settings; update or clear them first.') from None

    if dry_run:
        if template_instructions(wizard.root, language) is None:
            raise SetupError('Cannot load Intake agent template instructions.')
        action = 'update' if existing else 'create'
        wizard.console.print(f'  [DRY-RUN] Intake agent {name}: {action} (workspace-visible / public_to)')
        return existing['id'] if existing else None

    squad_list = squads if squads is not None else records(wizard.cli.call(workspace, ['squad', 'list']))
    dev_id = _resolve_squad(wizard, workspace, dev_name, squads=squad_list)
    fix_id = _resolve_squad(wizard, workspace, fix_name, squads=squad_list)
    try:
        expected = render_instructions(wizard.root, language, dev_name, dev_id, fix_name, fix_id)
    except ValueError:
        raise SetupError('Cannot load Intake agent template instructions.') from None

    desired_ver = setup_versions.intake_version(name, expected, runtime_id, desired_args, settings, workspace)

    if not snapshot:
        cmd = [
            'agent', 'create',
            '--name', name,
            '--runtime-id', runtime_id,
            '--instructions', expected,
            '--permission-mode', 'public_to',
            '--public-to-workspace',
            '--custom-args', json.dumps(desired_args),
        ] + model_cli_args(settings)
        url = wizard.env.get('MULTICA_API_URL', '')
        with setup_cleanup.creation('agent', workspace, url, name, root=wizard.root) as finish:
            created = wizard.cli.call(workspace, cmd)
            if not isinstance(created, dict) or not created.get('id'):
                raise SetupError('Intake agent creation returned no id; rediscover before retrying.')
            finish(created)
        agent_id = uid(created['id'])
        saved = wizard.cli.call(workspace, ['agent', 'get', agent_id])
        _verify_readback(saved, agent_id, name, workspace, runtime_id, desired_args, settings, expected)
        if isinstance(out_meta, dict):
            out_meta.update(id=agent_id, name=name, version=desired_ver, updated_at=saved.get('updated_at'), early_exit=False)
        return agent_id

    agent_id = snapshot['id']
    # Fast-path early exit when the live list/get record already matches every managed field.
    if (not switching
            and snapshot.get('instructions') == expected
            and arguments(snapshot.get('custom_args')) == desired_args
            and is_workspace_public(snapshot, workspace)
            and model_settings(snapshot) == settings):
        if isinstance(out_meta, dict):
            out_meta.update(id=agent_id, name=name, version=desired_ver, updated_at=snapshot.get('updated_at'), early_exit=True)
        return agent_id

    if list_complete:
        # Refresh authoritative single-agent snapshot before writing any update.
        snapshot = wizard.cli.call(workspace, ['agent', 'get', agent_id])
        if (not isinstance(snapshot, dict)
                or snapshot.get('id') != agent_id
                or snapshot.get('workspace_id') != workspace
                or snapshot.get('name') != name
                or snapshot.get('archived_at')):
            raise SetupError('Intake agent read-back identity mismatch; later stages stopped.')
        try:
            desired_args, settings, switching = _compute_plan(snapshot, runtime_id, provider, old_provider)
        except MulticaError:
            raise SetupError('Intake agent has unmanaged custom_args or model settings; update or clear them first.') from None
        desired_ver = setup_versions.intake_version(name, expected, runtime_id, desired_args, settings, workspace)

    update_cmd = ['agent', 'update', agent_id]
    if snapshot.get('instructions') != expected:
        update_cmd += ['--instructions', expected]
    if switching:
        update_cmd += ['--runtime-id', runtime_id]
    if arguments(snapshot.get('custom_args')) != desired_args:
        update_cmd += ['--custom-args', json.dumps(desired_args)]
    if not is_workspace_public(snapshot, workspace):
        update_cmd += ['--permission-mode', 'public_to', '--public-to-workspace']
    update_cmd += model_cli_args(settings, model_settings(snapshot))
    if len(update_cmd) > 3:
        wizard.cli.call(workspace, update_cmd)
    saved = wizard.cli.call(workspace, ['agent', 'get', agent_id])
    _verify_readback(saved, agent_id, name, workspace, runtime_id, desired_args, settings, expected)
    if isinstance(out_meta, dict):
        out_meta.update(id=agent_id, name=name, version=desired_ver, updated_at=saved.get('updated_at'), early_exit=False)
    return agent_id
