"""Scoped Agent runtime/argument setup; never change host Codex/Antigravity configuration."""
import uuid

from multica_client import MulticaError


SUPPORTED_PROVIDERS = ('codex', 'antigravity', 'claude', 'grok', 'omp')
CODEX_ARGS = ['-c', 'sandbox_mode="danger-full-access"', '-c', 'approval_policy="never"']
ANTIGRAVITY_ARGS = []
PROVIDER_DEFAULT_ARGS = {
    'codex': CODEX_ARGS,
    'antigravity': ANTIGRAVITY_ARGS,
    'claude': [],
    'grok': [],
    'omp': [],
}

# Ordered by responsibility: independent verification and architecture,
# implementation and design, routine delivery, shared acknowledgement.
ROLE_MODELS = {
    'codex': (
        ('gpt-6.2-sol', 'high'), ('gpt-6.2-sol', 'high'),
        ('gpt-6.2-sol', 'medium'), ('gpt-6-luna', 'low'),
    ),
    'antigravity': (
        ('gemini-4-neon-high', ''), ('gemini-4-carbon-high', ''),
        ('gemini-4-carbon-medium', ''), ('gemini-4-hydrogen-low', ''),
    ),
    'claude': (
        ('opus', 'high'), ('sonnet', 'high'),
        ('sonnet', 'medium'), ('haiku', 'low'),
    ),
    'grok': (
        ('grok-4.6', 'high'), ('grok-4.6', 'high'),
        ('grok-4.6', 'medium'), ('grok-4.6', 'low'),
    ),
    'omp': (
        ('openai-codex/gpt-5.5', 'high'), ('openai-codex/gpt-5.4', 'high'),
        ('openai-codex/gpt-5.4', 'medium'), ('openai-codex/gpt-5-mini', 'low'),
    ),
}
MODEL_FIELDS = ('model', 'thinking_level')
EMPTY_MODEL = ('', '')


def default_model(provider, role):
    """Return the model ID and native effort for the role."""
    role = role.lower().replace('-', '')
    if role in ('leader', 'architect') or role.endswith('reviewer'):
        index = 0
    elif role in ('designer', 'frontenddev', 'frontenddeveloper', 'backenddev', 'backenddeveloper', 'tester'):
        index = 1
    elif role == 'bridgeintake':
        index = 3
    else:
        index = 2
    return ROLE_MODELS.get(provider, (EMPTY_MODEL,) * 4)[index]


def model_settings(record):
    return tuple(record.get(key) or '' for key in MODEL_FIELDS)


def target_model(record, provider, role, *, switching_provider=False, old_provider=None, custom_args=()):
    target = default_model(provider, role)
    current = model_settings(record)
    normalized_role = role.lower().replace('-', '')
    if any('astra' in arg.lower() for arg in custom_args):
        raise MulticaError('Astra model overrides in custom_args must be removed before Agent setup.')
    migrate_astra = 'astra' in current[0].lower() and provider in ROLE_MODELS
    legacy_tester = normalized_role == 'tester' and current == ROLE_MODELS.get(provider, (EMPTY_MODEL,) * 4)[2]
    if migrate_astra and provider == 'codex' and normalized_role != 'tester':
        target = (target[0], current[1] or target[1])
    if current != EMPTY_MODEL and switching_provider:
        previous_providers = (old_provider,) if old_provider is not None else ROLE_MODELS
        previous_defaults = {default_model(previous, role) for previous in previous_providers}
        if normalized_role == 'tester':
            previous_defaults.update(ROLE_MODELS[previous][2] for previous in previous_providers
                                     if previous in ROLE_MODELS)
        if current != target and current not in previous_defaults and not migrate_astra:
            raise MulticaError('Cannot switch Agent provider with unmanaged model or thinking_level.')
    elif current != EMPTY_MODEL and current != (target[0], '') and not (migrate_astra or legacy_tester):
        return current
    # Older Agents may already select a model or effort with provider CLI flags.
    if any(arg.split('=', 1)[0] in ('-m', '--model', '--effort', '--thinking', '--reasoning-effort')
           or arg.startswith(('model=', 'model_reasoning_effort='))
           or arg.split('=', 1)[0] in ('-c model', '-c model_reasoning_effort',
                                      '--config model', '--config model_reasoning_effort')
           for arg in custom_args):
        if migrate_astra:
            raise MulticaError('Astra model overrides in custom_args must be removed before Agent setup.')
        return current if not switching_provider else EMPTY_MODEL
    return target


def model_cli_args(settings, previous=EMPTY_MODEL):
    return [arg for key, value, before in zip(MODEL_FIELDS, settings, previous) if value != before
            for arg in ('--' + key.replace('_', '-'), value)]


def arguments(value):
    if value is not None and (not isinstance(value, list) or any(not isinstance(x, str) for x in value)):
        raise MulticaError('Agent custom_args must be an array of strings or null.')
    return list(value or [])


def same_workspace(record, workspace):
    # The REST helpers also accept slugs; UUID selectors can be checked directly.
    try:
        uuid.UUID(workspace)
    except (ValueError, TypeError, AttributeError):
        return bool(record.get('workspace_id'))
    return record.get('workspace_id') == workspace


def runtime_index(client, workspace):
    values = client.list_runtimes(workspace, owner='')
    if isinstance(values, dict):
        values = next((values[key] for key in ('runtimes', 'items', 'data', 'results')
                       if isinstance(values.get(key), list)), None)
    if not isinstance(values, list) or any(not isinstance(x, dict) for x in values):
        raise MulticaError('Cannot verify Agent runtime providers.')
    result = {}
    for value in values:
        identifier = value.get('id')
        if not identifier or value.get('archived_at'):
            continue
        if identifier in result:
            raise MulticaError('Ambiguous Agent runtime identity.')
        result[identifier] = value
    return result


def runtime_provider(runtimes, identifier, workspace):
    record = runtimes.get(identifier)
    if (not record or not isinstance(record.get('provider'), str) or not record['provider']
            or record.get('workspace_id') is not None and not same_workspace(record, workspace)):
        raise MulticaError('Agent runtime identity/provider is unavailable or outside the workspace.')
    return record['provider']


def codex_runtime(runtimes, identifier, workspace):
    return runtime_provider(runtimes, identifier, workspace) == 'codex'


def default_args_for_provider(provider):
    return list(PROVIDER_DEFAULT_ARGS.get(provider, []))


def managed_args_for_transition(current_args, old_provider, new_provider, desired=None):
    """Compute target custom_args when switching runtimes; block unmanaged custom_args."""
    current = arguments(current_args)
    target = arguments(desired) if desired is not None else default_args_for_provider(new_provider)
    if current == target or not current:
        return target
    if old_provider in (None, 'codex') and current == CODEX_ARGS:
        return target
    if old_provider in PROVIDER_DEFAULT_ARGS and current == PROVIDER_DEFAULT_ARGS[old_provider]:
        return target
    raise MulticaError('Cannot switch Agent runtime while preserving unmanaged custom_args; update or clear custom_args first.')


def read_agent(client, workspace, identifier, name=None, runtime=None):
    value = client.get_agent(workspace, identifier)
    if (not isinstance(value, dict) or value.get('id') != identifier or value.get('archived_at')
            or not same_workspace(value, workspace) or 'custom_args' not in value
            or name is not None and value.get('name') != name
            or runtime is not None and value.get('runtime_id') != runtime):
        raise MulticaError('Agent identity, workspace or runtime changed; later writes stopped.')
    arguments(value['custom_args'])
    return value


def verify_or_fill(client, workspace, snapshot, desired=None, model=None):
    """Preserve nonempty snapshots; fill empty ones only after a fresh read."""
    before = arguments(snapshot['custom_args'])
    wanted = before if before else arguments(desired)
    fresh = read_agent(client, workspace, snapshot['id'], snapshot['name'], snapshot['runtime_id'])
    current = arguments(fresh['custom_args'])
    before_model = model_settings(snapshot)
    wanted_model = before_model if model is None else model
    if (current, model_settings(fresh)) not in ((before, before_model), (wanted, wanted_model)):
        raise MulticaError('Concurrent custom_args or model change; preserved current settings and stopped.')
    if (current, model_settings(fresh)) != (wanted, wanted_model):
        client.update_agent_runtime_settings(
            workspace, snapshot['id'], wanted if wanted != before else None,
            model=wanted_model if wanted_model != before_model else None,
        )
    verified = read_agent(client, workspace, snapshot['id'], snapshot['name'], snapshot['runtime_id'])
    if (arguments(verified['custom_args']), model_settings(verified)) != (wanted, wanted_model):
        raise MulticaError('Agent custom_args or model read-back verification failed; later stages stopped.')
    return verified


def switch_runtime_and_args(client, workspace, snapshot, target_runtime, old_provider, new_provider, desired=None,
                            model=None):
    """Switch Agent runtime and managed custom_args after fresh identity/concurrency checks."""
    before_runtime = snapshot['runtime_id']
    before_args = arguments(snapshot['custom_args'])
    wanted = managed_args_for_transition(before_args, old_provider, new_provider, desired)
    before_model = model_settings(snapshot)
    wanted_model = before_model if model is None else model
    fresh = read_agent(client, workspace, snapshot['id'], snapshot['name'])
    current_runtime = fresh.get('runtime_id')
    current_args = arguments(fresh['custom_args'])
    current = current_runtime, current_args, model_settings(fresh)
    if current not in ((before_runtime, before_args, before_model), (target_runtime, wanted, wanted_model)):
        raise MulticaError('Concurrent Agent runtime, custom_args or model change; preserved current settings and stopped.')
    if current != (target_runtime, wanted, wanted_model):
        client.update_agent_runtime_settings(workspace, snapshot['id'], wanted, target_runtime,
                                             model=wanted_model if wanted_model != before_model else None)
    verified = read_agent(client, workspace, snapshot['id'], snapshot['name'], target_runtime)
    if (arguments(verified['custom_args']), model_settings(verified)) != (wanted, wanted_model):
        raise MulticaError('Agent runtime/custom_args/model read-back verification failed; later stages stopped.')
    return verified
