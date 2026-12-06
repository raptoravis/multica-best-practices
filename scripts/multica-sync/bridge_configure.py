"""Narrow existing-v2 intake migration; no product/Project bootstrap."""
from pathlib import Path

import local_state


def unchanged(w,api,c,cli,interface,enabled,language):
    import interface_setup
    import interface_skill
    import intake_agent
    if enabled!=bool(c.get('intake_agent_id')) or c.get('cli_path')!=cli.path:
        return False
    if not c.get('interface_runtime_id') or interface.get('instructions')!=interface_setup.template_instructions(language,api):
        return False
    runtimes=cli.call(c['private_workspace_id'],['runtime','list'])
    selected=api.select_record(runtimes,c['interface_runtime_id'],'id')
    desired=api.CODEX_ARGS if selected.get('provider')=='codex' else []
    if api.arguments(interface.get('custom_args'))!=desired:
        return False
    if enabled:
        runtime=intake_agent.runtime(cli,c['team_workspace_id'],selected,
                                    w.args.intake_runtime or c['intake_runtime_id'],api)
        actor=cli.call(c['team_workspace_id'],['agent','get',c['intake_agent_id']])
        profile=cli.call(c['team_workspace_id'],['user','profile','get'])
        if (runtime['id']!=c['intake_runtime_id'] or actor.get('name')!=intake_agent.name_for(profile,c['member_id'],api)
                or actor.get('instructions')!=intake_agent.instructions(language,c,api)):
            return False
    return interface_skill.matches(cli,c['private_workspace_id'],language,c['agent_id'],api)


def sync_cache(w,sw,config,cached):
    if cached:
        if w.legacy_cache_path.exists():
            local_state.migrate_file(w.cache_path,w.legacy_cache_path,w.root)
            current=w.cache()
            if current!=cached:
                raise sw.SetupError('Setup cache changed during intake migration; existing files retained.')
            cached=current
        cached['agent_intake']=bool(config.get('intake_agent_id'))
        if config.get('intake_runtime_id'):cached['intake_runtime_id']=config['intake_runtime_id']
        else:cached.pop('intake_runtime_id',None)
        sw.save_object(w.cache_path,cached,w.root,w.cache_bytes)


def run(w):
    import setup_wizard as sw
    api=sw.load_bridge_module(w.root)
    import config_transition
    path=local_state.read_path(w.bridge_path,w.legacy_bridge_path,w.root)
    sw.safe_target(path,w.root)
    if not path.exists():
        raise sw.SetupError('Bridge-config requires an existing v2 bridge; run initial setup first.')
    runtime=api.runtime_path(path)
    try:
        pending=config_transition.recover(api,path,apply=False)
        if pending:
            if not w.args.apply:
                w.console.say('只读预览：发现中断的配置转换；--apply 将核对原文件并恢复，不创建任务。',
                              'Dry-run: interrupted config transition found; --apply validates and recovers it without creating tasks.')
                return 0
            with api.Lock(runtime/'start.lock'):
                with api.Lock(runtime/'process.lock'):
                    config_transition.recover(api,path,apply=True)
        api,c=w.bridge_config(required=True)
        status=api.status_snapshot(c,runtime)
        cached=w.cache()
        w.connection()
        cli=sw.CLI(sw.native_cli(w.args.cli_path or c.get('cli_path')),w.env)
        interface=cli.call(c['private_workspace_id'],['agent','get',c['agent_id']])
        if interface.get('id')!=c['agent_id'] or interface.get('workspace_id')!=c['private_workspace_id']:
            raise sw.SetupError('Existing interface identity differs; bridge-config stopped.')
        command=[w.python,w.bridge_script,'interface-setup','--config',path,
                 '--team-workspace',c['team_workspace_id'],'--private-workspace',c['private_workspace_id'],
                 '--member',c['member_id'],'--interface-agent',c['agent_id'],'--interface-name',interface['name'],
                 '--runtime',c.get('interface_runtime_id') or interface['runtime_id'],
                 '--development-squad',c['routes']['development']['squad_id'],
                 '--fix-squad',c['routes']['bug_fix']['squad_id'],
                 '--label',c['label'],'--poll-seconds',str(c['poll_seconds']),
                 '--language',w.args.language or cached.get('language','zh_CN'),'--cli-path',cli.path]
        if c.get('project_id'):command+=['--project',c['project_id']]
        enabled=w.args.agent_intake if w.args.agent_intake is not None else bool(c.get('intake_agent_id'))
        command+=['--agent-intake' if enabled else '--no-agent-intake']
        selector=w.args.intake_runtime or c.get('intake_runtime_id')
        if enabled and selector:command+=['--intake-runtime',selector]
        sw.run_child(command+['--setup-mode','dry-run'],env=w.env,timeout=300,operation='bridge interface preflight')
        if not w.args.apply:
            w.console.say('只读预览：只调整现有接单入口，保留路线、Project（含旧空值）及映射；--apply 才执行。',
                          'Dry-run: reconcile existing intake only, preserving routes, Project (including legacy null) and mappings. Use --apply to execute.')
            return 0
        receipt_path=runtime/'bridge-configure.receipt.json'
        sw.safe_target(receipt_path,w.root)
        existing=api.read_json(receipt_path) if receipt_path.exists() else None
        if (not existing or existing.get('phase')=='complete') and unchanged(w,api,c,cli,interface,enabled,w.args.language or cached.get('language','zh_CN')):
            api.Bridge(c,runtime,cli).validate_interface()
            sync_cache(w,sw,c,cached)
            w.console.say('现有接单配置已只读核验并复用；未重启服务、未重写配置或创建资源。',
                          'Existing intake verified and reused read-only; no service restart, config rewrite or resource creation.')
            return 0
        if status['pending']:
            raise sw.SetupError('Finish pending bridge mappings before changing bridge-config; no resources changed.')
        receipt=(existing if existing and existing.get('phase')!='complete' else
                 dict(version=1,phase='prepared',was_running=status['running'],config_before=c,
                      state_before=api.read_json(runtime/'state.json') if (runtime/'state.json').exists() else None))
        api.atomic_json(receipt_path,receipt)
        if status['running']:
            sw.run_child([w.python,w.bridge_script,'stop','--config',path],env=w.env,timeout=150,operation='bridge service stop')
        if path==w.legacy_bridge_path:
            path=local_state.migrate_bridge(w.bridge_path,w.legacy_bridge_path,w.root)
            runtime=api.runtime_path(path)
            receipt_path=runtime/'bridge-configure.receipt.json'
            command[command.index('--config')+1]=path
        w.env['MULTICA_SETUP_TRACK_CREATES']='1'
        w.env['MULTICA_SETUP_EXECUTION_WORKSPACE']=c['private_workspace_id']
        sw.run_child(command+['--setup-mode','run'],env=w.env,timeout=300,operation='bridge interface configuration')
        after=api.config_load(path)
        if any(after.get(key)!=c.get(key) for key in ('team_workspace_id','private_workspace_id','member_id','agent_id','routes','project_id')):
            raise sw.SetupError('Bridge-config changed fixed routing; saved recovery evidence retained.')
        sync_cache(w,sw,after,cached)
        receipt['phase']='configured';api.atomic_json(receipt_path,receipt)
        if receipt['was_running']:
            sw.run_child([w.python,w.bridge_script,'start','--config',path],env=w.env,timeout=300,operation='bridge service start')
        receipt['phase']='complete';receipt['config_after']=after
        api.atomic_json(receipt_path,receipt)
        w.console.say('接单配置已回读确认；原路线、Project 与映射保留，原服务运行状态已恢复。',
                      'Intake configuration verified; routes, Project and mappings preserved, original service state restored.')
        return 0
    except api.BridgeError as error:
        raise sw.SetupError(str(error)) from None
