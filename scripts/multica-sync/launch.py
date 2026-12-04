#!/usr/bin/env python3
"""Bootstrap a Starter and optionally preflight/update Codex runtime arguments."""
import sys

if __name__ == '__main__':
    sys.dont_write_bytecode = True
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import uuid

HERE = Path(__file__).resolve().parent
WANTED = ['-c', 'sandbox_mode="danger-full-access"', '-c', 'approval_policy="never"']


class LaunchError(Exception):
    """Safe diagnostics, without raw CLI records or credentials."""


def native_cli(value=None):
    selected = value or os.environ.get('MULTICA_CLI_PATH') or shutil.which('multica')
    if not selected and os.name == 'nt' and os.environ.get('LOCALAPPDATA'):
        selected = str(Path(os.environ['LOCALAPPDATA']) /
                       'Programs/@multicadesktop/resources/app.asar.unpacked/resources/bin/multica.exe')
    found = (str(Path(selected).resolve()) if selected and Path(selected).is_file()
             and os.access(selected, os.X_OK) else shutil.which(selected) if selected else None)
    if not found or Path(found).suffix.lower() in ('.cmd', '.bat', '.ps1'):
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
    path = HERE / 'config.local.json'
    if path.exists():
        try:
            config = json.loads(path.read_text(encoding='utf-8-sig'))
            if not isinstance(config, dict):
                raise ValueError()
        except (OSError, ValueError, UnicodeError):
            raise LaunchError('Invalid local config; existing data was preserved.') from None
    token = env.get('MULTICA_API_TOKEN') or config.get('api_token')
    url = env.get('MULTICA_API_URL') or config.get('base_url')
    if args.agent == 'codex' and (not isinstance(token, str) or not token.strip()
                                 or not isinstance(url, str) or not url.strip()):
        raise LaunchError('Codex setup requires API URL and API token from environment or config.local.json.')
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
    command = [args.python_path or sys.executable, '-B', HERE / 'bootstrap_squad.py',
               '--config', HERE / 'squad-bootstrap.example.json', '--workspace', workspace,
               '--starter', args.starter]
    if args.runtime:
        command += ['--runtime', args.runtime]
    if args.mode == 'dry-run':
        command.append('--dry-run')
    child(command, env)
    if args.agent != 'codex':
        return
    runtimes = call(['runtime', 'list', '--output', 'json'])
    agents = call(['agent', 'list', '--output', 'json'])
    if (not isinstance(runtimes, list) or not isinstance(agents, list)
            or any(not isinstance(x, dict) for x in runtimes + agents)):
        raise LaunchError('Expected runtime and agent lists as JSON arrays.')
    runtime_ids = {x['id'] for x in runtimes if x.get('provider') == 'codex'}
    agent_ids = list(dict.fromkeys(x['id'] for x in agents if x.get('runtime_id') in runtime_ids))

    def get(agent_id):
        value = call(['agent', 'get', agent_id, '--output', 'json'])
        if (not isinstance(value, dict) or not all(k in value for k in
                ('id', 'name', 'custom_args', 'workspace_id', 'runtime_id'))
                or value['id'] != agent_id or value['workspace_id'] != workspace
                or value['runtime_id'] not in runtime_ids):
            raise LaunchError('Agent identity, workspace or Codex runtime changed.')
        argv = value['custom_args']
        if argv is not None and (not isinstance(argv, list) or any(not isinstance(x, str) for x in argv)):
            raise LaunchError('Agent custom_args must be an array of strings or null.')
        return value

    snapshots = []
    for agent_id in agent_ids:
        value = get(agent_id)
        if 'MULTICA_BRIDGE_INTERFACE_V1' in (value.get('instructions') or ''):
            print('Preserved owned bridge interface runtime arguments.')
            continue
        if (value['custom_args'] or []) not in ([], WANTED):
            raise LaunchError('Existing custom args need manual merging. No argument writes started.')
        snapshots.append({key: value[key] for key in ('id', 'name', 'custom_args')})
        print('Checked: ' + value['name'])
    if args.mode == 'dry-run':
        print('Preflight passed: %d Codex agents. Dry-run: no arguments or backups written.' % len(snapshots))
        return
    if not snapshots:
        print('No eligible Codex agent arguments to change.')
        return
    backup = HERE / ('agent-args-backup-%s-%s.json' % (datetime.now().strftime('%Y%m%d-%H%M%S'), uuid.uuid4().hex))
    with backup.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(snapshots, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    print('Backup: ' + str(backup))
    for snapshot in snapshots:
        fresh = get(snapshot['id'])
        if 'MULTICA_BRIDGE_INTERFACE_V1' in (fresh.get('instructions') or ''):
            raise LaunchError('Agent became an owned bridge interface; later updates stopped.')
        current = fresh['custom_args'] or []
        if current != (snapshot['custom_args'] or []) and current != WANTED:
            raise LaunchError('Concurrent argument change detected; later updates stopped.')
        if current != WANTED:
            call(['agent', 'update', snapshot['id'], '--custom-args', json.dumps(WANTED), '--output', 'json'])
        if get(snapshot['id'])['custom_args'] != WANTED:
            raise LaunchError('Read-back verification failed; later updates stopped.')
        print('Saved and verified: ' + snapshot['name'])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('dry-run', 'run'), default='dry-run')
    parser.add_argument('--starter', choices=('software-development', 'software-development-reviewed', 'bug-fix'),
                        default='software-development')
    for key in ('agent', 'cli-path', 'python-path', 'runtime'):
        parser.add_argument('--' + key)
    try:
        launch(parser.parse_args(argv))
        return 0
    except LaunchError as error:
        print('launch: ' + str(error), file=sys.stderr)
    except (OSError, ValueError, TypeError, KeyError):
        print('launch: Invalid data or I/O failure; raw details suppressed.', file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())
