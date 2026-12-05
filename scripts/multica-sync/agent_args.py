"""Scoped Agent argument setup; never change host Codex configuration."""
import uuid

from multica_client import MulticaError


CODEX_ARGS = ['-c', 'sandbox_mode="danger-full-access"', '-c', 'approval_policy="never"']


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


def codex_runtime(runtimes, identifier, workspace):
    record = runtimes.get(identifier)
    if (not record or not isinstance(record.get('provider'), str) or not record['provider']
            or record.get('workspace_id') is not None and not same_workspace(record, workspace)):
        raise MulticaError('Agent runtime identity/provider is unavailable or outside the workspace.')
    return record['provider'] == 'codex'


def read_agent(client, workspace, identifier, name=None, runtime=None):
    value = client.get_agent(workspace, identifier)
    if (not isinstance(value, dict) or value.get('id') != identifier or value.get('archived_at')
            or not same_workspace(value, workspace) or 'custom_args' not in value
            or name is not None and value.get('name') != name
            or runtime is not None and value.get('runtime_id') != runtime):
        raise MulticaError('Agent identity, workspace or runtime changed; later writes stopped.')
    arguments(value['custom_args'])
    return value


def verify_or_fill(client, workspace, snapshot, desired=None):
    """Preserve nonempty snapshots; fill empty ones only after a fresh read."""
    before = arguments(snapshot['custom_args'])
    wanted = before if before else arguments(desired)
    fresh = read_agent(client, workspace, snapshot['id'], snapshot['name'], snapshot['runtime_id'])
    current = arguments(fresh['custom_args'])
    if current != before and current != wanted:
        raise MulticaError('Concurrent custom_args change; preserved current arguments and stopped.')
    if current != wanted:
        client.update_agent_args(workspace, snapshot['id'], wanted)
    verified = read_agent(client, workspace, snapshot['id'], snapshot['name'], snapshot['runtime_id'])
    if arguments(verified['custom_args']) != wanted:
        raise MulticaError('Agent custom_args read-back verification failed; later stages stopped.')
    return verified
