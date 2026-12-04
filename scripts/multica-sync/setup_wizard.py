#!/usr/bin/env python3
"""Repeatable Multica onboarding. Python 3.9+, standard library only.

All child output is untrusted and captured. Secrets travel only in child env;
setup never changes the calling shell, CLI profile, or product execution state.
Run prompts for missing settings only when stdin is a terminal; preview never prompts.
"""
import sys

if __name__ == '__main__':
    # Read-only entry points must not create application bytecode on first use.
    # Importing this module does not change the importing process's policy.
    sys.dont_write_bytecode = True
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')

import argparse
import getpass
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
from urllib.parse import urlsplit
import uuid

from starter_names import STARTER_STEMS, squad_name
import project_setup as project_context

ROOT = Path(__file__).resolve().parents[2]
MODES = ('dry-run', 'run', 'status', 'start', 'stop', 'opt-in')


class SetupError(Exception):
    """Only fixed, credential-free diagnostics may be presented to the user."""


class MissingSelection(SetupError):
    """An omitted first-time preview selection is an unmet prerequisite."""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise SetupError('Invalid arguments; use --help for supported options.')


def read_object(path):
    try:
        value = json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError, UnicodeError):
        raise SetupError('Invalid local JSON; existing data was preserved.') from None
    if not isinstance(value, dict):
        raise SetupError('Local settings must be a JSON object; existing data was preserved.')
    return value


def uid(value):
    try:
        result = uuid.UUID(value)
        if len(value) != 36 or not result.int:
            raise ValueError()
        return str(result)
    except (ValueError, TypeError, AttributeError):
        raise SetupError('Expected a nonzero full UUID.') from None


def printable(value):
    return isinstance(value, str) and bool(value.strip()) and all(x.isprintable() for x in value)


def stdin_terminal():
    """Windows NUL reports isatty=True but cannot supply interactive input."""
    if sys.stdin is None or not sys.stdin.isatty():
        return False
    if os.name == 'nt':
        import ctypes
        from ctypes import wintypes
        import msvcrt
        mode = wintypes.DWORD()
        try:
            handle = msvcrt.get_osfhandle(sys.stdin.fileno())
            return bool(ctypes.windll.kernel32.GetConsoleMode(wintypes.HANDLE(handle), ctypes.byref(mode)))
        except (OSError, ValueError, AttributeError):
            return False
    return True


def safe_target(path, root):
    """Require an untracked, Git-ignored, non-symlink local destination."""
    try:
        relative = path.relative_to(root)
    except ValueError:
        raise SetupError('Local settings must remain inside the template repository.') from None
    for part in (path,) + tuple(path.parents):
        try:
            info = part.lstat()
        except FileNotFoundError:
            info = None
        if info and (stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400):
            raise SetupError('Symlink or junction settings targets are refused.')
        if part == root:
            break
    if path.exists() and not path.is_file():
        raise SetupError('Local settings target must be a regular file.')
    try:
        tracked = subprocess.run(['git', '-C', str(root), 'ls-files', '--error-unmatch', '--', relative.as_posix()],
                                 capture_output=True, timeout=15, env=os.environ.copy())
        ignored = subprocess.run(['git', '-C', str(root), 'check-ignore', '--quiet', '--', relative.as_posix()],
                                 capture_output=True, timeout=15, env=os.environ.copy())
    except (OSError, subprocess.TimeoutExpired):
        raise SetupError('Cannot verify Git-ignore protection for local settings.') from None
    if tracked.returncode != 1 or ignored.returncode != 0:
        raise SetupError('Local settings must be Git-ignored and untracked; fix ignore rules first.')


def save_object(path, value, root, expected):
    safe_target(path, root)
    current = path.read_bytes() if path.exists() else None
    if current != expected:
        raise SetupError('Local settings changed concurrently; retry without resetting existing data.')
    temporary = path.with_name(path.stem + '.tmp-' + uuid.uuid4().hex + '.local.json')
    try:
        # The temp file also contains credentials; verify it before writing any bytes.
        safe_target(temporary, root)
        fd = os.open(str(temporary), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        safe_target(path, root)
        if (path.read_bytes() if path.exists() else None) != expected:
            raise SetupError('Local settings changed concurrently; no replacement was made.')
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def run_child(command, env=None, accepted=(0,), json_output=False, timeout=120, cwd=None):
    try:
        result = subprocess.run([str(x) for x in command], env=env, cwd=cwd,
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except (OSError, subprocess.TimeoutExpired):
        raise SetupError('Child command failed or timed out; partial writes may require a safe retry.') from None
    if result.returncode not in accepted:
        raise SetupError('Child command failed (exit %d); raw output suppressed; later stages stopped.' % result.returncode)
    try:
        # Text-only child logs are discarded, and may use a console code page.
        # Structured records still require strict UTF-8 before parsing.
        output = result.stdout.decode('utf-8-sig', errors='strict' if json_output else 'replace')
        return json.loads(output) if json_output else output
    except (UnicodeError, ValueError):
        raise SetupError('Child returned invalid UTF-8 or JSON; raw output suppressed.') from None


def executable(value, label):
    found = (str(Path(value).resolve()) if value and Path(value).is_file() and os.access(value, os.X_OK)
             else shutil.which(value) if value else None)
    if not found or Path(found).suffix.lower() in ('.cmd', '.bat', '.ps1'):
        raise SetupError(label + ' executable not found; supply its explicit path.')
    return str(Path(found).resolve())


def native_cli(value=None):
    selected = value or os.environ.get('MULTICA_CLI_PATH') or shutil.which('multica')
    if not selected and os.name == 'nt':
        selected = str(Path(os.environ.get('LOCALAPPDATA', '')) /
                       'Programs/@multicadesktop/resources/app.asar.unpacked/resources/bin/multica.exe')
    return executable(selected, 'Native Multica CLI')


class CLI:
    def __init__(self, path, env):
        self.path, self.env = path, env

    def call(self, workspace, args, raw=False):
        if workspace is None and list(args) not in (['workspace', 'list'], ['--version'], ['auth', 'status'],
                                                    ['daemon', 'status'], ['daemon', 'start']):
            raise SetupError('Target commands require an explicit workspace UUID.')
        prefix = ['--workspace-id', uid(workspace)] if workspace else []
        return run_child([self.path] + prefix + list(args) + ([] if raw else ['--output', 'json']),
                         env=self.env, json_output=not raw, timeout=60)

    def check_version(self, workspace=None):
        if not re.match(r'multica 0\.14\.0(?:\s|$)', self.call(workspace, ['--version'], raw=True)):
            raise SetupError('Only Multica CLI 0.14.0 is supported; verify flags before upgrading.')


def records(value):
    if not isinstance(value, list) or any(not isinstance(x, dict) for x in value):
        raise SetupError('Malformed discovery list; raw output suppressed.')
    return value


def select(values, selector, label, interactive=False, secret=None, preview=False):
    values = records(values)
    for record in values:
        uid(record.get('id'))
    if selector is not None:
        matches = [x for x in values if selector in (x.get('id'), x.get('name'), x.get('slug'))]
        if len(matches) != 1:
            raise SetupError(label + ' selector is stale or ambiguous; use an exact name, slug or full UUID.')
        return matches[0]
    if len(values) == 1:
        return values[0]
    if not interactive:
        if preview:
            raise MissingSelection(label + ' selection is missing; use --mode run in a terminal to choose once.')
        raise SetupError(label + ' requires an exact selector for unattended use; use --mode run in a terminal to choose once.')
    if not values:
        raise SetupError(label + ' has no available records; configure it separately.')
    guidance = {
        'Workspace': '选择执行工作区，用于同步模板和建队；桥接时为个人区 / '
                     'choose the execution workspace receiving Agents, Skills and Squads; use a private workspace for bridging',
        'Runtime': '选择执行 Agent 的已有运行时 / choose an existing runtime that executes Agents',
        'Team workspace': '选择桥接任务来源的团队工作区，须与执行工作区不同 / '
                          'choose the bridge task source team workspace, different from the execution workspace',
    }
    print(guidance.get(label, '选择已有记录 / Choose an existing record') + '。')
    print('输入下列编号，例如 1；无默认值，Enter 无效；q 取消 / '
          'Enter a listed number, e.g. 1; no default, Enter is invalid; q cancels.')
    print(label + ':')
    for index, record in enumerate(values, 1):
        # Discovery labels are untrusted, so display only a bounded printable label.
        name = record.get('name') or record.get('slug') or ''
        name = str(name).replace(secret, '[redacted]') if secret else str(name)
        name = ''.join(x for x in name[:100] if x.isprintable())
        print('  %d. %s (%s)' % (index, name, uid(record['id'])))
    while True:
        raw = input('Number / 选择编号 (q to cancel): ').strip()
        if raw.lower() == 'q':
            raise KeyboardInterrupt()
        try:
            answer = int(raw)
            if 1 <= answer <= len(values):
                return values[answer - 1]
        except ValueError:
            pass
        print('Enter a number from 1 to %d, or q.' % len(values))


def load_bridge_module(root):
    path = root / 'scripts/multica-bridge/bridge.py'
    spec = importlib.util.spec_from_file_location('multica_setup_bridge', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Wizard:
    def __init__(self, args, root=ROOT):
        self.args, self.root = args, root
        self.sync = root / 'scripts/multica-sync'
        self.settings_path = self.sync / 'config.local.json'
        self.cache_path = self.sync / 'setup.local.json'
        self.bridge_path = root / 'scripts/multica-bridge/config.local.json'
        self.bridge_script = root / 'scripts/multica-bridge/bridge.py'
        self.completed = []
        self.env = os.environ.copy()
        self.env['PYTHONDONTWRITEBYTECODE'] = '1'
        self.env['PYTHONUTF8'] = '1'
        self.env['PYTHONIOENCODING'] = 'utf-8'
        self.python = sys.executable

    def stage(self, name):
        self.completed.append(name)
        print('Completed / 已完成: ' + name, flush=True)

    def cache(self):
        safe_target(self.cache_path, self.root)
        self.cache_bytes = self.cache_path.read_bytes() if self.cache_path.exists() else None
        if self.cache_bytes is None:
            return {}
        data = read_object(self.cache_path)
        keys = {'version', 'workspace_id', 'team_workspace_id', 'runtime_id', 'repos', 'starter',
                'bridge', 'agent', 'language', 'cli_path', 'python_path'}
        if (set(data) != keys or type(data['version']) is not int or data['version'] != 1
                or type(data['bridge']) is not bool or data['agent'] not in (None, 'codex')
                or data['starter'] not in ('software-development', 'software-development-reviewed')
                or data['language'] not in ('zh_CN', 'en_US') or not isinstance(data['repos'], list)
                or not data['repos'] or any(not printable(x) or not Path(x).is_absolute() for x in data['repos'])
                or any(not printable(data[x]) or not Path(data[x]).is_absolute() for x in ('cli_path', 'python_path'))):
            raise SetupError('Invalid setup cache schema; existing selections were not reset.')
        for field in ('workspace_id', 'runtime_id'):
            uid(data[field])
        if data['team_workspace_id'] is not None:
            uid(data['team_workspace_id'])
        if data['bridge'] and (not data['team_workspace_id'] or data['team_workspace_id'] == data['workspace_id']):
            raise SetupError('Invalid cached bridge workspace pair.')
        return data

    def connection(self, prompt=False):
        safe_target(self.settings_path, self.root)
        self.settings_bytes = self.settings_path.read_bytes() if self.settings_path.exists() else None
        settings = {}
        if self.settings_bytes is not None:
            settings = read_object(self.settings_path)
        for field in ('api_token', 'base_url'):
            if field in settings and (not isinstance(settings[field], str) or not settings[field].strip()):
                raise SetupError('Invalid local connection setting; existing data was preserved.')
        token = self.env.get('MULTICA_API_TOKEN') or settings.get('api_token')
        url = self.args.api_url or self.env.get('MULTICA_API_URL') or settings.get('base_url') or self.args.default_api_url or ''
        try:
            parsed = urlsplit(url)
            if url and (parsed.scheme not in ('https', 'http') or not parsed.hostname or parsed.username is not None
                    or parsed.password is not None or parsed.query or parsed.fragment or not printable(url)):
                raise ValueError()
            parsed.port
        except (ValueError, TypeError):
            raise SetupError('API URL must be an http(s) URL without userinfo, query or fragment.') from None
        if not token and prompt:
            print('身份凭据用于连接 Multica API；输入真实 Token，输入将隐藏 / '
                  'Authentication uses your actual API token; input is masked.')
            print('从 Multica 账户获取 Token；无默认值，Enter 无效；不要输入环境变量名 / '
                  'Obtain a token from your Multica account; no default, Enter is invalid; do not enter a variable name.')
            while True:
                token = getpass.getpass('Multica API Token (masked / 隐藏输入): ')
                if token and token.strip() and not any(x in token for x in '\r\n\x00'):
                    break
                print('Invalid API Token; enter a nonempty value without control characters.')
        if token and (not isinstance(token, str) or not token.strip() or any(x in token for x in '\r\n\x00')):
            raise SetupError('Invalid API Token; no credential value was displayed.')
        if token and url:
            self.env.update(MULTICA_API_TOKEN=token, MULTICA_TOKEN=token,
                            MULTICA_API_URL=url.rstrip('/'), MULTICA_SERVER_URL=url.rstrip('/'))
        return settings, token, url.rstrip('/')

    def bridge_config(self, required=False):
        api = load_bridge_module(self.root)
        safe_target(self.bridge_path, self.root)
        if not self.bridge_path.exists():
            if required or (api.runtime_path(self.bridge_path) / 'state.json').exists():
                raise SetupError('Bridge config is missing; existing state was preserved. Run explicit setup first.')
            return api, None
        config = api.config_load(self.bridge_path)
        if config['version'] != 2:
            raise SetupError('Existing legacy bridge config is preserved; automatic v1 migration is refused.')
        api.Bridge(config, api.runtime_path(self.bridge_path), None)
        return api, config

    def bridge_status(self):
        safe_target(self.bridge_path, self.root)
        value = run_child([self.python, self.bridge_script, 'status', '--config', self.bridge_path,
                           '--output', 'json'], json_output=True, env=self.env)
        if not isinstance(value, dict) or type(value.get('running')) is not bool:
            raise SetupError('Invalid local bridge status; no service was started.')
        return value

    def services(self, daemon=False, bridge=False):
        # Check local state before any connection settings or native CLI call.
        status = self.bridge_status() if bridge else None
        if daemon:
            state = self.cli.call(None, ['daemon', 'status'])
            if not isinstance(state, dict) or state.get('status') not in ('running', 'stopped'):
                raise SetupError('Malformed daemon status; daemon start was refused.')
            if state['status'] == 'stopped':
                self.cli.call(None, ['daemon', 'start'], raw=True)
                saved = self.cli.call(None, ['daemon', 'status'])
                if not isinstance(saved, dict) or saved.get('status') != 'running':
                    raise SetupError('Daemon start read-back was not running; outcome remains unverified.')
            self.stage('daemon running')
            print('Daemon process only: selected-workspace monitoring, model authentication and execution remain UNVERIFIED.')
        if bridge:
            if not status['running']:
                run_child([self.python, self.bridge_script, 'start', '--config', self.bridge_path,
                           '--cli-path', self.cli.path], env=self.env, timeout=600)
            self.stage('bridge running')

    def project_report(self, plan, index):
        required = [key for key in plan['missing'] if key in project_context.REQUIRED_CONTEXT]
        if required:
            print('Repo #%d 开工前待确认 / Pending before execution: %s' % (index, '; '.join(
                project_context.onboarding_label(key) for key in required)))
        optional = sum(key in project_context.OPTIONAL_CONTEXT for key in plan['missing'])
        if optional:
            print('Repo #%d 高级可选信息暂缓 / Advanced optional details deferred: %d' % (index, optional))
        print('Repo #%d: context %s; commands were not executed; execution_ready=false.' %
              (index, 'PENDING/BLOCKED' if required else 'declared'))

    def lifecycle(self):
        args = self.args
        # status/stop intentionally do not read config.local.json or setup.local.json.
        if args.mode in ('status', 'stop'):
            if args.mode == 'status':
                status = self.bridge_status()
                print('Bridge: ' + ('running' if status['running'] else 'stopped'))
            else:
                safe_target(self.bridge_path, self.root)
                run_child([self.python, self.bridge_script, 'stop', '--config', self.bridge_path], env=self.env)
                print('Bridge stop requested / 已请求停止桥接。')
            return 0
        bridge = args.start_bridge or not args.start_daemon
        status = self.bridge_status() if bridge else None
        if bridge and status['running'] and not args.start_daemon:
            print('Bridge already running / 桥接已运行，已复用。')
            return 0
        _, token, _ = self.connection()
        if not token or not self.env.get('MULTICA_API_URL'):
            raise SetupError('API Token/URL missing; use --mode run in a terminal or connection environment variables.')
        cached = self.cache()  # start can reuse only executable selections, never bootstrap.
        self.python = executable(args.python_path or sys.executable, 'Python')
        self.cli = CLI(native_cli(args.cli_path or cached.get('cli_path')), self.env)
        self.cli.check_version()
        self.services(args.start_daemon, bridge)
        return 0

    def task(self, preview=False):
        api, config = self.bridge_config(required=True)
        args = self.args
        cached = self.cache()
        _, token, url = self.connection()
        if not token or not url:
            if preview:
                print('Missing API Token. Use --mode run in a terminal or MULTICA_API_TOKEN.')
                return 2
            raise SetupError('API Token missing; use --mode run in a terminal or MULTICA_API_TOKEN.')
        self.cli = CLI(native_cli(args.cli_path or cached.get('cli_path') or config.get('cli_path')), self.env)
        c, cli = config, self.cli
        workspace = c['team_workspace_id']
        cli.check_version(workspace)

        def identity():
            for ws in (workspace, c['private_workspace_id']):
                value = cli.call(ws, ['workspace', 'get', ws])
                if not isinstance(value, dict) or value.get('id') != ws:
                    raise SetupError('Workspace identity changed; opt-in stopped.')
            profile = cli.call(workspace, ['user', 'profile', 'get'])
            if not isinstance(profile, dict) or profile.get('id') != c['member_id']:
                raise SetupError('Current member differs from configured bridge member.')
            api.select_record(cli.call(workspace, ['workspace', 'member', 'list', workspace]), c['member_id'], 'user_id')
            # Validate the owned interface and both routes before exposing any task.
            api.Bridge(c, api.runtime_path(self.bridge_path), cli).validate_interface()

        identity()
        initial = cli.call(workspace, ['issue', 'get', args.issue])
        issue = api.issue_record(initial, workspace)
        issue_id = uid(issue['id'])
        try:
            requested = uid(args.issue)
        except SetupError:
            requested = None
        if (requested and requested != issue_id) or (not requested and issue.get('identifier') != args.issue):
            raise SetupError('Initial task lookup identity mismatch; no task write was attempted.')
        initial_status = issue['status']

        def fresh():
            # Revalidate local routing and user authorization at every task write boundary.
            if api.identity(api.config_load(self.bridge_path)) != api.identity(c):
                raise SetupError('Bridge routing changed concurrently; opt-in stopped.')
            identity()
            record = api.issue_record(cli.call(workspace, ['issue', 'get', issue_id]), workspace, issue_id)
            if record['status'] not in api.ACTIVE or record['status'] != initial_status:
                raise SetupError('Task status is terminal, unsupported or changed; status was not reset.')
            owner = (record.get('assignee_type'), record.get('assignee_id'))
            if owner not in ((None, None), ('', None), ('member', c['member_id'])):
                raise SetupError('Task belongs to another owner; no task was stolen.')
            return record

        fresh()

        def label_record():
            values = records(cli.call(workspace, ['label', 'list', '--resource-type', 'issue']))
            matches = [x for x in values if x.get('name') == c['label']]
            if len(matches) > 1:
                raise SetupError('Duplicate opt-in label names; resolve ambiguity manually.')
            if matches:
                value = matches[0]
                uid(value.get('id'))
                if value.get('workspace_id', workspace) != workspace:
                    raise SetupError('Opt-in label belongs to another workspace.')
                return value
            return None

        label = label_record()
        if preview:
            print('Dry-run: validate task, ensure configured label, assign member with --no-start, add label last. No writes.')
            return 0
        if not label:
            fresh()
            cli.call(workspace, ['label', 'create', '--name', c['label'], '--color', '#3b82f6'])
            self.stage('opt-in label ensured')
            label = label_record()
            if not label:
                raise SetupError('Label creation read-back failed; task was not assigned.')
        current = fresh()
        if current.get('assignee_id') != c['member_id']:
            cli.call(workspace, ['issue', 'assign', issue_id, '--to-id', c['member_id'], '--no-start'])
            self.stage('task member assigned (no-start)')
        current = fresh()
        if current.get('assignee_type') != 'member' or current.get('assignee_id') != c['member_id']:
            raise SetupError('Task assignment read-back failed; opt-in label was not added.')
        if not api.eligible(current, c):
            latest_label = label_record()
            if not latest_label or latest_label['id'] != label['id']:
                raise SetupError('Opt-in label identity changed; later writes stopped.')
            fresh()
            cli.call(workspace, ['issue', 'label', 'add', issue_id, label['id']])
            self.stage('opt-in label added')
        result = fresh()
        if not api.eligible(result, c):
            raise SetupError('Task opt-in read-back failed; partial changes retained for safe retry.')
        self.stage('task opt-in verified')
        return 0

    def setup(self):
        args = self.args
        cached = self.cache()
        interactive = args.mode == 'run' and stdin_terminal()
        if args.configure_context and not interactive:
            raise SetupError('--configure-context requires --mode run in a terminal; no setup writes started.')
        bridge = args.bridge if args.bridge is not None else cached.get('bridge', False)
        if args.start_bridge and not bridge:
            raise SetupError('StartBridge requires a saved bridge choice or explicit --bridge.')
        if args.team_workspace and not bridge:
            raise SetupError('TeamWorkspace requires --bridge or a saved bridge choice.')
        starter = args.starter or cached.get('starter', 'software-development')
        language = args.language or cached.get('language', 'zh_CN')
        agent = args.agent or cached.get('agent')
        repos = args.repo or cached.get('repos', [])
        if not repos and interactive:
            print('选择要生成或补全 MULTICA.md 的已有产品仓库目录 / '
                  'Choose an existing product repo directory whose MULTICA.md will be completed.')
            print('示例 / Examples: ../user-service (Windows: .\\user-service)。'
                  '相对路径以当前目录为准；无默认值，Enter 无效；q 取消 / '
                  'Relative paths use the current directory; no default, Enter is invalid; q cancels.')
            while True:
                value = input('Product repository path / 产品仓库路径 (q to cancel): ').strip()
                if value.lower() == 'q':
                    raise KeyboardInterrupt()
                if not value:
                    print('请填写已有产品仓库目录；无默认值 / Enter an existing product repo directory; no default.')
                    continue
                try:
                    path = project_context.checked_repo(value)
                    if path != self.root.resolve():
                        repos = [str(path)]
                        break
                except (project_context.SetupError, OSError, ValueError):
                    pass
                print('Choose an existing product directory; links and this template library are refused.')
        resolved = []
        for value in repos:
            path = project_context.checked_repo(value)
            if not path.is_dir() or path == self.root.resolve():
                raise SetupError('Repo must be an existing product directory, not this template library.')
            target = path / 'MULTICA.md'
            if target.is_symlink() or (target.exists() and not target.is_file()):
                raise SetupError('Product MULTICA.md must be a regular file; no changes were made.')
            resolved.append(str(path))
        resolved = list(dict.fromkeys(resolved))
        # Every repo is planned before asking, and every answer is validated
        # before context, connection settings or remote bootstrap can be written.
        context_plans = [project_context.plan_completion(repo, language) for repo in resolved]
        for index, plan in enumerate(context_plans, 1):
            cached_repo = str(plan['root']) in cached.get('repos', []) and plan['original'] is not None
            project_context.onboard_completion(plan, interactive, index, cached=cached_repo,
                                               configure=args.configure_context)
            self.project_report(plan, index)
        settings, token, url = self.connection(prompt=interactive)
        missing = []
        for index, plan in enumerate(context_plans, 1):
            required = [key for key in plan['missing'] if key in project_context.REQUIRED_CONTEXT]
            if required and args.mode == 'dry-run':
                missing.append('required MULTICA.md context (Repo #%d: %s)' % (index, ', '.join(required)))
        if not resolved:
            missing.append('product Repo (--repo <directory>)')
        if not token:
            missing.append('API Token (MULTICA_API_TOKEN or --mode run in a terminal)')
        if not url:
            missing.append('API URL (--api-url or MULTICA_API_URL; root Python entry provides Cloud fallback)')
        try:
            cli_path = native_cli(args.cli_path or cached.get('cli_path'))
        except SetupError:
            if args.mode != 'dry-run':
                raise
            cli_path = None
            missing.append('native CLI 0.14.0 (--cli-path <executable>)')
        self.python = executable(args.python_path or sys.executable, 'Python')
        probe = run_child([self.python, '-c', 'import json,sys; print(json.dumps(dict(version=list(sys.version_info[:2]), executable=sys.executable)))'], json_output=True)
        if (not isinstance(probe, dict) or not isinstance(probe.get('version'), list)
                or len(probe['version']) != 2 or tuple(probe['version']) < (3, 9)):
            raise SetupError('Python 3.9+ is required.')
        self.python = executable(probe.get('executable'), 'Python')
        print('Plan / 计划: validate selections -> bootstrap Starter%s -> initialize product repos%s.' %
              (' + bug-fix' if bridge else '', ' -> provision v2 interface' if bridge else ''))
        print('No automatic services; execution_ready=false; actual host isolation and G0/G4 remain required.')
        if missing:
            for requirement in missing:
                print('Missing / 缺少: ' + requirement)
            print('Run guidance / 执行: python multica-setup.py --mode run [--repo <product-repo>] (in a terminal)')
            if args.mode == 'dry-run':
                return 2
            raise SetupError('Missing requirements; no setup writes started.')
        self.env.update(MULTICA_TEMPLATE_LANG=language)
        self.env.pop('MULTICA_TEMPLATES_DIR', None)
        self.cli = CLI(cli_path, self.env)
        self.cli.check_version()
        workspaces = records(self.cli.call(None, ['workspace', 'list']))
        selected = select(workspaces, args.workspace if args.workspace is not None else cached.get('workspace_id'),
                          'Workspace', interactive, token, args.mode == 'dry-run')
        workspace = uid(selected['id'])
        workspace_value = self.cli.call(workspace, ['workspace', 'get', workspace])
        if not isinstance(workspace_value, dict) or workspace_value.get('id') != workspace:
            raise SetupError('Selected workspace read-back mismatch; no setup writes started.')
        runtimes = records(self.cli.call(workspace, ['runtime', 'list']))
        runtimes = [x for x in runtimes if not x.get('archived_at') and x.get('workspace_id') in (None, workspace)]
        runtime = uid(select(runtimes, args.runtime if args.runtime is not None else cached.get('runtime_id'),
                             'Runtime', interactive, token, args.mode == 'dry-run')['id'])
        team = None
        api, old_config = (self.bridge_config() if bridge else (None, None))
        if bridge:
            teams = [x for x in workspaces if x.get('id') != workspace]
            team = uid(select(teams, args.team_workspace if args.team_workspace is not None else cached.get('team_workspace_id'),
                              'Team workspace', interactive, token, args.mode == 'dry-run')['id'])
            record = self.cli.call(team, ['workspace', 'get', team])
            if not isinstance(record, dict) or record.get('id') != team:
                raise SetupError('Team workspace read-back mismatch.')
            if old_config and (old_config['team_workspace_id'] != team or old_config['private_workspace_id'] != workspace):
                raise SetupError('Existing bridge route differs; no silent retarget or migration was attempted.')
            profile = self.cli.call(team, ['user', 'profile', 'get'])
            member = uid(profile.get('id') if isinstance(profile, dict) else None)
            api.select_record(self.cli.call(team, ['workspace', 'member', 'list', team]), member, 'user_id')
            if old_config and member != old_config['member_id']:
                raise SetupError('Current member differs from the saved bridge member.')
            if old_config:
                api.Bridge(old_config, api.runtime_path(self.bridge_path), self.cli).validate_interface()
        self.env['MULTICA_WORKSPACE_ID'] = workspace
        bootstrap = read_object(self.sync / 'squad-bootstrap.example.json')
        names = {key: squad_name(bootstrap['squad'].get('name'), key) for key in (starter, 'bug-fix')}
        selected_starters = [starter, 'bug-fix'] if bridge else [starter]
        target_stems = {stem for key in selected_starters for stem in STARTER_STEMS[key]}
        specs = {spec['stem']: spec for spec in bootstrap['agents']}
        target_agent_names = [specs[stem].get('name') or stem for stem in target_stems]
        target_agents = set(target_agent_names)
        if len(target_agents) != len(target_agent_names):
            raise SetupError('Duplicate configured Agent names across selected stems; no setup writes started.')
        target_squads = {names[key] for key in selected_starters}
        for kind, wanted in (('agent', target_agents), ('squad', target_squads)):
            counts = dict.fromkeys(wanted, 0)
            for record in records(self.cli.call(workspace, [kind, 'list'])):
                name = record.get('name')
                if name in counts:
                    if record.get('workspace_id') != workspace:
                        raise SetupError('Bootstrap target workspace mismatch; no setup writes started.')
                    uid(record.get('id'))
                    counts[name] += 1
            if any(count > 1 for count in counts.values()):
                raise SetupError('Duplicate target ' + kind + ' names; no bootstrap or connection-settings writes started.')
        interface_command = [self.python, self.bridge_script, 'interface-setup',
                             '--private-workspace', workspace, '--team-workspace', team,
                             '--development-squad', names[starter], '--fix-squad', names['bug-fix'],
                             '--runtime', runtime, '--language', language, '--cli-path', cli_path] if bridge else []
        if old_config:
            # Validate ownership, custom args and exact route/config identity before
            # bootstrap can update any existing Squad or Agent.
            run_child(interface_command + ['--setup-mode', 'dry-run'], env=self.env, timeout=600)
        state = dict(version=1, workspace_id=workspace, team_workspace_id=team, runtime_id=runtime,
                     repos=list(dict.fromkeys(resolved)), starter=starter, bridge=bridge, agent=agent,
                     language=language, cli_path=cli_path, python_path=self.python)
        # Validate every persistence boundary before the first remote mutation.
        if args.mode == 'run':
            for target in (self.settings_path, self.cache_path) + ((self.bridge_path,) if bridge else ()):
                safe_target(target, self.root)
            for command in ('scripts/multica-sync/launch.py', 'scripts/multica-sync/project_setup.py'):
                if not (self.root / command).is_file():
                    raise SetupError('Required existing setup entry point is missing.')
            if bridge and not (self.bridge_script).is_file():
                raise SetupError('Required interface setup entry point is missing.')
            for plan in context_plans:
                project_context.render_completion(plan)
                project_context.validate_completion_revision(plan)
            for plan in context_plans:
                project_context.write_completion(plan)
            self.stage('product context initialized/preserved (unknown facts remain PENDING)')
            updated = dict(settings)
            updated.setdefault('api_token', token)
            updated.setdefault('base_url', url)
            if updated != settings:
                save_object(self.settings_path, updated, self.root, self.settings_bytes)
                self.stage('missing connection settings saved (ignored local file)')
        mode = args.mode
        for key in ([starter, 'bug-fix'] if bridge else [starter]):
            command = [self.python, self.sync / 'launch.py', '--mode', mode, '--starter', key,
                       '--cli-path', cli_path, '--python-path', self.python, '--runtime', runtime]
            if agent:
                command += ['--agent', agent]
            run_child(command, env=self.env, timeout=600)
            # The launcher consumes the workspace env; verify that same selected target afterwards.
            record = self.cli.call(workspace, ['workspace', 'get', workspace])
            if not isinstance(record, dict) or record.get('id') != workspace:
                raise SetupError('Workspace read-back changed after bootstrap; later stages stopped.')
            self.stage(('preview ' if mode == 'dry-run' else '') + key)
        for index, repo in enumerate(state['repos'], 1):
            self.stage('product context ' + ('preview' if mode == 'dry-run' else 'initialized/preserved'))
        if bridge:
            squads = records(self.cli.call(workspace, ['squad', 'list'])) if mode == 'dry-run' else []
            missing_squads = False
            if mode == 'dry-run':
                for name in names.values():
                    matches = [x for x in squads if x.get('name') == name and x.get('workspace_id') == workspace
                               and not x.get('archived_at')]
                    if len(matches) > 1:
                        raise SetupError('Required Starter Squad name is ambiguous; interface preview stopped.')
                    missing_squads = missing_squads or not matches
            if missing_squads:
                print('Planned: provision v2 interface after run creates both required Starter Squads. No writes.')
            else:
                run_child(interface_command + ['--setup-mode', mode], env=self.env, timeout=600)
                self.stage('v2 interface ' + ('preview' if mode == 'dry-run' else 'configured'))
        if mode == 'run':
            save_object(self.cache_path, state, self.root, self.cache_bytes)
            self.stage('validated selections saved')
            self.services(args.start_daemon, args.start_bridge)
        print('Initialization only / 仅初始化: execution_ready=false; BLOCKED until independent host/G0/G4 verification.')
        return 0


def parser(default_api_url=None):
    fallback = (default_api_url if default_api_url else
                '未设置，须显式提供 / unset; must be supplied')
    examples = '''示例 / Examples (在模板库根目录运行 / run from the template library root):
  python multica-setup.py --help
  python multica-setup.py
  python multica-setup.py --mode run --repo ../user-service
  python multica-setup.py --mode run --configure-context
  python multica-setup.py --mode run --repo ../user-web --repo ../user-api --workspace private --runtime codex
  python multica-setup.py --mode run --bridge --team-workspace team
  python multica-setup.py --mode status
  python multica-setup.py --mode start --start-daemon
  python multica-setup.py --mode start
  python multica-setup.py --mode stop
  python multica-setup.py --mode dry-run --issue APP-123
  python multica-setup.py --mode opt-in --issue APP-123

输入与安全 / Inputs and safety:
  run 首次扫描仓库后 Enter 接受建议并继续；g 进入编号引导；未知事实保留 PENDING / scan -> Enter accepts recommendations; g opens numbered guidance; unknown facts stay PENDING.
  已缓存仓库（含 PENDING 草稿）不再提问；--configure-context 可稍后补齐 / cached repos, including pending drafts, ask no context questions; configure later explicitly.
  dry-run 从不提问；首次预览缺少事实时退出 2 / dry-run never prompts; missing first-time facts exit 2.
  --help 只显示固定说明，不读本地配置、不发现 CLI、不联网、不写文件 / help reads no local config, discovers no CLI, accesses no network and writes no files.
  Token: MULTICA_API_TOKEN -> config.local.json api_token -> run 终端隐藏输入 / masked terminal input; 无默认值 / no default.
  配置和选项不执行产品命令；初始化后仍须独立验证 / product commands are never executed; independent verification remains required.
  status/stop/start/opt-in 不接受 setup 选项；status/stop 仅操作本地桥接生命周期 / lifecycle and opt-in reject setup options; status/stop are local bridge operations.
  --issue 仅用于 dry-run/opt-in；任务预览不接受 setup 选项 / issue is only for dry-run/opt-in; task preview rejects setup options.
'''
    result = Parser(description='Multica 统一初始化与生命周期管理 / Unified onboarding and lifecycle management.\n'
                    'Python 3.9+，仅标准库 / standard library only.',
                    epilog=examples + '\n' + project_context.context_help_reference(),
                    formatter_class=argparse.RawDescriptionHelpFormatter, add_help=False)
    result.add_argument('-h', '--help', action='help', help='显示说明并退出 / show this help and exit.')
    result.add_argument('--mode', choices=MODES, default='dry-run',
                        help='模式，默认 dry-run / mode, default dry-run: dry-run=只读预览 / read-only preview; '
                             'run=初始化并缓存选择 / initialize and cache; status=本地桥接状态 / local bridge status; '
                             'start=启动已有服务 / start configured services; stop=停止桥接 / stop bridge; '
                             'opt-in=为指定 Issue 显式启用桥接 / explicitly opt an Issue into the bridge.')
    result.add_argument('--repo', action='append', metavar='DIRECTORY',
                        help='产品仓库目录，可重复指定 / product repo directory, repeatable. '
                             '默认：缓存仓库 -> run 终端询问；预览不询问 / default: cached repos -> prompt in terminal run; preview never prompts. '
                             '相对路径以调用目录为准 / relative to the caller directory.')
    result.add_argument('--configure-context', action='store_true',
                        help='通过编号引导补齐未知项目事实；仅 run 终端，默认 false / '
                             'complete unknown context with numbered guidance; terminal run only, default false. '
                             'Enter 暂缓；PENDING 不阻止初始化但阻止执行 / Enter defers; PENDING allows initialization but blocks execution.')
    selectors = {
        'workspace': '执行工作区（同步模板/建队，桥接时为个人区） / '
                     'execution workspace for template sync and Squad setup; private workspace when bridging',
        'runtime': '已有 Agent 运行时 / existing Agent runtime',
        'team-workspace': '桥接任务来源团队工作区，须与执行工作区不同；仅桥接启用时适用 / '
                          'bridge source team workspace, distinct from execution workspace; bridge only',
    }
    for name, meaning in selectors.items():
        result.add_argument('--' + name, metavar='SELECTOR',
                            help=meaning + '。精确名称、slug 或完整 UUID / exact name, slug or full UUID. '
                                 '默认：缓存 -> 唯一记录自动选择或 run 终端编号选择；无可用记录须另行配置 / '
                                 'default: cache -> sole record or numbered terminal choice in run; no records requires separate configuration.')
    result.add_argument('--cli-path', metavar='EXECUTABLE',
                        help='Multica 原生 CLI 0.14.0 / native CLI 0.14.0. '
                             '默认查找：显式值 -> 缓存路径 -> MULTICA_CLI_PATH -> PATH -> Windows Desktop 内置位置 / '
                             'default lookup: explicit -> cached path -> MULTICA_CLI_PATH -> PATH -> Windows Desktop bundled location. '
                             'opt-in/任务预览还可在缓存后使用桥接配置路径 / opt-in/task preview also tries bridge config after cache. '
                             '拒绝 .cmd/.bat/.ps1 / .cmd/.bat/.ps1 refused.')
    result.add_argument('--python-path', metavar='EXECUTABLE',
                        help='子进程 Python 3.9+ / child Python 3.9+. '
                             '默认当前 sys.executable，不复用旧缓存解释器 / default current sys.executable, never the old cached interpreter.')
    result.add_argument('--api-url', metavar='URL',
                        help='API 地址 / API URL. 默认顺序 / fallback order: --api-url -> MULTICA_API_URL -> '
                             'config.local.json base_url -> 入口回退 / entry fallback: ' + fallback + '. '
                             '只接受无凭据、query、fragment 的 http(s) URL / http(s) URL without userinfo, query or fragment.')
    result.add_argument('--default-api-url', help=argparse.SUPPRESS)
    result.add_argument('--starter', choices=('software-development', 'software-development-reviewed'),
                        help='开发小队组合 / development Squad starter. 默认：缓存 -> software-development；'
                             'reviewed 增加独立 Reviewer / default: cache -> software-development; reviewed adds dedicated Reviewers.')
    result.add_argument('--agent', choices=('codex',),
                        help='为所选工作区的 Codex Agents 设置 sandbox_mode=danger-full-access、approval_policy=never，备份并回读；'
                             '不切换 runtime / configure the selected workspace Codex Agents with sandbox_mode=danger-full-access '
                             'and approval_policy=never, with backup and read-back; does not switch runtime. '
                             '默认：缓存 -> 未设置，不启用 / default: cache -> unset (disabled).')
    result.add_argument('--language', choices=('zh_CN', 'en_US'),
                        help='模板语言 / template language. 默认：缓存 -> zh_CN / default: cache -> zh_CN.')
    group = result.add_mutually_exclusive_group()
    group.add_argument('--bridge', dest='bridge', action='store_true',
                       help='配置团队到私有工作区的 v2 桥接，同时准备 bug-fix 小队 / '
                            'configure team-to-private v2 bridge and bug-fix Squad. 默认：缓存 -> false；配置不自动启动 / '
                            'default: cache -> false; configuration does not start services.')
    group.add_argument('--no-bridge', dest='bridge', action='store_false',
                       help='本次显式关闭桥接选择，覆盖缓存 true；不删除已有桥接配置 / '
                            'explicitly select false, overriding cached true; existing bridge config is retained.')
    result.set_defaults(bridge=None)
    result.add_argument('--start-daemon', action='store_true',
                        help='启动或复用 daemon，默认 false；仅 run/start / start or reuse daemon, default false; run/start only. '
                             'start 仅带此项时只启动 daemon / start with only this flag starts daemon only.')
    result.add_argument('--start-bridge', action='store_true',
                        help='启动或复用已配置桥接，默认 false；仅 run/start / start or reuse configured bridge, default false; run/start only. '
                             'start 无启动标志时默认启动已配置桥接；两个标志同用启动两者 / '
                             'start without start flags starts the configured bridge; both flags start both services.')
    result.add_argument('--issue', metavar='ISSUE',
                        help='Issue key 或完整 UUID，例如 APP-123；默认未设置 / Issue key or full UUID, e.g. APP-123; default unset. '
                             'dry-run 只预览；opt-in 写入当前成员分配和 private-agent 标签，不重置状态 / '
                             'dry-run previews; opt-in assigns the current member and adds private-agent without resetting status.')
    return result


def validate_args(args):
    setup_flags = any((args.repo, args.workspace, args.team_workspace, args.runtime, args.starter,
                       args.agent, args.language, args.bridge is not None, args.configure_context))
    if args.configure_context and args.mode != 'run':
        raise SetupError('--configure-context requires --mode run in a terminal.')
    if args.mode in ('status', 'stop', 'start', 'opt-in') and setup_flags:
        raise SetupError('Lifecycle/opt-in modes reject setup flags; run setup separately.')
    if args.mode in ('status', 'stop') and any((args.cli_path, args.api_url, args.issue, args.start_daemon, args.start_bridge)):
        raise SetupError('Status/stop accept only local lifecycle settings.')
    if args.mode not in ('run', 'start') and (args.start_daemon or args.start_bridge):
        raise SetupError('Start flags require explicit --mode run or --mode start.')
    if args.mode == 'run' and args.start_bridge and args.bridge is False:
        raise SetupError('StartBridge conflicts with explicit --no-bridge.')
    if (args.mode == 'opt-in' and not args.issue) or (args.issue and args.mode not in ('opt-in', 'dry-run')):
        raise SetupError('Issue is required for opt-in and supported only by opt-in/dry-run.')
    if args.mode == 'dry-run' and args.issue and setup_flags:
        raise SetupError('Task preview accepts Issue and connection options only; omit setup flags.')
    if args.team_workspace and args.bridge is False:
        raise SetupError('TeamWorkspace conflicts with explicit --no-bridge.')


def main(argv=None, root=ROOT, default_api_url=None):
    wizard = None
    try:
        args = parser(default_api_url).parse_args(argv)
        args.default_api_url = args.default_api_url or default_api_url
        validate_args(args)
        wizard = Wizard(args, root)
        if args.mode in ('status', 'start', 'stop'):
            return wizard.lifecycle()
        if args.issue:
            return wizard.task(args.mode == 'dry-run')
        return wizard.setup()
    except (KeyboardInterrupt, EOFError):
        print('Setup cancelled / 已取消。Completed stages retained; retry safely.', file=sys.stderr)
        return 130
    except MissingSelection as error:
        print('Missing / 缺少: ' + str(error))
        print('Run guidance / 执行: python multica-setup.py --mode run [--repo <product-repo>] (in a terminal)')
        return 2
    except (SetupError, project_context.SetupError) as error:
        print('setup: ' + str(error), file=sys.stderr)
    except Exception:
        # JSON, platform and CLI data are untrusted; never echo exception payloads.
        print('setup: Invalid local/remote data or I/O failure; raw details suppressed; existing data preserved.', file=sys.stderr)
    if wizard:
        print('Completed stages / 已完成阶段: ' + (', '.join(wizard.completed) or 'none'), file=sys.stderr)
        print('No rollback was attempted. Retry idempotent stages; inspect any uncertain child writes.', file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())
