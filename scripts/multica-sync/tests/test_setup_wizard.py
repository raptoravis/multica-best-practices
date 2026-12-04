"""Offline setup flow and write-boundary tests; never contact a real account."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts/multica-sync'))
import setup_wizard as wizard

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
import json, os, pathlib, sys
folder = pathlib.Path(os.environ['SETUP_FIXTURE'])
state_path = folder/'state.json'
state = json.loads(state_path.read_text(encoding='utf-8'))
args = json.loads(os.environ['SETUP_FIXTURE_ARGV'])
with (folder/'calls.jsonl').open('a', encoding='utf-8') as stream:
    stream.write(json.dumps(args)+'\n')
if os.environ.get('MULTICA_TOKEN') != 'FIXTURE_TOKEN_NEVER_PRINT' or os.environ.get('MULTICA_API_TOKEN') != 'FIXTURE_TOKEN_NEVER_PRINT':
    print('FIXTURE_TOKEN_NEVER_PRINT wrong transport', file=sys.stderr); sys.exit(30)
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
    values = [dict(id=runtime,name=state.get('runtime_name','runtime'),workspace_id=private,provider=state.get('provider','claude'))]
    if state.get('failure')=='runtime_duplicate': values.append(dict(id=label_id,name='runtime',workspace_id=private))
    output(values); sys.exit(0)
if args[:3] == ['user','profile','get']:
    output(dict(id=member if state.get('failure')!='foreign_member' else label_id)); sys.exit(0)
if args[:3] == ['workspace','member','list']: output([dict(user_id=member,name='Member')]); sys.exit(0)
if args[:2] == ['squad','list']: output(state.get('squads',[])); sys.exit(0)
if args[:2] == ['squad','get']:
    output(next(x for x in state.get('squads',[]) if x['id']==args[2])); sys.exit(0)
if args[:2] == ['agent','list']: output(state.get('agents',[])); sys.exit(0)
if args[:2] == ['agent','get']:
    output(next(x for x in state.get('agents',[]) if x['id']==args[2])); sys.exit(0)
if args[:2] == ['agent','update']:
    record=next(x for x in state.get('agents',[]) if x['id']==args[2])
    record['custom_args']=json.loads(args[args.index('--custom-args')+1]); save(); output(record); sys.exit(0)
if args[:2] == ['agent','create']:
    text = args[args.index('--instructions')+1]
    state.setdefault('agents',[]).append(dict(id=interface,name=args[args.index('--name')+1],
       workspace_id=private,runtime_id=runtime,permission_mode='private',custom_args=[],instructions=text))
    save(); output(dict(id=interface)); sys.exit(0)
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
    state['issue'].update(assignee_type='member',assignee_id=args[args.index('--to-id')+1]); save(); output(state['issue']); sys.exit(0)
if args[:3] == ['issue','label','add']:
    state['issue']['labels']=[dict(id=label_id,name='private-agent')]; save(); output(state['issue']); sys.exit(0)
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
    name=('BugfixSquad' if starter=='bug-fix' else 'DevReviewSquad' if starter.endswith('reviewed') else 'DevSquad')+' ['+starter+']'
    squad=dict(id=fix if starter=='bug-fix' else dev,name=name,workspace_id=private,leader_id=leader)
    state['squads']=[x for x in state.get('squads',[]) if x['id']!=squad['id']]+[squad]
    if not state.get('agents'):
        state['agents']=[dict(id=leader,name='Leader',runtime_id=runtime,workspace_id=private,custom_args=[])]
    state_path.write_text(json.dumps(state),encoding='utf-8')
print('fixture bootstrap complete')
'''


class LocalSafetyTests(unittest.TestCase):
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
        obj=wizard.Wizard(wizard.parser().parse_args(['--mode','run']),self.root)
        with patch.object(os, 'environ', dict(os.environ)), patch.object(wizard.getpass,'getpass',return_value=TOKEN) as prompt:
            obj.env={}
            self.assertEqual(obj.connection(prompt=True)[1],TOKEN)
            prompt.assert_called_once()

    def test_invalid_flags_fail_before_any_child(self):
        combinations=[['--start-bridge'],['--mode','run','--no-bridge','--start-bridge'],
                      ['--mode','status','--api-url',URL],['--mode','stop','--workspace',PRIVATE],
                      ['--mode','opt-in'],['--mode','start','--repo','x'],['--mode','run','--interactive']]
        for args in combinations:
            with self.subTest(args=args), patch.object(wizard,'run_child') as child,contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(wizard.main(args,self.root),1)
                child.assert_not_called()
        output=io.StringIO()
        with contextlib.redirect_stderr(output):
            self.assertEqual(wizard.main(['--unknown-option',TOKEN],self.root),1)
        self.assertNotIn(TOKEN,output.getvalue())


class NativeSetupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pwsh=shutil.which('pwsh')
        csc=Path(os.environ.get('WINDIR',''))/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
        if os.name!='nt' or not cls.pwsh or not csc.is_file():
            raise unittest.SkipTest('Native setup tests require Windows, pwsh and .NET Framework csc')
        cls.build=tempfile.TemporaryDirectory(prefix='multica-setup-native-')
        source=Path(cls.build.name)/'Fake.cs'; source.write_text(NATIVE,encoding='utf-8')
        cls.cli=Path(cls.build.name)/'multica.exe'
        subprocess.run([str(csc),'/nologo','/r:System.Web.Extensions.dll','/out:'+str(cls.cli),str(source)],
                       check=True,capture_output=True)

    @classmethod
    def tearDownClass(cls): cls.build.cleanup()

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='setup 空间-')
        self.addCleanup(self.tmp.cleanup)
        self.folder=Path(self.tmp.name)
        self.root=self.folder/'模板 repo'; self.root.mkdir()
        self.sync=self.root/'scripts/multica-sync'; self.sync.mkdir(parents=True)
        self.bridge=self.root/'scripts/multica-bridge'; self.bridge.mkdir()
        subprocess.run(['git','init','-q',str(self.root)],check=True,capture_output=True,env=os.environ.copy())
        (self.root/'.gitignore').write_text('*.local.json\n*.runtime/\n__pycache__/\nagent-args-backup-*.json\n',encoding='utf-8')
        for path in ('multica-setup.ps1','scripts/multica-sync/launch.ps1','scripts/multica-bridge/multica-interface-setup.ps1'):
            shutil.copyfile(ROOT/path,self.root/path)
        for name in ('setup_wizard.py','starter_names.py','squad-bootstrap.example.json','project_setup.py'):
            shutil.copyfile(ROOT/'scripts/multica-sync'/name,self.sync/name)
        for name in ('bridge.py','interface_setup.py'):
            shutil.copyfile(ROOT/'scripts/multica-bridge'/name,self.bridge/name)
        for language in ('zh_CN','en_US'):
            target=self.root/'templates'/language/'agents'; target.mkdir(parents=True)
            shutil.copyfile(ROOT/'templates'/language/'agents/bridge-interface.md',target/'bridge-interface.md')
            shutil.copyfile(ROOT/'templates'/language/'MULTICA.md',target.parent/'MULTICA.md')
        (self.sync/'bootstrap_squad.py').write_text(BOOTSTRAP,encoding='utf-8')
        self.repo=self.folder/'产品 空格'; self.repo.mkdir()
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

    def save(self): (self.folder/'state.json').write_text(json.dumps(self.state),encoding='utf-8')
    def reload(self): self.state=json.loads((self.folder/'state.json').read_text(encoding='utf-8'))

    def run_setup(self,*args,env=None,ps=False,cwd=None):
        command=([self.pwsh,'-NoProfile','-NonInteractive','-File',str(self.root/'multica-setup.ps1')]
                 if ps else [sys.executable,str(self.sync/'setup_wizard.py')])
        result=subprocess.run(command+list(args),cwd=cwd or self.other,env=env or self.env,capture_output=True,
                              encoding='utf-8',errors='replace',timeout=90)
        self.assertNotIn(TOKEN,result.stdout+result.stderr)
        return result

    def base(self,bridge=False):
        args=['--mode','run','--repo',str(self.repo),'--workspace','private','--runtime',RUNTIME,'--cli-path',str(self.cli)]
        return args+(['--bridge','--team-workspace','team'] if bridge else [])

    def calls(self):
        path=self.folder/'calls.jsonl'
        return [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines()] if path.exists() else []

    def snapshot(self, root):
        return {path.relative_to(root).as_posix(): path.read_bytes() if path.is_file() else None
                for path in root.rglob('*')}

    def test_full_real_ps_flow_repeats_across_cwd_and_preserves_product_content(self):
        self.state['provider']='codex'; self.save()
        result=self.run_setup('-Mode','run','-Repo',str(self.repo),'-Workspace','private','-Runtime',RUNTIME,
                              '-CliPath',str(self.cli),'-PythonPath',sys.executable,'-Bridge','-TeamWorkspace','team',
                              '-Agent','codex',ps=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        before=(self.repo/'MULTICA.md').read_bytes()
        result=self.run_setup('--mode','run',cwd=self.folder)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual((self.repo/'MULTICA.md').read_bytes(),before)
        cache=json.loads((self.sync/'setup.local.json').read_text(encoding='utf-8'))
        self.assertEqual(cache['workspace_id'],PRIVATE)
        self.assertEqual(cache['runtime_id'],RUNTIME)
        self.assertEqual(cache['python_path'],str(Path(sys.executable).resolve()))
        self.assertTrue(cache['bridge'])
        config=json.loads((self.bridge/'config.local.json').read_text(encoding='utf-8'))
        self.assertEqual(config['version'],2)
        self.assertEqual(config['member_id'],MEMBER)
        self.reload(); self.assertEqual(len(self.state['agents']),2)
        owned=next(x for x in self.state['agents'] if x['id']==INTERFACE)
        self.assertEqual(owned['custom_args'],[])
        boots=[json.loads(x) for x in (self.folder/'bootstrap.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertEqual(len(boots),4)
        for call in boots:
            self.assertEqual(call['python'],str(Path(sys.executable).resolve()))
            self.assertEqual(call['workspace'],PRIVATE)
            self.assertEqual(call['argv'][call['argv'].index('--runtime')+1],RUNTIME)
        self.assertFalse(any('daemon' in x or 'assign' in x for x in self.calls()))
        self.assertNotIn(TOKEN,json.dumps(self.calls()))
        self.assertIn('layout',result.stdout)
        self.assertIn('unit_test',result.stdout)
        # A PS false switch must override saved true, while interpreter discovery
        # works without an explicit PythonPath and interface ownership is preserved.
        calls_before=len(self.calls())
        result=self.run_setup('-Mode','run','-Bridge:$false',ps=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        cache=json.loads((self.sync/'setup.local.json').read_text(encoding='utf-8'))
        self.assertFalse(cache['bridge'])
        self.assertFalse(any('squad' in x and 'get' in x or 'create' in x for x in self.calls()[calls_before:]))

    def test_real_ps_mixed_case_enums_preserve_workspace_runtime_and_paths(self):
        self.state.update(provider='codex',workspace_name='PrivateCase',runtime_name='RuntimeCase'); self.save()
        case_repo=self.folder/'ProductCase 空格'; case_repo.mkdir()
        common=['-Repo',str(case_repo),'-Workspace','PrivateCase','-Runtime','RuntimeCase',
                '-CliPath',str(self.cli),'-PythonPath',sys.executable]
        for mode,starter,agent,language,expected_starter,expected_language in (
                ('RUN','SOFTWARE-DEVELOPMENT','CODEX','EN_us','software-development','en_US'),
                ('DrY-RuN','Software-Development-Reviewed','CoDeX','zH_cN','software-development-reviewed','zh_CN')):
            with self.subTest(language=language):
                result=self.run_setup(*common,'-Mode',mode,'-Starter',starter,'-Agent',agent,'-Language',language,ps=True)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                boots=[json.loads(x) for x in (self.folder/'bootstrap.jsonl').read_text(encoding='utf-8').splitlines()]
                self.assertEqual(boots[-1]['language'],expected_language)
                self.assertEqual(boots[-1]['argv'][boots[-1]['argv'].index('--starter')+1],expected_starter)
                self.assertEqual(boots[-1]['argv'][boots[-1]['argv'].index('--runtime')+1],RUNTIME)
                self.assertEqual('--dry-run' in boots[-1]['argv'],mode!='RUN')
        cache=json.loads((self.sync/'setup.local.json').read_text(encoding='utf-8'))
        self.assertEqual(cache['starter'],'software-development')
        self.assertEqual(cache['agent'],'codex')
        self.assertEqual(cache['language'],'en_US')
        self.assertEqual(cache['repos'],[str(case_repo.resolve())])
        self.assertEqual(cache['cli_path'],str(self.cli.resolve()))
        self.assertIn('Local static initialization only',(case_repo/'MULTICA.md').read_text(encoding='utf-8'))

    def test_terminal_run_prompts_without_interactive_flag(self):
        env={key:value for key,value in self.env.items() if key!='MULTICA_API_TOKEN'}
        output,errors=io.StringIO(),io.StringIO()
        with patch.object(os,'environ',env), patch.object(wizard.sys.stdin,'isatty',return_value=True), \
                patch('builtins.input',side_effect=[str(self.repo),'1']) as inputs, \
                patch.object(wizard.getpass,'getpass',return_value=TOKEN) as token, \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            result=wizard.main(['--mode','run','--cli-path',str(self.cli)],self.root)
        self.assertEqual(result,0,output.getvalue()+errors.getvalue())
        self.assertEqual(inputs.call_count,2)
        token.assert_called_once()
        self.assertNotIn(TOKEN,output.getvalue()+errors.getvalue())
        cache=json.loads((self.sync/'setup.local.json').read_text(encoding='utf-8'))
        self.assertEqual(cache['workspace_id'],PRIVATE)
        self.assertEqual(cache['repos'],[str(self.repo.resolve())])
        self.assertTrue((self.repo/'MULTICA.md').is_file())

    def test_preview_never_prompts_even_in_terminal(self):
        env={key:value for key,value in self.env.items() if key!='MULTICA_API_TOKEN'}
        before=self.snapshot(self.root)
        with patch.object(os,'environ',env), patch.object(wizard.sys.stdin,'isatty',return_value=True), \
                patch('builtins.input') as inputs, patch.object(wizard.getpass,'getpass') as token, \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(wizard.main(['--cli-path',str(self.cli)],self.root),2)
        inputs.assert_not_called()
        token.assert_not_called()
        self.assertEqual(self.snapshot(self.root),before)

    def test_nonterminal_run_does_not_prompt(self):
        env={key:value for key,value in self.env.items() if key!='MULTICA_API_TOKEN'}
        before=self.snapshot(self.root)
        with patch.object(os,'environ',env), patch.object(wizard.sys.stdin,'isatty',return_value=False), \
                patch('builtins.input') as inputs, patch.object(wizard.getpass,'getpass') as token, \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(wizard.main(['--mode','run','--cli-path',str(self.cli)],self.root),1)
            inputs.assert_not_called()
            token.assert_not_called()
        self.assertEqual(self.snapshot(self.root),before)

    def test_removed_interactive_switch_is_rejected_before_setup(self):
        before=self.snapshot(self.root)
        result=self.run_setup('-Mode','run','-Interactive',ps=True)
        self.assertNotEqual(result.returncode,0)
        self.assertFalse(self.calls())
        self.assertEqual(self.snapshot(self.root),before)

    def test_no_bridge_one_starter_and_explicit_false_overrides_cache(self):
        self.assertEqual(self.run_setup(*self.base()).returncode,0)
        self.assertFalse((self.bridge/'config.local.json').exists())
        self.assertEqual(len((self.folder/'bootstrap.jsonl').read_text().splitlines()),1)
        self.assertFalse(any('agent' in x and 'list' not in x for x in self.calls()))
        self.assertEqual(self.run_setup('--mode','run','--no-bridge').returncode,0)

    def test_missing_preview_does_not_prompt_network_or_write(self):
        env={k:v for k,v in self.env.items() if k not in ('MULTICA_API_TOKEN','MULTICA_API_URL')}
        env.pop('PYTHONDONTWRITEBYTECODE', None)
        env.pop('PYTHONPYCACHEPREFIX', None)
        for ps in (False, True):
            with self.subTest(ps=ps):
                before=self.snapshot(self.folder)
                args=('-CliPath',str(self.cli)) if ps else ('--cli-path',str(self.cli))
                result=self.run_setup(*args,env=env,ps=ps)
                self.assertEqual(result.returncode,2,result.stderr)
                self.assertIn('Missing',result.stdout)
                self.assertEqual(self.calls(),[])
                self.assertEqual(self.snapshot(self.folder),before)

    def test_duplicate_target_agents_stop_run_and_preview_before_any_setup_write(self):
        for bridge in (False, True):
            for mode in ('run','dry-run'):
                with self.subTest(bridge=bridge,mode=mode):
                    self.state['agents']=[dict(id=value,name='Leader',workspace_id=PRIVATE) for value in (LEADER,INTERFACE)]
                    self.save()
                    state_before=(self.folder/'state.json').read_bytes()
                    before=self.snapshot(self.root)
                    args=self.base(bridge=bridge); args[1]=mode
                    result=self.run_setup(*args)
                    self.assertEqual(result.returncode,1,result.stdout+result.stderr)
                    self.assertIn('Duplicate target agent names',result.stderr)
                    self.assertFalse((self.folder/'bootstrap.jsonl').exists())
                    self.assertEqual(self.snapshot(self.root),before)
                    self.assertEqual((self.folder/'state.json').read_bytes(),state_before)
                    self.assertFalse((self.repo/'MULTICA.md').exists())

    def test_duplicate_configured_agent_aliases_stop_before_any_setup_write(self):
        config_path=self.sync/'squad-bootstrap.example.json'
        config=json.loads(config_path.read_text(encoding='utf-8'))
        for spec in config['agents']:
            if spec['stem'] in ('leader','frontend-developer'): spec['name']='SharedAlias'
        config_path.write_text(json.dumps(config),encoding='utf-8')
        self.assertFalse(self.state.get('agents'))
        for bridge in (False,True):
            for mode in ('run','dry-run'):
                with self.subTest(bridge=bridge,mode=mode):
                    state_before=(self.folder/'state.json').read_bytes()
                    before=self.snapshot(self.root)
                    args=self.base(bridge=bridge); args[1]=mode
                    result=self.run_setup(*args)
                    self.assertEqual(result.returncode,1,result.stdout+result.stderr)
                    self.assertIn('Duplicate configured Agent names',result.stderr)
                    self.assertFalse((self.folder/'bootstrap.jsonl').exists())
                    self.assertEqual(self.snapshot(self.root),before)
                    self.assertEqual((self.folder/'state.json').read_bytes(),state_before)
                    self.assertFalse((self.repo/'MULTICA.md').exists())

    def test_duplicate_target_squads_stop_run_and_preview_before_any_setup_write(self):
        for bridge in (False, True):
            for mode in ('run','dry-run'):
                with self.subTest(bridge=bridge,mode=mode):
                    name='BugfixSquad [bug-fix]' if bridge else 'DevSquad [software-development]'
                    self.state['squads']=[dict(id=value,name=name,workspace_id=PRIVATE,leader_id=LEADER)
                                          for value in (DEV,FIX)]
                    self.save()
                    state_before=(self.folder/'state.json').read_bytes()
                    before=self.snapshot(self.root)
                    args=self.base(bridge=bridge); args[1]=mode
                    result=self.run_setup(*args)
                    self.assertEqual(result.returncode,1,result.stdout+result.stderr)
                    self.assertIn('Duplicate target squad names',result.stderr)
                    self.assertFalse((self.folder/'bootstrap.jsonl').exists())
                    self.assertEqual(self.snapshot(self.root),before)
                    self.assertEqual((self.folder/'state.json').read_bytes(),state_before)
                    self.assertFalse((self.repo/'MULTICA.md').exists())

    def test_missing_preview_selectors_are_prerequisites_but_invalid_selectors_are_errors(self):
        for field in ('workspace','runtime','team-workspace'):
            for invalid in (False,True):
                with self.subTest(field=field,invalid=invalid):
                    self.state.pop('failure',None)
                    self.state['extra_team']=field=='team-workspace'
                    if field=='runtime': self.state['failure']='runtime_duplicate'
                    self.save()
                    args=self.base(bridge=field=='team-workspace'); args[1]='dry-run'
                    index=args.index('--'+field)
                    if invalid:
                        args[index+1]='runtime' if field=='runtime' else 'stale-selector'
                    else:
                        del args[index:index+2]
                    before=self.snapshot(self.root)
                    result=self.run_setup(*args)
                    self.assertEqual(result.returncode,1 if invalid else 2,result.stdout+result.stderr)
                    if not invalid: self.assertIn('-Mode run',result.stdout)
                    self.assertFalse((self.folder/'bootstrap.jsonl').exists())
                    self.assertEqual(self.snapshot(self.root),before)
                    self.assertFalse((self.repo/'MULTICA.md').exists())

    def test_stale_ambiguous_and_hostile_failure_stop_before_setup(self):
        for failure in ('duplicate','hostile'):
            self.state['failure']=failure; self.save()
            result=self.run_setup(*self.base())
            self.assertEqual(result.returncode,1,result.stderr)
            self.assertFalse((self.folder/'bootstrap.jsonl').exists())
            self.assertFalse((self.repo/'MULTICA.md').exists())
        self.state.pop('failure'); self.save()
        self.assertEqual(self.run_setup(*self.base()).returncode,0)
        cache=json.loads((self.sync/'setup.local.json').read_text())
        cache['workspace_id']=LABEL
        (self.sync/'setup.local.json').write_text(json.dumps(cache))
        self.assertEqual(self.run_setup('--mode','run').returncode,1)

    def test_child_failure_retains_settings_without_later_stage_or_success_cache(self):
        self.state['failure']='bootstrap'; self.save()
        result=self.run_setup(*self.base())
        self.assertEqual(result.returncode,1)
        self.assertTrue((self.sync/'config.local.json').exists())
        self.assertFalse((self.sync/'setup.local.json').exists())
        self.assertFalse((self.repo/'MULTICA.md').exists())
        self.assertIn('missing connection settings saved',result.stderr)

    def test_local_lifecycle_ignores_corrupt_credentials_and_cache(self):
        self.assertEqual(self.run_setup(*self.base(bridge=True)).returncode,0)
        (self.sync/'config.local.json').write_text('{corrupt')
        (self.sync/'setup.local.json').write_text('{corrupt')
        count=len(self.calls())
        for mode in ('status','stop'):
            result=self.run_setup('--mode',mode)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual(len(self.calls()),count)

    def test_opt_in_writes_label_last_no_status_reset_and_repeats(self):
        self.assertEqual(self.run_setup(*self.base(bridge=True)).returncode,0)
        result=self.run_setup('--mode','dry-run','--issue',ISSUE)
        self.assertEqual(result.returncode,0,result.stderr)
        self.reload(); self.assertFalse(self.state.get('labels'))
        result=self.run_setup('--mode','opt-in','--issue',ISSUE)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.reload()
        self.assertEqual(self.state['issue']['status'],'todo')
        self.assertEqual(self.state['issue']['assignee_id'],MEMBER)
        writes=[x[2:] for x in self.calls() if x[2:4] in (['label','create'],['issue','assign']) or x[2:5]==['issue','label','add']]
        self.assertEqual([x[:2] for x in writes],[['label','create'],['issue','assign'],['issue','label']])
        self.assertIn('--no-start',writes[1])
        count=len(writes)
        self.assertEqual(self.run_setup('--mode','opt-in','--issue',ISSUE).returncode,0)
        after=[x for x in self.calls() if 'assign' in x or 'add' in x or 'create' in x and 'label' in x]
        self.assertEqual(len(after),count)

    def test_opt_in_refuses_foreign_terminal_duplicate_and_race(self):
        self.assertEqual(self.run_setup(*self.base(bridge=True)).returncode,0)
        baseline=json.loads(json.dumps(self.state))
        for kind in ('foreign','terminal','duplicate','foreign_member','race','foreign_workspace','wrong_issue'):
            self.state=json.loads(json.dumps(baseline))
            if kind=='foreign': self.state['issue'].update(assignee_type='agent',assignee_id=INTERFACE)
            elif kind=='terminal': self.state['issue']['status']='done'
            elif kind=='foreign_workspace': self.state['issue']['workspace_id']=PRIVATE
            elif kind=='duplicate': self.state['labels']=[dict(id=LABEL,name='private-agent'),dict(id=ISSUE,name='private-agent')]
            else: self.state['failure']=kind
            self.save()
            count=len(self.calls())
            result=self.run_setup('--mode','opt-in','--issue',ISSUE)
            self.assertEqual(result.returncode,1,kind+result.stdout+result.stderr)
            new=self.calls()[count:]
            self.assertFalse(any('assign' in x or x[2:5]==['issue','label','add'] for x in new),kind)

    def test_corrupt_bridge_state_and_legacy_config_preserved_before_bootstrap(self):
        self.assertEqual(self.run_setup(*self.base(bridge=True)).returncode,0)
        count=len((self.folder/'bootstrap.jsonl').read_text().splitlines())
        runtime=self.bridge/'config.local.runtime'; runtime.mkdir(exist_ok=True)
        (runtime/'state.json').write_text('{corrupt')
        self.assertEqual(self.run_setup('--mode','run').returncode,1)
        self.assertEqual(len((self.folder/'bootstrap.jsonl').read_text().splitlines()),count)
        self.assertEqual((runtime/'state.json').read_text(),'{corrupt')
        config=self.bridge/'config.local.json'
        value=json.loads(config.read_text()); value['version']=1; value.pop('routes')
        config.write_text(json.dumps(value))
        before=config.read_bytes()
        self.assertEqual(self.run_setup('--mode','run').returncode,1)
        self.assertEqual(config.read_bytes(),before)

    def test_fresh_bridge_preview_plans_missing_squads_without_writes(self):
        args=self.base(bridge=True)
        args[1]='dry-run'
        result=self.run_setup(*args)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('after run creates both',result.stdout)
        self.assertFalse((self.repo/'MULTICA.md').exists())
        self.assertFalse((self.sync/'config.local.json').exists())
        self.assertFalse((self.sync/'setup.local.json').exists())
        self.assertFalse((self.bridge/'config.local.json').exists())
        self.reload(); self.assertFalse(self.state.get('squads'))

    def test_stale_existing_route_stops_before_bootstrap(self):
        self.assertEqual(self.run_setup(*self.base(bridge=True)).returncode,0)
        count=len((self.folder/'bootstrap.jsonl').read_text().splitlines())
        self.reload(); self.state['squads'][0]['leader_id']=LABEL; self.save()
        result=self.run_setup('--mode','run')
        self.assertEqual(result.returncode,1,result.stdout+result.stderr)
        self.assertEqual(len((self.folder/'bootstrap.jsonl').read_text().splitlines()),count)

    def test_start_daemon_only_verifies_process_and_reuses_running_service(self):
        self.assertEqual(self.run_setup(*self.base()).returncode,0)
        count=len((self.folder/'bootstrap.jsonl').read_text().splitlines())
        for _ in range(2):
            result=self.run_setup('--mode','start','--start-daemon')
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn('UNVERIFIED',result.stdout)
        self.assertEqual(sum('daemon' in x and 'start' in x for x in self.calls()),1)
        self.assertEqual(len((self.folder/'bootstrap.jsonl').read_text().splitlines()),count)


if __name__=='__main__': unittest.main()
