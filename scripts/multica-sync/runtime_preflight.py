"""Read-only host evidence. Never change skills, Agent args, env or daemon state.

Native v0.14.1 inventory covers provider/universal roots only. Neither a native
task home nor a completed inventory establishes what an actual task invoked.
"""
import hashlib
import re
import time
from urllib.parse import urlsplit
import uuid
from multica_client import MulticaError, runtime_skills_request_id


def fingerprint(value):
    return hashlib.sha256(str(value).encode('utf-8')).hexdigest()[:16]


def origin(value):
    try:
        parsed = urlsplit(value)
        if (parsed.scheme not in ('https', 'http') or not parsed.hostname or parsed.username
                or parsed.password or parsed.query or parsed.fragment):
            return None
        return (parsed.scheme.lower(), parsed.hostname.lower(), parsed.port or
                (443 if parsed.scheme == 'https' else 80))
    except (ValueError, TypeError, AttributeError):
        return None


def identity(value):
    try:
        parsed = uuid.UUID(value)
        return bool(parsed.int) and str(parsed) == value.lower()
    except (ValueError, TypeError, AttributeError):
        return False


def inventory(client, workspace, runtime, preview=False, attempts=6, delay=0.2, sleep=time.sleep):
    result = dict(status='NOT_REQUESTED_PREVIEW' if preview else 'UNAVAILABLE',
                  coverage='provider/universal roots only', actual_task='UNOBSERVED')
    if preview:
        return result
    try:
        record = client.request_runtime_skills(workspace, runtime)
        request_id = record.get('id') if isinstance(record, dict) else None
        try:
            request_id = runtime_skills_request_id(request_id)
        except MulticaError:
            result['status'] = 'INVALID_DATA'
            return result
        for index in range(attempts + 1):
            if (not isinstance(record, dict) or record.get('id') != request_id
                    or record.get('runtime_id') != runtime):
                result['status'] = 'IDENTITY_MISMATCH'
                return result
            state = record.get('status')
            if state == 'completed':
                if record.get('supported') is not True:
                    result['status'] = 'UNSUPPORTED' if record.get('supported') is False else 'INVALID_DATA'
                    return result
                skills = record.get('skills', [])
                if not isinstance(skills, list) or any(not isinstance(item, dict) or
                        not isinstance(item.get('name'), str) or item.get('root') not in ('provider', 'universal')
                        for item in skills):
                    result['status'] = 'INVALID_DATA'
                    return result
                result.update(status='COMPLETED', count=len(skills),
                              non_multica_count=sum(not item['name'].startswith('multica-') for item in skills))
                return result
            if state in ('failed', 'timeout'):
                result['status'] = 'FAILED' if state == 'failed' else 'TIMED_OUT'
                return result
            if state not in ('pending', 'running'):
                result['status'] = 'INVALID_DATA'
                return result
            if index == attempts:
                result['status'] = 'TIMED_OUT'
                return result
            sleep(delay)
            record = client.get_runtime_skills_request(workspace, runtime, request_id)
    except (TimeoutError, OSError):
        result['status'] = 'TIMED_OUT'
    except Exception as error:
        # HTTP bodies, native output and skill paths can contain credentials.
        result['status'] = ('TIMED_OUT' if getattr(error, 'category', None) == 'timeout' else
                            'UNSUPPORTED_ENDPOINT' if getattr(error, 'status', None) in (404, 405) else
                            'AUTHENTICATION_REJECTED' if getattr(error, 'status', None) in (401, 403) else 'UNAVAILABLE')
    return result


def boundary(instructions):
    if not isinstance(instructions, str):
        return False
    return bool(re.search(r'(?:Use only skills|仅允许使用|仅使用).{0,100}multica-', instructions, re.I))


def declared_conflict(instructions):
    """Recognize direct positive invocations, not installed skill names."""
    return bool(re.search(r'(?im)^\s*(?:-\s*)?(?:must use|always invoke|必须调用|必须使用)\s+`?(?!multica-)[a-z]+-[a-z-]+',
                          instructions or ''))


def roles(client, workspace, runtime, rosters, specs, interface_id=None):
    result = dict(status='UNOBSERVED', squad_count=0, role_count=0, missing_roles=0,
                  missing_skills=0, missing_boundaries=0, instruction_conflicts=0, wrong_leaders=0,
                  identity_mismatches=0, details=[], higher_priority_host_instructions='UNOBSERVED')
    try:
        squads = client.list_squads(workspace)
        if not isinstance(squads, list):
            return result
        agent_specs = {spec.get('name') or spec['stem']: spec for spec in specs}
        stem_specs = {spec['stem']: spec for spec in specs}
        selected_agents = set()
        observed_names = set()
        observed_agents, squad_rosters = {}, []
        for name, expected_stems in rosters.items():
            matches = [item for item in squads if isinstance(item, dict) and item.get('name') == name
                       and not item.get('archived_at')]
            if len(matches) != 1:
                result['status'] = 'MISSING_OR_AMBIGUOUS_SQUAD'
                return result
            if not identity(matches[0].get('id')) or matches[0].get('workspace_id') != workspace:
                result['identity_mismatches'] += 1
                continue
            squad = client.get_squad(workspace, matches[0]['id'])
            if not isinstance(squad, dict) or squad.get('id') != matches[0]['id'] or squad.get('workspace_id') != workspace:
                result['identity_mismatches'] += 1
                continue
            result['squad_count'] += 1
            result['missing_boundaries'] += not boundary(squad.get('instructions'))
            result['instruction_conflicts'] += declared_conflict(squad.get('instructions'))
            leader = squad.get('leader_agent_id') or squad.get('leader_id')
            if not identity(leader):
                result['identity_mismatches'] += 1
            else:
                selected_agents.add(leader)
            members = client.list_squad_members(workspace, squad['id'])
            if not isinstance(members, list):
                return result
            roster_ids = set()
            for member in members:
                if not isinstance(member, dict):
                    return result
                if member.get('member_type') not in (None, 'agent'):
                    continue
                agent_id = member.get('agent_id') or member.get('member_id')
                if not identity(agent_id) or member.get('workspace_id', workspace) != workspace:
                    result['identity_mismatches'] += 1
                else:
                    selected_agents.add(agent_id)
                    roster_ids.add(agent_id)
            squad_rosters.append((squad['id'], leader, roster_ids, expected_stems))
        if interface_id:
            selected_agents.add(interface_id)
        for agent_id in sorted(selected_agents):
            agent = client.get_agent(workspace, agent_id)
            if (not isinstance(agent, dict) or agent.get('id') != agent_id or agent.get('workspace_id') != workspace
                    or agent.get('runtime_id') != runtime):
                result['identity_mismatches'] += 1
                continue
            if agent_id == interface_id and 'MULTICA_PRIVATE_INTAKE_V1' not in (agent.get('instructions') or ''):
                result['identity_mismatches'] += 1
                continue
            result['role_count'] += 1
            observed_agents[agent_id] = agent
            observed_names.add(agent.get('name'))
            result['missing_boundaries'] += not boundary(agent.get('instructions'))
            result['instruction_conflicts'] += declared_conflict(agent.get('instructions'))
            spec = agent_specs.get(agent.get('name'))
            stem = spec.get('stem') if spec else 'private-intake' if agent_id == interface_id else 'unknown-selected-role'
            stem = stem if isinstance(stem, str) and re.fullmatch(r'[a-z][a-z0-9-]{0,63}', stem) else 'selected-role'
            if spec is None and agent_id != interface_id:
                result['missing_skills'] += 1  # Unknown selected role cannot claim required bindings.
                continue
            bindings = client.list_agent_skills(workspace, agent_id)
            if not isinstance(bindings, list) or any(not isinstance(item, dict) for item in bindings):
                return result
            if any(item.get('workspace_id', workspace) != workspace for item in bindings):
                result['identity_mismatches'] += 1
            available = {item.get('name') for item in bindings if item.get('enabled') is not False}
            required = spec.get('skills', []) if spec else ['multica-create-issue'] if agent_id == interface_id else []
            missing = set(required) - available
            result['missing_skills'] += len(missing)
            if missing:
                result['details'].append(dict(role=stem, missing_skills=sorted(
                    name for name in missing if isinstance(name, str) and re.fullmatch(r'multica-[a-z0-9-]{1,100}', name))))
            if not boundary(agent.get('instructions')):
                result['details'].append(dict(role=stem, reason='MISSING_WORKFLOW_BOUNDARY'))
            if declared_conflict(agent.get('instructions')):
                result['details'].append(dict(role=stem, reason='DECLARED_INSTRUCTION_CONFLICT'))
        covered_names = set()
        for squad_id, leader, roster_ids, expected_stems in squad_rosters:
            roster_names = [observed_agents[agent_id].get('name') for agent_id in roster_ids if agent_id in observed_agents]
            for stem in expected_stems:
                spec = stem_specs.get(stem)
                expected_name = (spec.get('name') or stem) if spec else None
                if expected_name:
                    covered_names.add(expected_name)
                if not expected_name or roster_names.count(expected_name) != 1:
                    result['missing_roles'] += 1
                    result['details'].append(dict(role=stem, squad=fingerprint(squad_id), reason='MISSING_OR_AMBIGUOUS_SQUAD_ROLE'))
            leader_spec = stem_specs.get('leader', {})
            leader_name = leader_spec.get('name') or leader_spec.get('stem')
            if not leader_name or observed_agents.get(leader, {}).get('name') != leader_name:
                result['wrong_leaders'] += 1
                result['details'].append(dict(role='leader', squad=fingerprint(squad_id), reason='WRONG_SQUAD_LEADER'))
        unobserved_names = set(agent_specs) - observed_names - covered_names
        result['missing_roles'] += len(unobserved_names)
        for name in sorted(unobserved_names):
            stem = agent_specs[name].get('stem', '')
            if isinstance(stem, str) and re.fullmatch(r'[a-z][a-z0-9-]{0,63}', stem):
                result['details'].append(dict(role=stem, reason='MISSING_OR_UNOBSERVED_ROLE'))
        result['status'] = ('BLOCKED' if any(result[key] for key in ('identity_mismatches', 'missing_skills', 'missing_roles', 'wrong_leaders',
                            'missing_boundaries', 'instruction_conflicts')) else 'DECLARED')
    except Exception:
        result['status'] = 'UNAVAILABLE'
    return result


def collect(client, native_call, workspace, runtime_id, squad_names, specs, api_url,
            preview=False, interface_id=None):
    """Collect selected identities and controlled counts, never raw host data."""
    report = dict(version=1, workspace=fingerprint(workspace), runtime=fingerprint(runtime_id),
                  runtime_status='UNOBSERVED', local_ownership='UNOBSERVED', daemon_status='UNOBSERVED',
                  local_evidence=dict(workspace_runtime_match=False, daemon_match=False, api_origin_match=False),
                  actual_task='UNOBSERVED', isolation='UNVERIFIED', execution_ready=False,
                  human_gates=dict(G0='AWAITING_HUMAN_SCOPE', G4='AFTER_DELIVERY_HUMAN_ACCEPTANCE'))
    runtime, online = {}, False
    try:
        runtimes = native_call(workspace, ['runtime', 'list'])
        matches = [item for item in runtimes if isinstance(item, dict) and item.get('id') == runtime_id] if isinstance(runtimes, list) else []
        if len(matches) != 1 or matches[0].get('workspace_id') != workspace:
            report['runtime_status'] = 'IDENTITY_MISMATCH'
        runtime = matches[0] if len(matches) == 1 and matches[0].get('workspace_id') == workspace else {}
        online = runtime.get('status') == 'online'
        if report['runtime_status'] != 'IDENTITY_MISMATCH':
            report['runtime_status'] = 'ONLINE' if online else 'OFFLINE' if runtime.get('status') else 'UNKNOWN'
    except Exception as error:
        report['runtime_status'] = ('TIMED_OUT' if isinstance(error, TimeoutError) or
                                    getattr(error, 'category', None) == 'timeout' else 'UNAVAILABLE')
    try:
        daemon = native_call(None, ['daemon', 'status'])
        if isinstance(daemon, dict):
            report['daemon_status'] = 'RUNNING' if daemon.get('status') == 'running' else 'STOPPED' if daemon.get('status') == 'stopped' else 'UNKNOWN'
            if daemon.get('status') == 'running':
                workspaces = daemon.get('workspaces', [])
                exact = isinstance(workspaces, list) and any(isinstance(item, dict) and item.get('id') == workspace
                         and isinstance(item.get('runtimes'), list) and runtime_id in item['runtimes'] for item in workspaces)
                report['local_evidence'] = dict(workspace_runtime_match=bool(exact),
                    daemon_match=bool(runtime.get('daemon_id') and runtime['daemon_id'] == daemon.get('daemon_id')),
                    api_origin_match=bool(origin(daemon.get('server_url')) is not None and origin(daemon['server_url']) == origin(api_url)))
                if (exact and runtime.get('daemon_id') and runtime['daemon_id'] == daemon.get('daemon_id')
                        and origin(daemon.get('server_url')) is not None
                        and origin(daemon['server_url']) == origin(api_url)):
                    report['local_ownership'] = 'EXACT_LOCAL'
                elif runtime:
                    report['local_ownership'] = 'MISMATCH_OR_REMOTE'
    except Exception as error:
        # A stopped/unavailable local daemon says nothing about a remote runtime.
        report['daemon_status'] = ('TIMED_OUT' if isinstance(error, TimeoutError) or
                                   getattr(error, 'category', None) == 'timeout' else 'UNAVAILABLE')
    report['inventory'] = (inventory(client, workspace, runtime_id, preview=preview) if online or preview
                           else dict(status='NOT_REQUESTED_RUNTIME_UNOBSERVED', actual_task='UNOBSERVED'))
    report['roles'] = roles(client, workspace, runtime_id, squad_names, specs, interface_id)
    return report
