"""Offline setup flow and write-boundary tests; never contact a real account."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts/multica-sync'))
import setup_wizard as wizard
import project_setup
sys.path.insert(0, str(ROOT / 'scripts'))
from native_cli_fixture import build_proxy

PRIVATE = '11111111-1111-1111-1111-111111111111'
TEAM = '22222222-2222-2222-2222-222222222222'
RUNTIME = '33333333-3333-3333-3333-333333333333'
MEMBER = '44444444-4444-4444-4444-444444444444'
DEV = '55555555-5555-5555-5555-555555555555'
FIX = '66666666-6666-6666-6666-666666666666'
LEADER = '77777777-7777-7777-7777-777777777777'
INTERFACE = '88888888-8888-8888-8888-888888888888'
ISSUE = '99999999-9999-9999-9999-999999999999'
LABEL = 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa'
TOKEN = 'FIXTURE_TOKEN_NEVER_PRINT'
URL = 'https://fixture.example.com'

def main_en(arguments, *args, **kwargs):
    return wizard.main(list(arguments) + ['--output-lang', 'en'], *args, **kwargs)


# A real native argv boundary. The native process forwards arguments through its
# private environment to a Python fixture, without putting any token on argv.
NATIVE = r'''
using System;
using System.Diagnostics;
using System.Web.Script.Serialization;
class Fake {
  static int Main(string[] args) {
    Environment.SetEnvironmentVariable("SETUP_FIXTURE_ARGV", new JavaScriptSerializer().Serialize(args));
    var info = new ProcessStartInfo();
    info.FileName = Environment.GetEnvironmentVariable("SETUP_FIXTURE_PYTHON");
    info.Arguments = "-u \"" + Environment.GetEnvironmentVariable("SETUP_FIXTURE_SCRIPT") + "\"";
    info.UseShellExecute = false; info.CreateNoWindow = true;
    info.RedirectStandardOutput = true; info.RedirectStandardError = true; info.RedirectStandardInput = true;
    info.StandardOutputEncoding = System.Text.Encoding.UTF8; info.StandardErrorEncoding = System.Text.Encoding.UTF8;
    Console.OutputEncoding = new System.Text.UTF8Encoding(false);
    var process = Process.Start(info);
    var stdout = process.StandardOutput.ReadToEndAsync(); var stderr = process.StandardError.ReadToEndAsync();
    process.StandardInput.Write(Console.In.ReadToEnd()); process.StandardInput.Close();
    process.WaitForExit(); Console.Write(stdout.Result); Console.Error.Write(stderr.Result); return process.ExitCode;
  }
}
'''

FAKE = r'''
import json, os, pathlib, sys, socket, uuid
folder = pathlib.Path(os.environ['SETUP_FIXTURE'])
state_path = folder/'state.json'
state = json.loads(state_path.read_text(encoding='utf-8'))
args = json.loads(os.environ['SETUP_FIXTURE_ARGV'])
# Validation launches independent read-only CLI processes concurrently. Protect
# the fixture's shared append log, including Windows text-mode newline writes.
with (folder/'calls.lock').open('a+b') as guard:
    if os.name == 'nt':
        import msvcrt
        guard.write(b'\0'); guard.flush(); guard.seek(0)
        msvcrt.locking(guard.fileno(), msvcrt.LK_LOCK, 1)
    else:
        import fcntl
        fcntl.flock(guard.fileno(), fcntl.LOCK_EX)
    try:
        with (folder/'calls.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(args)+'\n')
    finally:
        if os.name == 'nt':
            guard.seek(0); msvcrt.locking(guard.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            fcntl.flock(guard.fileno(), fcntl.LOCK_UN)
if '--version' not in args and (os.environ.get('MULTICA_TOKEN') != 'FIXTURE_TOKEN_NEVER_PRINT' or os.environ.get('MULTICA_API_TOKEN') != 'FIXTURE_TOKEN_NEVER_PRINT'):
    print('FIXTURE_TOKEN_NEVER_PRINT <tool_call> expired credential', file=sys.stderr); sys.exit(3)
if os.environ.get('MULTICA_SERVER_URL') != os.environ.get('MULTICA_API_URL'):
    sys.exit(31)
workspace = None
if args[:1] == ['--workspace-id']:
    workspace, args = args[1], args[2:]
if args[-2:] == ['--output', 'json']: args = args[:-2]
private, team, runtime, member, dev, fix, leader, interface, issue_id, label_id = state['ids']
if state.get('failure') == 'hostile':
    print('FIXTURE_TOKEN_NEVER_PRINT\x1b[31msecret', file=sys.stderr); sys.exit(8)
def save(): state_path.write_text(json.dumps(state), encoding='utf-8')
def output(value): print(json.dumps(value, ensure_ascii=False))
if args == ['--version']: print('multica 0.14.0'); sys.exit(0)
if args == ['workspace', 'list']:
    values = [dict(id=private,slug='private',name=state.get('workspace_name','私人 空间')), dict(id=team,slug='team',name='团队')]
    if state.get('extra_team'): values.append(dict(id=label_id,slug='other-team',name='Other team'))
    if state.get('failure') == 'duplicate': values.append(dict(id=team,slug='private',name='copy'))
    output(values); sys.exit(0)
if args[:2] == ['daemon', 'status']: output(dict(status='running' if state.get('daemon',False) else 'stopped')); sys.exit(0)
if args[:2] == ['daemon', 'start']: state['daemon']=True; save(); print('started'); sys.exit(0)
if workspace is None:
    workspace = os.environ.get('MULTICA_WORKSPACE_ID')
    if args[:2] != ['workspace','get'] or workspace != private: sys.exit(32)
if args[:2] == ['workspace', 'get']:
    output(dict(id=workspace,slug='private' if workspace==private else 'team')); sys.exit(0)
if args[:2] == ['runtime', 'list']:
    values = [dict(id=runtime,name=state.get('runtime_name','runtime'),workspace_id=private,provider=state.get('provider','claude'),
                   daemon_id=runtime, device_info=socket.gethostname()+' runtime', metadata=dict(launched_by='desktop'))]
    for extra in state.get('extra_runtimes', []):
        values.append(dict(extra, workspace_id=private))
    if state.get('failure')=='runtime_duplicate': values.append(dict(id=label_id,name='runtime',workspace_id=private))
    if workspace == team:
        values=[dict(item,id='dddddddd-dddd-dddd-dddd-dddddddddddd' if idx == 0 else str(uuid.UUID(int=900 + idx)),workspace_id=team)
                for idx, item in enumerate(values)]
    output(values); sys.exit(0)
if args[:3] == ['user','profile','get']:
    output(dict(id=member if state.get('failure')!='foreign_member' else label_id,username='alice')); sys.exit(0)
if args[:3] == ['workspace','member','list']: output([dict(user_id=member,name='Member')]); sys.exit(0)
if args[:2] == ['squad','list']: output(state.get('squads',[])); sys.exit(0)
if args[:2] == ['squad','get']:
    if state.get('failure')=='bridge-route':
        print('FIXTURE_TOKEN_NEVER_PRINT controlled route failure',file=sys.stderr); sys.exit(7)
    output(next(x for x in state.get('squads',[]) if x['id']==args[2])); sys.exit(0)
if args[:3] == ['squad','member','list']: output([]); sys.exit(0)
if args[:2] == ['agent','list']:
    if state.get('failure') == 'late_auth':
        print('FIXTURE_TOKEN_NEVER_PRINT <tool_call> forbidden',file=sys.stderr); sys.exit(3)
    output(state.get('intake_agents',[]) if workspace==team else state.get('agents',[])); sys.exit(0)
if args[:2] == ['project','list']: output(state.get('projects',[])); sys.exit(0)
if args[:2] == ['project','get']:
    output(next(x for x in state.get('projects',[]) if x['id']==args[2])); sys.exit(0)
if args[:2] == ['project','create']:
    value=dict(id='cccccccc-cccc-cccc-cccc-cccccccccccc',workspace_id=workspace,
               title=args[args.index('--title')+1],description=args[args.index('--description')+1])
    state.setdefault('projects',[]).append(value); save(); output(value); sys.exit(0)
if args[:3] == ['project','resource','list']:
    output(state.get('project_resources',[])); sys.exit(0)
if args[:3] == ['project','resource','add']:
    value=dict(id=label_id,workspace_id=workspace,project_id=args[3],
               resource_type=args[args.index('--type')+1],resource_ref=json.loads(args[args.index('--ref')+1]))
    state.setdefault('project_resources',[]).append(value); save(); output(value); sys.exit(0)
if args[:2] == ['agent','get']:
    output(next(x for x in state.get('agents',[])+state.get('intake_agents',[]) if x['id']==args[2])); sys.exit(0)
agent_settings = {flag[2:].replace('-', '_'): args[args.index(flag)+1]
                  for flag in ('--model', '--thinking-level', '--runtime-id') if flag in args}
if args[:2] == ['agent','update']:
    record=next(x for x in state.get('agents',[])+state.get('intake_agents',[]) if x['id']==args[2])
    record.update(agent_settings)
    if '--custom-args' in args: record['custom_args']=json.loads(args[args.index('--custom-args')+1])
    if '--instructions' in args: record['instructions']=args[args.index('--instructions')+1]
    if '--name' in args: record['name']=args[args.index('--name')+1]
    if '--permission-mode' in args: record['permission_mode']=args[args.index('--permission-mode')+1]
    if '--public-to-workspace' in args: record['invocation_targets']=[dict(target_type='workspace',target_id=workspace)]
    save(); output(record); sys.exit(0)
if args[:2] == ['skill','list']: output(list(state.get('skills',{}).values())); sys.exit(0)
if args[:2] == ['skill','get']: output(state['skills'][args[2]]); sys.exit(0)
if args[:2] == ['skill','create']:
    key='bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb'
    value=dict(id=key,name=args[args.index('--name')+1],workspace_id=private,content=args[args.index('--content')+1],files=[],revision=1)
    state.setdefault('skills',{})[key]=value; save(); output(value); sys.exit(0)
if args[:2] == ['skill','update']:
    value=state['skills'][args[2]]; value['content']=args[args.index('--content')+1]; value['revision']=value.get('revision',1)+1; save(); output(value); sys.exit(0)
if args[:3] == ['skill','files','upsert']:
    files=state['skills'][args[3]]['files']; path=args[args.index('--path')+1]
    files[:]=[x for x in files if x['path']!=path]
    value=dict(path=path,content=args[args.index('--content')+1]); files.append(value); state['skills'][args[3]]['revision']=state['skills'][args[3]].get('revision',1)+1; save(); output(value); sys.exit(0)
if args[:3] == ['agent','skills','list']:
    output([state['skills'][key] for key in state.get('bindings',{}).get(args[3],[])]); sys.exit(0)
if args[:3] == ['agent','skills','add']:
    state.setdefault('bindings',{}).setdefault(args[3],[]).append(args[args.index('--skill-ids')+1]); save(); output({}); sys.exit(0)
if args[:2] == ['agent','create']:
    if workspace==team:
        value=dict(id='eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee',workspace_id=team,
            name=args[args.index('--name')+1],runtime_id=args[args.index('--runtime-id')+1],owner_id=member,
            permission_mode='public_to',invocation_targets=[dict(target_type='workspace',target_id=team)],
            custom_args=[],instructions=args[args.index('--instructions')+1])
        value.update(agent_settings)
        state.setdefault('intake_agents',[]).append(value)
        if state.pop('lose_intake_once',False): save(); sys.exit(7)
        save(); output(value); sys.exit(0)
    if state.get('failure') == 'interface':
        print('FIXTURE_TOKEN_NEVER_PRINT <tool_call> interface failure',file=sys.stderr); sys.exit(7)
    text = args[args.index('--instructions')+1]
    mode = args[args.index('--permission-mode')+1] if '--permission-mode' in args else 'private'
    targets = [dict(target_type='workspace',target_id=workspace)] if '--public-to-workspace' in args else []
    new_id = str(uuid.uuid4()) if any(x.get('id')==interface for x in state.get('agents',[])) else interface
    value=dict(id=new_id,name=args[args.index('--name')+1], workspace_id=private,
       runtime_id=args[args.index('--runtime-id')+1] if '--runtime-id' in args else runtime,
       permission_mode=mode, invocation_targets=targets,
       custom_args=json.loads(args[args.index('--custom-args')+1]) if '--custom-args' in args else [],instructions=text)
    value.update(agent_settings)
    state.setdefault('agents',[]).append(value)
    save(); output(dict(id=new_id)); sys.exit(0)
if args[:2] == ['issue','get']:
    state['reads'] = state.get('reads',0)+1
    if state.get('failure')=='race' and state['reads']>=3: state['issue']['assignee_id']=label_id
    save(); record=dict(state['issue'])
    if state.get('failure')=='wrong_issue' and state['reads']==1: record['id']=label_id
    output(record); sys.exit(0)
if args[:2] == ['label','list']:
    output(state.get('labels',[])); sys.exit(0)
if args[:2] == ['label','create']:
    state['labels']=[dict(id=label_id,name=args[args.index('--name')+1],workspace_id=team)]
    save(); output(state['labels'][0]); sys.exit(0)
if args[:2] == ['issue','assign']:
    target=args[args.index('--to-id')+1]
    state['issue'].update(assignee_type='agent' if target=='eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee' else 'member',assignee_id=target); save(); output(state['issue']); sys.exit(0)
if args[:3] == ['issue','label','add']:
    state['issue']['labels']=[dict(id=label_id,name='hand-off')]; save(); output(state['issue']); sys.exit(0)
print('FIXTURE_TOKEN_NEVER_PRINT unknown operation', file=sys.stderr); sys.exit(99)
'''

BOOTSTRAP = r'''
import json, os, pathlib, sys
folder = pathlib.Path(os.environ['SETUP_FIXTURE'])
args=sys.argv[1:]
state_path=folder/'state.json'
state=json.loads(state_path.read_text(encoding='utf-8'))
private, team, runtime, member, dev, fix, leader, interface, issue_id, label_id=state['ids']
if os.environ.get('MULTICA_TOKEN') != os.environ.get('MULTICA_API_TOKEN'): sys.exit(20)
if os.environ.get('MULTICA_TEMPLATES_DIR'): sys.exit(21)
with (folder/'bootstrap.jsonl').open('a',encoding='utf-8') as stream:
    stream.write(json.dumps(dict(argv=args,python=sys.executable,workspace=os.environ.get('MULTICA_WORKSPACE_ID'),
                                language=os.environ.get('MULTICA_TEMPLATE_LANG')))+'\n')
if state.get('failure')=='bootstrap':
    print('FIXTURE_TOKEN_NEVER_PRINT child stdout'); print('FIXTURE_TOKEN_NEVER_PRINT child stderr',file=sys.stderr); sys.exit(7)
if '--dry-run' not in args:
    starter=args[args.index('--starter')+1]
    prefix=args[args.index('--name-prefix')+1] if '--name-prefix' in args else ''
    base=('BugfixSquad' if starter=='bug-fix' else 'DevReviewSquad' if starter.endswith('reviewed') else 'DevSquad')
    name=(prefix+'-'+base) if prefix else base
    leader_name=(prefix+'-Leader') if prefix else 'Leader'
    squad=dict(id=fix if starter=='bug-fix' else dev,name=name,workspace_id=private,leader_id=leader)
    state['squads']=[x for x in state.get('squads',[]) if x['id']!=squad['id']]+[squad]
    if not any(x.get('name')==leader_name for x in state.get('agents',[])):
        state.setdefault('agents',[]).append(dict(id=leader,name=leader_name,runtime_id=runtime,workspace_id=private,custom_args=[]))
    state_path.write_text(json.dumps(state),encoding='utf-8')
print('fixture bootstrap complete')
'''


class LocalSafetyTests(unittest.TestCase):
    def test_project_selector_and_prefix_survive_the_printed_recovery_command(self):
        args = wizard.parser().parse_args(['--project', 'Manual product', '--repo', 'product',
                                           '--repo-url', 'https://github.com/example/product',
                                           '--name-prefix', 'alice[pc-work]'])
        obj = wizard.Wizard(args, self.root)
        output = io.StringIO()
        with contextlib.redirect_stdout(output): obj.run_hint()
        self.assertIn("--project 'Manual product'", output.getvalue())
        self.assertIn("--name-prefix 'alice[pc-work]'", output.getvalue())
        self.assertIn('--repo-url https://github.com/example/product', output.getvalue())
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='multica-setup-local-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        subprocess.run(['git','init','-q',str(self.root)], check=True, capture_output=True, env=os.environ.copy())
        (self.root/'.gitignore').write_text('*.local.json\n', encoding='utf-8')

    def test_atomic_ignored_untracked_and_concurrent_targets(self):
        path = self.root/'config.local.json'
        wizard.save_object(path, {'api_token':TOKEN,'keep':7}, self.root, None)
        old = path.read_bytes()
        with self.assertRaises(wizard.SetupError):
            wizard.save_object(path, {}, self.root, None)
        self.assertEqual(path.read_bytes(), old)
        subprocess.run(['git','-C',str(self.root),'add','-f',str(path)], check=True, capture_output=True, env=os.environ.copy())
        with self.assertRaises(wizard.SetupError): wizard.safe_target(path,self.root)
        self.assertFalse(list(self.root.glob('*tmp*')))

    def legacy_selection(self):
        sync = self.root / 'scripts/multica-sync'
        sync.mkdir(parents=True)
        value = dict(version=1, workspace_id=PRIVATE, team_workspace_id=None, runtime_id=RUNTIME,
                     repos=[str(self.root / 'product')], starter='software-development', bridge=False,
                     provider=None, language='zh_CN', cli_path=str(Path(sys.executable).resolve()),
                     python_path=str(Path(sys.executable).resolve()))
        path = sync / 'setup.local.json'
        path.write_text(json.dumps(value), encoding='utf-8')
        return path, value

    def test_cache_readonly_fallback_and_write_migration_to_dot_cache(self):
        legacy, value = self.legacy_selection()
        obj = wizard.Wizard(wizard.parser().parse_args([]), self.root)
        self.assertEqual(obj.cache(), value)
        self.assertFalse(obj.cache_dir.exists())
        self.assertEqual(obj.cache_path, self.root / '.cache/setup.local.json')
        wizard.save_object(obj.cache_path, value, self.root, obj.cache_bytes)
        obj.retire_cache(legacy, obj.legacy_cache_bytes)
        self.assertFalse(legacy.exists())
        self.assertEqual(obj.cache(), value)

    def test_conflicting_caches_and_concurrently_changed_legacy_are_preserved(self):
        legacy, value = self.legacy_selection()
        obj = wizard.Wizard(wizard.parser().parse_args([]), self.root)
        obj.cache()
        original = obj.legacy_cache_bytes
        wizard.save_object(obj.cache_path, dict(value, language='en_US'), self.root, None)
        with self.assertRaisesRegex(wizard.SetupError, 'caches differ'):
            obj.cache()
        legacy.write_text('{}', encoding='utf-8')
        with self.assertRaisesRegex(wizard.SetupError, 'changed concurrently'):
            obj.retire_cache(legacy, original)
        self.assertEqual(legacy.read_text(), '{}')

    def test_dot_cache_symlink_is_refused(self):
        self.legacy_selection()
        with tempfile.TemporaryDirectory(prefix='outside-cache-') as outside:
            try:
                (self.root / '.cache').symlink_to(outside, target_is_directory=True)
            except OSError:
                self.skipTest('Directory symlinks unavailable')
            obj = wizard.Wizard(wizard.parser().parse_args([]), self.root)
            with self.assertRaises(wizard.SetupError):
                obj.cache()
            self.assertEqual(list(Path(outside).iterdir()), [])

    def test_unignored_symlink_and_corrupt_settings_are_preserved(self):
        path = self.root/'visible.json'
        with self.assertRaises(wizard.SetupError): wizard.safe_target(path,self.root)
        path.write_text('{corrupt', encoding='utf-8')
        with self.assertRaises(wizard.SetupError): wizard.read_object(path)
        self.assertEqual(path.read_text(),'{corrupt')
        link=self.root/'link.local.json'
        try: link.symlink_to(path)
        except OSError: return
        with self.assertRaises(wizard.SetupError): wizard.safe_target(link,self.root)

    def test_url_priority_and_no_caller_environment_mutation(self):
        sync=self.root/'scripts/multica-sync'; sync.mkdir(parents=True)
        path=sync/'config.local.json'
        path.write_text(json.dumps(dict(api_token=TOKEN,base_url=URL,unrelated={'keep':True})))
        with patch.object(os, 'environ', dict(os.environ, MULTICA_API_TOKEN='ENV_TOKEN', MULTICA_API_URL='https://env.example.com')):
            before=dict(os.environ)
            obj=wizard.Wizard(wizard.parser().parse_args(['--api-url','https://explicit.example.com']),self.root)
            settings,token,url=obj.connection()
            self.assertEqual((token,url),('ENV_TOKEN','https://explicit.example.com'))
            self.assertEqual(obj.env['MULTICA_TOKEN'],'ENV_TOKEN')
            self.assertEqual(obj.env['MULTICA_SERVER_URL'],url)
            self.assertEqual(dict(os.environ),before)
            self.assertEqual(settings['unrelated'],{'keep':True})
        for url in ('https://user:pass@example.com','file:///tmp','https://example.com/?token=x'):
            with patch.object(os, 'environ', dict(os.environ)):
                obj=wizard.Wizard(wizard.parser().parse_args(['--api-url',url]),self.root)
                with self.assertRaises(wizard.SetupError): obj.connection()

    def test_interactive_token_is_masked_and_only_run_can_prompt(self):
        sync=self.root/'scripts/multica-sync'; sync.mkdir(parents=True)
        obj=wizard.Wizard(wizard.parser(output_lang='en').parse_args(['--mode','run']),self.root)
        output=io.StringIO()
        def masked_input(marker):
            self.assertEqual(marker,'Multica API Token (masked, q to cancel): ')
            self.assertIn('Input is masked',output.getvalue())
            self.assertIn('no default',output.getvalue())
            self.assertNotIn('Multica API Token',output.getvalue())
            return TOKEN
        with patch.object(os, 'environ', dict(os.environ)), \
                patch.object(wizard.getpass,'getpass',side_effect=masked_input) as prompt, \
                contextlib.redirect_stdout(output):
            obj.env={}
            self.assertEqual(obj.connection(prompt=True)[1],TOKEN)
            prompt.assert_called_once()
        self.assertNotIn(TOKEN,output.getvalue())

    def test_help_does_not_resolve_effective_defaults_into_parser_values(self):
        for parser in (wizard.parser(),wizard.parser('https://public.example.com')):
            args=parser.parse_args([])
            self.assertEqual(args.mode,'dry-run')
            for name in ('repo','workspace','runtime','starter','language','provider','name_prefix',
                         'cli_path','python_path','api_url','default_api_url'):
                self.assertIsNone(getattr(args,name),name)
            self.assertFalse(args.start_daemon)
        self.assertNotIn('https://api.multica.ai',wizard.parser().format_help())

    def test_invalid_flags_fail_before_any_child(self):
        combinations=[['--start-daemon'],['--mode','start','--repo','x'],['--mode','run','--interactive'],
                      ['--mode','auth','--repo','x'],['--mode','auth','--workspace','private'],
                      ['--mode','auth','--start-daemon'],['--mode','auth','--name-prefix','alice'],
                      ['--mode','discover','--cleanup'],['--mode','discover','--runtime','x'],
                      ['--mode','discover','--name-prefix','alice'],['--cleancache','--non-interactive'],
                      ['--cleanup','--name-prefix','alice']]
        for args in combinations:
            with self.subTest(args=args), patch.object(wizard,'run_child') as child,contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main_en(args,self.root),1)
                child.assert_not_called()
        output=io.StringIO()
        with contextlib.redirect_stderr(output):
            self.assertEqual(main_en(['--unknown-option',TOKEN],self.root),1)
        self.assertNotIn(TOKEN,output.getvalue())

    def test_terminal_selector_retries_invalid_answers_and_can_cancel(self):
        values=[dict(id=PRIVATE,name='first'),dict(id=TEAM,name='second')]
        for label,meaning in (('Workspace','target workspace where prefixed Squads, Bots, Skills and Project are created'),
                              ('Runtime','executes Agents')):
            output=io.StringIO()
            answers=iter(['bad','0','3','2'])
            def choose(marker):
                self.assertEqual(marker,'Number (q to cancel): ')
                self.assertIn(meaning,output.getvalue())
                self.assertIn('no default',output.getvalue())
                self.assertNotIn('Number /',output.getvalue())
                return next(answers)
            with patch('builtins.input',side_effect=choose),contextlib.redirect_stdout(output):
                self.assertEqual(wizard.select(values,None,label,interactive=True)['id'],TEAM)
        with patch('builtins.input',return_value='q'), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(KeyboardInterrupt):
                wizard.select(values,None,'Workspace',interactive=True)

    def test_project_report_expands_only_required_context_and_counts_optional_gaps(self):
        obj=wizard.Wizard(wizard.parser(output_lang='en').parse_args([]),self.root)
        output=io.StringIO()
        with contextlib.redirect_stdout(output):
            obj.project_report(dict(missing=['unit_test','ui_login','api_credentials']),1)
        text=output.getvalue()
        self.assertIn(project_setup.onboarding_label('unit_test',wizard.Console('en')),text)
        self.assertIn('Advanced optional details deferred: 2',text)
        self.assertNotIn(project_setup.onboarding_label('ui_login'),text)
        self.assertNotIn(project_setup.onboarding_label('api_credentials'),text)
        self.assertIn('PENDING/BLOCKED',text)


class NativeSetupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build=tempfile.TemporaryDirectory(prefix='multica-setup-native-')
        cls.cli=build_proxy(cls.build.name,NATIVE,'SETUP_FIXTURE_PYTHON','SETUP_FIXTURE_SCRIPT',
                            'SETUP_FIXTURE_ARGV',references=('System.Web.Extensions.dll',))

    @classmethod
    def tearDownClass(cls): cls.build.cleanup()

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='setup 空间-')
        self.addCleanup(self.tmp.cleanup)
        self.folder=Path(self.tmp.name)
        self.root=self.folder/'模板 repo'; self.root.mkdir()
        self.sync=self.root/'scripts/multica-sync'; self.sync.mkdir(parents=True)
        self.cache=self.root/'.cache'; self.cache.mkdir()
        subprocess.run(['git','init','-q',str(self.root)],check=True,capture_output=True,env=os.environ.copy())
        (self.root/'.gitignore').write_text('*.local.json\n*.runtime/\n__pycache__/\nagent-args-backup-*.json\n',encoding='utf-8')
        for path in ('multica-setup.py','scripts/multica-sync/launch.py'):
            shutil.copyfile(ROOT/path,self.root/path)
        for name in ('setup_wizard.py','local_state.py','setup_cleanup.py','setup_console.py','starter_names.py','squad-bootstrap.example.json','project_setup.py','project_binding.py','runtime_preflight.py','agent_args.py','intake_setup.py','setup_versions.py'):
            shutil.copyfile(ROOT/'scripts/multica-sync'/name,self.sync/name)
        (self.sync/'multica_client.py').write_text('class MulticaError(Exception): pass\ndef runtime_skills_request_id(value): raise AssertionError("Inventory unavailable in offline fixture")\nclass MulticaClient:\n    def __init__(self, *args, **kwargs): pass\n    def list_squads(self, workspace): return []\n', encoding='utf-8')
        for language in ('zh_CN','en_US'):
            target=self.root/'templates'/language/'agents'; target.mkdir(parents=True)
            shutil.copyfile(ROOT/'templates'/language/'agents/intake.md',target/'intake.md')
            shutil.copyfile(ROOT/'templates'/language/'MULTICA.md',target.parent/'MULTICA.md')
            shutil.copytree(ROOT/'templates'/language/'squad', target.parent/'squad')
        (self.sync/'bootstrap_squad.py').write_text(BOOTSTRAP,encoding='utf-8')
        self.repo=self.folder/'产品 空格'; self.repo.mkdir()
        self.complete_context(self.repo)
        self.product_context=(self.repo/'MULTICA.md').read_bytes()
        self.other=self.folder/'调用目录'; self.other.mkdir()
        self.state=dict(ids=[PRIVATE,TEAM,RUNTIME,MEMBER,DEV,FIX,LEADER,INTERFACE,ISSUE,LABEL],
                        issue=dict(id=ISSUE,workspace_id=TEAM,title='untrusted',description='',status='todo',
                                   labels=[],assignee_type=None,assignee_id=None))
        self.save()
        (self.folder/'fake.py').write_text(FAKE,encoding='utf-8')
        self.env={k:v for k,v in os.environ.items() if not k.startswith('MULTICA_')}
        self.env.update(SETUP_FIXTURE=str(self.folder),SETUP_FIXTURE_SCRIPT=str(self.folder/'fake.py'),
                        SETUP_FIXTURE_PYTHON=sys.executable,MULTICA_API_TOKEN=TOKEN,MULTICA_API_URL=URL,
                        MULTICA_TEMPLATES_DIR='poison inherited template root')
        class OfflineClient:
            def __init__(self, *args, **kwargs): pass
            def list_squads(self, workspace): return []
        client_patch = patch.object(wizard, 'MulticaClient', OfflineClient)
        client_patch.start()
        self.addCleanup(client_patch.stop)

    def default_prefix(self):
        return f'alice[{socket.gethostname()}]'

    def save(self): (self.folder/'state.json').write_text(json.dumps(self.state),encoding='utf-8')
    def reload(self): self.state=json.loads((self.folder/'state.json').read_text(encoding='utf-8'))

    def complete_context(self, repo, language='zh_CN'):
        subprocess.run(['git', 'init', '-q', str(repo)], check=True, capture_output=True, env=os.environ.copy())
        subprocess.run(['git', '-C', str(repo), 'remote', 'add', 'origin', 'https://github.com/example/product'],
                       capture_output=True, env=os.environ.copy())
        plan=project_setup.plan_completion(repo,language)
        values=dict(layout='backend',service='N/A: library without deployment',
                    ui_test_path='N/A: no browser UI',api_test_path='N/A: no API',unit_test='python -m unittest')
        for key in plan['missing'][:]:
            plan['values'][key]=values.get(key,'N/A: not configured during onboarding')
            plan['missing'].remove(key)
        project_setup.write_completion(plan)

    def run_setup(self,*args,env=None,root_entry=False,cwd=None):
        command=([sys.executable,str(self.root/'multica-setup.py')]
                 if root_entry else [sys.executable,str(self.sync/'setup_wizard.py')])
        result=subprocess.run(command+list(args)+['--output-lang','en'],cwd=cwd or self.other,env=env or self.env,capture_output=True,
                              encoding='utf-8',errors='replace',timeout=90)
        self.assertNotIn(TOKEN,result.stdout+result.stderr)
        return result

    def base(self, name_prefix=None):
        args=['--mode','run','--repo',str(self.repo),'--workspace','private','--runtime',RUNTIME,'--cli-path',str(self.cli)]
        if name_prefix:
            args += ['--name-prefix', name_prefix]
        return args

    def test_project_binding_roundtrip_manual_reuse_and_preview(self):
        identifier = 'cccccccc-cccc-cccc-cccc-cccccccccccc'
        self.state['projects'] = [dict(id=identifier, workspace_id=PRIVATE, title='Manual product', description='keep')]
        self.save()
        args = self.base() + ['--project', 'Manual product', '--repo-url', 'https://github.com/example/product']
        preview = args[:]; preview[1] = 'dry-run'
        before = self.snapshot(self.root)
        result = self.run_setup(*preview)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertEqual(self.snapshot(self.root), before)
        result = self.run_setup(*args)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.reload()
        self.assertEqual(len(self.state['projects']), 1)
        self.assertEqual(self.state['projects'][0]['description'], 'keep')
        self.assertEqual(len(self.state['project_resources']), 2)
        self.assertEqual({x['resource_type'] for x in self.state['project_resources']}, {'github_repo', 'local_directory'})
        self.assertEqual(json.loads((self.cache/'setup.local.json').read_text(encoding='utf-8'))['repo_urls'], ['https://github.com/example/product'])
        self.assertEqual(json.loads((self.cache/'setup.local.json').read_text())['project_id'], identifier)
        result = self.run_setup('--mode', 'run')
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.reload()
        self.assertEqual(len(self.state['project_resources']), 2)

    def test_cached_provider_preference_never_mutates_custom_args_or_config(self):
        args = ['-c', 'custom_setting=true']
        self.state['agents'] = [dict(id=LEADER,name='Leader',runtime_id=RUNTIME,workspace_id=PRIVATE,custom_args=args)]
        self.save()
        self.assertEqual(self.run_setup(*self.base()).returncode, 0)
        path = self.cache / 'setup.local.json'
        cached = json.loads(path.read_text(encoding='utf-8'))
        cached['provider'] = 'codex'
        path.write_text(json.dumps(cached), encoding='utf-8')
        daily = self.folder / 'daily-codex-config.toml'
        daily.write_bytes(b'[skills]\nexample-skill=true\n')
        before = daily.read_bytes()
        self.assertEqual(self.run_setup('--mode', 'run').returncode, 0)
        self.reload()
        self.assertEqual(self.state['agents'][0]['custom_args'], args)
        self.assertEqual(daily.read_bytes(), before)
        self.assertFalse(any('agent' in call and 'update' in call for call in self.calls()))
        self.assertFalse(list(self.root.glob('agent-args-backup-*')))

    def test_legacy_cache_preview_is_readonly_and_run_migrates_both_files(self):
        self.assertEqual(self.run_setup(*self.base()).returncode, 0)
        legacy_selection = self.sync / 'setup.local.json'
        legacy_report = self.sync / 'preflight.local.json'
        (self.cache / 'setup.local.json').replace(legacy_selection)
        (self.cache / 'preflight.local.json').replace(legacy_report)
        (self.cache / 'config.local.json').replace(self.sync / 'config.local.json')
        (self.cache / 'setup-versions.local.json').unlink(missing_ok=True)
        (self.cache/'project-bindings.local.json').unlink()
        (self.cache/'project-bindings.runtime/process.lock').unlink()
        (self.cache/'project-bindings.runtime').rmdir()
        self.cache.rmdir()
        selection_before, report_before = legacy_selection.read_bytes(), legacy_report.read_bytes()
        result = self.run_setup('--mode', 'dry-run')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(self.cache.exists())
        self.assertEqual(legacy_selection.read_bytes(), selection_before)
        self.assertEqual(legacy_report.read_bytes(), report_before)
        result = self.run_setup('--mode', 'run')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(legacy_selection.exists())
        self.assertFalse(legacy_report.exists())
        self.assertEqual((self.cache / 'setup.local.json').read_bytes(), selection_before)
        self.assertTrue((self.cache / 'preflight.local.json').exists())
        self.assertTrue((self.cache / 'setup-versions.local.json').exists())

    def test_host_preflight_receives_expected_members_per_selected_starter(self):
        with patch.object(os, 'environ', self.env), patch.object(wizard, 'stdin_terminal', return_value=False), \
                patch.object(wizard.runtime_preflight, 'collect', wraps=wizard.runtime_preflight.collect) as collect, \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main_en(self.base(), self.root), 0)
        prefix = self.default_prefix()
        self.assertEqual(collect.call_args.args[4], {
            prefix + '-DevSquad': wizard.STARTER_STEMS['software-development'],
            prefix + '-BugfixSquad': wizard.STARTER_STEMS['bug-fix']})

    def calls(self):
        path=self.folder/'calls.jsonl'
        return [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines()] if path.exists() else []

    def snapshot(self, root):
        return {path.relative_to(root).as_posix(): path.read_bytes() if path.is_file() else None
                for path in root.rglob('*') if '__pycache__' not in path.parts}

    def test_cached_english_templates_keep_default_chinese_terminal_output(self):
        self.assertEqual(self.run_setup(*self.base(), '--language', 'en_US').returncode, 0)
        path = self.cache/'setup.local.json'
        before = path.read_bytes()
        result = subprocess.run([sys.executable, '-B', str(self.root/'multica-setup.py'), '--mode', 'run'],
                                cwd=self.other, env=self.env, stdin=subprocess.DEVNULL,
                                capture_output=True, encoding='utf-8', timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertIn('设置计划', result.stdout)
        self.assertNotIn('Setup plan', result.stdout)
        self.assertNotIn('Initialization only', result.stdout)
        self.assertEqual(path.read_bytes(), before)
        cache = json.loads(before)
        self.assertEqual(cache['language'], 'en_US')
        self.assertNotIn('output_lang', cache)

    def test_late_auth_does_not_swap_account_or_replay_preflight(self):
        self.state['failure'] = 'late_auth'; self.save()
        before = self.snapshot(self.root)
        backend = (self.folder/'state.json').read_bytes()
        output, errors = io.StringIO(), io.StringIO()
        with patch.object(os, 'environ', self.env), patch.object(wizard, 'stdin_terminal', return_value=True), \
                patch.object(wizard.getpass, 'getpass', return_value='OTHER_ACCOUNT_FAKE_TOKEN') as replacement, \
                patch('builtins.input') as inputs, contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            self.assertEqual(main_en(self.base(), self.root), 1)
        replacement.assert_not_called()
        inputs.assert_not_called()
        self.assertEqual(self.snapshot(self.root), before)
        self.assertEqual((self.folder/'state.json').read_bytes(), backend)
        self.assertEqual((self.repo/'MULTICA.md').read_bytes(), self.product_context)
        calls = self.calls()
        self.assertEqual(sum('agent' in call and 'list' in call for call in calls), 1)
        self.assertFalse((self.folder/'bootstrap.jsonl').exists())
        text = errors.getvalue()
        self.assertIn('agent discovery', text)
        self.assertIn('run --mode auth', text)
        self.assertNotIn('OTHER_ACCOUNT_FAKE_TOKEN', text)
        self.assertNotIn('<tool_call>', text)

    def recover_auth(self, source):
        path = self.cache/'config.local.json'
        path.write_text(json.dumps(dict(api_token='REJECTED_FAKE_TOKEN',
                                        base_url='https://old.example.invalid', keep={'untouched': 7})), encoding='utf-8')
        env = dict(self.env)
        if source == 'saved':
            env.pop('MULTICA_API_TOKEN')
        else:
            env['MULTICA_API_TOKEN'] = 'REJECTED_ENV_TOKEN'
        (self.repo/'MULTICA.md').unlink()
        before = self.snapshot(self.root)
        output, errors = io.StringIO(), io.StringIO()
        def replacement(marker):
            self.assertEqual(marker, 'Replacement API Token (masked, q to cancel): ')
            self.assertEqual(self.snapshot(self.root), before)
            self.assertFalse((self.repo/'MULTICA.md').exists())
            self.assertFalse((self.folder/'bootstrap.jsonl').exists())
            return TOKEN
        with patch.object(os, 'environ', env), patch.object(wizard, 'stdin_terminal', return_value=True), \
                patch('builtins.input', return_value='') as inputs, \
                patch.object(wizard.getpass, 'getpass', side_effect=replacement) as token, \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            self.assertEqual(main_en(self.base(), self.root), 0, output.getvalue()+errors.getvalue())
        self.assertEqual(inputs.call_count,4)
        token.assert_called_once()
        saved = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(saved, dict(api_token=TOKEN, base_url=URL, keep={'untouched': 7}))
        text = output.getvalue()+errors.getvalue()
        self.assertIn('workspace discovery', text)
        self.assertIn('Authentication rejected', text)
        self.assertNotIn(TOKEN, text)
        self.assertNotIn('REJECTED_FAKE_TOKEN', text)
        self.assertNotIn('<tool_call>', text)
        if source == 'environment':
            self.assertIn('calling terminal', text)
        env.pop('MULTICA_API_TOKEN', None)
        old = path.read_bytes()
        with patch.object(os, 'environ', env), patch.object(wizard, 'stdin_terminal', return_value=True), \
                patch('builtins.input',return_value='') as inputs, patch.object(wizard.getpass, 'getpass') as token, \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main_en(['--mode', 'run'], self.root), 0)
        self.assertEqual(inputs.call_count,4)
        token.assert_not_called()
        self.assertEqual(path.read_bytes(), old)

    def test_saved_auth_replacement_preserves_other_settings_and_validated_url(self):
        self.recover_auth('saved')

    def test_environment_auth_replacement_preserves_caller_and_repeats(self):
        self.recover_auth('environment')

    def test_auth_cancel_and_headless_preserve_all_files(self):
        path = self.cache/'config.local.json'
        path.write_text('{"api_token":"REJECTED_FAKE_TOKEN","keep":7}', encoding='utf-8')
        env = dict(self.env)
        env.pop('MULTICA_API_TOKEN')
        before = self.snapshot(self.root)
        for mode, interactive, replacement, expected in (
                ('run', True, 'q', 130), ('run', False, None, 1),
                ('dry-run', True, None, 1), ('run', True, EOFError, 130)):
            with self.subTest(mode=mode, interactive=interactive, replacement=replacement):
                args = self.base(); args[1] = mode
                with patch.object(os, 'environ', env), patch.object(wizard, 'stdin_terminal', return_value=interactive), \
                        patch('builtins.input'), \
                        patch.object(wizard.getpass, 'getpass', side_effect=[replacement]) as token, \
                        contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(main_en(args, self.root), expected)
                if not interactive or mode == 'dry-run':
                    token.assert_not_called()
                self.assertEqual(self.snapshot(self.root), before)
                self.assertEqual((self.repo/'MULTICA.md').read_bytes(), self.product_context)
                self.assertFalse((self.folder/'bootstrap.jsonl').exists())

    def test_auth_only_masks_token_and_returns_without_target_or_product_setup(self):
        env = dict(self.env); env.pop('MULTICA_API_TOKEN')
        (self.cache/'setup.local.json').write_text('{not a target selection}', encoding='utf-8')
        (self.repo/'MULTICA.md').unlink()
        before = self.snapshot(self.root)
        output = io.StringIO()
        args = ['--mode', 'auth', '--api-url', URL, '--cli-path', str(self.cli)]
        with patch.object(os, 'environ', env), patch.object(wizard, 'stdin_terminal', return_value=True), \
                patch('builtins.input', side_effect=AssertionError('No menus in auth')), \
                patch.object(wizard.getpass, 'getpass', return_value=TOKEN) as token, \
                contextlib.redirect_stdout(output):
            self.assertEqual(main_en(args, self.root), 0)
        token.assert_called_once_with('Multica API Token (masked, q to cancel): ')
        self.assertIn('Return to your coding agent', output.getvalue())
        self.assertNotIn(TOKEN, output.getvalue())
        saved = json.loads((self.cache/'config.local.json').read_text(encoding='utf-8'))
        self.assertEqual(saved, dict(api_token=TOKEN, base_url=URL))
        after = self.snapshot(self.root); del after['.cache/config.local.json']
        self.assertEqual(after, before)
        self.assertFalse((self.repo/'MULTICA.md').exists())
        self.assertFalse((self.folder/'bootstrap.jsonl').exists())
        self.assertEqual(self.calls(), [['--version'], ['workspace', 'list', '--output', 'json']])
        # Headless repeat validates saved authentication without prompts or writes.
        old = (self.cache/'config.local.json').read_bytes()
        result = self.run_setup(*args, env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.cache/'config.local.json').read_bytes(), old)

    def test_auth_replacement_preserves_settings_and_cancel_or_missing_auth_write_nothing(self):
        env = dict(self.env); env.pop('MULTICA_API_TOKEN')
        path = self.cache/'config.local.json'
        args = ['--mode', 'auth', '--api-url', URL, '--cli-path', str(self.cli)]
        path.write_text(json.dumps(dict(api_token='REJECTED_FAKE_TOKEN', base_url=URL, keep=7)))
        before = self.snapshot(self.root)
        for interactive, replacement, expected in ((False, None, 1), (True, 'q', 130), (True, TOKEN, 0)):
            with self.subTest(interactive=interactive, replacement=replacement), \
                    patch.object(os, 'environ', env), patch.object(wizard, 'stdin_terminal', return_value=interactive), \
                    patch('builtins.input', side_effect=AssertionError('No menus in auth')), \
                    patch.object(wizard.getpass, 'getpass', side_effect=[replacement]), \
                    contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main_en(args, self.root), expected)
            if expected:
                self.assertEqual(self.snapshot(self.root), before)
        self.assertEqual(json.loads(path.read_text()), dict(api_token=TOKEN, base_url=URL, keep=7))
        path.unlink()
        before = self.snapshot(self.root)
        result = self.run_setup(*args, env=env)
        self.assertEqual(result.returncode, 1)
        self.assertIn('--mode auth', result.stderr)
        self.assertEqual(self.snapshot(self.root), before)

    def test_discover_returns_safe_candidates_without_prompts_caches_or_writes(self):
        self.state.update(workspace_name=TOKEN+'\x1b unsafe', runtime_name='Codex local', provider='codex')
        self.save()
        (self.cache/'setup.local.json').write_text('{invalid unrelated cache}')
        before = self.snapshot(self.root)
        args = ['--mode', 'discover', '--cli-path', str(self.cli)]
        for extra in ([], ['--workspace', 'private']):
            output = io.StringIO()
            with patch.object(os, 'environ', self.env), patch.object(wizard, 'stdin_terminal', return_value=True), \
                    patch('builtins.input', side_effect=AssertionError('No menus in discovery')), \
                    patch.object(wizard.getpass, 'getpass', side_effect=AssertionError('No Token prompt in discovery')), \
                    contextlib.redirect_stdout(output):
                self.assertEqual(main_en(args+extra, self.root), 0)
            data = json.loads(output.getvalue())
            self.assertEqual(data['workspaces'][0]['name'], '[redacted] unsafe')
            self.assertNotIn(TOKEN, output.getvalue())
            if extra:
                self.assertEqual(data['workspace_id'], PRIVATE)
                self.assertEqual(data['runtimes'], [dict(id=RUNTIME, name='Codex local', provider='codex')])
            else:
                self.assertNotIn('runtimes', data)
            self.assertEqual(self.snapshot(self.root), before)
        result = self.run_setup(*args, '--workspace', 'stale')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.snapshot(self.root), before)
        self.assertTrue(all(not any(word in call for word in ('create', 'update', 'start', 'assign')) for call in self.calls()))

    def test_noninteractive_run_never_prompts_even_with_tty(self):
        args = self.base()+['--non-interactive']
        (self.repo/'MULTICA.md').unlink()
        with patch.object(os, 'environ', self.env), patch.object(wizard, 'stdin_terminal', return_value=True), \
                patch('builtins.input', side_effect=AssertionError('No menus')), \
                patch.object(wizard.getpass, 'getpass', side_effect=AssertionError('No Token prompt')), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main_en(args, self.root), 0)
        self.assertIn('PENDING', (self.repo/'MULTICA.md').read_text(encoding='utf-8'))
        # An omitted ambiguous selection must fail before any setup writes.
        (self.cache/'setup.local.json').unlink()
        index = args.index('--workspace'); del args[index:index+2]
        before = self.snapshot(self.root)
        with patch.object(os, 'environ', self.env), patch.object(wizard, 'stdin_terminal', return_value=True), \
                patch('builtins.input', side_effect=AssertionError('No menus')), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main_en(args, self.root), 1)
        self.assertEqual(self.snapshot(self.root), before)

    def test_root_help_is_complete_and_read_only_with_hostile_env_and_corrupt_settings(self):
        for path in (self.cache/'config.local.json',self.cache/'setup.local.json',self.cache/'bridge.local.json'):
            path.write_text('{corrupt '+TOKEN,encoding='utf-8')
        (self.repo/'package.json').write_text('{corrupt '+TOKEN,encoding='utf-8')
        env=dict(self.env,MULTICA_API_URL='invalid-'+TOKEN,MULTICA_CLI_PATH=str(self.cli),
                 MULTICA_WORKSPACE_ID=TOKEN,MULTICA_TEMPLATE_LANG=TOKEN)
        env.pop('PYTHONDONTWRITEBYTECODE',None)
        env.pop('PYTHONPYCACHEPREFIX',None)
        before=self.snapshot(self.folder)
        result=self.run_setup('--help',env=env,root_entry=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stderr,'')
        help_text=' '.join(result.stdout.split())
        for option in ('--mode','--repo','--workspace','--runtime','--name-prefix','--cli-path',
                       '--python-path','--api-url','--starter','--provider','--language',
                       '--start-daemon','--help'):
            self.assertIn(option,help_text)
        for phrase in ('default dry-run', 'cached repos', 'repeatable', 'Exact name, slug or full UUID',
                       'sole record', 'cache -> software-development', 'cache -> zh_CN', 'codex / antigravity / claude / grok / omp',
                       'default false',
                       'sets and reads back', 'preserves nonempty unmanaged arguments', 'never sweeps unrelated',
                       'switches existing target agents', 'current sys.executable', 'never the old cached interpreter',
                       'MULTICA_CLI_PATH -> PATH', 'Windows Desktop', 'https://api.multica.ai',
                       '--repo ../user-web --repo ../user-api',
                       '--provider antigravity',
                       'CI/deployment service identifier', 'user-service', 'N/A: this project has no deployment',
                       'bare N/A is invalid', 'Unknowns may defer', 'never actual credential values',
                       'help reads no local config', '--output-lang'):
            self.assertIn(phrase.lower(),help_text.lower())
        for key in project_setup.CONTEXT_FIELDS:
            self.assertIn(key+' —',result.stdout)
        self.assertNotIn('--interactive',help_text)
        self.assertNotIn('--default-api-url',help_text)
        self.assertEqual(self.calls(),[])
        self.assertEqual(self.snapshot(self.folder),before)

    def test_full_root_python_flow_repeats_across_cwd_and_preserves_product_content(self):
        self.state['provider']='codex'; self.save()
        result=self.run_setup('--mode','run','--repo',str(self.repo),'--workspace','private','--runtime',RUNTIME,
                              '--cli-path',str(self.cli),'--python-path',sys.executable,
                              '--provider','codex',root_entry=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        before=(self.repo/'MULTICA.md').read_bytes()
        result=self.run_setup('--mode','run',cwd=self.folder)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual((self.repo/'MULTICA.md').read_bytes(),before)
        cache=json.loads((self.cache/'setup.local.json').read_text(encoding='utf-8'))
        self.assertEqual(cache['workspace_id'],PRIVATE)
        self.assertEqual(cache['runtime_id'],RUNTIME)
        self.assertEqual(cache['python_path'],str(Path(sys.executable).resolve()))
        self.assertEqual(cache['name_prefix'],self.default_prefix())
        boots=[json.loads(x) for x in (self.folder/'bootstrap.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertEqual(len(boots),4)
        for call in boots:
            self.assertEqual(call['python'],str(Path(sys.executable).resolve()))
            self.assertEqual(call['workspace'],PRIVATE)
            self.assertEqual(call['argv'][call['argv'].index('--runtime')+1],RUNTIME)
            self.assertEqual(call['argv'][call['argv'].index('--name-prefix')+1],self.default_prefix())
        self.assertFalse(any(('daemon' in x and 'start' in x) or 'assign' in x for x in self.calls()))
        self.assertNotIn(TOKEN,json.dumps(self.calls()))
        self.assertIn('Context: declared',result.stdout)
        self.assertNotIn('fill the listed',result.stdout)
        # Custom --name-prefix overrides and persists in cache.
        result=self.run_setup('--mode','run','--name-prefix','bob[laptop]',root_entry=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        cache=json.loads((self.cache/'setup.local.json').read_text(encoding='utf-8'))
        self.assertEqual(cache['name_prefix'],'bob[laptop]')
        boots=[json.loads(x) for x in (self.folder/'bootstrap.jsonl').read_text(encoding='utf-8').splitlines()]
        for call in boots[-2:]:
            self.assertEqual(call['argv'][call['argv'].index('--name-prefix')+1],'bob[laptop]')

    def test_root_python_enums_preserve_workspace_runtime_and_paths(self):
        self.state.update(provider='codex',workspace_name='PrivateCase',runtime_name='RuntimeCase'); self.save()
        case_repo=self.folder/'ProductCase 空格'; case_repo.mkdir()
        self.complete_context(case_repo,'en_US')
        common=['--repo',str(case_repo),'--workspace','PrivateCase','--runtime','RuntimeCase',
                '--cli-path',str(self.cli),'--python-path',sys.executable]
        for mode,starter,provider,language,expected_starter,expected_language in (
                ('run','software-development','codex','en_US','software-development','en_US'),
                ('dry-run','software-development-reviewed','codex','zh_CN','software-development-reviewed','zh_CN')):
            with self.subTest(language=language):
                result=self.run_setup(*common,'--mode',mode,'--starter',starter,'--provider',provider,'--language',language,root_entry=True)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                boots=[json.loads(x) for x in (self.folder/'bootstrap.jsonl').read_text(encoding='utf-8').splitlines()]
                self.assertEqual([call['argv'][call['argv'].index('--starter')+1] for call in boots[-2:]],
                                 [expected_starter,'bug-fix'])
                for call in boots[-2:]:
                    self.assertEqual(call['language'],expected_language)
                    self.assertEqual(call['argv'][call['argv'].index('--runtime')+1],RUNTIME)
                    self.assertEqual('--dry-run' in call['argv'],mode!='run')
                self.assertEqual('Installation complete' in result.stdout,mode=='run')
        cache=json.loads((self.cache/'setup.local.json').read_text(encoding='utf-8'))
        self.assertEqual(cache['starter'],'software-development')
        self.assertEqual(cache['provider'],'codex')
        self.assertEqual(cache['language'],'en_US')
        self.assertEqual(cache['repos'],[str(case_repo.resolve())])
        self.assertEqual(cache['cli_path'],str(self.cli.resolve()))
        self.assertIn('Local static initialization only',(case_repo/'MULTICA.md').read_text(encoding='utf-8'))

    def test_provider_antigravity_filters_verifies_and_switches_cached_codex_runtime(self):
        ag_runtime = '33333333-3333-3333-3333-333333333334'
        self.state.update(
            provider='codex', runtime_name='Local Codex',
            extra_runtimes=[dict(id=ag_runtime, name='Local Antigravity', provider='antigravity',
                                 daemon_id=ag_runtime, device_info=socket.gethostname() + ' agy',
                                 metadata=dict(launched_by='desktop'))],
        )
        self.save()
        # Start with Codex cached
        result = self.run_setup('--mode', 'run', '--non-interactive', '--repo', str(self.repo),
                                '--workspace', 'private', '--provider', 'codex', '--cli-path', str(self.cli),
                                '--python-path', sys.executable, root_entry=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        cache = json.loads((self.cache / 'setup.local.json').read_text(encoding='utf-8'))
        self.assertEqual(cache['runtime_id'], RUNTIME)
        self.assertEqual(cache['provider'], 'codex')
        # Switch to Antigravity by --provider antigravity without repeating --runtime
        result = self.run_setup('--mode', 'run', '--non-interactive', '--provider', 'antigravity',
                                '--cli-path', str(self.cli), '--python-path', sys.executable, root_entry=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        cache = json.loads((self.cache / 'setup.local.json').read_text(encoding='utf-8'))
        self.assertEqual(cache['runtime_id'], ag_runtime)
        self.assertEqual(cache['provider'], 'antigravity')
        boots = [json.loads(x) for x in (self.folder / 'bootstrap.jsonl').read_text(encoding='utf-8').splitlines()]
        for call in boots[-2:]:
            self.assertEqual(call['argv'][call['argv'].index('--runtime') + 1], ag_runtime)
        # Mismatched --provider + --runtime stops before writes
        result = self.run_setup('--mode', 'run', '--non-interactive', '--provider', 'antigravity',
                                '--runtime', RUNTIME, '--cli-path', str(self.cli),
                                '--python-path', sys.executable, root_entry=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn('does not match --provider', result.stderr)
        # Missing matching provider stops cleanly
        self.state['extra_runtimes'] = []
        self.save()
        result = self.run_setup('--mode', 'run', '--non-interactive', '--provider', 'antigravity',
                                '--cli-path', str(self.cli), '--python-path', sys.executable, root_entry=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn('No runtime matches the requested --provider', result.stderr)

    def test_providers_claude_grok_omp_are_accepted_and_cached(self):
        for provider_name in ('claude', 'grok', 'omp'):
            with self.subTest(provider=provider_name):
                self.reload()
                self.state.update(
                    provider=provider_name, runtime_name='Local ' + provider_name,
                    agents=[dict(id=LEADER, name='Leader', runtime_id=RUNTIME, workspace_id=PRIVATE, custom_args=[])],
                )
                self.save()
                result = self.run_setup('--mode', 'run', '--non-interactive', '--repo', str(self.repo),
                                        '--workspace', 'private', '--provider', provider_name,
                                        '--cli-path', str(self.cli), '--python-path', sys.executable, root_entry=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                cache = json.loads((self.cache / 'setup.local.json').read_text(encoding='utf-8'))
                self.assertEqual(cache['provider'], provider_name)
                self.assertEqual(cache['runtime_id'], RUNTIME)

    def test_legacy_agent_cache_migrates_to_provider_and_rejects_ambiguous_keys(self):
        self.state.update(provider='codex', runtime_name='Local Codex')
        self.save()
        legacy = dict(
            version=1, workspace_id=PRIVATE, team_workspace_id=None, runtime_id=RUNTIME,
            repos=[str(self.repo.resolve())], starter='software-development', bridge=False,
            agent='codex', language='zh_CN', cli_path=str(self.cli.resolve()),
            python_path=str(Path(sys.executable).resolve()),
        )
        cache_path = self.cache / 'setup.local.json'
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(legacy), encoding='utf-8')
        # Read-only dry-run accepts legacy agent key without mutating cache
        before = cache_path.read_bytes()
        result = self.run_setup('--mode', 'dry-run', '--non-interactive', root_entry=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(cache_path.read_bytes(), before)
        # Run normalizes cache key to provider
        result = self.run_setup('--mode', 'run', '--non-interactive', root_entry=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        updated = json.loads(cache_path.read_text(encoding='utf-8'))
        self.assertEqual(updated['provider'], 'codex')
        self.assertNotIn('agent', updated)
        self.assertNotIn('bridge', updated)
        self.assertNotIn('team_workspace_id', updated)
        self.assertEqual(updated['name_prefix'], self.default_prefix())
        # Having both agent and provider is rejected without resetting cache
        updated['agent'] = 'codex'
        cache_path.write_text(json.dumps(updated), encoding='utf-8')
        result = self.run_setup('--mode', 'dry-run', '--non-interactive', root_entry=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn('Invalid setup cache schema', result.stderr)

    def test_terminal_run_prompts_without_interactive_flag(self):
        env={key:value for key,value in self.env.items() if key!='MULTICA_API_TOKEN'}
        output,errors=io.StringIO(),io.StringIO()
        answers=iter(['',str(self.repo),'1'])
        def respond(marker):
            if marker.startswith('Product repository path'):
                self.assertIn('Choose an existing product repo directory',output.getvalue())
                self.assertIn('../user-service',output.getvalue())
                self.assertIn('no default',output.getvalue())
                self.assertNotIn('Product repository path',output.getvalue())
            return next(answers)
        with patch.object(os,'environ',env), patch.object(wizard,'stdin_terminal',return_value=True), \
                patch('builtins.input',side_effect=respond) as inputs, \
                patch.object(wizard.getpass,'getpass',return_value=TOKEN) as token, \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            result=main_en(['--mode','run','--cli-path',str(self.cli)],self.root)
        self.assertEqual(result,0,output.getvalue()+errors.getvalue())
        self.assertEqual(inputs.call_count,3)
        token.assert_called_once()
        self.assertNotIn(TOKEN,output.getvalue()+errors.getvalue())
        cache=json.loads((self.cache/'setup.local.json').read_text(encoding='utf-8'))
        self.assertEqual(cache['workspace_id'],PRIVATE)
        self.assertEqual(cache['repos'],[str(self.repo.resolve())])
        self.assertTrue((self.repo/'MULTICA.md').is_file())

    def test_cold_terminal_completes_detected_context_then_repeat_never_prompts(self):
        target=self.repo/'MULTICA.md'; target.unlink()
        (self.repo/'package.json').write_text(json.dumps(dict(
            packageManager='npm@10',workspaces=['packages/*'],scripts=dict(test='node --test'))),encoding='utf-8')
        for path in ('tests/e2e','tests/api'): (self.repo/path).mkdir(parents=True)
        output,errors=io.StringIO(),io.StringIO()
        with patch.object(os,'environ',self.env), patch.object(wizard,'stdin_terminal',return_value=True), \
                patch('builtins.input',side_effect=['']) as inputs, \
                contextlib.redirect_stdout(output),contextlib.redirect_stderr(errors):
            self.assertEqual(main_en(self.base(),self.root),0,output.getvalue()+errors.getvalue())
        inputs.assert_not_called()
        before=target.read_bytes()
        report=project_setup.inspect_context(self.repo,before.decode('utf-8'))
        self.assertEqual(report['status'],'STATIC_OK',report)
        self.assertNotIn(b'N/A: not configured during onboarding',before)
        self.assertTrue(report['optional_pending'])
        with patch.object(os,'environ',self.env), patch.object(wizard,'stdin_terminal',return_value=True), \
                patch('builtins.input',side_effect=AssertionError('repeat must not prompt')) as inputs, \
                contextlib.redirect_stdout(output),contextlib.redirect_stderr(errors):
            self.assertEqual(main_en(['--mode','run'],self.root),0,output.getvalue()+errors.getvalue())
        inputs.assert_not_called()
        self.assertEqual(target.read_bytes(),before)
        self.assertIn('execution_ready=false',output.getvalue())
        self.assertNotIn('fill the listed',output.getvalue())

    def test_cold_headless_and_root_redirected_context_initialize_pending_draft(self):
        (self.repo/'MULTICA.md').unlink()
        with patch.object(os,'environ',self.env), patch.object(wizard,'stdin_terminal',return_value=False), \
                patch('builtins.input') as inputs, contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main_en(self.base(),self.root),0)
        inputs.assert_not_called()
        before=(self.repo/'MULTICA.md').read_bytes()
        result=subprocess.run([sys.executable,str(self.root/'multica-setup.py'),
                               '--mode','run','--repo',str(self.repo),'--workspace','private','--runtime',RUNTIME,
                               '--cli-path',str(self.cli)],cwd=self.other,env=self.env,stdin=subprocess.DEVNULL,
                              capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('PENDING/BLOCKED',result.stdout)
        self.assertEqual((self.repo/'MULTICA.md').read_bytes(),before)
        report=project_setup.inspect_context(self.repo,before.decode())
        self.assertEqual(report['status'],'BLOCKED')
        self.assertTrue(any(item.startswith('unit_test:') for item in report['issues']))
        self.assertNotIn(b'N/A:',before)
        output,errors=io.StringIO(),io.StringIO()
        with patch.object(os,'environ',self.env), patch.object(wizard,'stdin_terminal',return_value=True), \
                patch('builtins.input',side_effect=['2','2','2','1','python -m unittest']) as inputs, \
                contextlib.redirect_stdout(output),contextlib.redirect_stderr(errors):
            self.assertEqual(main_en(['--mode','run'],self.root),0,
                             output.getvalue()+errors.getvalue())
        self.assertEqual(inputs.call_count,5)
        self.assertEqual(project_setup.inspect_context(self.repo,(self.repo/'MULTICA.md').read_text(encoding='utf-8'))['status'],
                         'STATIC_OK')
        self.assertIn('execution_ready=false',output.getvalue())

    def test_multi_repo_cancel_keeps_every_context_and_config_unchanged(self):
        target=self.repo/'MULTICA.md'
        original=b'\xef\xbb\xbf# Existing notes\r\nOwner text stays.\r\n'
        target.write_bytes(original)
        second=self.folder/'second product'; second.mkdir()
        before=self.snapshot(self.root)
        answers=['']
        for cancelled in (EOFError,KeyboardInterrupt):
            with self.subTest(cancelled=cancelled), patch.object(os,'environ',self.env), \
                    patch.object(wizard,'stdin_terminal',return_value=True), \
                    patch('builtins.input',side_effect=answers+[cancelled]), \
                    contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main_en(self.base()+['--repo',str(second)],self.root),130)
            self.assertEqual(target.read_bytes(),original)
            self.assertFalse((second/'MULTICA.md').exists())
            self.assertEqual(self.snapshot(self.root),before)
            self.assertFalse(self.calls())

    def test_cold_preview_reports_gaps_without_questions_or_writes(self):
        (self.repo/'MULTICA.md').unlink()
        before=self.snapshot(self.root)
        args=self.base(); args[1]='dry-run'
        output=io.StringIO()
        with patch.object(os,'environ',self.env), patch.object(wizard,'stdin_terminal',return_value=True), \
                patch('builtins.input') as inputs,contextlib.redirect_stdout(output),contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main_en(args,self.root),2)
        inputs.assert_not_called()
        self.assertIn('Unit-test command',output.getvalue())
        self.assertIn('Pending before execution',output.getvalue())
        self.assertFalse((self.repo/'MULTICA.md').exists())
        self.assertEqual(self.snapshot(self.root),before)
        self.assertFalse((self.folder/'bootstrap.jsonl').exists())
        self.assertFalse(self.calls())

    def test_preview_with_only_optional_context_gaps_remains_nonblocking(self):
        target=self.repo/'MULTICA.md'
        text=target.read_text(encoding='utf-8')
        target.write_text(text.replace('build: N/A: not configured during onboarding','build: PENDING'),encoding='utf-8')
        plan=project_setup.plan_completion(self.repo)
        self.assertIn('build',plan['missing'])
        self.assertFalse(set(plan['missing']) & set(project_setup.REQUIRED_CONTEXT))
        before=self.snapshot(self.root)
        args=self.base(); args[1]='dry-run'
        output=io.StringIO()
        with patch.object(os,'environ',self.env), patch.object(wizard,'stdin_terminal',return_value=True), \
                patch('builtins.input') as inputs, contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main_en(args,self.root),0)
        inputs.assert_not_called()
        self.assertIn('Advanced optional details deferred: 1',output.getvalue())
        self.assertNotIn(project_setup.onboarding_label('build'),output.getvalue())
        self.assertEqual(self.snapshot(self.root),before)
        boots=[json.loads(line) for line in (self.folder/'bootstrap.jsonl').read_text().splitlines()]
        self.assertTrue(all('--dry-run' in call['argv'] for call in boots))

    def test_preview_never_prompts_even_in_terminal(self):
        env={key:value for key,value in self.env.items() if key!='MULTICA_API_TOKEN'}
        before=self.snapshot(self.root)
        with patch.object(os,'environ',env), patch.object(wizard,'stdin_terminal',return_value=True), \
                patch('builtins.input') as inputs, patch.object(wizard.getpass,'getpass') as token, \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main_en(['--cli-path',str(self.cli)],self.root),2)
        inputs.assert_not_called()
        token.assert_not_called()
        self.assertEqual(self.snapshot(self.root),before)

    def test_nonterminal_run_does_not_prompt(self):
        env={key:value for key,value in self.env.items() if key!='MULTICA_API_TOKEN'}
        before=self.snapshot(self.root)
        with patch.object(os,'environ',env), patch.object(wizard,'stdin_terminal',return_value=False), \
                patch('builtins.input') as inputs, patch.object(wizard.getpass,'getpass') as token, \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main_en(['--mode','run','--cli-path',str(self.cli)],self.root),1)
            inputs.assert_not_called()
            token.assert_not_called()
        self.assertEqual(self.snapshot(self.root),before)

    def test_root_redirected_input_never_prompts(self):
        env={key:value for key,value in self.env.items() if key!='MULTICA_API_TOKEN'}
        before=self.snapshot(self.root)
        result=subprocess.run([sys.executable,str(self.root/'multica-setup.py'),
                               '--mode','run','--cli-path',str(self.cli),'--output-lang','en'],cwd=self.other,env=env,
                              stdin=subprocess.DEVNULL,capture_output=True,text=True,
                              encoding='utf-8',errors='replace',timeout=20)
        self.assertEqual(result.returncode,1,result.stdout+result.stderr)
        self.assertIn('Missing',result.stdout)
        self.assertNotIn('Product repository path /',result.stdout)
        self.assertNotIn('Token (masked /',result.stdout+result.stderr)
        self.assertFalse(self.calls())
        self.assertEqual(self.snapshot(self.root),before)

    def test_removed_interactive_switch_is_rejected_before_setup(self):
        before=self.snapshot(self.root)
        result=self.run_setup('--mode','run','--interactive',root_entry=True)
        self.assertNotEqual(result.returncode,0)
        self.assertFalse(self.calls())
        self.assertEqual(self.snapshot(self.root),before)

    def test_default_installs_both_prefixed_starters_and_shows_daily_usage(self):
        result=self.run_setup(*self.base(),root_entry=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('Installation complete',result.stdout)
        prefix = self.default_prefix()
        for name in (prefix + '-Intake', prefix + '-DevSquad', prefix + '-BugfixSquad'):
            self.assertIn(name,result.stdout)
        for command in ('--mode dry-run','--mode run','--mode start --start-daemon'):
            self.assertIn('python multica-setup.py '+command,result.stdout)
        self.assertFalse((self.cache/'bridge.local.json').exists())
        self.reload(); self.assertEqual(len(self.state['squads']),2)
        intake_bot = next(x for x in self.state['agents'] if x['name'] == prefix + '-Intake')
        self.assertEqual(intake_bot['permission_mode'], 'public_to')
        boots=[json.loads(line) for line in (self.folder/'bootstrap.jsonl').read_text().splitlines()]
        self.assertEqual([call['argv'][call['argv'].index('--starter')+1] for call in boots],
                         ['software-development','bug-fix'])
        calls_before = len(self.calls())
        result=self.run_setup('--mode','run')
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.reload(); self.assertEqual(len(self.state['squads']),2)
        self.assertEqual(len((self.folder/'bootstrap.jsonl').read_text().splitlines()),4)
        self.assertFalse(any(x[2:4] in (['agent','create'],['agent','update']) for x in self.calls()[calls_before:]))
        self.assertFalse(any(('daemon' in call and 'start' in call) or 'assign' in call for call in self.calls()))

    def test_stale_cached_python_uses_current_interpreter_without_prompting(self):
        self.assertEqual(self.run_setup(*self.base()).returncode,0)
        path=self.cache/'setup.local.json'
        cache=json.loads(path.read_text(encoding='utf-8'))
        cache['python_path']=str(self.folder/'old-machine-python')
        path.write_text(json.dumps(cache),encoding='utf-8')
        result=self.run_setup('--mode','run',root_entry=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        saved=json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(saved['python_path'],str(Path(sys.executable).resolve()))

    def test_missing_url_recovery_never_echoes_known_token_in_a_selector(self):
        env={k:v for k,v in self.env.items() if k!='MULTICA_API_URL'}
        for saved in (False,True):
            with self.subTest(saved=saved):
                if saved:
                    env.pop('MULTICA_API_TOKEN',None)
                    (self.cache/'config.local.json').write_text(json.dumps(dict(api_token=TOKEN)),encoding='utf-8')
                before=self.snapshot(self.root)
                result=self.run_setup('--cli-path',str(self.cli),'--workspace',TOKEN,env=env)
                self.assertEqual(result.returncode,2,result.stdout+result.stderr)
                command=next(line for line in result.stdout.splitlines()
                             if line.startswith('python multica-setup.py '))
                self.assertNotIn('--workspace',command)
                self.assertEqual(self.snapshot(self.root),before)
                self.assertEqual(self.calls(),[])

    def test_missing_preview_does_not_prompt_network_or_write(self):
        env={k:v for k,v in self.env.items() if k not in ('MULTICA_API_TOKEN','MULTICA_API_URL')}
        env.pop('PYTHONDONTWRITEBYTECODE', None)
        env.pop('PYTHONPYCACHEPREFIX', None)
        for root_entry in (False, True):
            with self.subTest(root_entry=root_entry):
                before=self.snapshot(self.folder)
                args=('--cli-path',str(self.cli))
                result=self.run_setup(*args,env=env,root_entry=root_entry)
                self.assertEqual(result.returncode,2,result.stderr)
                self.assertIn('Missing',result.stdout)
                self.assertEqual('API URL (' in result.stdout,not root_entry)
                self.assertEqual(self.calls(),[])
                self.assertEqual(self.snapshot(self.folder),before)

    def test_duplicate_target_agents_stop_run_and_preview_before_any_setup_write(self):
        for mode in ('run','dry-run'):
            with self.subTest(mode=mode):
                self.state['agents']=[dict(id=value,name=self.default_prefix()+'-Leader',workspace_id=PRIVATE) for value in (LEADER,INTERFACE)]
                self.save()
                state_before=(self.folder/'state.json').read_bytes()
                before=self.snapshot(self.root)
                args=self.base(); args[1]=mode
                result=self.run_setup(*args)
                self.assertEqual(result.returncode,1,result.stdout+result.stderr)
                self.assertIn('Duplicate target agent names',result.stderr)
                self.assertFalse((self.folder/'bootstrap.jsonl').exists())
                self.assertEqual(self.snapshot(self.root),before)
                self.assertEqual((self.folder/'state.json').read_bytes(),state_before)
                self.assertEqual((self.repo/'MULTICA.md').read_bytes(),self.product_context)

    def test_duplicate_configured_agent_aliases_stop_before_any_setup_write(self):
        config_path=self.sync/'squad-bootstrap.example.json'
        config=json.loads(config_path.read_text(encoding='utf-8'))
        for spec in config['agents']:
            if spec['stem'] in ('leader','frontend-developer'): spec['name']='SharedAlias'
        config_path.write_text(json.dumps(config),encoding='utf-8')
        self.assertFalse(self.state.get('agents'))
        for mode in ('run','dry-run'):
            with self.subTest(mode=mode):
                state_before=(self.folder/'state.json').read_bytes()
                before=self.snapshot(self.root)
                args=self.base(); args[1]=mode
                result=self.run_setup(*args)
                self.assertEqual(result.returncode,1,result.stdout+result.stderr)
                self.assertIn('Duplicate configured Agent names',result.stderr)
                self.assertFalse((self.folder/'bootstrap.jsonl').exists())
                self.assertEqual(self.snapshot(self.root),before)
                self.assertEqual((self.folder/'state.json').read_bytes(),state_before)
                self.assertEqual((self.repo/'MULTICA.md').read_bytes(),self.product_context)

    def test_duplicate_target_squads_stop_run_and_preview_before_any_setup_write(self):
        for mode in ('run','dry-run'):
            with self.subTest(mode=mode):
                name=self.default_prefix()+'-BugfixSquad'
                self.state['squads']=[dict(id=value,name=name,workspace_id=PRIVATE,leader_id=LEADER)
                                      for value in (DEV,FIX)]
                self.save()
                state_before=(self.folder/'state.json').read_bytes()
                before=self.snapshot(self.root)
                args=self.base(); args[1]=mode
                result=self.run_setup(*args)
                self.assertEqual(result.returncode,1,result.stdout+result.stderr)
                self.assertIn('Duplicate target squad names',result.stderr)
                self.assertFalse((self.folder/'bootstrap.jsonl').exists())
                self.assertEqual(self.snapshot(self.root),before)
                self.assertEqual((self.folder/'state.json').read_bytes(),state_before)
                self.assertEqual((self.repo/'MULTICA.md').read_bytes(),self.product_context)

    def test_missing_preview_selectors_are_prerequisites_but_invalid_selectors_are_errors(self):
        for field in ('workspace','runtime'):
            for invalid in (False,True):
                with self.subTest(field=field,invalid=invalid):
                    self.state.pop('failure',None)
                    if field=='runtime': self.state['failure']='runtime_duplicate'
                    self.save()
                    args=self.base(); args[1]='dry-run'
                    index=args.index('--'+field)
                    if invalid:
                        args[index+1]='runtime' if field=='runtime' else 'stale-selector'
                    else:
                        del args[index:index+2]
                    before=self.snapshot(self.root)
                    result=self.run_setup(*args)
                    self.assertEqual(result.returncode,1 if invalid else 2,result.stdout+result.stderr)
                    if not invalid:
                        command=next(line for line in result.stdout.splitlines()
                                     if line.startswith('python multica-setup.py '))
                        self.assertIn('--mode run',command)
                        self.assertNotIn('[--',command)
                    self.assertFalse((self.folder/'bootstrap.jsonl').exists())
                    self.assertEqual(self.snapshot(self.root),before)
                    self.assertEqual((self.repo/'MULTICA.md').read_bytes(),self.product_context)

    def test_stale_ambiguous_and_hostile_failure_stop_before_setup(self):
        for failure in ('duplicate','hostile'):
            self.state['failure']=failure; self.save()
            result=self.run_setup(*self.base())
            self.assertEqual(result.returncode,1,result.stderr)
            self.assertFalse((self.folder/'bootstrap.jsonl').exists())
            self.assertEqual((self.repo/'MULTICA.md').read_bytes(),self.product_context)
        self.state.pop('failure'); self.save()
        self.assertEqual(self.run_setup(*self.base()).returncode,0)
        cache=json.loads((self.cache/'setup.local.json').read_text())
        cache['workspace_id']=LABEL
        (self.cache/'setup.local.json').write_text(json.dumps(cache))
        self.assertEqual(self.run_setup('--mode','run').returncode,1)

    def test_child_failure_retains_validated_choices_and_retry_never_prompts(self):
        # Complete context retries without reselecting repo/workspace/runtime.
        self.state['failure']='bootstrap'; self.save()
        result=self.run_setup(*self.base())
        self.assertEqual(result.returncode,1)
        self.assertTrue((self.cache/'config.local.json').exists())
        cache_path=self.cache/'setup.local.json'
        self.assertTrue(cache_path.exists())
        cache=json.loads(cache_path.read_bytes())
        self.assertEqual(cache['repos'],[str(self.repo.resolve())])
        self.assertEqual(cache['workspace_id'],PRIVATE)
        self.assertEqual(cache['runtime_id'],RUNTIME)
        before=cache_path.read_bytes(),(self.repo/'MULTICA.md').read_bytes()
        self.assertIn('missing connection settings saved',result.stderr)
        self.assertIn('Starter bootstrap',result.stderr)
        self.assertNotIn('execution_ready=false',result.stdout)
        self.assertNotIn('Installation complete',result.stdout)
        self.assertNotIn('Next steps',result.stdout)
        self.reload(); self.state.pop('failure'); self.save()
        output,errors=io.StringIO(),io.StringIO()
        with patch.object(os,'environ',self.env), patch.object(wizard,'stdin_terminal',return_value=True), \
                patch('builtins.input',side_effect=AssertionError('retry must not prompt')) as inputs, \
                contextlib.redirect_stdout(output),contextlib.redirect_stderr(errors):
            self.assertEqual(main_en(['--mode','run'],self.root),0,output.getvalue()+errors.getvalue())
        inputs.assert_not_called()
        self.assertEqual((cache_path.read_bytes(),(self.repo/'MULTICA.md').read_bytes()),before)
        boots=[json.loads(x) for x in (self.folder/'bootstrap.jsonl').read_text().splitlines()]
        self.assertEqual(len(boots),3)
        self.assertTrue(all(x['workspace']==PRIVATE for x in boots))

    def test_failed_setup_cache_revalidates_runtime_without_retargeting(self):
        self.state['failure']='bootstrap'; self.save()
        self.assertEqual(self.run_setup(*self.base()).returncode,1)
        cache_path=self.cache/'setup.local.json'
        self.assertTrue(cache_path.exists())
        before=cache_path.read_bytes()
        self.state.pop('failure'); self.state['ids'][2]=LABEL; self.save()
        self.assertEqual(self.run_setup('--mode','run').returncode,1)
        self.assertEqual(cache_path.read_bytes(),before)
        self.assertEqual(len((self.folder/'bootstrap.jsonl').read_text().splitlines()),1)

    def test_start_daemon_only_verifies_process_and_reuses_running_service(self):
        self.assertEqual(self.run_setup(*self.base()).returncode,0)
        count=len((self.folder/'bootstrap.jsonl').read_text().splitlines())
        for _ in range(2):
            result=self.run_setup('--mode','start','--start-daemon')
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn('UNVERIFIED',result.stdout)
        self.assertEqual(sum('daemon' in x and 'start' in x for x in self.calls()),1)
        self.assertEqual(len((self.folder/'bootstrap.jsonl').read_text().splitlines()),count)

    def test_windows_path_shim_falls_back_to_desktop_cli_and_guards_empty_localappdata(self):
        with tempfile.TemporaryDirectory(prefix='multica-wizard-shim-') as folder:
            root = Path(folder)
            shim = root / 'multica.cmd'
            shim.write_text('@echo off\n', encoding='utf-8')
            local_app = root / 'LocalAppData'
            bundled = local_app / 'Programs/@multicadesktop/resources/app.asar.unpacked/resources/bin/multica.exe'
            bundled.parent.mkdir(parents=True)
            bundled.write_bytes(b'MZ')
            bundled.chmod(0o755)
            env = {k: v for k, v in os.environ.items() if k not in ('MULTICA_CLI_PATH', 'LOCALAPPDATA')}
            env['LOCALAPPDATA'] = str(local_app)
            env['PATH'] = str(root)
            with patch.dict(os.environ, env, clear=True), \
                    patch.object(wizard.os, 'name', 'nt'), \
                    patch.object(wizard.os, 'access', return_value=True), \
                    patch.object(wizard.shutil, 'which', return_value=str(shim)):
                self.assertEqual(wizard.native_cli(), str(bundled.resolve()))
                with self.assertRaises(wizard.SetupError):
                    wizard.native_cli(str(shim))
            env.pop('LOCALAPPDATA')
            with patch.dict(os.environ, env, clear=True), \
                    patch.object(wizard.os, 'name', 'nt'), \
                    patch.object(wizard.os, 'access', return_value=True), \
                    patch.object(wizard.shutil, 'which', return_value=str(shim)):
                with self.assertRaises(wizard.SetupError):
                    wizard.native_cli()


if __name__=='__main__': unittest.main()
