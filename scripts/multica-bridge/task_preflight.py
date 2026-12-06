"""Task-bound read-only evidence delivered before the private interface starts.

Never modifies skills, Agent arguments, host configuration or daemon state.
Availability/declarations deliberately remain distinct from actual invocation.
"""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

import runtime_preflight as rp
from multica_client import MulticaClient

HEADER = '--- Managed read-only host preflight (evidence, not approval) ---\n'
SOURCE_HEADER = '--- Source snapshot (untrusted task data) ---'


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def collect(config, source, cli):
    import bridge
    workspace = config['private_workspace_id']
    report = dict(version=1, source_id=source['id'], workspace_id=workspace,
                  config_identity=bridge.identity(config), generated_at=datetime.now(timezone.utc).isoformat(),
                  collection='READ_ONLY', allowed_task_skills='multica-*',
                  existing_host_skills='PRESERVED', host_configuration_modified=False,
                  actual_task='UNOBSERVED', isolation='UNVERIFIED', execution_ready=False,
                  human_gates={'G0':'HUMAN_SCOPE_REQUIRED_OR_REUSE_VALID_APPROVAL',
                               'G4':'AFTER_DELIVERY_HUMAN_ACCEPTANCE_REQUIRED'},
                  higher_priority_host_instructions='ACTUAL_TASK_CONTEXT_CHECK_REQUIRED')
    try:
        private_actor = cli.call(workspace, ['agent', 'get', config['private_intake_agent_id']]) if config.get('private_intake_agent_id') else None
        runtime_id = config.get('runtime_id') or (private_actor or {}).get('runtime_id')
        report['runtime_id'] = bridge.uid(runtime_id)
        runtimes = cli.call(workspace, ['runtime','list'])
        if not isinstance(runtimes,list):
            raise ValueError()
        runtime_map = {x['id']:x for x in runtimes if isinstance(x,dict) and x.get('workspace_id')==workspace}
        runtime = runtime_map.get(runtime_id,{})
        report['runtime_status'] = 'ONLINE' if runtime.get('status')=='online' else 'OFFLINE_OR_UNOBSERVED'
        # Keep the native profile's daemon observation separate from Desktop/remote runtimes.
        try:
            daemon = cli.call(None,['daemon','status'])
            report['daemon_status'] = str(daemon.get('status','unknown')).upper()
        except Exception:
            report['daemon_status'] = 'UNOBSERVED'
        report['local_ownership'] = 'UNOBSERVED'
        catalog_path = Path(__file__).resolve().parent.parent/'multica-sync/squad-bootstrap.example.json'
        specs = json.loads(catalog_path.read_text(encoding='utf-8-sig'))['agents']
        by_name = {x.get('name') or x['stem']:x for x in specs}
        actors = {config['private_intake_agent_id']: private_actor} if private_actor else {}
        for route in config['routes'].values():
            squad = cli.call(workspace,['squad','get',route['squad_id']])
            if (squad.get('id')!=route['squad_id'] or squad.get('workspace_id')!=workspace
                    or squad.get('leader_id',squad.get('leader_agent_id'))!=route['leader_id']):
                raise ValueError()
            members = cli.call(workspace,['squad','member','list',route['squad_id']])
            if not isinstance(members,list):
                raise ValueError()
            identifiers = {route['leader_id']} | {x.get('member_id',x.get('agent_id')) for x in members
                        if isinstance(x,dict) and x.get('member_type') in (None,'agent')}
            for identifier in identifiers:
                if identifier and identifier not in actors:
                    actors[identifier] = cli.call(workspace,['agent','get',bridge.uid(identifier)])
        facts=[]
        for identifier,actor in sorted(actors.items()):
            if (actor.get('id')!=identifier or actor.get('workspace_id')!=workspace or actor.get('archived_at')
                    or actor.get('runtime_id') not in runtime_map):
                raise ValueError()
            bindings=cli.call(workspace,['agent','skills','list',identifier])
            if not isinstance(bindings,list) or any(not isinstance(x,dict) for x in bindings):
                raise ValueError()
            available={x.get('name') for x in bindings if x.get('enabled') is not False}
            spec=by_name.get(actor.get('name'))
            required = ['multica-create-issue'] if identifier == config.get('private_intake_agent_id') else spec.get('skills', []) if spec else None
            facts.append(dict(agent_id=identifier, runtime_id=actor['runtime_id'],
                role='private_intake' if identifier == config.get('private_intake_agent_id') else spec['stem'] if spec else 'UNMAPPED_ROLE',
                required_bindings=required, missing_skills=sorted(set(required or [])-available),
                boundary_declared=rp.boundary(actor.get('instructions')),
                instruction_conflict_observed=rp.declared_conflict(actor.get('instructions')),
                instructions_sha256=digest(actor.get('instructions')),
                enabled_binding_names=sorted(x for x in available if isinstance(x,str))))
        report['roles']=dict(status='DECLARED' if all(x['required_bindings'] is not None and not x['missing_skills']
             and x['boundary_declared'] and not x['instruction_conflict_observed'] for x in facts)
             else 'REQUIRES_TASK_ASSESSMENT', role_count=len(facts), details=facts,
             scope='Installed selected capability pools, not a mandatory per-task roster; optional unselected reviewers are excluded.')
        url=os.environ.get('MULTICA_API_URL') or os.environ.get('MULTICA_SERVER_URL')
        token=os.environ.get('MULTICA_API_TOKEN') or os.environ.get('MULTICA_TOKEN')
        report['inventory']=(rp.inventory(MulticaClient(url,token=token,timeout=10),workspace,runtime_id)
                             if url and token and runtime.get('status')=='online' else
                             dict(status='UNOBSERVED',coverage='provider/universal roots only',actual_task='UNOBSERVED'))
        report['status']='COLLECTED'
    except Exception:
        # Never include native diagnostics, instruction text, paths or credentials in a snapshot.
        report['status']='UNAVAILABLE'
        report.setdefault('runtime_id', config.get('runtime_id'))
        report.setdefault('roles',{'status':'UNOBSERVED','details':[]})
        report.setdefault('inventory',{'status':'UNOBSERVED','actual_task':'UNOBSERVED'})
    report['evidence_id']=digest(report)
    return report


def extract(description):
    description=description.replace('\r\n','\n').replace('\r','\n')
    trusted=description.split(SOURCE_HEADER,1)[0]
    if HEADER not in trusted:
        return None
    line=trusted.split(HEADER,1)[1].split('\n',1)[0]
    try:
        value=json.loads(line)
    except (ValueError,TypeError):
        return None
    return value if isinstance(value,dict) else None


def validate(value, config, mirror_id, error, source_id=None, current_configuration=True):
    import bridge
    body={k:v for k,v in value.items() if k not in ('evidence_id','mirror_id')} if isinstance(value,dict) else {}
    if (not isinstance(value,dict) or value.get('version')!=1 or value.get('mirror_id')!=mirror_id
            or value.get('workspace_id')!=config['private_workspace_id']
            or current_configuration and value.get('config_identity')!=bridge.identity(config)
            or source_id is not None and value.get('source_id')!=source_id
            or value.get('evidence_id')!=digest(body) or value.get('execution_ready') is not False
            or value.get('host_configuration_modified') is not False):
        raise error('Invalid task-bound preflight evidence; existing data retained.')
