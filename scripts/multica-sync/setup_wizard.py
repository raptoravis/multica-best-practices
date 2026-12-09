#!/usr/bin/env python3
"""Repeatable Multica onboarding. Python 3.9+, standard library only.

All child output is untrusted and captured. Secrets travel only in child env;
setup never changes the calling shell, CLI profile, or product execution state.
Run prompts for missing settings only when stdin is a terminal; preview never prompts.
"""
import sys

if __name__ == '__main__':
    # Lazy helper imports must share this module and its controlled error types.
    sys.modules['setup_wizard'] = sys.modules[__name__]
    # Read-only entry points must not create application bytecode on first use.
    # Importing this module does not change the importing process's policy.
    sys.dont_write_bytecode = True
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')

import argparse
from datetime import datetime
import getpass
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import stat
import subprocess
from urllib.parse import urlsplit
import uuid

from starter_names import STARTER_STEMS, squad_name
from agent_args import SUPPORTED_PROVIDERS
import project_setup as project_context
import runtime_preflight
from multica_client import MulticaClient
import local_state
import project_binding
from setup_console import Console, wrap

ROOT = Path(__file__).resolve().parents[2]
MODES = ('dry-run', 'run', 'auth', 'discover', 'status', 'start', 'stop', 'flush', 'opt-in', 'bridge-config')
STAGES = {
    'product context initialized/preserved (unknown facts remain PENDING)': '项目上下文已初始化或保留；未知事实仍为 PENDING',
    'missing connection settings saved (ignored local file)': '连接设置已保存到忽略的本地文件',
    'validated selections saved': '已保存验证后的选择',
    'daemon running': 'daemon 已运行', 'bridge running': '桥接已运行', 'bridge stopped': '桥接已停止',
    'single-task bridge configured': '单任务桥接已配置', 'single-task bridge preview': '单任务桥接预览完成',
    'Project and product repositories verified': 'Project 与产品仓库关联已回读核验',
    'product context initialized/preserved': '项目上下文已初始化或保留',
    'product context preview': '项目上下文预览完成',
    'opt-in label ensured': 'opt-in 标签已就绪', 'task member assigned (no-start)': '已分配成员，未启动任务',
    'opt-in label added': '已添加 opt-in 标签', 'task opt-in verified': '已验证任务 opt-in',
}


OPERATION_NAMES = {
    'cleanup resource lookup': '清理资源查询', 'cleanup deletion': '资源清理',
    'cleanup reference lookup': '清理引用检查',
    'workspace discovery': '工作区发现', 'CLI version check': 'CLI 版本检查',
    'runtime discovery': '运行时发现', 'workspace lookup': '工作区查询',
    'agent discovery': 'Agent 发现', 'agent lookup': 'Agent 查询',
    'agent update': 'Agent 更新', 'agent creation': 'Agent 创建',
    'squad discovery': 'Squad 发现', 'squad lookup': 'Squad 查询',
    'user profile lookup': '当前用户查询', 'workspace membership lookup': '工作区成员资格查询',
    'authentication status': '认证状态查询', 'daemon status': 'daemon 状态查询', 'daemon start': 'daemon 启动',
    'task lookup': '任务查询', 'opt-in label discovery': 'opt-in 标签发现',
    'opt-in label creation': 'opt-in 标签创建', 'task assignment': '任务分配',
    'task label addition': '任务标签添加', 'bridge status': '桥接状态查询',
    'bridge service start': '桥接服务启动', 'bridge service stop': '桥接服务停止',
    'bridge service flush': '桥接立即同步',
    'Python interpreter probe': 'Python 解释器验证', 'Starter bootstrap': 'Starter 建队',
    'Starter preview': 'Starter 预览', 'bridge interface preflight': '桥接接口预检',
    'bridge interface configuration': '桥接接口配置', 'bridge interface preview': '桥接接口预览',
    'single-task bridge preview': '单任务桥接预览', 'single-task bridge configuration': '单任务桥接配置',
    'single-task configuration preview': '单任务配置预览', 'single-task configuration apply': '单任务配置刷新',
    'native operation': '原生 CLI 操作', 'setup helper': '设置子步骤',
    'project discovery': 'Project 发现', 'project lookup': 'Project 查询',
    'project creation': 'Project 创建', 'project resource discovery': 'Project 仓库资源查询',
    'project resource creation': 'Project 仓库资源关联',
}
NATIVE_OPERATIONS = {
    ('project', 'list'): 'project discovery', ('project', 'get'): 'project lookup',
    ('project', 'create'): 'project creation', ('project', 'resource', 'list'): 'project resource discovery',
    ('project', 'resource', 'add'): 'project resource creation',
    ('workspace', 'list'): 'workspace discovery', ('--version',): 'CLI version check',
    ('runtime', 'list'): 'runtime discovery', ('workspace', 'get'): 'workspace lookup',
    ('agent', 'list'): 'agent discovery', ('agent', 'get'): 'agent lookup',
    ('agent', 'update'): 'agent update', ('agent', 'create'): 'agent creation',
    ('squad', 'list'): 'squad discovery', ('squad', 'get'): 'squad lookup',
    ('skill', 'get'): 'cleanup resource lookup', ('skill', 'delete'): 'cleanup deletion',
    ('skill', 'list'): 'cleanup resource lookup',
    ('agent', 'archive'): 'cleanup deletion', ('squad', 'delete'): 'cleanup deletion',
    ('squad', 'member', 'list'): 'cleanup reference lookup',
    ('agent', 'skills', 'list'): 'cleanup reference lookup',
    ('user', 'profile', 'get'): 'user profile lookup',
    ('workspace', 'member', 'list'): 'workspace membership lookup',
    ('auth', 'status'): 'authentication status', ('daemon', 'status'): 'daemon status',
    ('daemon', 'start'): 'daemon start', ('issue', 'get'): 'task lookup',
    ('label', 'list'): 'opt-in label discovery', ('label', 'create'): 'opt-in label creation',
    ('issue', 'assign'): 'task assignment', ('issue', 'label', 'add'): 'task label addition',
}


class SetupError(Exception):
    """Only fixed, credential-free diagnostics may be presented to the user."""


class ChildError(SetupError):
    """Controlled operation and category; never child-provided diagnostics."""
    def __init__(self, operation, category, code=None):
        self.operation, self.category, self.code = operation, category, code
        super().__init__(operation + ': ' + category)

    def diagnostic(self, console):
        categories = {
            'authentication': ('认证被拒绝（凭据无效、过期或无权限）。请提供有效 API Token，并检查账户权限。',
                               'Authentication rejected (invalid, expired or forbidden credentials). Supply a valid API Token and check account permissions.'),
            'network': ('网络连接失败。请检查 API 地址、网络及代理后重试。',
                        'Network connection failed. Check the API URL, network and proxy, then retry.'),
            'not-found': ('目标不存在。请检查所选工作区及资源是否仍可访问。',
                          'Target not found. Check that the selected workspace and resource still exist and are accessible.'),
            'validation': ('请求校验失败。请检查所选配置与原生 CLI 版本。',
                           'Request validation failed. Check selected settings and the native CLI version.'),
            'timeout': ('操作超时。请检查连接后安全重试；写入操作的结果可能需要核查。',
                        'Operation timed out. Check the connection and retry safely; any write outcome may need inspection.'),
            'unavailable': ('无法启动程序。请检查可执行文件路径与权限。',
                            'Could not start the executable. Check its path and permissions.'),
            'invalid-data': ('返回的数据不是有效 UTF-8 或 JSON；原始输出已隐藏。',
                             'Returned invalid UTF-8 or JSON; raw output suppressed.'),
            'command': ('子命令失败；原始输出已隐藏。后续阶段已停止，请安全重试并核查未确认的写入。',
                        'Child command failed; raw output suppressed. Later stages stopped; retry safely and inspect uncertain writes.'),
        }
        operation = self.operation if console.language == 'en' else OPERATION_NAMES.get(self.operation, '原生 CLI 操作')
        code = (' (exit %d)' % self.code) if self.code is not None else ''
        if self.operation == 'bridge status' and self.category == 'command':
            return operation + code + ': ' + console.text(
                '任务状态查询失败；原始输出已隐藏。请检查本地桥接配置和运行记录。',
                'Task status query failed; raw output suppressed. Check local bridge configuration and journal.')
        return operation + code + ': ' + console.text(*categories[self.category])


class MissingSelection(SetupError):
    """An omitted first-time preview selection is an unmet prerequisite."""


class Parser(argparse.ArgumentParser):
    def format_help(self):
        result = wrap(super().format_help(), self._get_formatter()._width)
        if getattr(self, 'output_locale', 'en') == 'chs':
            result = result.replace('usage: ', '用法: ', 1).replace('\noptions:', '\n选项:').replace('\noptional arguments:', '\n选项:')
        return result + '\n'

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
    if current is not None and json.loads(current.decode('utf-8-sig')) == value:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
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


def run_child(command, env=None, accepted=(0,), json_output=False, timeout=120, cwd=None, operation='setup helper', native=False):
    try:
        result = subprocess.run([str(x) for x in command], env=env, cwd=cwd,
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except subprocess.TimeoutExpired:
        raise ChildError(operation, 'timeout') from None
    except OSError:
        raise ChildError(operation, 'unavailable') from None
    if result.returncode not in accepted:
        category = {2: 'network', 3: 'authentication', 4: 'not-found', 5: 'validation'}.get(result.returncode, 'command') if native else 'command'
        raise ChildError(operation, category, result.returncode)
    try:
        output = result.stdout.decode('utf-8-sig', errors='strict' if json_output else 'replace')
        return json.loads(output) if json_output else output
    except (UnicodeError, ValueError):
        raise ChildError(operation, 'invalid-data') from None


SHIM_SUFFIXES = ('.cmd', '.bat', '.ps1')


def executable(value, label):
    found = (str(Path(value).resolve()) if value and Path(value).is_file() and os.access(value, os.X_OK)
             else shutil.which(value) if value else None)
    if not found or Path(found).suffix.lower() in SHIM_SUFFIXES:
        raise SetupError(label + ' executable not found; supply its explicit path.')
    return str(Path(found).resolve())


def _which_native(name):
    found = shutil.which(name)
    if found and Path(found).suffix.lower() not in SHIM_SUFFIXES:
        return found
    if os.name == 'nt' and found:
        for directory in os.environ.get('PATH', '').split(os.pathsep):
            if not directory:
                continue
            candidate = shutil.which(name, path=directory)
            if candidate and Path(candidate).suffix.lower() not in SHIM_SUFFIXES:
                return candidate
    return None


def native_cli(value=None):
    explicit = value or os.environ.get('MULTICA_CLI_PATH')
    selected = explicit or _which_native('multica')
    if not selected and not explicit and os.name == 'nt' and os.environ.get('LOCALAPPDATA'):
        selected = str(Path(os.environ['LOCALAPPDATA']) /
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
                         env=self.env, json_output=not raw, timeout=60, native=True,
                         operation=NATIVE_OPERATIONS.get(tuple(args[:3]),
                             NATIVE_OPERATIONS.get(tuple(args[:2]),
                                 NATIVE_OPERATIONS.get(tuple(args[:1]), 'native operation'))))


    def check_version(self, workspace=None):
        version = self.call(workspace, ['--version'], raw=True)
        match = re.match(r'^multica\s+v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?(?:\s|$)', version)
        core = tuple(int(part) for part in match.groups()[:3]) if match else None
        if core is None or core < (0, 14, 0) or (core == (0, 14, 0) and match.group(4)):
            raise SetupError('Multica CLI >=0.14.0 is required. Upgrade the CLI or specify --cli-path.')



def records(value):
    if not isinstance(value, list) or any(not isinstance(x, dict) for x in value):
        raise SetupError('Malformed discovery list; raw output suppressed.')
    return value


def select(values, selector, label, interactive=False, secret=None, preview=False, console=None):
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
        raise SetupError(label + ' requires an exact selector for unattended use; query --mode discover and pass the selected target.')
    if not values:
        raise SetupError(label + ' has no available records; configure it separately.')
    ui = console or Console('en')
    guidance = {
        'Workspace': ('选择执行工作区，用于同步模板和建队；桥接时为个人区。',
                      'Choose the execution workspace receiving Agents, Skills and Squads; private when bridging.'),
        'Runtime': ('选择执行 Agent 的已有运行时。', 'Choose an existing runtime that executes Agents.'),
        'Team workspace': ('选择桥接任务来源团队工作区，须与执行区不同。',
                           'Choose the bridge task source team workspace, distinct from execution workspace.'),
    }
    ui.say(*guidance.get(label, ('选择已有记录。', 'Choose an existing record.')))
    ui.say('输入下列编号；无默认值，Enter 无效；q 取消。', 'Enter a listed number; no default, Enter is invalid; q cancels.')
    for index, record in enumerate(values, 1):
        name = str(record.get('name') or record.get('slug') or '')
        tokens = [secret] if isinstance(secret, str) else secret or []
        for token in sorted({value for value in tokens if isinstance(value, str) and value}, key=len, reverse=True):
            name = name.replace(token, '[redacted]')
        name = ''.join(x for x in name[:100] if x.isprintable())
        ui.print('  %d. %s' % (index, name))
        ui.print('     ' + uid(record['id']))
    while True:
        raw = ui.prompt('选择编号（q 取消）: ', 'Number (q to cancel): ').strip()
        if raw.lower() == 'q':
            raise KeyboardInterrupt()
        try:
            answer = int(raw)
            if 1 <= answer <= len(values):
                return values[answer - 1]
        except ValueError:
            pass
        ui.say('请输入 1 到 %d 的编号，或 q。' % len(values), 'Enter a number from 1 to %d, or q.' % len(values))


def load_bridge_module(root):
    path = root / 'scripts/multica-bridge/bridge.py'
    spec = importlib.util.spec_from_file_location('multica_setup_bridge', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Wizard:
    def __init__(self, args, root=ROOT):
        self.args, self.root = args, root
        self.console = Console(getattr(args, 'output_lang', 'chs'))
        self.replaced_token = False
        self.used_tokens = []
        self.discovery_complete = False
        self.sync = root / 'scripts/multica-sync'
        self.cache_dir = root / '.cache'
        self.settings_path = self.cache_dir / 'config.local.json'
        self.legacy_settings_path = self.sync / 'config.local.json'
        self.cache_path = self.cache_dir / 'setup.local.json'
        self.preflight_path = self.cache_dir / 'preflight.local.json'
        self.legacy_cache_path = self.sync / 'setup.local.json'
        self.legacy_preflight_path = self.sync / 'preflight.local.json'
        self.bridge_path = self.cache_dir / 'bridge.local.json'
        self.legacy_bridge_path = root / 'scripts/multica-bridge/config.local.json'
        self.bridge_script = root / 'scripts/multica-bridge/bridge.py'
        self.completed = []
        self.env = os.environ.copy()
        # Only this invocation's explicit setup run may collect creation receipts.
        self.env.pop('MULTICA_SETUP_TRACK_CREATES', None)
        self.env['PYTHONDONTWRITEBYTECODE'] = '1'
        self.env['PYTHONUTF8'] = '1'
        self.env['PYTHONIOENCODING'] = 'utf-8'
        self.python = sys.executable

    def stage(self, name):
        self.completed.append(name)
        translated = '已预览 ' + name[8:] if name.startswith('preview ') else STAGES.get(name, name)
        self.console.say('[OK] ' + translated, '[OK] ' + name)

    def cache(self):
        safe_target(self.cache_path, self.root)
        safe_target(self.legacy_cache_path, self.root)
        self.cache_bytes = self.cache_path.read_bytes() if self.cache_path.exists() else None
        self.legacy_cache_bytes = self.legacy_cache_path.read_bytes() if self.legacy_cache_path.exists() else None
        if (self.cache_bytes is not None and self.legacy_cache_bytes is not None
                and self.cache_bytes != self.legacy_cache_bytes
                and read_object(self.cache_path) != read_object(self.legacy_cache_path)):
            raise SetupError('Current and legacy setup caches differ; reconcile them or use --cleancache.')
        source = self.cache_path if self.cache_bytes is not None else self.legacy_cache_path
        if self.cache_bytes is None and self.legacy_cache_bytes is None:
            return {}
        data = read_object(source)
        optional_keys = {'project_id', 'repo_urls', 'agent_intake', 'intake_runtime_id'}
        base_keys = {'version', 'workspace_id', 'team_workspace_id', 'runtime_id', 'repos', 'starter',
                     'bridge', 'language', 'cli_path', 'python_path'}
        has_provider = 'provider' in data
        has_legacy_agent = 'agent' in data
        if has_provider == has_legacy_agent:
            raise SetupError('Invalid setup cache schema; existing selections were not reset.')
        if has_legacy_agent:
            if data['agent'] not in (None, 'codex'):
                raise SetupError('Invalid setup cache schema; existing selections were not reset.')
            data = dict(data)
            data['provider'] = data.pop('agent')
        keys = base_keys | {'provider'}
        if (set(data) - optional_keys != keys
                or type(data['version']) is not int or data['version'] != 1
                or type(data['bridge']) is not bool or data['provider'] not in (None,) + SUPPORTED_PROVIDERS
                or data['starter'] not in ('software-development', 'software-development-reviewed')
                or data['language'] not in ('zh_CN', 'en_US') or not isinstance(data['repos'], list)
                or not data['repos'] or any(not printable(x) or not Path(x).is_absolute() for x in data['repos'])
                or any(not printable(data[x]) or not Path(data[x]).is_absolute() for x in ('cli_path', 'python_path'))):
            raise SetupError('Invalid setup cache schema; existing selections were not reset.')
        if 'agent_intake' in data and type(data['agent_intake']) is not bool:
            raise SetupError('Invalid cached Agent intake choice.')
        if data.get('intake_runtime_id') is not None:
            uid(data['intake_runtime_id'])
        for field in ('workspace_id', 'runtime_id'):
            uid(data[field])
        if data.get('project_id') is not None:
            uid(data['project_id'])
        if 'repo_urls' in data and (not isinstance(data['repo_urls'], list) or len(data['repo_urls']) != len(data['repos'])
                                   or any(not isinstance(x, str) or not x or project_binding.github_url(x) != x for x in data['repo_urls'])):
            raise SetupError('Invalid cached repository URLs; existing selections were preserved.')
        if data['team_workspace_id'] is not None:
            uid(data['team_workspace_id'])
        if data['bridge'] and (not data['team_workspace_id'] or data['team_workspace_id'] == data['workspace_id']):
            raise SetupError('Invalid cached bridge workspace pair.')
        return data

    def retire_cache(self, path, original):
        """Remove a legacy cache only after its replacement has been saved."""
        safe_target(path, self.root)
        if (path.read_bytes() if path.exists() else None) != original:
            raise SetupError('Legacy cache changed concurrently; existing data was preserved.')
        if original is not None:
            path.unlink()

    def connection(self, prompt=False):
        safe_target(self.settings_path, self.root)
        source = local_state.read_path(self.settings_path, self.legacy_settings_path, self.root)
        self.settings_bytes = self.settings_path.read_bytes() if self.settings_path.exists() else None
        self.legacy_settings_bytes = self.legacy_settings_path.read_bytes() if self.legacy_settings_path.exists() else None
        settings = {}
        if source.exists():
            settings = read_object(source)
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
        self.token_source = 'environment' if self.env.get('MULTICA_API_TOKEN') else 'saved' if settings.get('api_token') else 'input'
        if not token and prompt:
            self.console.say('请从 Multica 账户获取 API Token；输入隐藏，无默认值。q 取消。',
                             'Obtain an API Token from your Multica account. Input is masked; no default. q cancels.')
            token = self.read_token()
        if token and (not isinstance(token, str) or not token.strip() or not all(x.isprintable() for x in token)):
            raise SetupError('Invalid API Token; no credential value was displayed.')
        if token:
            self.used_tokens.append(token)
        if token and url:
            self.env.update(MULTICA_API_TOKEN=token, MULTICA_TOKEN=token,
                            MULTICA_API_URL=url.rstrip('/'), MULTICA_SERVER_URL=url.rstrip('/'))
        return settings, token, url.rstrip('/')

    def migrate_local(self):
        """Explicit run only: preserve and relocate all repo-owned local data."""
        for path, original in ((self.settings_path, self.settings_bytes), (self.legacy_settings_path, self.legacy_settings_bytes)):
            if (path.read_bytes() if path.exists() else None) != original:
                raise SetupError('Local settings changed concurrently; retry without resetting existing data.')
        for name in ('config.local.json', 'config.local.env', 'squad-bootstrap.json', 'setup-owned.local.json'):
            local_state.migrate_file(self.cache_dir / name, self.sync / name, self.root)
        local_state.migrate_bridge(self.bridge_path, self.legacy_bridge_path, self.root)
        local_state.migrate_intake(self.cache_dir / 'issue-intake', self.sync / 'issue-intake', self.root)
        for path in self.legacy_bridge_path.parent.glob('config.reset-*.runtime'):
            local_state.migrate_directory(self.cache_dir / 'backups' / path.name, path, self.root)
        self.settings_bytes = self.settings_path.read_bytes() if self.settings_path.exists() else None

    def read_token(self, replacement=False):
        while True:
            prompt = self.console.text('替换 API Token（隐藏输入，q 取消）: ' if replacement else 'Multica API Token（隐藏输入，q 取消）: ',
                                       'Replacement API Token (masked, q to cancel): ' if replacement else 'Multica API Token (masked, q to cancel): ')
            token = getpass.getpass(prompt)
            if token.lower() == 'q':
                raise KeyboardInterrupt()
            if token and token.strip() and all(x.isprintable() for x in token):
                return token
            self.console.say('Token 不能为空或含控制字符。', 'Token must be nonempty and contain no control characters.')

    def preflight_call(self, workspace, args, interactive):
        # Only initial discovery may change credentials, before any selected identity.
        may_replace = (interactive and not self.discovery_complete and workspace is None
                       and list(args) == ['workspace', 'list'])
        while True:
            try:
                result = self.cli.call(workspace, args)
                if workspace is None and list(args) == ['workspace', 'list']:
                    self.discovery_complete = True
                return result
            except ChildError as error:
                if error.category != 'authentication' or not may_replace:
                    raise
                self.console.print(error.diagnostic(self.console))
                origin = urlsplit(self.env['MULTICA_API_URL'])
                self.console.item(self.console.text('API 来源', 'API origin'), origin.scheme + '://' + origin.netloc)
                self.console.say('尚未开始设置写入；可更换 Token 后重试当前查询。',
                                 'No setup writes started. Replace the Token to retry this query.')
                token = self.read_token(replacement=True)
                self.used_tokens.append(token)
                self.env.update(MULTICA_API_TOKEN=token, MULTICA_TOKEN=token)
                self.replaced_token = True
                if self.token_source == 'environment':
                    self.console.say('本次仅更换子进程凭据；调用终端中的旧 MULTICA_API_TOKEN 仍需自行更新。',
                                     'The child credential is replaced for this run. Update the stale MULTICA_API_TOKEN in your calling terminal separately.')

    def bridge_config(self, required=False):
        api = load_bridge_module(self.root)
        path = local_state.read_path(self.bridge_path, self.legacy_bridge_path, self.root)
        safe_target(path, self.root)
        if not path.exists():
            if required or any((api.runtime_path(p) / 'state.json').exists() for p in (self.bridge_path, self.legacy_bridge_path)):
                raise SetupError('Bridge config is missing; existing state was preserved. Run explicit setup first.')
            return api, None
        config = api.config_load(path)
        # Single-task bridge configuration validated by config_load above.
        api.Bridge(config, api.runtime_path(path), None)
        return api, config

    def credentials(self):
        """Authenticate without entering product or target-selection questions."""
        interactive = self.args.mode == 'auth' and stdin_terminal()
        settings, token, url = self.connection(prompt=interactive)
        if not token or not url:
            raise SetupError('API credentials are missing; use --mode auth in a local terminal.')
        self.cli = CLI(native_cli(self.args.cli_path), self.env)
        self.cli.check_version()
        workspaces = records(self.preflight_call(None, ['workspace', 'list'], interactive))
        for item in workspaces:
            uid(item.get('id'))
        return settings, url, workspaces

    def auth(self):
        settings, url, _ = self.credentials()
        # Reuse the existing migration/conflict guards before any local write.
        self.migrate_local()
        updated = dict(settings, api_token=self.env['MULTICA_API_TOKEN'], base_url=url)
        if updated != settings or not self.settings_path.exists():
            save_object(self.settings_path, updated, self.root, self.settings_bytes)
        self.console.say('API Token 已验证并保存。请返回 coding agent 继续设置；工作区和 runtime 在对话中选择。',
                         'API Token verified and saved. Return to your coding agent to continue; choose workspace and runtime in chat.')
        return 0

    def discover(self):
        """Read-only, credential-free candidate data for the host skill."""
        _, _, workspaces = self.credentials()
        def public(values):
            result = []
            for value in values:
                item = {'id': uid(value.get('id'))}
                for key in ('name', 'slug', 'provider'):
                    if isinstance(value.get(key), str):
                        text = value[key]
                        for token in sorted(set(self.used_tokens), key=len, reverse=True):
                            text = text.replace(token, '[redacted]')
                        item[key] = ''.join(c for c in text[:200] if c.isprintable())
                result.append(item)
            return result
        result = {'workspaces': public(workspaces)}
        if self.args.workspace is not None:
            workspace = uid(select(workspaces, self.args.workspace, 'Workspace')['id'])
            value = self.cli.call(workspace, ['workspace', 'get', workspace])
            if not isinstance(value, dict) or value.get('id') != workspace:
                raise SetupError('Selected workspace read-back mismatch; no setup writes started.')
            runtimes = records(self.cli.call(workspace, ['runtime', 'list']))
            runtimes = [x for x in runtimes if not x.get('archived_at') and x.get('workspace_id') in (None, workspace)]
            result.update(workspace_id=workspace, runtimes=public(runtimes))
        print(json.dumps(result, ensure_ascii=False))
        return 0

    def bridge_status(self):
        path = local_state.read_path(self.bridge_path, self.legacy_bridge_path, self.root)
        safe_target(path, self.root)
        value = run_child([self.python, self.bridge_script, 'status', '--config', path,
                           '--output', 'json'], json_output=True, env=self.env, operation='bridge status')
        if not isinstance(value, dict) or type(value.get('running')) is not bool:
            raise SetupError('Invalid local bridge status; no service was started.')
        return value

    def bridge_health(self, config_path=None):
        path = config_path or local_state.read_path(self.bridge_path, self.legacy_bridge_path, self.root)
        health_file = path.with_suffix('.runtime') / 'health.json'
        if not health_file.exists():
            return None
        try:
            value = json.loads(health_file.read_text(encoding='utf-8-sig'))
        except (OSError, ValueError, UnicodeError):
            return None
        return value if isinstance(value, dict) else None

    def show_bridge_status(self, status, health):
        ui = self.console
        running = status.get('running')
        abnormal = health and health.get('status') in ('error', 'crashed')
        if running is None:
            ui.say('桥接: 状态未知（无法确认进程是否运行）', 'Bridge: unknown (process state unavailable)')
        elif running:
            degraded = health and health.get('status') == 'degraded'
            ui.say('桥接: 运行中' + ('（异常）' if abnormal else '（部分任务受阻）' if degraded else ''),
                   'Bridge: running' + (' (unhealthy)' if abnormal else ' (some tasks held)' if degraded else ''))
        else:
            crashed = health and health.get('status') == 'crashed'
            ui.say('桥接: 已停止' + ('（异常退出）' if crashed else '（异常）' if abnormal else ''),
                   'Bridge: stopped' + (' (crashed)' if crashed else ' (unhealthy)' if abnormal else ''))
        if isinstance(status.get('pending'), int) and isinstance(status.get('synced'), int):
            ui.say('任务计数: 待处理 %d / 已同步 %d' % (status['pending'], status['synced']),
                   'Tasks: pending %d / synced %d' % (status['pending'], status['synced']))
        if not health:
            return
        state_name = health.get('status')
        if isinstance(state_name, str) and state_name:
            ui.say('健康状态: ' + state_name, 'Health: ' + state_name)
        held = health.get('task_warnings')
        if type(held) is int and held > 0:
            ui.say('受阻任务: %d；原映射保留，其他任务继续。请核对任务是否存在及访问权限；每 5 分钟复查，flush 可立即复查。' % held,
                   'Held tasks: %d; journals retained, other tasks continue. Check existence/access; retry every five minutes or flush now.' % held)
        heartbeat = health.get('last_heartbeat_at')
        if isinstance(heartbeat, str) and heartbeat:
            try:
                parsed = datetime.fromisoformat(heartbeat[:-1] + '+00:00' if heartbeat.endswith('Z') else heartbeat)
                if parsed.tzinfo is not None:
                    heartbeat = parsed.astimezone().isoformat()
            except (ValueError, OverflowError, OSError):
                pass  # Preserve unreadable legacy timestamps in diagnostic output.
            ui.say('最近心跳: ' + heartbeat, 'Last heartbeat: ' + heartbeat)
        failures = health.get('consecutive_failures')
        if isinstance(failures, int) and failures > 0:
            ui.say('连续失败次数: %d' % failures, 'Consecutive failures: %d' % failures)
        last_error = health.get('last_error')
        if isinstance(last_error, str) and last_error.strip():
            ui.say('最近错误: ' + last_error.strip(), 'Last error: ' + last_error.strip())

    def failed_bridge_status(self, path):
        # Process locking is independent of configuration and task-journal validity.
        # Never infer liveness from an old health snapshot or a PID file.
        running, health = None, None
        try:
            if path is not None:
                safe_target(path, self.root)
                runtime = path.with_suffix('.runtime')
                safe_target(runtime / 'process.lock', self.root)
                api = load_bridge_module(self.root)
                running = api.is_running(runtime) if (runtime / 'process.lock').exists() else False
                health = self.bridge_health(path)
        except (OSError, SetupError, local_state.LocalStateError):
            pass
        self.show_bridge_status({'running': running}, health)
        self.console.say('任务状态: 查询失败，计数不可用。', 'Tasks: query failed; counts unavailable.')
        sys.stdout.flush()

    def services(self, daemon=False, bridge=False, foreground=False):
        # Check local state before any connection settings or native CLI call.
        status = self.bridge_status() if bridge else None
        if bridge and foreground and status['running']:
            raise SetupError('Bridge is already running; run --mode stop before starting with --foreground.')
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
            self.console.say('仅 daemon 进程已就绪；工作区监控、模型认证和执行仍 UNVERIFIED。', 'Daemon process only: selected-workspace monitoring, model authentication and execution remain UNVERIFIED.')
        if bridge:
            if foreground:
                local_state.migrate_bridge(self.bridge_path, self.legacy_bridge_path, self.root)
                self.console.say('正在前台启动桥接（持续输出心跳；按 Ctrl+C 停止）...',
                                 'Starting bridge in foreground (streaming heartbeats; press Ctrl+C to stop)...')
                command = [str(self.python), str(self.bridge_script), 'run', '--config', str(self.bridge_path),
                           '--cli-path', str(self.cli.path)]
                try:
                    result = subprocess.run(command, env=self.env)
                except KeyboardInterrupt:
                    self.stage('bridge stopped')
                    return
                except OSError:
                    raise ChildError('bridge service start', 'unavailable') from None
                if result.returncode not in (0, 130):
                    raise ChildError('bridge service start', 'command', result.returncode)
                self.stage('bridge stopped')
                return
            if not status['running']:
                local_state.migrate_bridge(self.bridge_path, self.legacy_bridge_path, self.root)
                self.console.say('正在启动桥接并校验远端绑定，请稍候...',
                                 'Starting bridge and validating remote bindings; please wait...')
                sys.stdout.flush()
                run_child([self.python, self.bridge_script, 'start', '--config', self.bridge_path,
                           '--cli-path', self.cli.path], env=self.env, timeout=600, operation='bridge service start')
            self.stage('bridge running')
            self.console.say('桥接已在后台运行（异常时将记录 health.json 并发送系统通知；可用 --mode status 查看心跳，或加 --foreground 前台运行）。',
                             'Bridge running in background (failures record health.json and send desktop notifications; check --mode status or pass --foreground for live heartbeats).')

    def project_report(self, plan, index):
        ui = self.console
        required = [key for key in plan['missing'] if key in project_context.REQUIRED_CONTEXT]
        ui.section('仓库 #%d 上下文' % index, 'Repo #%d context' % index)
        for key, source in plan.get('sources', {}).items():
            if key in plan['values']:
                ui.item(key, plan['values'][key])
                ui.print('    ' + source)
        if plan.get('warnings'):
            ui.say('静态扫描存在覆盖限制或候选歧义；相关必需项仍须确认。',
                   'Static scanning has coverage limits or ambiguous candidates; affected required facts need confirmation.')
        if required:
            ui.say('开工前待确认:', 'Pending before execution:')
            for key in required:
                ui.print('  - ' + project_context.onboarding_label(key, ui))
        optional = sum(key in project_context.OPTIONAL_CONTEXT for key in plan['missing'])
        if optional:
            ui.say('高级可选信息暂缓: %d' % optional, 'Advanced optional details deferred: %d' % optional)
        ui.say('上下文: ' + ('PENDING/BLOCKED' if required else '已声明'),
               'Context: ' + ('PENDING/BLOCKED' if required else 'declared'))
    def lifecycle(self):
        args = self.args
        # Local lifecycle commands never read credentials or setup selections.
        if args.mode in ('status', 'stop', 'flush'):
            if args.mode == 'status':
                path = None
                try:
                    path = local_state.read_path(self.bridge_path, self.legacy_bridge_path, self.root)
                    status = self.bridge_status()
                except (SetupError, local_state.LocalStateError):
                    self.failed_bridge_status(path)
                    raise
                self.show_bridge_status(status, self.bridge_health(path))
            else:
                path = local_state.read_path(self.bridge_path, self.legacy_bridge_path, self.root)
                safe_target(path, self.root)
                run_child([self.python, self.bridge_script, args.mode, '--config', path], env=self.env, operation='bridge service ' + args.mode)
                if args.mode == 'flush':
                    self.console.say('已请求立即同步；当前同步结束后会立即处理，不等待轮询间隔。',
                                     'Immediate sync requested; runs after any current cycle without waiting for the poll interval.')
                else:
                    self.console.say('已请求停止桥接。', 'Bridge stop requested.')
            return 0
        bridge = args.start_bridge or not args.start_daemon
        if args.foreground and not bridge:
            raise SetupError('--foreground requires starting the bridge.')
        status = self.bridge_status() if bridge else None
        if bridge and status['running'] and not args.start_daemon:
            if args.foreground:
                raise SetupError('Bridge is already running; run --mode stop before starting with --foreground.')
            self.console.say('桥接已运行，已复用。', 'Bridge already running; reused.')
            return 0
        _, token, _ = self.connection()
        if not token or not self.env.get('MULTICA_API_URL'):
            raise SetupError('API Token/URL missing; use --mode run in a terminal or connection environment variables.')
        cached = self.cache()  # start can reuse only executable selections, never bootstrap.
        self.python = executable(args.python_path or sys.executable, 'Python')
        self.cli = CLI(native_cli(args.cli_path or cached.get('cli_path')), self.env)
        self.cli.check_version()
        self.services(args.start_daemon, bridge, foreground=args.foreground)
        return 0

    def task(self, preview=False):
        api, config = self.bridge_config(required=True)
        args = self.args
        cached = self.cache()
        _, token, url = self.connection()
        if not token or not url:
            if preview:
                self.console.say('缺少 API Token；请在终端 --mode run 或配置 MULTICA_API_TOKEN。', 'Missing API Token. Use --mode run in a terminal or MULTICA_API_TOKEN.')
                return 2
            raise SetupError('API Token missing; use --mode run in a terminal or MULTICA_API_TOKEN.')
        self.cli = CLI(native_cli(args.cli_path or cached.get('cli_path') or config.get('cli_path')), self.env)
        c, cli = config, self.cli
        bridge_path = local_state.read_path(self.bridge_path, self.legacy_bridge_path, self.root)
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
            api.Bridge(c, api.runtime_path(bridge_path), cli).validate()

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
            if api.identity(api.config_load(bridge_path)) != api.identity(c):
                raise SetupError('Bridge routing changed concurrently; opt-in stopped.')
            identity()
            record = api.issue_record(cli.call(workspace, ['issue', 'get', issue_id]), workspace, issue_id)
            if record['status'] not in api.ACTIVE or record['status'] != initial_status:
                raise SetupError('Task status is terminal, unsupported or changed; status was not reset.')
            owner = (record.get('assignee_type'), record.get('assignee_id'))
            allowed = ((None, None), ('', None), ('member', c['member_id']))
            if c.get('intake_agent_id'):
                allowed += (('agent', c['intake_agent_id']),)
            if owner not in allowed:
                raise SetupError('Task belongs to another owner; no task was stolen.')
            return record

        fresh()

        if c.get('intake_agent_id'):
            if preview:
                self.console.say('只读预览：将任务指派给接单 Agent，保留标签与状态。未写入。',
                                 'Dry-run: assign the intake Agent without changing labels/status. No writes.')
                return 0
            if not api.eligible(fresh(), c):
                cli.call(workspace, ['issue', 'assign', issue_id, '--to-id', c['intake_agent_id'], '--no-start'])
            if not api.eligible(fresh(), c):
                raise SetupError('Intake assignment read-back failed; partial changes retained.')
            self.stage('task opt-in verified')
            return 0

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
            self.console.say('只读预览：验证任务与标签，以 --no-start 分配成员，最后添加标签。未写入。', 'Dry-run: validate task, ensure configured label, assign member with --no-start, add label last. No writes.')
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

    def run_hint(self):
        """Resume the same setup intent without optional-argument notation."""
        command = ['python', 'multica-setup.py', '--mode', 'run']
        for name in ('repo', 'workspace', 'runtime', 'team_workspace', 'starter',
                     'provider', 'language', 'cli_path', 'python_path', 'api_url', 'project', 'repo_url'):
            value = getattr(self.args, name)
            for item in value if isinstance(value, list) else [value]:
                if item is not None:
                    # Never echo a credential accidentally repeated in a selector.
                    if any(token in str(item) for token in self.used_tokens if token):
                        continue
                    command.extend(['--' + name.replace('_', '-'), str(item)])
        if self.args.bridge is not None:
            command.append('--bridge' if self.args.bridge else '--no-bridge')
        if self.args.agent_intake is not None:
            command.append('--agent-intake' if self.args.agent_intake else '--no-agent-intake')
        if self.args.intake_runtime:
            command.extend(['--intake-runtime', self.args.intake_runtime])
        for name in ('start_daemon', 'start_bridge'):
            if getattr(self.args, name):
                command.append('--' + name.replace('_', '-'))
        if self.args.non_interactive:
            command.append('--non-interactive')
        if self.console.language == 'en':
            command.extend(['--output-lang', 'en'])
        # Windows examples run in PowerShell; POSIX examples run in a shell.
        quote = (lambda value: "'" + value.replace("'", "''") + "'"
                 if not re.fullmatch(r'[A-Za-z0-9_./:=+-]+', value) else value) if os.name == 'nt' else shlex.quote
        self.console.command(' '.join(quote(value) for value in command))

    def next_steps(self, names, bridge):
        command = 'python multica-setup.py'
        locale = ' --output-lang en' if self.console.language == 'en' else ''
        def show(options):
            self.console.command(command + ' ' + options + locale)
        self.console.section('安装完成', 'Installation complete')
        for name in names.values():
            self.console.print('  ' + name)
        self.console.section('下一步（在本模板库根目录执行）', 'Next steps (run from the template library root)')
        self.console.say('设置只需完成一次；日常不必重复运行 --mode run。以下是操作说明，不会自动启动服务或接入任务。',
                         'Setup is done once; daily use does not require --mode run. The instructions below do not start services or enroll tasks automatically.')
        self.console.say('若上方仍有 PENDING / BLOCKED，先处理具体缺口；安装完成不等于任务开工条件已全部验证。',
                         'Resolve any PENDING / BLOCKED items above first; installation does not establish verified execution readiness.')
        dev = next(name for key, name in names.items() if key != 'bug-fix')
        fix = names.get('bug-fix', 'BugfixSquad')
        if bridge:
            self.console.say('共享工作区桥接已配置。', 'Shared workspace bridging is configured.')
            self.console.say('日常使用：保持已授权的 Desktop / daemon runtime 在线，并监视个人执行工作区。已有可用 runtime 无需再启动另一个 daemon。',
                             'Daily use: keep the authenticated Desktop / daemon runtime online and watching the private workspace. An existing usable runtime needs no second daemon.')
            self.console.say('1. 查看桥接进程状态；它不等于模型或任务执行已通过：',
                             '1. Inspect bridge process status; this does not prove model readiness or task execution:')
            show('--mode status')
            self.console.say('2. 需要接单或重启电脑后，桥接未运行时启动；已运行时无需重复操作：',
                             '2. Before intake or after a reboot, start the bridge if stopped; leave an already running bridge alone:')
            if self.args.start_bridge:
                self.console.say('本次已显式启动桥接；以下命令供后续恢复使用。',
                                 'Bridging was explicitly started this run; keep this command for later recovery.')
            show('--mode start --start-bridge')
            if getattr(self, 'agent_intake', False):
                _, config = self.bridge_config(required=True)
                agent = self.cli.call(config['team_workspace_id'], ['agent', 'get', config['intake_agent_id']])
                self.console.say('3. 在 Multica 将团队区活动 Issue 指派给接单 Agent；无需 hand-off。外部处理的任务留在共享区手工流转，不指派接单 Agent。',
                                 '3. In Multica assign active team Issues to the intake Agent; no hand-off required. Keep externally handled tasks in the shared workspace for manual status updates; do not assign intake.')
                agent_name = str(agent.get('name', '')) if isinstance(agent, dict) else ''
                for secret in sorted(set(self.used_tokens), key=len, reverse=True):
                    if secret:
                        agent_name = agent_name.replace(secret, '[redacted]')
                self.console.item('Agent', ''.join(c for c in agent_name[:200] if c.isprintable()))
                self.console.say('接单身份无工具静默；后台将唯一执行任务直接交给固定小队。在共享源或该个人任务回复并确认 G0/G4。',
                                 'Intake stays tool-free and silent; background code directly assigns one execution Issue. Reply and confirm G0/G4 on the source or that private Issue.')
            else:
                self.console.say('3. 在团队工作区创建本人可接入的活动任务；每条需要同步的任务分别接入，将 APP-123 换为真实任务 key / UUID：',
                             '3. Create an eligible active team task for this member and enroll each task you want synced; replace APP-123 with its actual key / UUID:')
                show('--mode opt-in --issue APP-123')
                self.console.say('opt-in 只设置接入条件；后台创建并直接分配唯一执行任务，不创建父子任务。在共享源或该个人任务确认 G0/G4。',
                             'Opt-in only sets enrollment. Background code creates/directly assigns one execution Issue without parents/children; confirm G0/G4 on the source or that private Issue.')
            self.console.say('4. 暂不接单时可停止本机桥接；不停止 Desktop / daemon，也不取消已派发的任务：',
                             '4. Stop local bridging when intake is not needed; this does not stop Desktop / daemon or cancel dispatched tasks:')
            show('--mode stop')
        else:
            self.console.say('当前使用独立工作区：日常无需运行桥接命令，也不需要 opt-in。',
                             'Current mode: independent workspace. Daily use needs neither bridge commands nor opt-in.')
            self.console.say('保持设置时选定的 Desktop / daemon runtime 已授权并在线，在同一执行工作区创建 Issue，按任务类型分配小队：',
                             'Keep the selected Desktop / daemon runtime authenticated and online. Create an Issue in that execution workspace and select the Squad by task type:')
            self.console.item('功能 / 需求' if self.console.language != 'en' else 'Feature / requirement', dev)
            self.console.item('Bug 修复' if self.console.language != 'en' else 'Bug fix', fix)
            self.console.say('也可在本模板库调用 multica-create-issue 整理并分配需求；其普通建单默认不启动模型。之后在 Multica 按正常流程开始任务，G0/G4 在该 Issue 确认。',
                             'You can also invoke multica-create-issue in this library to prepare/assign the request; ordinary intake does not start a model by default. Start the task through normal Multica workflow and confirm G0/G4 on that Issue.')
            self.console.section('以后需要关联团队工作区时（可选）', 'If you later need a linked team workspace (optional)')
            if self.bridge_path.exists():
                self.console.say('旧桥接配置已保留，本次未验证，也未替你停止其进程。先检查状态和固定路线；需要暂停旧桥接时显式停止：',
                                 'Saved bridging was retained but not validated or stopped this run. Inspect status/fixed routes first; explicitly stop old bridging if needed:')
                show('--mode status')
                show('--mode stop')
            self.console.say('确定要关联后再运行以下命令；复用已确认选择，核对不同的团队来源区与个人执行区。配置成功后才按关联模式的提示启动和接入任务：',
                             'Run this only when you choose to link workspaces. Reuse confirmed choices and verify distinct team/private targets. After configuration, follow linked-mode startup and enrollment instructions:')
            show('--mode run --bridge')
        self.console.section('仅自行管理原生 CLI daemon 时（可选）', 'Only for a separately managed native CLI daemon (optional)')
        self.console.say('已有可用 Desktop / daemon runtime 时跳过本节。若需要另启本机 daemon，先完成模型授权，并确保同一 CLI profile 已登录；缺原生登录时在本机终端执行（替换 API_URL；--token 后不填密钥）：',
                         'Skip this section with a usable Desktop / daemon runtime. For a separate local daemon, complete model authorization and native login for the same CLI profile; for missing login run locally (replace API_URL; append no secret after --token):')
        native = getattr(getattr(self, 'cli', None), 'path', 'multica')
        api_url = self.env.get('MULTICA_API_URL', '')
        origin = urlsplit(api_url)
        if (origin.scheme not in ('http', 'https') or not origin.hostname or origin.username
                or origin.password or origin.query or origin.fragment
                or any(token in api_url for token in self.used_tokens if token)):
            api_url = '<API_URL>'
        quote = ((lambda value: "'" + value.replace("'", "''") + "'") if os.name == 'nt' else shlex.quote)
        login = ('& ' if os.name == 'nt' else '') + ' '.join(
            quote(str(value)) for value in (native, '--server-url', api_url, 'login', '--token'))
        self.console.command(login)
        self.console.say('初始化保存的 API Token 不替代原生 profile 登录。登录与模型授权就绪后，按当前模式启动：',
                         'The setup API Token does not replace native profile login. Once login and model authorization are ready, start services for the current mode:')
        if self.args.start_daemon:
            self.console.say('本次已显式启动 daemon；仅在后续停止或重启电脑后需要恢复时使用。',
                             'The daemon was explicitly started this run; use this later only if stopped or after a reboot.')
        show('--mode start --start-daemon --start-bridge' if bridge else '--mode start --start-daemon')
        self.console.section('仅在需要检查或更新时', 'Only when inspection or updates are needed')
        self.console.say('只读复查项目上下文、身份和技能绑定（不是每天必跑）：',
                         'Read-only inspection of context, identities and bindings (not required every day):')
        show('--mode dry-run')
        self.console.say('模板或产品事实变更时再同步 / 补齐配置；会复用缓存：',
                         'Synchronize templates or complete changed product facts only when needed; saved choices are reused:')
        show('--mode run')
        self.console.say('操作说明：QUICK-START.md；英文版：QUICK-START.en.md。',
                         'Usage guide: QUICK-START.en.md (Chinese: QUICK-START.md).')

    def setup(self):
        args = self.args
        cached = self.cache()
        if cached:
            self.console.say('已载入本地选择缓存；将重新验证目标。', 'Loaded cached selections; targets will be revalidated.')
        interactive = args.mode == 'run' and not args.non_interactive and stdin_terminal()
        bridge = args.bridge if args.bridge is not None else cached.get('bridge', False)
        intake_preference = args.agent_intake if args.agent_intake is not None else cached.get('agent_intake', True)
        agent_intake = intake_preference and bridge
        if args.agent_intake is True and not bridge:
            raise SetupError('Agent intake requires --bridge or a saved bridge choice.')
        if args.intake_runtime and not agent_intake:
            raise SetupError('--intake-runtime requires Agent intake enabled.')
        self.agent_intake = agent_intake
        if args.start_bridge and not bridge:
            raise SetupError('StartBridge requires a saved bridge choice or explicit --bridge.')
        if args.team_workspace and not bridge:
            raise SetupError('TeamWorkspace requires --bridge or a saved bridge choice.')
        starter = args.starter or cached.get('starter', 'software-development')
        language = args.language or cached.get('language', 'zh_CN')
        cached_provider = cached.get('provider')
        provider = args.provider or cached_provider
        repos = args.repo or cached.get('repos', [])
        if not repos and interactive:
            self.console.say('请选择要生成或补全 MULTICA.md 的已有产品仓库目录。',
                             'Choose an existing product repo directory whose MULTICA.md will be completed.')
            self.console.say('例如 ../user-service。相对路径以调用目录为准；无默认值；q 取消。',
                             'Example: ../user-service. Paths are relative to the caller directory; no default; q cancels.')
            while True:
                value = self.console.prompt('产品仓库路径（q 取消）: ', 'Product repository path (q to cancel): ').strip()
                if value.lower() == 'q':
                    raise KeyboardInterrupt()
                if not value:
                    self.console.say('请填写已有产品仓库目录；无默认值。', 'Enter an existing product repo directory; no default.')
                    continue
                try:
                    path = project_context.checked_repo(value)
                    if path != self.root.resolve():
                        repos = [str(path)]
                        break
                except (project_context.SetupError, OSError, ValueError):
                    pass
                self.console.say('请选择已有产品目录；不接受链接或模板库自身。', 'Choose an existing product directory; links and this template library are refused.')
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
            project_context.onboard_completion(plan, interactive, index, cached=cached_repo, console=self.console)
            if not plan.get('summary_shown'):
                self.project_report(plan, index)
        settings, token, url = self.connection(prompt=interactive)
        missing = []
        for index, plan in enumerate(context_plans, 1):
            required = [key for key in plan['missing'] if key in project_context.REQUIRED_CONTEXT]
            if required and args.mode == 'dry-run':
                missing.append(self.console.text('MULTICA.md 必需上下文（仓库 #%d）', 'required MULTICA.md context (Repo #%d)') % index)
        if not resolved:
            missing.append(self.console.text('产品仓库 (--repo <directory>)', 'product Repo (--repo <directory>)'))
        if not token:
            missing.append(self.console.text('API Token（MULTICA_API_TOKEN 或终端 --mode auth）', 'API Token (MULTICA_API_TOKEN or terminal --mode auth)'))
        if not url:
            missing.append(self.console.text('API URL（--api-url 或 MULTICA_API_URL）', 'API URL (--api-url or MULTICA_API_URL; root Python entry provides Cloud fallback)'))
        try:
            cli_path = native_cli(args.cli_path or cached.get('cli_path'))
        except SetupError:
            if args.mode != 'dry-run':
                raise
            cli_path = None
            missing.append(self.console.text('原生 CLI >=0.14.0 (--cli-path <executable>)', 'native CLI >=0.14.0 (--cli-path <executable>)'))
        self.python = executable(args.python_path or sys.executable, 'Python')
        probe = run_child([self.python, '-c', 'import json,sys; print(json.dumps(dict(version=list(sys.version_info[:2]), executable=sys.executable)))'], json_output=True, operation='Python interpreter probe')
        if (not isinstance(probe, dict) or not isinstance(probe.get('version'), list)
                or len(probe['version']) != 2 or tuple(probe['version']) < (3, 9)):
            raise SetupError('Python 3.9+ is required.')
        self.python = executable(probe.get('executable'), 'Python')
        self.console.section('设置计划', 'Setup plan')
        self.console.say('  1. 只读验证连接与选择', '  1. Validate connection and selections (read-only)')
        selected_starters = [starter, 'bug-fix']
        self.console.print('  2. Starter: ' + ' + '.join(selected_starters))
        if bridge:
            self.console.say('  3. 配置单任务桥接', '  3. Configure single-task bridging')
        if missing:
            for requirement in missing:
                self.console.print(self.console.text('缺少: ', 'Missing: ') + requirement)
            self.run_hint()
            if args.mode == 'dry-run':
                return 2
            raise SetupError('Missing requirements; no setup writes started.')
        self.env.update(MULTICA_TEMPLATE_LANG=language)
        self.env.pop('MULTICA_TEMPLATES_DIR', None)
        self.cli = CLI(cli_path, self.env)
        self.cli.check_version()
        workspaces = records(self.preflight_call(None, ['workspace', 'list'], interactive))
        selected = select(workspaces, args.workspace if args.workspace is not None else cached.get('workspace_id'),
                          'Workspace', interactive, self.used_tokens, args.mode == 'dry-run', console=self.console)
        workspace = uid(selected['id'])
        workspace_value = self.cli.call(workspace, ['workspace', 'get', workspace])
        if not isinstance(workspace_value, dict) or workspace_value.get('id') != workspace:
            raise SetupError('Selected workspace read-back mismatch; no setup writes started.')
        runtimes = records(self.cli.call(workspace, ['runtime', 'list']))
        runtimes = [x for x in runtimes if not x.get('archived_at') and x.get('workspace_id') in (None, workspace)]
        if args.provider is not None:
            if args.runtime is not None:
                runtime_record = select(runtimes, args.runtime, 'Runtime', interactive, self.used_tokens,
                                        args.mode == 'dry-run', console=self.console)
                if runtime_record.get('provider') != args.provider:
                    raise SetupError('Selected runtime provider does not match --provider.')
            else:
                matching = [x for x in runtimes if x.get('provider') == args.provider]
                if not matching:
                    raise SetupError('No runtime matches the requested --provider.')
                cached_runtime = cached.get('runtime_id')
                selector = cached_runtime if any(x.get('id') == cached_runtime for x in matching) else None
                runtime_record = select(matching, selector, 'Runtime', interactive, self.used_tokens,
                                        args.mode == 'dry-run', console=self.console)
        else:
            runtime_record = select(runtimes, args.runtime if args.runtime is not None else cached.get('runtime_id'),
                                    'Runtime', interactive, self.used_tokens, args.mode == 'dry-run', console=self.console)
        runtime = uid(runtime_record['id'])
        if args.provider is not None:
            provider = args.provider
        else:
            selected_provider = runtime_record.get('provider')
            if args.runtime is not None or cached_provider is None:
                provider = (cached_provider if cached_provider == selected_provider
                            else selected_provider if selected_provider in SUPPORTED_PROVIDERS else None)
        team = None
        api, old_config = (self.bridge_config() if bridge else (None, None))
        if old_config and args.agent_intake is None and 'agent_intake' not in cached:
            agent_intake = bool(old_config.get('intake_agent_id'))
            intake_preference = agent_intake
            self.agent_intake = agent_intake
        if bridge:
            teams = [x for x in workspaces if x.get('id') != workspace]
            team = uid(select(teams, args.team_workspace if args.team_workspace is not None else cached.get('team_workspace_id'),
                              'Team workspace', interactive, self.used_tokens, args.mode == 'dry-run', console=self.console)['id'])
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
            if agent_intake:
                # Read-only discovery before product/bootstrap writes; no cross-workspace runtime guessing.
                import importlib
                intake = importlib.import_module('intake_agent')
                intake.name_for(profile, member, api)
                cached_intake_runtime = (
                    old_config.get('intake_runtime_id') if old_config and old_config.get('runtime_id') == runtime
                    else cached.get('intake_runtime_id') if cached.get('runtime_id') == runtime else None
                )
                intake_runtime = intake.runtime(self.cli, team, runtime_record,
                    args.intake_runtime or cached_intake_runtime, api)['id']
            if old_config:
                old_bridge_path = local_state.read_path(self.bridge_path, self.legacy_bridge_path, self.root)
                extra_runtimes = (runtime,) if runtime != old_config['runtime_id'] else ()
                extra_intake = ((intake_runtime,) if agent_intake and intake_runtime
                                and intake_runtime != old_config.get('intake_runtime_id') else ())
                api.Bridge(old_config, api.runtime_path(old_bridge_path), self.cli).validate(
                    allowed_runtimes=extra_runtimes, allowed_intake_runtimes=extra_intake)
        self.env['MULTICA_WORKSPACE_ID'] = workspace
        bootstrap = read_object(self.sync / 'squad-bootstrap.example.json')
        names = {key: squad_name(bootstrap['squad'].get('name'), key) for key in (starter, 'bug-fix')}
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
        project_plan = project_binding.plan(self, workspace, runtime_record, resolved, args.project,
                                            cached.get('project_id') if resolved == cached.get('repos') else None,
                                            args.repo_url or (cached.get('repo_urls') if resolved == cached.get('repos') else None))
        self.console.say('Project：将创建或复用并核验产品仓库关联。',
                         'Project: create/reuse and verify product repository resources.')
        title = project_plan['title']
        for secret in self.used_tokens:
            title = title.replace(secret, '[redacted]')
        self.console.item('Project', ''.join(c for c in title if c.isprintable()))
        for index, (directory, repo_url) in enumerate(zip(project_plan['repos'], project_plan['repo_urls']), 1):
            for label, value in ((self.console.text('仓库目录 #%d', 'Repository directory #%d') % index, directory),
                                 (self.console.text('仓库 URL #%d', 'Repository URL #%d') % index, repo_url)):
                for secret in self.used_tokens:
                    value = value.replace(secret, '[redacted]')
                self.console.item(label, ''.join(c for c in value if c.isprintable()))
        if old_config and (old_config['runtime_id'] != runtime
                           or (agent_intake and old_config.get('intake_runtime_id') != intake_runtime)):
            old_runtime = api.runtime_path(local_state.read_path(self.bridge_path, self.legacy_bridge_path, self.root))
            if args.mode == 'run' and api.is_running(old_runtime):
                raise SetupError('Stop the bridge with --mode stop before switching provider or runtime.')
        if old_config and (not old_config.get('project_id') or old_config.get('project_id') != project_plan['project_id']):
            old_runtime = api.runtime_path(local_state.read_path(self.bridge_path, self.legacy_bridge_path, self.root))
            if api.is_running(old_runtime):
                raise SetupError('Stop the bridge with --mode stop before adding/changing its Project binding.')
            if (old_runtime / 'state.json').exists() and api.read_json(old_runtime / 'state.json').get('mappings'):
                raise SetupError('Existing bridge mappings require explicit Project reconciliation; no silent retargeting.')
        interface_command = [self.python, self.bridge_script, 'single-setup',
                             '--private-workspace', workspace, '--team-workspace', team,
                             '--development-squad', names[starter], '--fix-squad', names['bug-fix'],
                             '--runtime', runtime, '--language', language, '--cli-path', cli_path] if bridge else []
        if old_config:
            interface_command += ['--label', old_config['label'], '--poll-seconds', str(old_config['poll_seconds'])]
        if bridge:
            interface_command += ['--agent-intake' if agent_intake else '--no-agent-intake']
            if agent_intake:
                interface_command += ['--intake-runtime', intake_runtime]
        if old_config:
            # Validate ownership, custom args and exact route/config identity before
            # bootstrap can update any existing Squad or Agent.
            run_child(interface_command + ['--setup-mode', 'dry-run'], env=self.env, timeout=600, operation='bridge interface preflight')
        state = dict(version=1, workspace_id=workspace, team_workspace_id=team, runtime_id=runtime,
                     repos=list(dict.fromkeys(resolved)), starter=starter, bridge=bridge, provider=provider,
                     language=language, cli_path=cli_path, python_path=self.python)
        state['agent_intake'] = intake_preference
        if agent_intake:
            state['intake_runtime_id'] = intake_runtime
        elif intake_preference and cached.get('intake_runtime_id'):
            state['intake_runtime_id'] = cached['intake_runtime_id']
        state['project_id'] = project_plan['project_id']
        state['repo_urls'] = project_plan['repo_urls']
        # Validate every persistence boundary before the first remote mutation.
        report_bytes = None
        if args.mode == 'run':
            self.migrate_local()
            from setup_cleanup import Journal
            Journal(self.root)  # Validate recovery data before any setup writes.
            for target in (self.settings_path, self.cache_path, self.preflight_path, self.legacy_preflight_path) + ((self.bridge_path,) if bridge else ()):
                safe_target(target, self.root)
            report_path = self.preflight_path
            report_bytes = report_path.read_bytes() if report_path.exists() else None
            legacy_report_bytes = self.legacy_preflight_path.read_bytes() if self.legacy_preflight_path.exists() else None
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
            if self.replaced_token:
                updated['api_token'] = self.env['MULTICA_API_TOKEN']
                updated['base_url'] = url
            else:
                updated.setdefault('api_token', token)
            updated.setdefault('base_url', url)
            if updated != settings:
                save_object(self.settings_path, updated, self.root, self.settings_bytes)
                self.stage('missing connection settings saved (ignored local file)')
            # Choices are resumable input, not a claim that remote setup succeeded.
            # Persist before bootstrap/interface writes so failures do not lose them.
            save_object(self.cache_path, state, self.root, self.cache_bytes)
            self.cache_bytes = self.cache_path.read_bytes()
            self.retire_cache(self.legacy_cache_path, self.legacy_cache_bytes)
            self.stage('validated selections saved')
            identifier = project_binding.provision(self, project_plan)
            state['project_id'] = identifier
            save_object(self.cache_path, state, self.root, self.cache_bytes)
            self.stage('Project and product repositories verified')
        if bridge and project_plan['project_id']:
            interface_command += ['--project', project_plan['project_id']]
        mode = args.mode
        if mode == 'run':
            self.env['MULTICA_SETUP_TRACK_CREATES'] = '1'
            self.env['MULTICA_SETUP_EXECUTION_WORKSPACE'] = workspace
        for key in selected_starters:
            command = [self.python, self.sync / 'launch.py', '--mode', mode, '--starter', key,
                       '--cli-path', cli_path, '--python-path', self.python, '--runtime', runtime]
            # Kept for command compatibility; bootstrap owns scoped argument setup.
            if args.provider:
                command += ['--provider', args.provider]
            run_child(command, env=self.env, timeout=600, operation='Starter preview' if mode == 'dry-run' else 'Starter bootstrap')
            # The launcher consumes the workspace env; verify that same selected target afterwards.
            record = self.cli.call(workspace, ['workspace', 'get', workspace])
            if not isinstance(record, dict) or record.get('id') != workspace:
                raise SetupError('Workspace read-back changed after bootstrap; later stages stopped.')
            self.stage(('preview ' if mode == 'dry-run' else '') + key)
        if mode == 'dry-run':
            self.stage('product context preview')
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
                self.console.say('计划：run 创建两个必需小队后配置单任务桥接（含个人区镜像接入 Agent 与 multica-create-issue，无子任务）。未写入。', 'Planned: configure single-task bridging after both Squads (with private mirror-intake Agent and multica-create-issue, without child tasks). No writes.')
            else:
                run_child(interface_command + ['--setup-mode', mode], env=self.env, timeout=600,
                          operation='single-task bridge preview' if mode == 'dry-run' else 'single-task bridge configuration')
                self.stage('single-task bridge ' + ('preview' if mode == 'dry-run' else 'configured'))
        interface_id = None
        if bridge and mode == 'run':
            _, current_config = self.bridge_config()
            interface_id = (current_config or {}).get('private_intake_agent_id')
        report = runtime_preflight.collect(
            MulticaClient(url, token=self.env['MULTICA_API_TOKEN'], timeout=5), self.cli.call,
            workspace, runtime, {names[key]: STARTER_STEMS[key] for key in selected_starters},
            [specs[stem] for stem in target_stems], url,
            preview=mode == 'dry-run', interface_id=interface_id)
        required_gaps = sum(key in project_context.REQUIRED_CONTEXT for plan in context_plans for key in plan['missing'])
        report['context'] = dict(status='PENDING' if required_gaps else 'STATIC_OK', required_gaps=required_gaps)
        report['project'] = dict(status='PLANNED' if mode == 'dry-run' else 'VERIFIED',
                                 project_id=project_plan['project_id'], repository_count=len(project_plan['repos']),
                                 resource_count=len(project_plan['resources']))
        report['intake'] = dict(mode='agent' if agent_intake else ('member_label' if bridge else 'independent'),
                                status=('PLANNED' if mode == 'dry-run' else 'VERIFIED') if bridge else 'NOT_APPLICABLE',
                                actual_execution='UNOBSERVED')
        if mode == 'run':
            report_path = self.preflight_path
            save_object(report_path, report, self.root, report_bytes)
            self.retire_cache(self.legacy_preflight_path, legacy_report_bytes)
        self.console.section('初始化与主机预检结果', 'Initialization and host preflight results')
        self.console.print(self.console.text('上下文: ', 'Context: ') + report['context']['status'])
        self.console.print(self.console.text('运行时: ', 'Runtime: ') + report['runtime_status'] +
                           self.console.text('；本机归属: ', '; local ownership: ') + report['local_ownership'])
        self.console.print(self.console.text('技能清单: ', 'Inventory: ') + report.get('inventory', {}).get('status', 'UNOBSERVED') +
                           self.console.text('；选中角色: ', '; selected roles: ') + report.get('roles', {}).get('status', 'UNOBSERVED'))
        self.console.say('只读预检保留现有技能及配置，核对必需 multica-* 技能绑定。实际任务证据 UNOBSERVED。',
                         'Read-only preflight preserves existing skills/settings and checks required multica-* bindings. Actual task evidence: UNOBSERVED.')
        self.console.say('G0: 默认通过（高风险/范围冲突/关键输入缺失时升级人工）；G4: 独立验收通过后自动放行（高风险或验收不确定时人工确认）。execution_ready=false。',
                         'G0: default-approved unless high risk, scope conflict or missing input; G4: auto-pass after independent verification unless high risk or uncertain. execution_ready=false.')
        if mode == 'run':
            self.services(args.start_daemon, args.start_bridge, foreground=args.foreground)
        if mode == 'run':
            self.next_steps(names, bridge)
        return 0


def parser(default_api_url=None, output_lang='chs'):
    ui = Console(output_lang)
    t = ui.text
    class HelpFormatter(argparse.HelpFormatter):
        def __init__(self, prog):
            super().__init__(prog, width=ui.width, max_help_position=26)
        def _split_lines(self, text, width):
            return wrap(text, width).splitlines()
        def _fill_text(self, text, width, indent):
            return '\n'.join(indent + line for line in wrap(text, width).splitlines())
    examples = t('示例（在模板库根目录运行）:', 'Examples (run from the template library root):') + '\n' + '\n'.join([
        '  python multica-setup.py --help',
        '  python multica-setup.py --output-lang en --help',
        '  python multica-setup.py --mode run --repo ../user-service --repo-url https://github.com/org/user-service',
        '  python multica-setup.py --mode run --repo ../user-web --repo ../user-api --repo-url https://github.com/org/user-web --repo-url https://github.com/org/user-api',
        '  python multica-setup.py --mode run --bridge --team-workspace team',
        '  python multica-setup.py --mode auth',
        '  python multica-setup.py --mode discover --workspace private',
        '  python multica-setup.py --mode run --non-interactive --repo ../product --repo-url https://github.com/org/product --workspace private --runtime Codex',
        '  python multica-setup.py --mode run --non-interactive --repo ../product --repo-url https://github.com/org/product --workspace private --provider antigravity',
        '  python multica-setup.py --mode status',
        '  python multica-setup.py --mode start --start-daemon',
        '  python multica-setup.py --mode stop',
        '  python multica-setup.py --mode flush',
        '  python multica-setup.py --cleanup',
        '  python multica-setup.py --cleanup --cleancache --mode run --yes',
        '  python multica-setup.py --mode opt-in --issue APP-123'])
    safety = t('输入与安全\nrun 自动采用静态证据与既定建议，仅对剩余必需事实提供编号选择；Enter 暂缓未知事实。\n缓存仓库仅询问未解决的必需项；dry-run 从不提问，缺少必要信息退出 2。\n--help 不读本地配置、不发现 CLI、不联网、不写文件。\nToken 来源：MULTICA_API_TOKEN -> config.local.json api_token -> run 终端隐藏输入。\n只读预检认证被拒绝时可隐藏输入替换 Token 或 q 取消；写入阶段不自动重试。\n不执行产品命令；只读主机预检不改技能开关或日常配置；实际任务证据与人工 G0/G4 独立。',
               'Inputs and safety\nIn run, static evidence and established defaults apply automatically; concise choices resolve only remaining required gaps. Unknowns may defer with Enter.\nCached repos ask only unresolved required facts; dry-run never prompts and missing prerequisites exit 2.\n--help reads no local config, discovers no CLI, accesses no network and writes no files.\nToken: MULTICA_API_TOKEN -> config.local.json api_token -> masked terminal input in run.\nRead-only preflight authentication rejection allows a masked replacement or q to cancel; write stages never automatically retry.\nProduct commands are never executed. Read-only host preflight preserves skills and daily settings; actual task evidence and human G0/G4 remain separate.')
    result = Parser(description=t('Multica 统一初始化与生命周期管理。Python 3.9+，仅标准库。',
                                  'Multica unified onboarding and lifecycle management. Python 3.9+, standard library only.'),
                    epilog=examples + '\n\n' + safety + '\n\n' + project_context.localized_help(ui),
                    formatter_class=HelpFormatter, add_help=False, allow_abbrev=False)
    result.output_locale = output_lang
    result.add_argument('-h', '--help', action='help', help=t('显示说明并退出。', 'Show this help and exit.'))
    result.add_argument('--output-lang', choices=('chs', 'en'), default=output_lang,
                        help=t('终端输出语言；默认 chs。独立于模板语言，不缓存。', 'Terminal output language; default chs. Independent of template language; never cached.'))
    result.add_argument('--mode', choices=MODES, default='dry-run',
                        help=t('默认 dry-run：只读预览；run：初始化并缓存；auth：仅隐藏输入、验证并保存 API Token；discover：只读 JSON 工作区 / runtime 候选；status：本地桥接状态；start：启动已有服务；stop：停止桥接；flush：请求正在运行的桥接立即同步；opt-in：显式启用指定 Issue；bridge-config：只预览现有接单配置，加 --apply 执行。',
                               'Mode, default dry-run: read-only preview; run: initialize and cache; auth: masked API Token input, validation and local saving only; discover: read-only workspace/runtime JSON candidates; status: local bridge status; start: configured services; stop: stop bridge; flush: request immediate sync from the running bridge; opt-in: explicit Issue opt-in; bridge-config: preview existing intake, add --apply to execute.'))
    result.add_argument('--apply',action='store_true',help=t('仅 bridge-config：刷新已有单任务桥接配置；省略为只读预览，不触发产品/Project 初始化。',
                         'Bridge-config only: refresh existing single-task bridge configuration; omitted means read-only preview without product/Project setup.'))
    result.add_argument('--non-interactive', action='store_true', help=t('仅 dry-run/run：禁止所有终端提问。供 coding agent 在对话中收集选择后传入参数；缺少选择时退出。', 'Dry-run/run only: disable all terminal prompts. Coding agents collect choices in chat and pass selectors; missing selections stop execution.'))
    result.add_argument('--cleanup', action='store_true', help=t('预览配置执行区的创建记录与旧资源候选；无记录时核对模板、绑定与成员关系。--mode run 确认后清理 Squad / Agent / Skill。', 'Preview creation receipts and corroborated legacy candidates in the configured execution workspace. Recover older resources through templates, bindings and memberships; --mode run cleans confirmed Squads/Agents/Skills.'))
    result.add_argument('--cleancache', action='store_true', help=t('预览本地重置；--mode run 清除连接凭据、.cache 中的选择 / 预检、旧缓存和桥接配置，转存旧映射，让下次从头配置。保留创建记录；可与 --cleanup 同用。', 'Preview local reset; --mode run clears saved connection credentials, .cache selections/preflight, legacy caches and bridge config, archiving old mappings for fresh setup. Keep creation receipts; may combine with --cleanup.'))
    result.add_argument('--yes', action='store_true', help=t('仅清理且 --mode run 时使用；确认已展示的清理范围，非交互执行必需。', 'Cleanup with --mode run only: confirm the displayed scope; required for unattended execution.'))
    result.add_argument('--repo', action='append', metavar='DIRECTORY', help=t('已有产品仓库，可重复指定。默认缓存仓库；首次 run 终端询问。相对路径以调用目录为准。', 'Existing product repo directory, repeatable. Default: cached repos, otherwise terminal run prompt. Relative to the caller directory.'))
    for name, zh, en in (
            ('workspace', '同步模板和建队的执行工作区；桥接时为个人区', 'Execution workspace for template sync and Squad setup; private when bridging'),
            ('runtime', '已有 Agent 运行时', 'Existing Agent runtime'),
            ('team-workspace', '桥接任务来源团队工作区，须与执行区不同', 'Bridge source team workspace, distinct from execution workspace')):
        result.add_argument('--' + name, metavar='SELECTOR', help=t(zh + '。精确名称、slug 或完整 UUID。默认缓存；唯一记录自动选择，否则 run 终端编号选择。', en + '. Exact name, slug or full UUID. Default: cache, then sole record or numbered terminal choice in run.'))
    result.add_argument('--cli-path', metavar='EXECUTABLE', help=t('原生 CLI 最低版本 0.14.0；不设版本白名单或上限。默认：显式 -> 缓存 -> MULTICA_CLI_PATH -> PATH -> Windows Desktop 内置路径。拒绝 .cmd/.bat/.ps1。', 'Native CLI minimum version 0.14.0; no version allowlist or upper bound. Lookup: explicit -> cache -> MULTICA_CLI_PATH -> PATH -> Windows Desktop bundled location. Refuses .cmd/.bat/.ps1.'))
    result.add_argument('--python-path', metavar='EXECUTABLE', help=t('子进程 Python 3.9+；默认当前 sys.executable，不复用旧缓存解释器。', 'Child Python 3.9+; default current sys.executable, never the old cached interpreter.'))
    result.add_argument('--api-url', metavar='URL', help=t('默认顺序：--api-url -> MULTICA_API_URL -> config.local.json base_url -> 入口回退：', 'Fallback: --api-url -> MULTICA_API_URL -> config.local.json base_url -> entry fallback: ') + (default_api_url or t('未设置，须显式提供。', 'unset; must be supplied.')) + t(' 仅接受无用户凭据、query 或 fragment 的 http(s) URL。', ' Only http(s) URLs without userinfo, query or fragment.'))
    result.add_argument('--default-api-url', help=argparse.SUPPRESS)
    result.add_argument('--starter', choices=('software-development', 'software-development-reviewed'), help=t('开发队默认缓存 -> software-development；reviewed 增加独立 Reviewer。始终同时安装 bug-fix 修复队。', 'Development Squad: cache -> software-development; reviewed adds dedicated Reviewers. Always installs the bug-fix Squad too.'))
    result.add_argument('--provider', choices=SUPPORTED_PROVIDERS, help=t(
        '按 provider（codex / antigravity / claude / grok / omp）筛选或校验 runtime。初始化按 Agent 角色设置模型和推理强度并回读。'
        '仅切换目标 Agent，保留非受管自定义参数。跨 provider 遇到手工模型或参数时停止。',
        'Filter or verify the runtime by provider (codex / antigravity / claude / grok / omp). Setup sets and reads back '
        'role-specific models and effort, preserves nonempty unmanaged arguments, switches existing target Agents '
        'when requested, and never sweeps unrelated Agents. Provider switches stop on manual models or unmanaged arguments.'))
    result.add_argument('--language', choices=('zh_CN', 'en_US'), help=t('模板语言。默认缓存 -> zh_CN；不影响终端语言。', 'Template language. Default: cache -> zh_CN; does not change terminal language.'))
    group = result.add_mutually_exclusive_group()
    group.add_argument('--bridge', dest='bridge', action='store_true', help=t('配置单任务桥接；桥接开关默认缓存 -> false，两队始终安装，接单默认开启；不自动启动服务，不创建父子任务或接口镜像。', 'Configure single-task bridging; default cache -> false, both Squads and default Agent intake; no automatic service start, parent/child tasks or interface parent.'))
    group.add_argument('--no-bridge', dest='bridge', action='store_false', help=t('覆盖缓存 true，关闭本次桥接；保留已有配置。', 'Disable bridging, overriding cached true; retain existing configuration.'))
    result.set_defaults(bridge=None)
    intake = result.add_mutually_exclusive_group()
    intake.add_argument('--agent-intake', dest='agent_intake', action='store_true',
                        help=t('共享区 Agent 接单；新桥接默认开启，已有缓存或旧桥接保留选择。需 --bridge；创建“用户名[机器名]接单”，指派代替成员 + hand-off。',
                               'Shared Agent intake; default cache -> true for new bridges, preserving saved/legacy choices. Requires --bridge; creates the host-scoped intake Agent (username[hostname] + intake suffix); assignment replaces member + hand-off.'))
    intake.add_argument('--no-agent-intake', dest='agent_intake', action='store_false',
                        help=t('显式关闭 Agent 接单，恢复成员 + 标签；保留接单 Agent 历史，不自动归档。',
                               'Disable Agent intake in favor of member/label enrollment; preserve the Agent and history without automatic archival.'))
    result.set_defaults(agent_intake=None)
    result.add_argument('--intake-runtime', metavar='SELECTOR',
                        help=t('共享区接单 runtime 的精确名称或 UUID；默认缓存或匹配个人区 runtime 的同 daemon/provider，歧义停止。',
                               'Exact shared intake runtime name or UUID; reuse cache or match private runtime daemon/provider; ambiguity blocks.'))
    result.add_argument('--start-daemon', action='store_true', help=t('仅 run/start；默认 false。start 仅带此项时只启动 daemon。', 'Run/start only; default false. Start with only this flag starts daemon only.'))
    result.add_argument('--start-bridge', action='store_true', help=t('仅 run/start；默认 false。start 无启动标志时启动已有桥接；两个标志同用启动两者。', 'Run/start only; default false. Start without start flags starts the configured bridge; both flags start both services.'))
    result.add_argument('--foreground', action='store_true', help=t('仅配合桥接启动（run --start-bridge 或 start）；前台持续运行并输出实时心跳与错误，按 Ctrl+C 停止。', 'Bridge start only (run --start-bridge or start); run in the foreground with live heartbeats and errors until Ctrl+C.'))
    result.add_argument('--issue', metavar='ISSUE', help=t('Issue key 或完整 UUID，如 APP-123；默认未设置。仅 dry-run/opt-in；不重置状态；任务预览不接受设置选项。', 'Issue key or full UUID, e.g. APP-123; default unset. Dry-run/opt-in only; no status reset; task preview rejects setup flags.'))
    result.add_argument('--project', help=t('执行区 Project 的精确名称或 UUID；默认复用缓存，否则取首个产品目录名；多个 --repo 归入同一产品 Project。', 'Exact execution Project title or UUID; reuse cache or first repository directory name. Repeated --repo belongs to one product Project.'))
    result.add_argument('--repo-url', action='append', help=t('仓库 GitHub URL，可重复；与 --repo 按顺序一一对应。默认缓存或 Git origin；URL 与本地目录均须关联并回读。', 'Repeatable GitHub repository URL, paired with --repo in order. Default: cache or Git origin. Both URL and local directory are attached and read back.'))
    return result


def validate_args(args):
    if args.mode=='bridge-config':
        if any((args.cleanup,args.cleancache,args.yes,args.repo,args.workspace,args.runtime,args.team_workspace,
                args.starter,args.provider,args.bridge is not None,args.issue,args.start_daemon,args.start_bridge,
                args.foreground,args.project,args.repo_url,args.non_interactive)):
            raise SetupError('Bridge-config accepts existing-intake and connection options only; no product/route/Project selectors.')
        if args.intake_runtime and args.agent_intake is False:
            raise SetupError('--intake-runtime conflicts with --no-agent-intake.')
        return
    if args.apply:
        raise SetupError('--apply requires --mode bridge-config.')
    if args.agent_intake is not None or args.intake_runtime:
        if args.mode not in ('dry-run', 'run') or args.cleanup or args.cleancache or args.issue:
            raise SetupError('Agent intake options require setup dry-run/run without cleanup or task flags.')
        if args.agent_intake and args.bridge is False:
            raise SetupError('Agent intake conflicts with --no-bridge.')
        if args.intake_runtime and args.agent_intake is False:
            raise SetupError('--intake-runtime conflicts with --no-agent-intake.')
    if args.repo_url and (args.mode not in ('dry-run', 'run') or args.cleanup or args.cleancache or args.issue):
        raise SetupError('--repo-url requires setup dry-run/run without cleanup or task flags.')
    if args.project is not None and (not printable(args.project) or len(args.project) > 200):
        raise SetupError('Project title must be printable and at most 200 characters.')
    if args.project and (args.mode not in ('dry-run', 'run') or args.cleanup or args.cleancache or args.issue):
        raise SetupError('--project requires setup dry-run/run without cleanup or task flags.')
    if args.mode in ('auth', 'discover'):
        if any((args.cleanup, args.cleancache, args.yes, args.repo, args.runtime, args.team_workspace,
                args.starter, args.provider, args.language, args.bridge is not None, args.issue,
                args.start_daemon, args.start_bridge, args.foreground, args.python_path, args.non_interactive,
                args.mode == 'auth' and args.workspace)):
            raise SetupError('Auth/discover accept connection options only; discover also accepts --workspace.')
        return
    if args.non_interactive and (args.mode not in ('dry-run', 'run') or args.cleanup or args.cleancache):
        raise SetupError('--non-interactive requires setup dry-run/run without cleanup.')
    if args.cleanup or args.cleancache:
        if (args.mode not in ('dry-run', 'run') or any((args.repo, args.team_workspace, args.runtime,
                args.starter, args.provider, args.language, args.bridge is not None, args.issue,
                args.start_daemon, args.start_bridge, args.foreground, args.python_path))):
            raise SetupError('Cleanup accepts dry-run/run and connection selectors only; omit setup/lifecycle flags.')
        if not args.cleanup and any((args.workspace, args.cli_path, args.api_url)):
            raise SetupError('Cache cleanup is local and rejects connection selectors.')
        if args.yes and args.mode != 'run':
            raise SetupError('--yes requires cleanup with --mode run.')
        return
    if args.yes:
        raise SetupError('--yes requires cleanup with --mode run.')
    setup_flags = any((args.repo, args.workspace, args.team_workspace, args.runtime, args.starter,
                       args.provider, args.language, args.bridge is not None))
    if args.mode in ('status', 'stop', 'flush', 'start', 'opt-in') and setup_flags:
        raise SetupError('Lifecycle/opt-in modes reject setup flags; run setup separately.')
    if args.mode in ('status', 'stop', 'flush') and any((args.cli_path, args.api_url, args.issue, args.start_daemon, args.start_bridge, args.foreground)):
        raise SetupError('Status/stop/flush accept only local lifecycle settings.')
    if args.mode not in ('run', 'start') and (args.start_daemon or args.start_bridge or args.foreground):
        raise SetupError('Start flags require explicit --mode run or --mode start.')
    if args.foreground and args.mode == 'run' and not args.start_bridge:
        raise SetupError('--foreground requires --start-bridge in --mode run.')
    if args.foreground and args.mode == 'start' and args.start_daemon and not args.start_bridge:
        raise SetupError('--foreground requires starting the bridge.')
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
    ui = Console()
    try:
        arguments = list(sys.argv[1:] if argv is None else argv)
        # Select help language before argparse handles --help, in either flag order.
        language_parser = Parser(add_help=False, allow_abbrev=False)
        language_parser.add_argument('--output-lang')
        selected, _ = language_parser.parse_known_args(arguments)
        if selected.output_lang not in (None, 'chs', 'en'):
            raise SetupError('Invalid --output-lang; choose chs or en.')
        ui = Console(selected.output_lang or 'chs')
        args = parser(default_api_url, ui.language).parse_args(arguments)
        args.default_api_url = args.default_api_url or default_api_url
        validate_args(args)
        wizard = Wizard(args, root)
        if args.mode=='bridge-config':
            import single_configure
            return single_configure.run(wizard)
        if args.mode == 'auth':
            return wizard.auth()
        if args.mode == 'discover':
            return wizard.discover()
        if args.cleanup or args.cleancache:
            import setup_cleanup
            return setup_cleanup.run(wizard)
        if args.mode in ('status', 'start', 'stop', 'flush'):
            return wizard.lifecycle()
        if args.issue:
            return wizard.task(args.mode == 'dry-run')
        return wizard.setup()
    except (KeyboardInterrupt, EOFError):
        ui.say('已取消设置；已完成的阶段保留，可安全重试。', 'Setup cancelled. Completed stages retained; retry safely.', file=sys.stderr)
        return 130
    except MissingSelection as error:
        if wizard.args.non_interactive:
            ui.say('缺少必要选择；请用 --mode discover 查询候选，在对话中确定并传入 selector。',
                   'Missing selection; query --mode discover, choose in chat and pass an exact selector.')
        else:
            ui.say('缺少必要选择；请在终端运行一次以选择目标。', str(error))
        wizard.run_hint()
        return 2
    except ChildError as error:
        ui.print(error.diagnostic(ui), file=sys.stderr)
        if wizard and wizard.args.mode == 'status':
            return 1
        if wizard and wizard.env.get('MULTICA_API_URL'):
            origin = urlsplit(wizard.env['MULTICA_API_URL'])
            ui.print(ui.text('API 来源: ', 'API origin: ') + origin.scheme + '://' + origin.netloc, file=sys.stderr)
        if error.category == 'authentication':
            ui.say('仅初始工作区发现可在终端替换 Token。请检查账户权限，并在本机运行 --mode auth 验证凭据，再返回 coding agent 继续核验身份与选择。',
                   'Only initial workspace discovery can replace the Token in a terminal. Check account permissions and run --mode auth locally, then return to your coding agent to revalidate identities and selections.', file=sys.stderr)
    except (SetupError, project_context.SetupError, local_state.LocalStateError) as error:
        ui.print('setup: ' + ui.error(str(error)), file=sys.stderr)
        if wizard and wizard.args.mode == 'status':
            return 1
    except Exception:
        ui.say('setup: 本地或远程数据、I/O 无效；原始信息已隐藏，原有数据已保留。',
               'setup: Invalid local/remote data or I/O failure; raw details suppressed; existing data preserved.', file=sys.stderr)
    if wizard:
        ui.say('已完成阶段:', 'Completed stages:', file=sys.stderr)
        for stage in wizard.completed:
            translated = '已预览 ' + stage[8:] if stage.startswith('preview ') else STAGES.get(stage, stage)
            ui.print('  - ' + (translated if ui.language == 'chs' else stage), file=sys.stderr)
        ui.say('未回滚。请安全重试并核查未确认的子步骤写入。',
               'No rollback was attempted. Retry safely and inspect uncertain child writes.', file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())
