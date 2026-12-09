#!/usr/bin/env python3
"""Create a templated Issue, assign a local Squad or enroll via existing bridging.

Python 3.9+, stdlib only. Reuses setup credentials and native CLI; never starts
models, changes status on retry, or writes product repository files.
"""

import argparse
import contextlib
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys


if __name__ == '__main__':
    sys.dont_write_bytecode = True

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / 'multica-setup.py').is_file())
sys.path.insert(0, str(ROOT / 'scripts/multica-sync'))
import setup_wizard as setup  # noqa: E402
from starter_names import STARTER_NAMES, squad_name  # noqa: E402
import local_state  # noqa: E402

bridge = setup.load_bridge_module(ROOT)


class IntakeError(ValueError):
    """Safe fixed diagnostic: do not echo task content or credentials."""


class NativeCLI(bridge.CLI):
    def __init__(self, path, env):
        self.path, self.env, self.timeout = setup.native_cli(path), env, 60
        self.server_url = env['MULTICA_API_URL']

    def call(self, workspace, args, body=None, raw=False):
        if workspace is None and list(args) != ['workspace', 'list']:
            raise IntakeError('Workspace identity is required.')
        command = [self.path] + (['--workspace-id', bridge.uid(workspace)] if workspace else [])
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


def request(path):
    data = setup.read_object(path)
    required = {'request_id', 'title', 'description', 'starter', 'language'}
    if (not required <= set(data) or set(data) - required - {'workspace', 'squad', 'delivery'}
            or data['starter'] not in STARTER_NAMES
            or data['language'] not in ('zh_CN', 'en_US')
            or data.get('delivery', 'squad') not in ('squad', 'bridge')):
        raise IntakeError('Invalid request fields, Starter or language.')
    data['request_id'] = bridge.uid(data['request_id'])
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
        bridge.uid(item.get('id'))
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


def target(cli, data, cached, base_name=None, bridge_path=None):
    config = bridge.config_load(bridge_path) if data.get('delivery') == 'bridge' and bridge_path else None
    if data.get('delivery') == 'bridge' and not config:
        raise IntakeError('Team intake requires verified single-task bridging.')
    default_workspace = config['team_workspace_id'] if config else cached.get('workspace_id')
    discovery = available(cli, data.get('workspace') or default_workspace)
    if 'workspace' not in discovery:
        raise IntakeError('Choose an exact workspace from discovery first.')
    workspace = discovery['workspace']['id']
    expected_name = squad_name(base_name, data['starter'])
    if config:
        if workspace != config['team_workspace_id']:
            raise IntakeError('Requested team workspace differs from the fixed bridge source.')
        route = config['routes']['bug_fix' if data['starter'] == 'bug-fix' else 'development']
        selected = cli.call(config['private_workspace_id'], ['squad', 'get', route['squad_id']])
        if (not isinstance(selected, dict) or selected.get('id') != route['squad_id']
                or selected.get('workspace_id') != config['private_workspace_id']
                or selected.get('leader_id') != route['leader_id']):
            raise IntakeError('Bridge route Squad identity differs from the fixed mapping.')
        if (data.get('squad') and data['squad'] not in (selected.get('id'), selected.get('name'))):
            raise IntakeError('Requested Squad differs from the fixed bridge route.')
        if selected.get('name') in STARTER_NAMES.values() and selected['name'] != expected_name:
            raise IntakeError('Bridge Squad and requested Starter differ; clarify the workflow first.')
    else:
        selected = setup.select(discovery['squads'], data.get('squad') or expected_name, 'Squad')
    plan = dict(data, workspace_id=workspace, squad_id=bridge.uid(selected['id']),
                workspace_name=discovery['workspace'].get('name', ''), squad_name=selected.get('name', ''),
                server_url=cli.server_url, delivery=data.get('delivery', 'squad'),
                assignment_workspace_id=config['private_workspace_id'] if config else workspace,
                bridge_identity=bridge.identity(config) if config else None)
    if config:
        plan.update(bridge_path=bridge_path, bridge_config=config)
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
    if plan.get('delivery') == 'bridge':
        config = bridge.config_load(plan['bridge_path'])
        if bridge.identity(config) != plan['bridge_identity']:
            raise IntakeError('Bridge routing changed; no intake write was attempted.')
        bridge.Bridge(config, bridge.runtime_path(plan['bridge_path']), cli).validate()
        profile = cli.call(workspace, ['user', 'profile', 'get'])
        if not isinstance(profile, dict) or profile.get('id') != config['member_id']:
            raise IntakeError('Current team member differs from the configured bridge member.')
        bridge.select_record(cli.call(workspace, ['workspace', 'member', 'list', workspace]),
                             config['member_id'], 'user_id')
        return
    squad = cli.call(workspace, ['squad', 'get', squad_id])
    if (not isinstance(current, dict) or current.get('id') != workspace or current.get('archived_at')
            or not isinstance(squad, dict) or squad.get('id') != squad_id
            or squad.get('workspace_id') != workspace or squad.get('archived_at')):
        raise IntakeError('Squad is missing, archived or belongs to another workspace.')
    leader_id = bridge.uid(squad.get('leader_id'))
    leader = cli.call(workspace, ['agent', 'get', leader_id])
    if (not isinstance(leader, dict) or leader.get('id') != leader_id
            or leader.get('workspace_id') != workspace or leader.get('archived_at')):
        raise IntakeError('Squad Leader identity is invalid.')


def issue(cli, plan, identifier):
    result = bridge.issue_record(cli.call(plan['workspace_id'], ['issue', 'get', identifier]),
                                 plan['workspace_id'], expected=bridge.uid(identifier))
    if (result['title'] != plan['title']
            # Native CLI/server read-back may omit terminal newlines. Preserve
            # every other byte, including meaningful Markdown trailing spaces.
            or bridge.description_text(result.get('description')).rstrip('\n')
            != bridge.description_text(plan['body']).rstrip('\n')):
        raise IntakeError('Existing Issue content differs; do not overwrite or create another automatically.')
    return result


def execute(cli, plan, state, save, mode, enroll=None):
    if state:
        if (set(state) - {'fingerprint', 'phase', 'issue_id'}
                or not isinstance(state.get('fingerprint'), str)
                or state.get('phase') not in ('creating', 'created', 'assigning', 'assigned', 'enrolling', 'enrolled')
                or (state.get('phase') != 'creating' and not state.get('issue_id'))):
            raise IntakeError('Saved intake state is invalid; do not reset it or create another Issue.')
        if state.get('issue_id'):
            bridge.uid(state['issue_id'])
    identity = {key: plan[key] for key in ('server_url', 'request_id', 'workspace_id', 'squad_id',
                                         'starter', 'language', 'title', 'body', 'delivery',
                                         'assignment_workspace_id', 'bridge_identity')}
    fingerprint = hashlib.sha256(json.dumps(identity, sort_keys=True).encode('utf-8')).hexdigest()
    if state and state.get('fingerprint') != fingerprint:
        raise IntakeError('Saved request identity differs; retain it and inspect the original Issue.')
    if state.get('issue_id'):
        current = issue(cli, plan, bridge.uid(state['issue_id']))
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
        report['action'] = ('resume_existing' if current else
                            'create_then_enroll' if plan['delivery'] == 'bridge' else 'create_then_assign_no_start')
        return report
    validate_target(cli, plan)
    if current is None:
        if state.get('phase') == 'creating':
            raise IntakeError('Creation outcome is uncertain; inspect later instead of creating a duplicate.')
        state.update(fingerprint=fingerprint, phase='creating')
        save(state)
        created = cli.call(plan['workspace_id'], ['issue', 'create', '--title', plan['title'],
                                                '--status', 'todo', '--description-stdin'], plan['body'])
        created = bridge.issue_record(created, plan['workspace_id'])
        state.update(issue_id=created['id'], phase='created')
        save(state)
        current = issue(cli, plan, created['id'])
        report['created'] = True
    else:
        state.update(fingerprint=fingerprint, issue_id=current['id'])
        save(state)
    if plan['delivery'] == 'bridge':
        config = plan['bridge_config']
        owner = (current.get('assignee_type'), current.get('assignee_id'))
        allowed = ((None, None), ('', None), ('member', config['member_id']))
        if config.get('intake_agent_id'):
            allowed += (('agent', config['intake_agent_id']),)
        if current['status'] not in bridge.ACTIVE or owner not in allowed:
            raise IntakeError('Team Issue ownership/status changed; no enrollment was attempted.')
        route_hint='bug_fix' if plan['starter']=='bug-fix' else 'development'
        recorded=(current.get('metadata') or {}).get('bridge_route_hint')
        if recorded is not None and recorded!=route_hint:
            raise IntakeError('Existing structured bridge route differs; no retargeting performed.')
        if recorded is None:
            if bridge.eligible(current,config):
                raise IntakeError('Source already enrolled without a route hint; no late routing write attempted.')
            validate_target(cli,plan)
            cli.call(plan['workspace_id'],['issue','metadata','set',current['id'],'--key','bridge_route_hint','--value',route_hint,'--type','string'])
            current=issue(cli,plan,current['id'])
            if (current.get('metadata') or {}).get('bridge_route_hint')!=route_hint:
                raise IntakeError('Structured bridge route read-back failed; source retained.')
        if not bridge.eligible(current, config):
            if enroll is None:
                raise IntakeError('Existing bridge enrollment is unavailable; retain the created source Issue.')
            validate_target(cli, plan)
            state['phase'] = 'enrolling'
            save(state)
            enroll(current['id'])
            enrolled = issue(cli, plan, current['id'])
            if not bridge.eligible(enrolled, config) or enrolled['status'] != current['status']:
                raise IntakeError('Enrollment read-back failed; preserve the source Issue and progress.')
            current = enrolled
        state['phase'] = 'enrolled'
        save(state)
        report.update(issue_id=current['id'], identifier=current.get('identifier'), status=current['status'],
                      enrolled=True, assignment_pending=True)
        return report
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
            bridge_path = local_state.read_path(ROOT / '.cache/bridge.local.json', ROOT / 'scripts/multica-bridge/config.local.json', ROOT)
            plan = target(cli, data, cached, base, bridge_path)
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
                with bridge.Lock(lock):
                    state = setup.read_object(path) if path.exists() else {}
                    expected = path.read_bytes() if path.exists() else None
                    def save(value):
                        nonlocal expected
                        setup.save_object(path, value, ROOT, expected)
                        expected = path.read_bytes()
                    def enroll(identifier):
                        wizard.args.issue, wizard.args.cli_path = identifier, cli.path
                        original = wizard.bridge_config
                        def fixed_config(required=False):
                            api, config = original(required=required)
                            if not config or bridge.identity(config) != plan['bridge_identity']:
                                raise IntakeError('Bridge routing changed before enrollment; source Issue was retained.')
                            return api, config
                        wizard.bridge_config = fixed_config
                        try:
                            with contextlib.redirect_stdout(io.StringIO()):
                                wizard.task()
                        finally:
                            wizard.bridge_config = original
                    report = execute(cli, plan, state, save, args.mode, enroll=enroll)
    except (IntakeError, setup.SetupError, bridge.BridgeError, local_state.LocalStateError) as error:
        report = {'error': str(error), 'issue_id': state.get('issue_id'),
                  'phase': state.get('phase'), 'model_started': False}
    except setup.ChildError as error:
        report = {'error': 'Bridge enrollment failed (%s); inspect the retained source Issue.' % error.category,
                  'issue_id': state.get('issue_id'), 'phase': state.get('phase'), 'model_started': False}
    except Exception:
        # Bridge instances load their own module/exception type; contain those
        # failures too, without exposing SDK output or losing partial progress.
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
