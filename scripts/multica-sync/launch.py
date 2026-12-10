#!/usr/bin/env python3
"""Bootstrap a Starter with verified, role-specific runtime defaults."""
import sys

if __name__ == '__main__':
    sys.dont_write_bytecode = True
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import uuid

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import local_state
from agent_args import SUPPORTED_PROVIDERS
from starter_names import normalize_name_prefix, user_host_prefix


class LaunchError(Exception):
    """Safe diagnostics, without raw CLI records or credentials."""


SHIM_SUFFIXES = ('.cmd', '.bat', '.ps1')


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
    found = (str(Path(selected).resolve()) if selected and Path(selected).is_file()
             and os.access(selected, os.X_OK) else shutil.which(selected) if selected else None)
    if not found or Path(found).suffix.lower() in SHIM_SUFFIXES:
        raise LaunchError('Native Multica CLI not found; supply --cli-path with an executable.')
    return str(Path(found).resolve())


def child(command, env, structured=False):
    try:
        result = subprocess.run([str(x) for x in command], env=env, stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=600)
    except (OSError, subprocess.TimeoutExpired):
        raise LaunchError('Child command failed or timed out; raw output suppressed.') from None
    if result.returncode:
        raise LaunchError('Child command failed (exit %d); raw output suppressed.' % result.returncode)
    if structured:
        try:
            return json.loads(result.stdout.decode('utf-8-sig'))
        except (ValueError, UnicodeError):
            raise LaunchError('Multica stdout is not valid UTF-8 JSON; raw output suppressed.') from None
    secrets = sorted({env[key] for key in ('MULTICA_API_TOKEN', 'MULTICA_TOKEN', 'MULTICA_COOKIE', 'MULTICA_CSRF')
                      if env.get(key)}, key=len, reverse=True)
    for raw, stream in ((result.stdout, sys.stdout), (result.stderr, sys.stderr)):
        text = raw.decode('utf-8-sig', errors='replace')
        for secret in secrets:
            text = text.replace(secret, '[redacted]')
        if text:
            print(text, end='', file=stream)


def launch(args):
    env = os.environ.copy()
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    env['PYTHONUTF8'] = '1'
    env['PYTHONIOENCODING'] = 'utf-8'
    config = {}
    path = local_state.read_path(HERE.parents[1] / '.cache/config.local.json', HERE / 'config.local.json', HERE.parents[1])
    if path.exists():
        try:
            config = json.loads(path.read_text(encoding='utf-8-sig'))
            if not isinstance(config, dict):
                raise ValueError()
        except (OSError, ValueError, UnicodeError):
            raise LaunchError('Invalid local config; existing data was preserved.') from None
    token = env.get('MULTICA_API_TOKEN') or config.get('api_token')
    url = env.get('MULTICA_API_URL') or config.get('base_url')
    if token:
        env['MULTICA_API_TOKEN'] = env['MULTICA_TOKEN'] = token
    if url:
        env['MULTICA_API_URL'] = env['MULTICA_SERVER_URL'] = url
    cli = native_cli(args.cli_path)
    workspace = env.get('MULTICA_WORKSPACE_ID')

    def call(argv):
        return child([cli] + (['--workspace-id', workspace] if workspace else []) + list(argv), env, True)

    record = call(['workspace', 'get', '--output', 'json'])
    try:
        selected = uuid.UUID(record['id'])
        if not selected.int or len(record['id']) != 36:
            raise ValueError()
        selected = str(selected)
        if workspace and workspace != selected:
            raise ValueError()
    except (ValueError, TypeError, KeyError):
        raise LaunchError('No valid selected workspace; run scripts/multica-login.py --workspace <slug> first.') from None
    workspace = selected
    print('Workspace: ' + workspace)
    if args.name_prefix is not None:
        try:
            prefix = normalize_name_prefix(args.name_prefix)
        except ValueError as error:
            raise LaunchError(str(error)) from None
    else:
        profile = call(['user', 'profile', 'get', '--output', 'json'])
        try:
            prefix = user_host_prefix(profile)
        except ValueError as error:
            raise LaunchError(str(error)) from None
    print('Prefix: ' + prefix)
    runtime = args.runtime
    if args.provider:
        runtimes = call(['runtime', 'list', '--output', 'json'])
        if not isinstance(runtimes, list) or any(not isinstance(x, dict) for x in runtimes):
            raise LaunchError('Malformed runtime inventory; raw output suppressed.')
        active = [x for x in runtimes if not x.get('archived_at') and x.get('workspace_id') in (None, workspace)]
        if runtime:
            matches = [x for x in active if x.get('id') == runtime or x.get('name') == runtime]
            if len(matches) != 1:
                raise LaunchError('Selected --runtime was not uniquely found in the workspace.')
            if matches[0].get('provider') != args.provider:
                raise LaunchError('Selected runtime provider does not match --provider.')
            runtime = matches[0].get('id')
        else:
            matches = [x for x in active if x.get('provider') == args.provider]
            if not matches:
                raise LaunchError('No runtime matches the requested --provider.')
            if len(matches) > 1:
                raise LaunchError('Multiple runtimes match --provider; specify --runtime.')
            runtime = matches[0].get('id')
        if not isinstance(runtime, str) or not runtime:
            raise LaunchError('Matched runtime is missing a valid id.')
    command = [args.python_path or sys.executable, '-B', HERE / 'bootstrap_squad.py',
               '--config', HERE / 'squad-bootstrap.example.json', '--workspace', workspace,
               '--starter', args.starter, '--name-prefix', prefix]
    if runtime:
        command += ['--runtime', runtime]
    if args.mode == 'dry-run':
        command.append('--dry-run')
    child(command, env)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('dry-run', 'run'), default='dry-run')
    parser.add_argument('--starter', choices=('software-development', 'software-development-reviewed', 'bug-fix'),
                        default='software-development')
    parser.add_argument('--provider', choices=SUPPORTED_PROVIDERS)
    for key in ('cli-path', 'python-path', 'runtime', 'name-prefix'):
        parser.add_argument('--' + key)
    try:
        launch(parser.parse_args(argv))
        return 0
    except (LaunchError, local_state.LocalStateError) as error:
        print('launch: ' + str(error), file=sys.stderr)
    except (OSError, ValueError, TypeError, KeyError):
        print('launch: Invalid data or I/O failure; raw details suppressed.', file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())
