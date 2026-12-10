#!/usr/bin/env python3
"""Create a templated Issue and assign a same-workspace Squad with --no-start.

Python 3.9+, stdlib only. Reuses setup credentials and native CLI; never starts
models, changes status on retry, or writes product repository files.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


if __name__ == '__main__':
    sys.dont_write_bytecode = True

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / 'multica-setup.py').is_file())
sys.path.insert(0, str(ROOT / 'scripts/multica-sync'))
import setup_wizard as setup  # noqa: E402
from starter_names import STARTER_NAMES, squad_name, user_host_prefix  # noqa: E402
import local_state  # noqa: E402


class IntakeError(ValueError):
    """Safe fixed diagnostic: do not echo task content or credentials."""


def uid(value):
    try:
        return setup.uid(value)
    except setup.SetupError:
        raise IntakeError('Expected a nonzero, full UUID.') from None


def description_text(value):
    return re.sub(r'\r+\n', '\n', value or '').replace('\r', '\n')


def issue_record(record, workspace, expected=None):
    if not isinstance(record, dict):
        raise IntakeError('Malformed issue record.')
    if uid(record.get('workspace_id')) != workspace:
        raise IntakeError('Issue workspace mismatch.')
    record_id = uid(record.get('id'))
    if expected and record_id != expected:
        raise IntakeError('Issue identity mismatch.')
    if (not isinstance(record.get('status'), str) or not isinstance(record.get('title'), str)
            or not isinstance(record.get('description', ''), (str, type(None)))
            or not isinstance(record.get('labels'), list)):
        raise IntakeError('Issue fields are missing or invalid.')
    return record


class NativeCLI:
    def __init__(self, path, env):
        self.path, self.env, self.timeout = setup.native_cli(path), env, 60
        self.server_url = env['MULTICA_API_URL']

    def call(self, workspace, args, body=None, raw=False):
        if workspace is None and list(args) != ['workspace', 'list']:
            raise IntakeError('Workspace identity is required.')
        command = [self.path] + (['--workspace-id', uid(workspace)] if workspace else [])
        command += list(args) + ([] if raw else ['--output', 'json'])
        try:
            result = subprocess.run(
                command, input=body.encode('utf-8') if body is not None else None,
                stdin=subprocess.DEVNULL if body is None else None, capture_output=True,
                env=self.env, shell=False, timeout=self.timeout,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            if result.returncode:
                category = {2: 'network', 3: 'authentication', 4: 'not-found', 5: 'validation'}.get(
                    result.returncode, 'command')
                raise IntakeError('Native CLI %s failed (%s, exit %d); inspect saved progress before retrying.'
                                  % (' '.join(args[:2]), category, result.returncode))
            text = result.stdout.decode('utf-8-sig')
            return text if raw else json.loads(text)
        except (OSError, subprocess.TimeoutExpired, UnicodeError, ValueError) as error:
            if isinstance(error, IntakeError):
                raise
            raise IntakeError('Native CLI response is unavailable; write outcome may be uncertain.') from None

    def check_version(self, workspace):
        version = self.call(workspace, ['--version'], raw=True)
        match = re.match(r'^multica\s+v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?(?:\s|$)', version)
        core = tuple(int(part) for part in match.groups()[:3]) if match else None
        if core is None or core < (0, 14, 0) or (core == (0, 14, 0) and match.group(4)):
            raise IntakeError('Multica CLI >=0.14.0 is required. Upgrade the CLI or specify --cli-path.')

    def issues(self, workspace, filters=()):
        offset, found, fingerprints = 0, {}, set()
        while True:
            page = self.call(workspace, ['issue', 'list', '--limit', '100', '--offset', str(offset)] + list(filters))
            if (not isinstance(page, dict) or not isinstance(page.get('issues'), list)
                    or type(page.get('has_more')) is not bool
                    or type(page.get('offset')) is not int or page['offset'] != offset
                    or type(page.get('limit')) is not int or not 1 <= page['limit'] <= 100
                    or type(page.get('total')) is not int or page['total'] < 0
                    or len(page['issues']) > page['limit']):
                raise IntakeError('Malformed issue pagination response.')
            records = [issue_record(x, workspace) for x in page['issues']]
            fingerprint = tuple(x['id'] for x in records)
            if page['has_more'] and (not records or fingerprint in fingerprints):
                raise IntakeError('Issue pagination made no progress.')
            fingerprints.add(fingerprint)
            for record in records:
                found[record['id']] = record
            offset += len(records)
            if not page['has_more']:
                return list(found.values())
            if offset >= page['total']:
                raise IntakeError('Inconsistent issue pagination total.')


def request(path):
    data = setup.read_object(path)
    required = {'request_id', 'title', 'description', 'starter', 'language'}
    if (not required <= set(data) or set(data) - required - {'workspace', 'squad', 'delivery'}
            or data['starter'] not in STARTER_NAMES
            or data['language'] not in ('zh_CN', 'en_US')
            or data.get('delivery', 'squad') != 'squad'):
        raise IntakeError('Invalid request fields, Starter or language.')
    data['request_id'] = uid(data['request_id'])
    for key in ('title', 'description', 'workspace', 'squad'):
        if key in data and (not isinstance(data[key], str) or not data[key].strip()):
            raise IntakeError('Request text and selectors must be nonempty strings.')
    if len(data['title']) > 300 or len(data['description'].encode('utf-8')) > 1024 * 1024:
        raise IntakeError('Title or description exceeds the supported size.')
    if 'multica-create-issue:' in data['description']:
        raise IntakeError('Request description contains a reserved intake marker.')
    return data


def available(cli, workspace=None):
    workspaces = setup.records(cli.call(None, ['workspace', 'list']))
    workspaces = [item for item in workspaces if not item.get('archived_at')]
    for item in workspaces:
        uid(item.get('id'))
    if workspace is None and len(workspaces) != 1:
        return {'workspaces': workspaces, 'squads': []}
    selected = setup.select(workspaces, workspace, 'Workspace')
    current = cli.call(selected['id'], ['workspace', 'get', selected['id']])
    if (not isinstance(current, dict) or current.get('id') != selected['id']
            or current.get('archived_at')):
        raise IntakeError('Workspace read-back mismatch.')
    squads = setup.records(cli.call(selected['id'], ['squad', 'list']))
    squads = [item for item in squads if item.get('workspace_id') == selected['id']
              and not item.get('archived_at')]
    return {'workspaces': workspaces, 'workspace': selected, 'squads': squads}


def default_squad_selector(cli, workspace, starter, base_name, cached, squads):
    if cached.get('name_prefix') and (not cached.get('workspace_id') or cached.get('workspace_id') == workspace):
        return squad_name(base_name, starter, prefix=cached['name_prefix'])
    try:
        profile = cli.call(workspace, ['user', 'profile', 'get'])
        prefixed = squad_name(base_name, starter, prefix=user_host_prefix(profile))
        if any(item.get('name') == prefixed for item in squads):
            return prefixed
    except (IntakeError, ValueError):
        pass
    return squad_name(base_name, starter)


def target(cli, data, cached, base_name=None):
    discovery = available(cli, data.get('workspace') or cached.get('workspace_id'))
    if 'workspace' not in discovery:
        raise IntakeError('Choose an exact workspace from discovery first.')
    workspace = discovery['workspace']['id']
    selector = data.get('squad') or default_squad_selector(
        cli, workspace, data['starter'], base_name, cached, discovery['squads'])
    selected = setup.select(discovery['squads'], selector, 'Squad')
    plan = dict(data, workspace_id=workspace, squad_id=uid(selected['id']),
                workspace_name=discovery['workspace'].get('name', ''), squad_name=selected.get('name', ''),
                server_url=cli.server_url, delivery='squad',
                assignment_workspace_id=workspace)
    validate_target(cli, plan)
    marker = '<!-- multica-create-issue:' + data['request_id'] + ' -->'
    gate = ('G0: 默认确认（仅遇高风险改动、范围冲突或关键信息缺失时请人类确认）；本次仅创建并分配，不启动模型。' if data['language'] == 'zh_CN'
            else 'G0: default-approved (human confirmation only for high-risk changes, scope conflicts or missing essential input); creation and assignment only, no model start.')
    plan['body'] = data['description'].rstrip() + '\n\n' + gate + '\n\n' + marker + '\n'
    plan['marker'] = marker
    return plan


def validate_target(cli, plan):
    workspace, squad_id = plan['workspace_id'], plan['squad_id']
    current = cli.call(workspace, ['workspace', 'get', workspace])
    if not isinstance(current, dict) or current.get('id') != workspace or current.get('archived_at'):
        raise IntakeError('Workspace read-back mismatch.')
    squad = cli.call(workspace, ['squad', 'get', squad_id])
    if (not isinstance(squad, dict) or squad.get('id') != squad_id
            or squad.get('workspace_id') != workspace or squad.get('archived_at')):
        raise IntakeError('Squad is missing, archived or belongs to another workspace.')
    leader_id = uid(squad.get('leader_id'))
    leader = cli.call(workspace, ['agent', 'get', leader_id])
    if (not isinstance(leader, dict) or leader.get('id') != leader_id
            or leader.get('workspace_id') != workspace or leader.get('archived_at')):
        raise IntakeError('Squad Leader identity is invalid.')


def issue(cli, plan, identifier):
    result = issue_record(cli.call(plan['workspace_id'], ['issue', 'get', identifier]),
                          plan['workspace_id'], expected=uid(identifier))
    if (result['title'] != plan['title']
            # Native CLI/server read-back may omit terminal newlines. Preserve
            # every other byte, including meaningful Markdown trailing spaces.
            or description_text(result.get('description')).rstrip('\n')
            != description_text(plan['body']).rstrip('\n')):
        raise IntakeError('Existing Issue content differs; do not overwrite or create another automatically.')
    return result


def execute(cli, plan, state, save, mode):
    if state:
        if (set(state) - {'fingerprint', 'phase', 'issue_id'}
                or not isinstance(state.get('fingerprint'), str)
                or state.get('phase') not in ('creating', 'created', 'assigning', 'assigned')
                or (state.get('phase') != 'creating' and not state.get('issue_id'))):
            raise IntakeError('Saved intake state is invalid; do not reset it or create another Issue.')
        if state.get('issue_id'):
            uid(state['issue_id'])
    identity = {key: plan[key] for key in ('server_url', 'request_id', 'workspace_id', 'squad_id',
                                           'starter', 'language', 'title', 'body', 'delivery',
                                           'assignment_workspace_id')}
    fingerprint = hashlib.sha256(json.dumps(identity, sort_keys=True).encode('utf-8')).hexdigest()
    if state and state.get('fingerprint') != fingerprint:
        raise IntakeError('Saved request identity differs; retain it and inspect the original Issue.')
    if state.get('issue_id'):
        current = issue(cli, plan, uid(state['issue_id']))
    else:
        matches = [item for item in cli.issues(plan['workspace_id'])
                   if plan['marker'] in (item.get('description') or '')]
        if len(matches) > 1:
            raise IntakeError('Multiple Issues carry this request marker; resolve ambiguity first.')
        current = issue(cli, plan, matches[0]['id']) if matches else None
    report = {'request_id': plan['request_id'], 'workspace_id': plan['workspace_id'],
              'squad_id': plan['squad_id'], 'squad_name': plan['squad_name'],
              'model_started': False, 'g0': 'DEFAULT_APPROVED_UNLESS_HIGH_RISK', 'created': False, 'assigned': False,
              'delivery': plan['delivery']}
    if current:
        report.update(issue_id=current['id'], identifier=current.get('identifier'), status=current['status'])
    if mode == 'dry-run':
        report['action'] = 'resume_existing' if current else 'create_then_assign_no_start'
        return report
    validate_target(cli, plan)
    if current is None:
        if state.get('phase') == 'creating':
            raise IntakeError('Creation outcome is uncertain; inspect later instead of creating a duplicate.')
        state.update(fingerprint=fingerprint, phase='creating')
        save(state)
        created = cli.call(plan['workspace_id'], ['issue', 'create', '--title', plan['title'],
                                                  '--status', 'todo', '--description-stdin'], plan['body'])
        created = issue_record(created, plan['workspace_id'])
        state.update(issue_id=created['id'], phase='created')
        save(state)
        current = issue(cli, plan, created['id'])
        report['created'] = True
    else:
        state.update(fingerprint=fingerprint, issue_id=current['id'])
        save(state)
    owner = (current.get('assignee_type'), current.get('assignee_id'))
    if owner != ('squad', plan['squad_id']):
        if (owner not in ((None, None), ('', None)) or state.get('phase') == 'assigned' or current['status'] != 'todo'):
            raise IntakeError('Existing Issue ownership/status changed; no reassignment was attempted.')
        validate_target(cli, plan)
        latest = issue(cli, plan, current['id'])
        if ((latest.get('assignee_type'), latest.get('assignee_id')) not in ((None, None), ('', None))
                or latest['status'] != current['status']):
            raise IntakeError('Issue ownership/status changed before assignment; no task was stolen.')
        current = latest
        state['phase'] = 'assigning'
        save(state)
        cli.call(plan['workspace_id'], ['issue', 'assign', current['id'], '--to-id',
                                        plan['squad_id'], '--no-start'])
        assigned = issue(cli, plan, current['id'])
        if ((assigned.get('assignee_type'), assigned.get('assignee_id')) != ('squad', plan['squad_id'])
                or assigned['status'] != current['status']):
            raise IntakeError('Assignment read-back failed; retain the created Issue and saved progress.')
        current = assigned
    state['phase'] = 'assigned'
    save(state)
    report.update(issue_id=current['id'], identifier=current.get('identifier'), status=current['status'], assigned=True)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--request-file', type=Path)
    parser.add_argument('--mode', choices=('discover', 'dry-run', 'run'), default='dry-run')
    parser.add_argument('--workspace', help='Exact workspace selector for discovery only.')
    parser.add_argument('--api-url')
    parser.add_argument('--cli-path')
    args = parser.parse_args(argv)
    report, state, env = {}, {}, {}
    try:
        if args.mode != 'discover' and (not args.request_file or args.workspace):
            raise IntakeError('Supply a request file; use its workspace field outside discovery.')
        wizard_args = setup.parser().parse_args([])
        wizard_args.api_url = args.api_url
        wizard = setup.Wizard(wizard_args, root=ROOT)
        cached = wizard.cache()
        _, token, url = wizard.connection()
        if not token or not url:
            raise IntakeError('Setup API credentials are missing; use local secret input or complete multica-setup first.')
        env = wizard.env
        cli = NativeCLI(args.cli_path or cached.get('cli_path'), env)
        if args.mode == 'discover':
            found = available(cli, args.workspace)
            report = {key: [{'id': item['id'], 'name': item.get('name'), 'slug': item.get('slug')}
                            for item in found[key]] for key in ('workspaces', 'squads')}
            if 'workspace' in found:
                report['workspace_id'] = found['workspace']['id']
        else:
            data = request(args.request_file)
            base = None
            config_path = local_state.read_path(ROOT / '.cache/squad-bootstrap.json', ROOT / 'scripts/multica-sync/squad-bootstrap.json', ROOT)
            if config_path.exists():
                config = setup.read_object(config_path)
                squad_config = config.get('squad') or {}
                if not isinstance(squad_config, dict):
                    raise IntakeError('Custom bootstrap Squad configuration is invalid.')
                base = squad_config.get('name')
                if base is not None and (not isinstance(base, str) or not base.strip()):
                    raise IntakeError('Custom bootstrap Squad name is invalid.')
            plan = target(cli, data, cached, base)
            cli.check_version(plan['workspace_id'])
            current = ROOT / '.cache/issue-intake'
            legacy = ROOT / 'scripts/multica-sync/issue-intake'
            if args.mode == 'run':
                local_state.migrate_intake(current, legacy, ROOT)
                folder = current / (data['request_id'] + '.runtime')
            else:
                folder = local_state.read_path(current, legacy, ROOT) / (data['request_id'] + '.runtime')
            path = folder / 'state.local.json'
            setup.safe_target(path, ROOT)
            state = setup.read_object(path) if path.exists() else {}
            if args.mode == 'dry-run':
                report = execute(cli, plan, state, lambda _: None, args.mode)
            else:
                lock = folder / 'lock.local.json'
                setup.safe_target(lock, ROOT)
                with local_state.Lock(lock):
                    state = setup.read_object(path) if path.exists() else {}
                    expected = path.read_bytes() if path.exists() else None
                    def save(value):
                        nonlocal expected
                        setup.save_object(path, value, ROOT, expected)
                        expected = path.read_bytes()
                    report = execute(cli, plan, state, save, args.mode)
    except (IntakeError, setup.SetupError, local_state.LocalStateError) as error:
        report = {'error': str(error), 'issue_id': state.get('issue_id'),
                  'phase': state.get('phase'), 'model_started': False}
    except Exception:
        report = {'error': 'Intake stopped; preserve the request and saved progress, then inspect the current gap.',
                  'issue_id': state.get('issue_id'), 'phase': state.get('phase'), 'model_started': False}
    output = json.dumps(report, ensure_ascii=False, indent=2)
    for key in ('MULTICA_API_TOKEN', 'MULTICA_TOKEN'):
        if env.get(key):
            output = output.replace(env[key], '[redacted]')
    print(output)
    return 1 if 'error' in report else 0


if __name__ == '__main__':
    raise SystemExit(main())
