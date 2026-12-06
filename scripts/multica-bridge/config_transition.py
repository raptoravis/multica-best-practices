"""Recoverable local config/state transition. Never creates or retargets tasks."""
import copy

PENDING = 'config-transition.pending.json'


def validate(api, receipt, runtime):
    if not isinstance(receipt,dict) or set(receipt)!={'version','config_before','config_after','state_before','state_after'} or receipt['version']!=1:
        raise api.BridgeError('Invalid transition receipt; existing files retained.')
    before=api.config_validate(copy.deepcopy(receipt['config_before']))
    after=api.config_validate(copy.deepcopy(receipt['config_after']))
    for key in ('version','team_workspace_id','private_workspace_id','member_id','agent_id','routes','label'):
        if before.get(key)!=after.get(key):
            raise api.BridgeError('Transition changes fixed routing; recovery refused.')
    old=receipt['state_before'];new=receipt['state_after']
    api.Bridge(before,runtime,None,state=copy.deepcopy(old))
    api.Bridge(after,runtime,None,state=copy.deepcopy(new))
    expected=copy.deepcopy(old);expected['identity']=api.identity(after)
    if expected!=new:
        raise api.BridgeError('Transition changed mappings or receipts; recovery refused.')
    if any(x['phase']!='synced' for x in old['mappings'].values()):
        raise api.BridgeError('Pending mappings prevent config transition recovery.')
    if before.get('project_id')!=after.get('project_id') and (before.get('project_id') or old['mappings']):
        raise api.BridgeError('Project transition is not an empty legacy upgrade; recovery refused.')
    return before,after


def write(api, path, before, after, state):
    runtime=api.runtime_path(path)
    pending=runtime/PENDING
    if pending.exists():
        raise api.BridgeError('An interrupted transition requires recovery before another write.')
    new=copy.deepcopy(state);new['identity']=api.identity(after)
    raw_before=api.read_json(path)
    if api.config_validate(copy.deepcopy(raw_before))!=before:
        raise api.BridgeError('Configuration changed before transition; all files retained.')
    receipt=dict(version=1,config_before=raw_before,config_after=after,state_before=state,state_after=new)
    validate(api,receipt,runtime)
    api.atomic_json(runtime/('config-transition-'+api.uuid.uuid4().hex+'.json'),receipt)
    api.atomic_json(pending,receipt)
    api.atomic_json(runtime/'state.json',new)
    api.atomic_json(path,after)
    if api.read_json(path)!=after or api.read_json(runtime/'state.json')!=new:
        raise api.BridgeError('Transition read-back differs; pending receipt retained for recovery.')
    pending.unlink()


def recover(api, path, apply=False):
    runtime=api.runtime_path(path);pending=runtime/PENDING
    if not pending.exists():
        return False
    receipt=api.read_json(pending)
    before,after=validate(api,receipt,runtime)
    current=api.read_json(path);state=api.read_json(runtime/'state.json')
    if current not in (receipt['config_before'],receipt['config_after']) or state not in (receipt['state_before'],receipt['state_after']):
        raise api.BridgeError('Concurrent edits conflict with transition recovery; all files retained.')
    if not apply:
        return True
    api.atomic_json(runtime/'state.json',receipt['state_after'])
    api.atomic_json(path,after)
    if api.read_json(path)!=after or api.read_json(runtime/'state.json')!=receipt['state_after']:
        raise api.BridgeError('Recovery read-back differs; pending receipt retained.')
    pending.unlink()
    return True
