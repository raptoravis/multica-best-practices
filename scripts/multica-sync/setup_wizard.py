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
from concurrent.futures import ThreadPoolExecutor
import getpass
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

from starter_names import STARTER_STEMS, agent_name, normalize_name_prefix, squad_name, user_host_prefix
from agent_args import (
    SUPPORTED_PROVIDERS,
    arguments as agent_arguments,
    default_args_for_provider,
    same_workspace,
    target_model,
)
import project_setup as project_context
import runtime_preflight
from multica_client import MulticaClient, MulticaError
import local_state
import intake_setup
import project_binding
import setup_versions
from setup_console import Console, wrap

ROOT = Path(__file__).resolve().parents[2]
MODES = ('dry-run', 'run', 'auth', 'discover', 'start')
STAGES = {
    'product context initialized/preserved (unknown facts remain PENDING)': '项目上下文已初始化或保留；未知事实仍为 PENDING',
    'missing connection settings saved (ignored local file)': '连接设置已保存到忽略的本地文件',
    'validated selections saved': '已保存验证后的选择',
    'daemon running': 'daemon 已运行',
    'Project and product repositories verified': 'Project 与产品仓库关联已回读核验',
    'product context initialized/preserved': '项目上下文已初始化或保留',
    'product context preview': '项目上下文预览完成',
    'preview intake': '预览个人接单 bot',
    'intake agent ready': '个人接单 bot 已就绪（工作区可见/可用）',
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
    'Python interpreter probe': 'Python 解释器验证', 'Starter bootstrap': 'Starter 建队',
    'Starter preview': 'Starter 预览',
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
    ('autopilot', 'list'): 'cleanup reference lookup',
    ('autopilot', 'get'): 'cleanup resource lookup', ('autopilot', 'delete'): 'cleanup deletion',
    ('agent', 'archive'): 'cleanup deletion', ('squad', 'delete'): 'cleanup deletion',
    ('squad', 'member', 'list'): 'cleanup reference lookup',
    ('agent', 'skills', 'list'): 'cleanup reference lookup',
    ('user', 'profile', 'get'): 'user profile lookup',
    ('workspace', 'member', 'list'): 'workspace membership lookup',
    ('auth', 'status'): 'authentication status', ('daemon', 'status'): 'daemon status',
    ('daemon', 'start'): 'daemon start',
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
        'Workspace': ('选择目标工作区，直接同步模板并创建带用户前缀的小队、Bots 与 Project。',
                      'Choose the target workspace where prefixed Squads, Bots, Skills and Project are created.'),
        'Runtime': ('选择执行 Agent 的已有运行时。', 'Choose an existing runtime that executes Agents.'),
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
        self.versions_path = self.cache_dir / setup_versions.VERSIONS_FILE
        self.legacy_cache_path = self.sync / 'setup.local.json'
        self.legacy_preflight_path = self.sync / 'preflight.local.json'
        self.completed = []
        self.env = os.environ.copy()
        # Only this invocation's explicit setup run may collect creation receipts or update version ledger.
        self.env.pop('MULTICA_SETUP_TRACK_CREATES', None)
        self.env.pop('MULTICA_SETUP_WRITE_VERSIONS', None)
        self.env['PYTHONDONTWRITEBYTECODE'] = '1'
        self.env['PYTHONUTF8'] = '1'
        self.env['PYTHONIOENCODING'] = 'utf-8'
        self.python = sys.executable

    def stage(self, name, note_zh=None, note_en=None):
        self.completed.append(name)
        translated = '已预览 ' + name[8:] if name.startswith('preview ') else STAGES.get(name, name)
        zh = translated + (f'（{note_zh}）' if note_zh else '')
        en = name + (f' ({note_en})' if note_en else '')
        self.console.say('[OK] ' + zh, '[OK] ' + en)

    def _template_skills(self, language):
        return setup_versions.collect_template_skills(self.root / 'templates' / language / 'skills')

    @staticmethod
    def _read_template_instructions(path):
        return setup_versions.read_template_instructions(path)

    def _evaluate_starters(self, url, workspace, runtime, provider, language, name_prefix,
                           selected_starters, bootstrap, specs, names, agent_records, squad_records,
                           runtimes, ledger):
        """Compare live remote resources against deterministic desired versions for fast early exit."""
        result = dict(
            up_to_date={key: False for key in selected_starters},
            starter_versions={},
            skill_versions={},
            agent_versions={},
            squad_versions={},
            members={},
            skills_list=None,
        )
        agents_by_name = {
            item.get('name'): item for item in agent_records
            if isinstance(item, dict) and item.get('name') and not item.get('archived_at')
        }
        squads_by_name = {
            item.get('name'): item for item in squad_records
            if isinstance(item, dict) and item.get('name') and not item.get('archived_at')
        }
        runtime_providers = {
            item['id']: item.get('provider') for item in runtimes
            if isinstance(item, dict) and item.get('id') and not item.get('archived_at')
        }
        defaults = bootstrap.get('defaults') or {}
        agents_root = self.root / 'templates' / language / 'agents'

        # Stage 1 (zero extra HTTP): verify whether all agents and squads in each starter
        # already exist in the live lists with matching settings versions.
        candidate_starters = []
        desired_agents = {}
        desired_squads = {}
        for key in selected_starters:
            stems = STARTER_STEMS[key]
            squad_title = names[key]
            squad_rec = squads_by_name.get(squad_title)
            if (not squad_rec or not squad_rec.get('id') or not same_workspace(squad_rec, workspace)
                    or not setup_versions.squad_record_complete(squad_rec)):
                continue
            squad_path = self.root / 'templates' / language / 'squad' / key / 'squad.md'
            if not squad_path.is_file():
                continue
            try:
                squad_inst = self._read_template_instructions(squad_path)
            except OSError:
                continue
            all_agents_match = True
            starter_agent_ids = {}
            starter_agent_vers = {}
            for stem in stems:
                spec = specs[stem]
                aname = spec['name']
                arec = agents_by_name.get(aname)
                tpath = agents_root / f'{stem}.md'
                if (not arec or not arec.get('id') or not same_workspace(arec, workspace)
                        or not setup_versions.agent_record_complete(arec) or not tpath.is_file()):
                    all_agents_match = False
                    break
                if arec.get('runtime_id') != runtime:
                    all_agents_match = False
                    break
                try:
                    inst = self._read_template_instructions(tpath)
                    current_args = agent_arguments(arec.get('custom_args'))
                    effective_provider = provider or runtime_providers.get(runtime)
                    desired_args = current_args or default_args_for_provider(effective_provider)
                    configured_args = agent_arguments(spec.get('custom_args', defaults.get('custom_args')))
                    if not current_args and configured_args:
                        desired_args = configured_args
                    settings = target_model(
                        arec, effective_provider, stem,
                        old_provider=runtime_providers.get(arec.get('runtime_id')),
                        custom_args=desired_args, switching_provider=False,
                    )
                except (OSError, MulticaError):
                    all_agents_match = False
                    break
                desired_ver = setup_versions.agent_settings_version(aname, inst, runtime, desired_args, settings)
                if setup_versions.live_agent_settings_version(arec) != desired_ver:
                    all_agents_match = False
                    break
                starter_agent_ids[stem] = arec['id']
                starter_agent_vers[aname] = desired_ver
            if not all_agents_match:
                continue
            leader_id = starter_agent_ids.get('leader', '')
            desired_sq_ver = setup_versions.squad_version(squad_title, f'Starter: {key}', squad_inst, leader_id)
            if setup_versions.live_squad_version(squad_rec) != desired_sq_ver:
                continue
            candidate_starters.append(key)
            desired_agents[key] = (starter_agent_ids, starter_agent_vers)
            desired_squads[key] = (squad_rec['id'], squad_title, desired_sq_ver, squad_rec.get('updated_at'))

        if not candidate_starters:
            return result

        # Stage 2: only when agents & squads already match, fetch skills + squad members in parallel.
        templates = self._template_skills(language)
        client = MulticaClient(url, token=self.env['MULTICA_API_TOKEN'], timeout=15)
        squad_ids_to_fetch = [(key, desired_squads[key][0]) for key in candidate_starters]
        try:
            with ThreadPoolExecutor(max_workers=min(4, 1 + len(squad_ids_to_fetch))) as pool:
                skills_future = pool.submit(client.list_skills, workspace)
                member_futures = {
                    sq_id: pool.submit(client.list_squad_members, workspace, sq_id)
                    for _, sq_id in squad_ids_to_fetch
                }
                remote_skills_raw = skills_future.result()
                live_members = {sq_id: fut.result() for sq_id, fut in member_futures.items()}
        except MulticaError:
            return result
        if not isinstance(remote_skills_raw, list) or any(not isinstance(m, list) for m in live_members.values()):
            return result

        remote_skills = {
            item['name']: item for item in remote_skills_raw
            if isinstance(item, dict) and item.get('name') and not item.get('archived_at')
        }
        result['skills_list'] = remote_skills_raw
        result['members'] = live_members

        for key in candidate_starters:
            stems = STARTER_STEMS[key]
            starter_agent_ids, starter_agent_vers = desired_agents[key]
            sq_id, sq_title, sq_ver, sq_updated = desired_squads[key]
            wanted_skills = sorted({s for stem in stems for s in specs[stem].get('skills', [])})
            skill_ids = {}
            skill_vers = {}
            skills_ok = True
            for sname in wanted_skills:
                rskill = remote_skills.get(sname)
                payload = templates.get(sname)
                if not rskill or not rskill.get('id') or not same_workspace(rskill, workspace):
                    skills_ok = False
                    break
                if payload is not None:
                    dver = setup_versions.skill_version(payload)
                    cached_entry = ledger.get_skill(url, workspace, sname) if ledger else None
                    if not setup_versions.skill_fast_match(rskill, payload, dver, cached_entry):
                        skills_ok = False
                        break
                    skill_vers[sname] = dver
                skill_ids[sname] = rskill['id']
            if not skills_ok:
                continue

            bindings_ok = True
            binding_vers = {}
            for stem in stems:
                spec = specs[stem]
                aname = spec['name']
                desired_sids = [skill_ids[s] for s in spec.get('skills', []) if s in skill_ids]
                if desired_sids:
                    if setup_versions.agent_record_bindings_match(agents_by_name[aname], desired_sids, 'ensure') is not True:
                        bindings_ok = False
                        break
                    binding_vers[aname] = setup_versions.agent_bindings_version(desired_sids, 'ensure')
            if not bindings_ok:
                continue

            members_raw = live_members.get(sq_id, [])
            members_by_id = {
                (m.get('member_id') or m.get('agent_id')): m for m in members_raw
                if isinstance(m, dict) and m.get('member_type') in (None, 'agent')
            }
            members_ok = True
            member_pairs = []
            for stem in stems:
                aid = starter_agent_ids[stem]
                role = specs[stem].get('role', '')
                if aid not in members_by_id:
                    members_ok = False
                    break
                member_pairs.append((aid, members_by_id[aid].get('role') or role))
            if not members_ok:
                continue

            members_ver = setup_versions.squad_members_version(member_pairs)
            st_ver = setup_versions.starter_version(
                key, skill_vers, starter_agent_vers, binding_vers, sq_ver, members_ver,
            )
            result['up_to_date'][key] = True
            result['starter_versions'][key] = st_ver
            result['skill_versions'].update(skill_vers)
            result['agent_versions'].update(starter_agent_vers)
            result['squad_versions'][sq_title] = dict(
                id=sq_id, version=sq_ver, members_version=members_ver, updated_at=sq_updated,
            )
        return result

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
        # Accept legacy bridge keys on read so existing users upgrade cleanly; they are omitted on next save.
        optional_keys = {'project_id', 'repo_urls', 'name_prefix',
                         'team_workspace_id', 'bridge', 'agent_intake', 'intake_runtime_id'}
        base_keys = {'version', 'workspace_id', 'runtime_id', 'repos', 'starter',
                     'language', 'cli_path', 'python_path'}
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
                or data['provider'] not in (None,) + SUPPORTED_PROVIDERS
                or data['starter'] not in ('software-development', 'software-development-reviewed')
                or data['language'] not in ('zh_CN', 'en_US') or not isinstance(data['repos'], list)
                or not data['repos'] or any(not printable(x) or not Path(x).is_absolute() for x in data['repos'])
                or any(not printable(data[x]) or not Path(data[x]).is_absolute() for x in ('cli_path', 'python_path'))):
            raise SetupError('Invalid setup cache schema; existing selections were not reset.')
        if 'name_prefix' in data and data['name_prefix'] is not None:
            try:
                data = dict(data)
                data['name_prefix'] = normalize_name_prefix(data['name_prefix'])
            except ValueError:
                raise SetupError('Invalid cached name prefix; existing selections were not reset.') from None
        for field in ('workspace_id', 'runtime_id'):
            uid(data[field])
        if data.get('project_id') is not None:
            uid(data['project_id'])
        if 'repo_urls' in data and (not isinstance(data['repo_urls'], list) or len(data['repo_urls']) != len(data['repos'])
                                   or any(not isinstance(x, str) or not x or project_binding.github_url(x) != x for x in data['repo_urls'])):
            raise SetupError('Invalid cached repository URLs; existing selections were preserved.')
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
        local_state.migrate_intake(self.cache_dir / 'issue-intake', self.sync / 'issue-intake', self.root)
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

    def services(self, daemon=False):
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
        _, token, _ = self.connection()
        if not token or not self.env.get('MULTICA_API_URL'):
            raise SetupError('API Token/URL missing; use --mode run in a terminal or connection environment variables.')
        cached = self.cache()  # start can reuse only executable selections, never bootstrap.
        self.python = executable(args.python_path or sys.executable, 'Python')
        self.cli = CLI(native_cli(args.cli_path or cached.get('cli_path')), self.env)
        self.cli.check_version()
        self.services(daemon=True)
        return 0

    def run_hint(self):
        """Resume the same setup intent without optional-argument notation."""
        command = ['python', 'multica-setup.py', '--mode', 'run']
        for name in ('repo', 'workspace', 'runtime', 'starter', 'name_prefix',
                     'provider', 'language', 'cli_path', 'python_path', 'api_url', 'project', 'repo_url'):
            value = getattr(self.args, name)
            for item in value if isinstance(value, list) else [value]:
                if item is not None:
                    # Never echo a credential accidentally repeated in a selector.
                    if any(token in str(item) for token in self.used_tokens if token):
                        continue
                    command.extend(['--' + name.replace('_', '-'), str(item)])
        if self.args.start_daemon:
            command.append('--start-daemon')
        if self.args.non_interactive:
            command.append('--non-interactive')
        if self.console.language == 'en':
            command.extend(['--output-lang', 'en'])
        # Windows examples run in PowerShell; POSIX examples run in a shell.
        quote = (lambda value: "'" + value.replace("'", "''") + "'"
                 if not re.fullmatch(r'[A-Za-z0-9_./:=+-]+', value) else value) if os.name == 'nt' else shlex.quote
        self.console.command(' '.join(quote(value) for value in command))

    def next_steps(self, names, name_prefix):
        command = 'python multica-setup.py'
        locale = ' --output-lang en' if self.console.language == 'en' else ''
        def show(options):
            self.console.command(command + ' ' + options + locale)
        self.console.section('安装完成', 'Installation complete')
        self.console.item('命名前缀' if self.console.language != 'en' else 'Name prefix', name_prefix)
        intake_bot = intake_setup.intake_name(name_prefix)
        self.console.item('接单 Bot（工作区可见）' if self.console.language != 'en' else 'Intake bot (workspace-visible)', intake_bot)
        for name in names.values():
            self.console.print('  ' + name)
        self.console.section('下一步（在本模板库根目录执行）', 'Next steps (run from the template library root)')
        self.console.say('设置只需完成一次；日常不必重复运行 --mode run。以下是操作说明，不会自动启动服务或创建任务。',
                         'Setup is done once; daily use does not require --mode run. The instructions below do not start services or create tasks automatically.')
        self.console.say('若上方仍有 PENDING / BLOCKED，先处理具体缺口；安装完成不等于任务开工条件已全部验证。',
                         'Resolve any PENDING / BLOCKED items above first; installation does not establish verified execution readiness.')
        dev = next(name for key, name in names.items() if key != 'bug-fix')
        fix = names.get('bug-fix', squad_name(starter='bug-fix', prefix=name_prefix))
        self.console.say('小队与 Bots 已直接创建在目标工作区，并统一带有当前用户及机器前缀，无需跨区桥接。小队 bots 设为 Only for me（仅自己可用），接单 bot 设为工作区可见/可用。',
                         'Squads and Bots are created directly in the target workspace with your user/machine prefix; no workspace bridging is needed. Squad bots are Only for me (private) while the Intake bot is workspace-visible and usable.')
        self.console.say('保持设置时选定的 Desktop / daemon runtime 已授权并在线，在该工作区创建 Issue：',
                         'Keep the selected Desktop / daemon runtime authenticated and online, then create an Issue in that workspace:')
        self.console.item('统一接单入口（推荐，自动整理并分流）' if self.console.language != 'en' else 'Single intake entry (recommended, auto-triage)', intake_bot)
        self.console.item('直接指派开发队（功能 / 需求）' if self.console.language != 'en' else 'Direct feature / requirement Squad', dev)
        self.console.item('直接指派修复队（Bug 修复）' if self.console.language != 'en' else 'Direct bug-fix Squad', fix)
        self.console.say('也可在本模板库调用 multica-create-issue 整理并分配需求；默认不启动模型。之后在 Multica 按正常流程开始任务，G0/G4 在该 Issue 确认。',
                         'You can also invoke multica-create-issue in this library to prepare and assign the request; creation does not start a model by default. Start the task through normal Multica workflow and confirm G0/G4 on that Issue.')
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
        self.console.say('初始化保存的 API Token 不替代原生 profile 登录。登录与模型授权就绪后，按需启动本机 daemon：',
                         'The setup API Token does not replace native profile login. Once login and model authorization are ready, start the local daemon if needed:')
        if self.args.start_daemon:
            self.console.say('本次已显式启动 daemon；仅在后续停止或重启电脑后需要恢复时使用。',
                             'The daemon was explicitly started this run; use this later only if stopped or after a reboot.')
        show('--mode start --start-daemon')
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
        if args.name_prefix is not None:
            try:
                name_prefix = normalize_name_prefix(args.name_prefix)
            except ValueError as error:
                raise SetupError(str(error)) from None
        elif cached.get('name_prefix'):
            name_prefix = cached['name_prefix']
        else:
            profile = self.cli.call(workspace, ['user', 'profile', 'get'])
            try:
                name_prefix = user_host_prefix(profile)
            except ValueError as error:
                raise SetupError(str(error)) from None
        safe_prefix = name_prefix
        for secret in self.used_tokens:
            safe_prefix = safe_prefix.replace(secret, '[redacted]')
        self.console.item(self.console.text('命名前缀', 'Name prefix'), ''.join(c for c in safe_prefix if c.isprintable()))
        self.env['MULTICA_WORKSPACE_ID'] = workspace
        bootstrap = read_object(self.sync / 'squad-bootstrap.example.json')
        try:
            names = {key: squad_name(bootstrap['squad'].get('name'), key, prefix=name_prefix) for key in (starter, 'bug-fix')}
            target_stems = {stem for key in selected_starters for stem in STARTER_STEMS[key]}
            specs = {spec['stem']: dict(spec, name=agent_name(spec, name_prefix)) for spec in bootstrap['agents']}
        except ValueError as error:
            raise SetupError(str(error)) from None
        target_agent_names = [specs[stem]['name'] for stem in target_stems] + [intake_setup.intake_name(name_prefix)]
        target_agents = set(target_agent_names)
        if len(target_agents) != len(target_agent_names):
            raise SetupError('Duplicate configured Agent names across selected stems; no setup writes started.')
        target_squads = {names[key] for key in selected_starters}
        live_lists = {}
        for kind, wanted in (('agent', target_agents), ('squad', target_squads)):
            counts = dict.fromkeys(wanted, 0)
            listed = records(self.cli.call(workspace, [kind, 'list']))
            live_lists[kind] = listed
            for record in listed:
                name = record.get('name')
                if name in counts:
                    if record.get('workspace_id') != workspace:
                        raise SetupError('Bootstrap target workspace mismatch; no setup writes started.')
                    uid(record.get('id'))
                    counts[name] += 1
            if any(count > 1 for count in counts.values()):
                raise SetupError('Duplicate target ' + kind + ' names; no bootstrap or connection-settings writes started.')
        agent_records = live_lists['agent']
        squad_records = live_lists['squad']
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
        state = dict(version=1, workspace_id=workspace, runtime_id=runtime, name_prefix=name_prefix,
                     repos=list(dict.fromkeys(resolved)), starter=starter, provider=provider,
                     language=language, cli_path=cli_path, python_path=self.python)
        state['project_id'] = project_plan['project_id']
        state['repo_urls'] = project_plan['repo_urls']
        # Validate every persistence boundary before the first remote mutation.
        report_bytes = None
        if args.mode == 'run':
            self.migrate_local()
            from setup_cleanup import Journal
            Journal(self.root)  # Validate recovery data before any setup writes.
            for target in (self.settings_path, self.cache_path, self.preflight_path, self.versions_path, self.legacy_preflight_path):
                safe_target(target, self.root)
            report_path = self.preflight_path
            report_bytes = report_path.read_bytes() if report_path.exists() else None
            legacy_report_bytes = self.legacy_preflight_path.read_bytes() if self.legacy_preflight_path.exists() else None
            for command in ('scripts/multica-sync/launch.py', 'scripts/multica-sync/project_setup.py'):
                if not (self.root / command).is_file():
                    raise SetupError('Required existing setup entry point is missing.')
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
            # Persist before bootstrap writes so failures do not lose them.
            save_object(self.cache_path, state, self.root, self.cache_bytes)
            self.cache_bytes = self.cache_path.read_bytes()
            self.retire_cache(self.legacy_cache_path, self.legacy_cache_bytes)
            self.stage('validated selections saved')
            identifier = project_binding.provision(self, project_plan)
            state['project_id'] = identifier
            save_object(self.cache_path, state, self.root, self.cache_bytes)
            if project_plan.get('early_exit'):
                pver = project_plan.get('version', '')
                self.stage('Project and product repositories verified',
                           f'版本 {pver} 未变更，快速跳过', f'version {pver} unchanged, early exit')
            else:
                self.stage('Project and product repositories verified')
        mode = args.mode
        if mode == 'run':
            self.env['MULTICA_SETUP_TRACK_CREATES'] = '1'
            self.env['MULTICA_SETUP_WRITE_VERSIONS'] = '1'
            self.env['MULTICA_SETUP_EXECUTION_WORKSPACE'] = workspace
        ledger = setup_versions.VersionLedger(self.root)
        effective_provider = runtime_record.get('provider') or provider
        eval_result = self._evaluate_starters(
            url, workspace, runtime, effective_provider, language, name_prefix,
            selected_starters, bootstrap, specs, names, agent_records, squad_records,
            runtimes, ledger,
        )
        ran_any_bootstrap = False
        early_exits = []
        if project_plan.get('early_exit'):
            early_exits.append('project')
        for idx, key in enumerate(selected_starters):
            if mode == 'run' and eval_result['up_to_date'].get(key):
                ver = eval_result['starter_versions'].get(key, '')
                early_exits.append(key)
                self.stage(key, f'版本 {ver} 未变更，快速跳过', f'version {ver} unchanged, early exit')
                continue
            command = [self.python, self.sync / 'launch.py', '--mode', mode, '--starter', key,
                       '--cli-path', cli_path, '--python-path', self.python, '--runtime', runtime,
                       '--name-prefix', name_prefix]
            # Kept for command compatibility; bootstrap owns scoped argument setup.
            if args.provider:
                command += ['--provider', args.provider]
            run_child(command, env=self.env, timeout=600, operation='Starter preview' if mode == 'dry-run' else 'Starter bootstrap')
            # The launcher consumes the workspace env; verify that same selected target afterwards.
            record = self.cli.call(workspace, ['workspace', 'get', workspace])
            if not isinstance(record, dict) or record.get('id') != workspace:
                raise SetupError('Workspace read-back changed after bootstrap; later stages stopped.')
            if mode == 'run':
                ran_any_bootstrap = True
            self.stage(('preview ' if mode == 'dry-run' else '') + key)
            # Refresh live lists for subsequent starters so shared skills/agents updated by
            # the first starter allow the second starter to early-exit when unchanged.
            if mode == 'run' and idx + 1 < len(selected_starters):
                agent_records = records(self.cli.call(workspace, ['agent', 'list']))
                squad_records = records(self.cli.call(workspace, ['squad', 'list']))
                ledger = setup_versions.VersionLedger(self.root)
                next_eval = self._evaluate_starters(
                    url, workspace, runtime, effective_provider, language, name_prefix,
                    selected_starters[idx + 1:], bootstrap, specs, names, agent_records, squad_records,
                    runtimes, ledger,
                )
                eval_result['up_to_date'].update(next_eval['up_to_date'])
                eval_result['starter_versions'].update(next_eval['starter_versions'])
                eval_result['skill_versions'].update(next_eval['skill_versions'])
                eval_result['agent_versions'].update(next_eval['agent_versions'])
                eval_result['squad_versions'].update(next_eval['squad_versions'])
                eval_result['members'].update(next_eval['members'])
        intake_meta = {}
        intake_setup.ensure_intake(
            self, workspace, runtime, effective_provider,
            name_prefix, language, names[starter], names['bug-fix'], dry_run=(mode == 'dry-run'),
            agents=None if ran_any_bootstrap else agent_records,
            squads=None if ran_any_bootstrap else squad_records,
            runtimes=runtimes,
            out_meta=intake_meta,
        )
        if mode == 'run' and intake_meta.get('early_exit'):
            iver = intake_meta.get('version', '')
            early_exits.append('intake')
            self.stage('intake agent ready', f'版本 {iver} 未变更，快速跳过', f'version {iver} unchanged, early exit')
        else:
            self.stage('preview intake' if mode == 'dry-run' else 'intake agent ready')
        if mode == 'dry-run':
            self.stage('product context preview')
        live_snapshot = None
        if not ran_any_bootstrap and all(eval_result['up_to_date'].get(k) for k in selected_starters):
            live_snapshot = dict(
                runtimes=runtimes,
                squads=squad_records,
                agents=agent_records,
                members=eval_result['members'],
            )
        report = runtime_preflight.collect(
            MulticaClient(url, token=self.env['MULTICA_API_TOKEN'], timeout=5), self.cli.call,
            workspace, runtime, {names[key]: STARTER_STEMS[key] for key in selected_starters},
            [specs[stem] for stem in target_stems], url,
            preview=mode == 'dry-run',
            live_snapshot=live_snapshot)
        context_versions = {}
        for plan in context_plans:
            mpath = Path(plan['root']) / 'MULTICA.md'
            mbytes = mpath.read_bytes() if mpath.is_file() else None
            context_versions[str(plan['root'])] = setup_versions.context_version(str(plan['root']), mbytes, language)
        bundle_ver = setup_versions.setup_bundle_version(
            workspace, runtime, effective_provider, name_prefix, language,
            eval_result['starter_versions'], intake_meta.get('version'),
            project_plan.get('version'), context_versions,
        )
        required_gaps = sum(key in project_context.REQUIRED_CONTEXT for plan in context_plans for key in plan['missing'])
        report['context'] = dict(status='PENDING' if required_gaps else 'STATIC_OK', required_gaps=required_gaps)
        report['project'] = dict(status='PLANNED' if mode == 'dry-run' else 'VERIFIED',
                                 project_id=project_plan['project_id'], repository_count=len(project_plan['repos']),
                                 resource_count=len(project_plan['resources']),
                                 version=project_plan.get('version'))
        report['name_prefix'] = name_prefix
        report['versions'] = dict(
            schema=setup_versions.VERSION_SCHEMA,
            bundle=bundle_ver,
            project=project_plan.get('version'),
            intake=intake_meta.get('version'),
            starters=eval_result['starter_versions'],
            early_exits=early_exits,
        )
        if mode == 'run':
            ledger = setup_versions.VersionLedger(self.root)
            if eval_result['skill_versions'] and isinstance(eval_result.get('skills_list'), list):
                skills_by_name = {
                    item['name']: item for item in eval_result['skills_list']
                    if isinstance(item, dict) and item.get('name') and item.get('id')
                }
                for sname, sver in eval_result['skill_versions'].items():
                    rskill = skills_by_name.get(sname)
                    if rskill:
                        ledger.set_skill(url, workspace, sname, rskill['id'], sver, rskill.get('updated_at'))
            if project_plan.get('version'):
                ledger.set_section(url, workspace, 'project', dict(
                    id=project_plan.get('project_id'), title=project_plan.get('title'),
                    version=project_plan.get('version'),
                ))
            if intake_meta.get('version'):
                ledger.set_section(url, workspace, 'intake', dict(
                    id=intake_meta.get('id'), name=intake_meta.get('name'),
                    version=intake_meta.get('version'), updated_at=intake_meta.get('updated_at'),
                ))
            if eval_result['starter_versions']:
                ledger.set_section(url, workspace, 'starters', dict(eval_result['starter_versions']))
            if eval_result['agent_versions']:
                ledger.set_section(url, workspace, 'agents', dict(eval_result['agent_versions']))
            if eval_result['squad_versions']:
                ledger.set_section(url, workspace, 'squads', dict(eval_result['squad_versions']))
            ledger.set_section(url, workspace, 'contexts', context_versions)
            ledger.set_section(url, workspace, 'bundle', dict(version=bundle_ver))
            ledger.save()
            report_path = self.preflight_path
            save_object(report_path, report, self.root, report_bytes)
            self.retire_cache(self.legacy_preflight_path, legacy_report_bytes)
        self.console.section('初始化与主机预检结果', 'Initialization and host preflight results')
        self.console.print(self.console.text('上下文: ', 'Context: ') + report['context']['status'])
        self.console.print(self.console.text('运行时: ', 'Runtime: ') + report['runtime_status'] +
                           self.console.text('；本机归属: ', '; local ownership: ') + report['local_ownership'])
        if report['local_ownership'] == 'DESKTOP_SAME_DEVICE':
            self.console.say('Desktop 元数据表明运行时属于本机；原生 CLI daemon 状态单独报告，无需为此另启服务。',
                             'Desktop metadata identifies this device; native CLI daemon status is separate and does not require another service.')
        self.console.print(self.console.text('技能清单: ', 'Inventory: ') + report.get('inventory', {}).get('status', 'UNOBSERVED') +
                           self.console.text('；选中角色: ', '; selected roles: ') + report.get('roles', {}).get('status', 'UNOBSERVED'))
        self.console.say('只读预检保留现有技能及配置，核对必需 multica-* 技能绑定。实际任务证据 UNOBSERVED。',
                         'Read-only preflight preserves existing skills/settings and checks required multica-* bindings. Actual task evidence: UNOBSERVED.')
        self.console.say('setup 不运行真实任务：UNOBSERVED / execution_ready=false 表示执行能力尚未验证，本身不表示设置失败；配置问题见上下文及角色预检结果。',
                         'Setup does not run actual tasks: UNOBSERVED / execution_ready=false means execution is not yet verified, not a setup failure by itself; see context and role checks for configuration issues.')
        self.console.say('G0: 默认通过（高风险/范围冲突/关键输入缺失时升级人工）；G4: 独立验收通过后自动放行（高风险或验收不确定时人工确认）。execution_ready=false。',
                         'G0: default-approved unless high risk, scope conflict or missing input; G4: auto-pass after independent verification unless high risk or uncertain. execution_ready=false.')
        if mode == 'run':
            self.services(args.start_daemon)
        if mode == 'run':
            self.next_steps(names, name_prefix)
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
        '  python multica-setup.py --mode auth',
        '  python multica-setup.py --mode discover --workspace team',
        '  python multica-setup.py --mode run --non-interactive --repo ../product --repo-url https://github.com/org/product --workspace team --runtime Codex',
        '  python multica-setup.py --mode run --non-interactive --repo ../product --repo-url https://github.com/org/product --workspace team --provider antigravity',
        '  python multica-setup.py --mode start --start-daemon',
        '  python multica-setup.py --cleanup',
        '  python multica-setup.py --cleanup --cleancache --mode run --yes'])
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
                        help=t('默认 dry-run：只读预览；run：在指定工作区创建带用户前缀的双队、Bots 与 Project 并缓存；auth：仅隐藏输入、验证并保存 API Token；discover：只读 JSON 工作区 / runtime 候选；start：启动原生 CLI daemon。',
                               'Mode, default dry-run: read-only preview; run: create prefixed Squads, Bots and Project directly in the selected workspace and cache choices; auth: masked API Token input, validation and local saving only; discover: read-only workspace/runtime JSON candidates; start: start the native CLI daemon.'))
    result.add_argument('--non-interactive', action='store_true', help=t('仅 dry-run/run：禁止所有终端提问。供 coding agent 在对话中收集选择后传入参数；缺少选择时退出。', 'Dry-run/run only: disable all terminal prompts. Coding agents collect choices in chat and pass selectors; missing selections stop execution.'))
    result.add_argument('--cleanup', action='store_true', help=t('预览已配置工作区中的创建记录与旧资源候选；无记录时核对模板、绑定与成员关系（仅限当前前缀或旧未加前缀资源）。--mode run 确认后先删归属已核验的 Autopilot 自动化，再清理 Squad（groups）/ Agent（bots）/ Skill；无关自动化引用时停止。', 'Preview creation receipts and corroborated legacy candidates in the configured workspace (scoped to your prefix or legacy unprefixed resources). --mode run deletes verified owned Autopilot automations before Squads (groups), Agents (bots) and Skills; unrelated automation references block cleanup.'))
    result.add_argument('--cleancache', action='store_true', help=t('预览本地重置；--mode run 清除连接凭据、.cache 中的选择 / 预检和旧缓存，让下次从头配置。保留创建记录；可与 --cleanup 同用。', 'Preview local reset; --mode run clears saved connection credentials, .cache selections/preflight and legacy caches for fresh setup. Keep creation receipts; may combine with --cleanup.'))
    result.add_argument('--yes', action='store_true', help=t('仅清理且 --mode run 时使用；确认已展示的清理范围，非交互执行必需。', 'Cleanup with --mode run only: confirm the displayed scope; required for unattended execution.'))
    result.add_argument('--repo', action='append', metavar='DIRECTORY', help=t('已有产品仓库，可重复指定。默认缓存仓库；首次 run 终端询问。相对路径以调用目录为准。', 'Existing product repo directory, repeatable. Default: cached repos, otherwise terminal run prompt. Relative to the caller directory.'))
    for name, zh, en in (
            ('workspace', '直接创建小队、Bots 与 Project 的目标工作区', 'Target workspace receiving prefixed Squads, Bots, Skills and Project'),
            ('runtime', '已有 Agent 运行时', 'Existing Agent runtime')):
        result.add_argument('--' + name, metavar='SELECTOR', help=t(zh + '。精确名称、slug 或完整 UUID。默认缓存；唯一记录自动选择，否则 run 终端编号选择。', en + '. Exact name, slug or full UUID. Default: cache, then sole record or numbered terminal choice in run.'))
    result.add_argument('--name-prefix', metavar='PREFIX', help=t('Bots 与小队的命名前缀（自动追加连字符，如 alice[pc-work]-Leader）。默认自动取当前登录用户 username/name 与本机机器名，即 <用户>[<机器名>]。', 'Name prefix for created Bots and Squads (joined with `-`, e.g. alice[pc-work]-Leader). Default: auto-derived as <username|name>[<hostname>].'))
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
    result.add_argument('--start-daemon', action='store_true', help=t('仅 run/start；默认 false。', 'Run/start only; default false.'))
    result.add_argument('--project', help=t('目标工作区 Project 的精确名称或 UUID；默认复用缓存，否则取首个产品目录名；多个 --repo 归入同一产品 Project。', 'Exact target Project title or UUID; reuse cache or first repository directory name. Repeated --repo belongs to one product Project.'))
    result.add_argument('--repo-url', action='append', help=t('仓库 GitHub URL，可重复；与 --repo 按顺序一一对应。默认缓存或 Git origin；URL 与本地目录均须关联并回读。', 'Repeatable GitHub repository URL, paired with --repo in order. Default: cache or Git origin. Both URL and local directory are attached and read back.'))
    return result


def validate_args(args):
    if args.name_prefix is not None:
        if args.mode not in ('dry-run', 'run') or args.cleanup or args.cleancache:
            raise SetupError('Invalid arguments; use --help for supported options.')
        try:
            normalize_name_prefix(args.name_prefix)
        except ValueError as error:
            raise SetupError(str(error)) from None
    if args.repo_url and (args.mode not in ('dry-run', 'run') or args.cleanup or args.cleancache):
        raise SetupError('--repo-url requires setup dry-run/run without cleanup or task flags.')
    if args.project is not None and (not printable(args.project) or len(args.project) > 200):
        raise SetupError('Project title must be printable and at most 200 characters.')
    if args.project and (args.mode not in ('dry-run', 'run') or args.cleanup or args.cleancache):
        raise SetupError('--project requires setup dry-run/run without cleanup or task flags.')
    if args.mode in ('auth', 'discover'):
        if any((args.cleanup, args.cleancache, args.yes, args.repo, args.runtime,
                args.starter, args.provider, args.language,
                args.start_daemon, args.python_path, args.non_interactive,
                args.mode == 'auth' and args.workspace)):
            raise SetupError('Auth/discover accept connection options only; discover also accepts --workspace.')
        return
    if args.non_interactive and (args.mode not in ('dry-run', 'run') or args.cleanup or args.cleancache):
        raise SetupError('--non-interactive requires setup dry-run/run without cleanup.')
    if args.cleanup or args.cleancache:
        if (args.mode not in ('dry-run', 'run') or any((args.repo, args.runtime,
                args.starter, args.provider, args.language,
                args.start_daemon, args.python_path))):
            raise SetupError('Cleanup accepts dry-run/run and connection selectors only; omit setup/lifecycle flags.')
        if not args.cleanup and any((args.workspace, args.cli_path, args.api_url)):
            raise SetupError('Cache cleanup is local and rejects connection selectors.')
        if args.yes and args.mode != 'run':
            raise SetupError('--yes requires cleanup with --mode run.')
        return
    if args.yes:
        raise SetupError('--yes requires cleanup with --mode run.')
    setup_flags = any((args.repo, args.workspace, args.runtime, args.starter,
                       args.provider, args.language, args.name_prefix))
    if args.mode == 'start' and setup_flags:
        raise SetupError('Lifecycle mode rejects setup flags; run setup separately.')
    if args.mode not in ('run', 'start') and args.start_daemon:
        raise SetupError('Start flags require explicit --mode run or --mode start.')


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
        if args.mode == 'auth':
            return wizard.auth()
        if args.mode == 'discover':
            return wizard.discover()
        if args.cleanup or args.cleancache:
            import setup_cleanup
            return setup_cleanup.run(wizard)
        if args.mode == 'start':
            return wizard.lifecycle()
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
        if wizard and wizard.env.get('MULTICA_API_URL'):
            origin = urlsplit(wizard.env['MULTICA_API_URL'])
            ui.print(ui.text('API 来源: ', 'API origin: ') + origin.scheme + '://' + origin.netloc, file=sys.stderr)
        if error.category == 'authentication':
            ui.say('仅初始工作区发现可在终端替换 Token。请检查账户权限，并在本机运行 --mode auth 验证凭据，再返回 coding agent 继续核验身份与选择。',
                   'Only initial workspace discovery can replace the Token in a terminal. Check account permissions and run --mode auth locally, then return to your coding agent to revalidate identities and selections.', file=sys.stderr)
    except (SetupError, project_context.SetupError, local_state.LocalStateError) as error:
        ui.print('setup: ' + ui.error(str(error)), file=sys.stderr)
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
