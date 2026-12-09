"""Refresh only the single-task bridge; no compatibility migration or product setup."""
from agent_args import model_settings


def run(w):
    import setup_wizard as sw
    api,c=w.bridge_config(required=True)
    import intake_agent
    import mirror_intake_skill
    import private_intake
    w.connection();w.python=sw.executable(w.args.python_path or sw.sys.executable,'Python')
    cli=sw.CLI(sw.native_cli(w.args.cli_path or c.get('cli_path')),w.env)
    cached=w.cache();runtime=api.runtime_path(w.bridge_path)
    language=w.args.language or cached.get('language','zh_CN')
    command=[w.python,w.bridge_script,'single-setup','--config',w.bridge_path,
             '--team-workspace',c['team_workspace_id'],'--private-workspace',c['private_workspace_id'],
             '--member',c['member_id'],'--runtime',c['runtime_id'],
             '--private-intake-agent',c['private_intake_agent_id'],
             '--development-squad',c['routes']['development']['squad_id'],
             '--fix-squad',c['routes']['bug_fix']['squad_id'],'--label',c['label'],
             '--poll-seconds',str(c['poll_seconds']),'--cli-path',cli.path,
             '--language',language]
    enabled=w.args.agent_intake if w.args.agent_intake is not None else bool(c.get('intake_agent_id'))
    command+=['--agent-intake' if enabled else '--no-agent-intake']
    intake_runtime=w.args.intake_runtime or c.get('intake_runtime_id')
    if enabled and intake_runtime:command+=['--intake-runtime',intake_runtime]
    if c.get('project_id'):command+=['--project',c['project_id']]
    sw.run_child(command+['--setup-mode','dry-run'],env=w.env,timeout=300,operation='single-task configuration preview')
    if not w.args.apply:return 0
    status=api.status_snapshot(c,runtime)
    receipt_path=runtime/'single-refresh.receipt.json'
    receipt=api.read_json(receipt_path) if receipt_path.exists() else None
    if receipt and (set(receipt)!={'version','identity','was_running','phase'} or receipt['version']!=1
                    or receipt['identity']!=api.identity(c) or type(receipt['was_running']) is not bool
                    or receipt['phase'] not in ('prepared','complete')):
        raise sw.SetupError('Invalid refresh receipt; existing files retained.')
    same=enabled==bool(c.get('intake_agent_id')) and cli.path==c.get('cli_path')
    if same:
        private_actor=cli.call(c['private_workspace_id'],['agent','get',c['private_intake_agent_id']])
        runtime_record=sw.select(sw.records(cli.call(c['private_workspace_id'],['runtime','list'])),c['runtime_id'],'Runtime')
        desired_args=list(api.CODEX_ARGS) if runtime_record.get('provider')=='codex' else []
        same=(private_actor.get('instructions')==private_intake.template_instructions(language,api)
              and api.arguments(private_actor.get('custom_args'))==desired_args
              and model_settings(private_actor)==api.intake_model(
                  private_actor,c['runtime_id'],runtime_record.get('provider'),'bridge-private-intake')
              and mirror_intake_skill.matches(cli,c['private_workspace_id'],language,c['private_intake_agent_id'],api))
    if enabled and same:
        actor=cli.call(c['team_workspace_id'],['agent','get',c['intake_agent_id']])
        profile=cli.call(c['team_workspace_id'],['user','profile','get'])
        shared_runtime=intake_agent.runtime(
            cli,c['team_workspace_id'],runtime_record,w.args.intake_runtime or c['intake_runtime_id'],api)
        same=(actor.get('name')==intake_agent.name_for(profile,c['member_id'],api)
              and actor.get('instructions')==intake_agent.instructions(language,c,api)
              and shared_runtime['id']==c['intake_runtime_id']
              and actor.get('runtime_id')==c['intake_runtime_id']
              and actor.get('custom_args') in (None,[])
              and model_settings(actor)==api.intake_model(
                  actor,c['intake_runtime_id'],shared_runtime.get('provider'),'bridge-intake'))
    if same:
        api.Bridge(c,runtime,cli).validate()
        if receipt and receipt['phase']=='prepared' and receipt['was_running'] and not status['running']:
            sw.run_child([w.python,w.bridge_script,'start','--config',w.bridge_path],env=w.env,timeout=300,operation='bridge service start')
        if receipt and receipt['phase']=='prepared':receipt['phase']='complete';api.atomic_json(receipt_path,receipt)
        print('Single-task configuration reused read-only; no resource writes, config rewrite or service restart.')
        return 0
    if status['pending']:raise sw.SetupError('Finish pending executions before refreshing bridge configuration.')
    if not receipt or receipt['phase']=='complete':
        receipt=dict(version=1,identity=api.identity(c),was_running=status['running'],phase='prepared')
        api.atomic_json(receipt_path,receipt)
    if status['running']:sw.run_child([w.python,w.bridge_script,'stop','--config',w.bridge_path],env=w.env,timeout=150,operation='bridge service stop')
    sw.run_child(command+['--setup-mode','run'],env=w.env,timeout=300,operation='single-task configuration apply')
    after=api.config_load(w.bridge_path)
    if api.identity(after)!=api.identity(c):raise sw.SetupError('Fixed execution identity changed; explicit fresh setup required.')
    if receipt['was_running']:sw.run_child([w.python,w.bridge_script,'start','--config',w.bridge_path],env=w.env,timeout=300,operation='bridge service start')
    receipt['phase']='complete';api.atomic_json(receipt_path,receipt)
    print('Single-task bridge refreshed; original service state restored.')
    return 0
