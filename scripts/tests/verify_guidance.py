#!/usr/bin/env python3
"""Replay both onboarding output languages with a native CLI and loopback API."""
import argparse
import contextlib
import hashlib
import io
from importlib.machinery import PathFinder
import json
import os
from pathlib import Path
import platform
import posixpath
import re
import runpy
import shlex
import shutil
import subprocess
import sys
import tempfile
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

if __name__ == '__main__':
    sys.dont_write_bytecode = True

import onboarding_fixture as fixture
import verify_onboarding as onboarding

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/multica-sync'))
import setup_wizard as wizard

ISSUE = '00000000-0000-0000-0000-000000000901'
LABEL = '00000000-0000-0000-0000-000000000902'
STAGES = ('01-cold-preview', '02-first-install', '03-cached-preview',
          '04-cached-repeat', '05-daemon-start')


class GuidanceError(RuntimeError):
    """Only fixed, sanitized diagnostics may be included in acceptance failures."""


def require(condition, message):
    if not condition:
        raise GuidanceError(message)


class ReplayFixture(fixture.Fixture):
    """Task/label state belongs to this replay, leaving older fixtures unchanged."""
    def __init__(self):
        super().__init__()
        self.labels = []
        self.issue = dict(id=ISSUE, identifier='APP-123', workspace_id=fixture.TEAM,
                          title='Offline guidance task', description='', status='todo',
                          assignee_type=None, assignee_id=None, labels=[])
        self.task_writes = []

    def snapshot(self):
        with self.lock:
            return json.dumps(dict(data=self.data, labels=self.labels, issue=self.issue,
                                   inventory_requests=self.inventory_requests), sort_keys=True)

    def counts(self):
        with self.lock:
            result = super().counts()
            result['writes'] = sum(request['method'] != 'GET' for request in self.requests)
            return result

    def route(self, method, path, body, scope):
        if method == 'GET' and scope == fixture.TEAM and path in ('/api/agents', '/api/squads'):
            return []
        if method == 'GET' and path == '/api/issues':
            issues = [self.issue] if scope == fixture.TEAM else []
            return dict(issues=issues, total=len(issues))
        if scope == fixture.TEAM:
            if method == 'GET' and path in ('/api/issues/' + ISSUE, '/api/issues/APP-123'):
                return self.issue
            if path == '/api/labels':
                if method == 'GET':
                    return dict(labels=self.labels)
                if method == 'POST':
                    if self.labels or body.get('name') != 'hand-off':
                        raise KeyError('Unexpected label write')
                    label = dict(body, id=LABEL, workspace_id=scope)
                    self.labels.append(label)
                    self.task_writes.append('label-create')
                    return label
            if method == 'PUT' and path == '/api/issues/' + ISSUE:
                if body != dict(assignee_type='member', assignee_id=fixture.USER, suppress_run=True):
                    raise KeyError('Unexpected task mutation')
                self.issue.update(assignee_type=body['assignee_type'], assignee_id=body['assignee_id'])
                self.task_writes.append('member-assign')
                return self.issue
            if method == 'POST' and path == '/api/issues/' + ISSUE + '/labels':
                if body != dict(label_id=LABEL) or len(self.labels) != 1:
                    raise KeyError('Unexpected label association')
                self.issue['labels'] = list(self.labels)
                self.task_writes.append('label-associate')
                return self.issue
        return super().route(method, path, body, scope)


def path_key(value):
    """Compare Windows or POSIX spellings without relying on the test host OS."""
    value = str(value).replace('\\', '/')
    normalized = posixpath.normpath(value)
    return normalized.casefold() if re.match(r'^[A-Za-z]:/', value) or value.startswith('//') else normalized


class ServiceGuard:
    """Fail closed at run_child; no native daemon may start."""
    def __init__(self, cli, delegate, env=None):
        self.cli, self.delegate = path_key(cli), delegate
        self.env = env
        self.daemon = False
        self.actions = []

    def __call__(self, command, **kwargs):
        argv = [str(value) for value in command]
        require(bool(argv), 'Empty child command refused.')
        known_python = path_key(Path(argv[0]).resolve()) == path_key(Path(sys.executable).resolve())
        require(path_key(argv[0]) == self.cli or known_python, 'Unknown child executable refused.')
        if kwargs.get('env') is None and self.env is not None:
            kwargs['env'] = self.env
        if 'daemon' in argv:
            require(path_key(argv[0]) == self.cli and argv[1:3] in
                    (['daemon', 'status'], ['daemon', 'start']), 'Unknown daemon service command refused.')
            action = argv[2]
            require(argv[3:] == ([] if action == 'start' else ['--output', 'json']),
                    'Unexpected daemon service arguments refused.')
            self.actions.append('daemon-' + action)
            if action == 'start':
                self.daemon = True
                return 'SIMULATED daemon start'
            return dict(status='running' if self.daemon else 'stopped')
        require(not any(value in ('start', 'stop', '_worker') for value in argv[1:]) and
                not (len(argv) > 2 and argv[2] in ('run', 'once')),
                'Unrecognized service launch/stop refused.')
        return self.delegate(command, **kwargs)


def fingerprint(folder):
    return {path.relative_to(folder).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in folder.rglob('*') if path.is_file() and '.git' not in path.parts}


def snapshot(root, product, api):
    return dict(root=fingerprint(root), product=fingerprint(product), api=api.snapshot())


def state_digest(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True).encode('utf-8')).hexdigest()


def printed_command(output, mode, language, daemon=False):
    """Extract the command actually printed; never construct replacement args."""
    candidates = []
    for line in output.splitlines():
        if not line.startswith('python multica-setup.py '):
            continue
        try:
            argv = shlex.split(line)
        except ValueError:
            raise GuidanceError('Printed command has invalid shell quoting.') from None
        if '--mode' in argv and argv[argv.index('--mode') + 1:][:1] == [mode]:
            if mode == 'start' and ('--start-daemon' in argv) != daemon:
                continue
            candidates.append(argv[2:])
    require(len(candidates) == 1, 'Missing or ambiguous printed %s command.' % mode)
    args = candidates[0]
    if '--output-lang' in args:
        require(args[args.index('--output-lang') + 1:][:1] == [language],
                'Printed command changed the output language.')
    else:
        require(language == 'chs', 'Printed command lost the output language.')
    return args


def discover_cli(explicit=None):
    """An explicit/env choice is mandatory; only absent auto-discovery can skip."""
    selected = explicit if explicit is not None else os.environ.get('MULTICA_GUIDANCE_CLI')
    if selected is not None:
        require(bool(selected) and Path(selected).is_file() and os.access(selected, os.X_OK)
                and Path(selected).suffix.lower() not in ('.cmd', '.bat', '.ps1'),
                'Explicit guidance CLI is unavailable or is not a native executable.')
        return Path(selected).resolve()
    found = shutil.which('multica')
    if not found and os.name == 'nt':
        candidate = Path(os.environ.get('LOCALAPPDATA', '')) / 'Programs/@multicadesktop/resources/app.asar.unpacked/resources/bin/multica.exe'
        found = str(candidate) if candidate.is_file() else None
    return discover_cli(found) if found else None


def run_entry(root, args):
    """Execute the copied public entry while retaining the isolated wizard hooks."""
    entry = root / 'multica-setup.py'
    proxy = ModuleType('setup_wizard')
    calls = 0

    def delegated_main(*positional, **kwargs):
        nonlocal calls
        spec = PathFinder.find_spec('setup_wizard', sys.path)
        require(spec is not None and spec.origin is not None and
                Path(spec.origin).resolve() == (root / 'scripts/multica-sync/setup_wizard.py').resolve(),
                'Root entry module path does not resolve to the isolated setup_wizard.py.')
        calls += 1
        kwargs['root'] = root
        return wizard.main(*positional, **kwargs)

    proxy.main = delegated_main
    # Shared helpers lazily import setup_wizard for persistence/validation too.
    # Keep them on the same isolated, patched implementation as the public entry.
    proxy.__getattr__ = lambda name: getattr(wizard, name)
    # Remove the harness's library path so resolution reflects a standalone
    # entry, rather than accidentally finding the already imported source tree.
    library = (ROOT / 'scripts/multica-sync').resolve()
    entry_path = [value for value in sys.path if Path(value).resolve() != library]
    # The public entry changes process-wide interpreter state. Give it private
    # argument/path lists and restore imports, streams and bytecode on every exit.
    with contextlib.ExitStack() as restore, \
            patch.object(sys, 'argv', [str(entry)] + list(args)), \
            patch.object(sys, 'path', entry_path), \
            patch.dict(sys.path_importer_cache, {}), \
            patch.object(sys, 'modules', sys.modules), \
            patch.dict(sys.modules, {'setup_wizard': proxy}), \
            patch.object(sys, 'stdin', sys.stdin), \
            patch.object(sys, 'stdout', sys.stdout), \
            patch.object(sys, 'stderr', sys.stderr), \
            patch.object(sys, 'dont_write_bytecode', sys.dont_write_bytecode):
        for stream in (sys.stdout, sys.stderr):
            if hasattr(stream, 'reconfigure'):
                config = {key: getattr(stream, key) for key in
                          ('encoding', 'errors', 'line_buffering', 'write_through')}
                restore.callback(stream.reconfigure, **config)
        try:
            runpy.run_path(str(entry), run_name='__main__')
        except SystemExit as error:
            status = error.code if isinstance(error.code, int) else 0 if error.code is None else 1
        else:
            status = 0
    require(calls == 1, 'Root entry did not delegate exactly once to setup_wizard.main.')
    return status


def verify_case(folder, cli, language, output_filter=None):
    """Run the same five-stage chain; output_filter supports fault injection."""
    rows = []
    stage = 'prepare'
    try:
        root, product, _ = onboarding.prepare(folder / 'case', known=True)
        with ReplayFixture() as api:
            env = onboarding.isolated_env(folder, cli, api.url)
            profile = folder / 'isolated-profile'
            profile.mkdir()
            env.update(USERPROFILE=str(profile), APPDATA=str(profile / 'AppData/Roaming'),
                       LOCALAPPDATA=str(profile / 'AppData/Local'))
            guard = ServiceGuard(cli, wizard.run_child, env)
            # Replace only these modules' environment view. Mutating the process
            # environment can lose empty Windows variables during restoration.
            isolated_os = SimpleNamespace(**dict(vars(os), environ=env))

            def run(name, args, expected=0, interactive=False, readonly=False, prompts=0):
                nonlocal stage
                stage = name
                before = snapshot(root, product, api)
                writes = api.counts()['writes']
                output, errors, asked = io.StringIO(), io.StringIO(), []

                def answer(prompt):
                    if '产品仓库路径' in prompt or 'Product repository path' in prompt:
                        kind, value = 'product', str(product)
                    elif '推荐 [' in prompt or 'choice [' in prompt:
                        kind, value = 'context', ''
                    elif '选择编号' in prompt or 'Number (' in prompt:
                        kind, value = 'selection', '1'
                    else:
                        raise GuidanceError('Unexpected interactive prompt.')
                    asked.append(kind)
                    return value

                def secret(prompt):
                    require(name == STAGES[1], 'Unexpected credential prompt.')
                    asked.append('masked-token')
                    return fixture.TOKEN

                with patch.object(wizard, 'os', isolated_os), \
                        patch.object(wizard.project_context, 'os', isolated_os), \
                        patch.object(wizard, 'stdin_terminal', return_value=interactive), \
                        patch.object(wizard, 'run_child', side_effect=guard), \
                        patch('builtins.input', side_effect=answer), \
                        patch.object(wizard.getpass, 'getpass', side_effect=secret), \
                        contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                    status = run_entry(root, args)
                text = output.getvalue() + errors.getvalue()
                require(fixture.TOKEN not in text and fixture.REJECTED_TOKEN not in text,
                        'Fixture credential appeared in captured output.')
                require(status == expected, 'Unexpected exit: expected %d, received %d.' % (expected, status))
                require(len(asked) == prompts, 'Unexpected prompt count: %d.' % len(asked))
                after = snapshot(root, product, api)
                delta = api.counts()['writes'] - writes
                if readonly:
                    require(delta == 0 and before == after, 'Read-only stage changed files, configuration or API state.')
                rows.append(dict(name=name, exit=status, prompts=asked, api_write_delta=delta,
                                 state_sha256=state_digest(after),
                                 output_sha256=hashlib.sha256(text.encode('utf-8')).hexdigest()))
                return output_filter(name, text) if output_filter else text

            def fixed(args):
                return args + ['--output-lang', language]

            cold = run(STAGES[0], fixed(['--mode', 'dry-run']), expected=2, readonly=True)
            installed = run(STAGES[1], printed_command(cold, 'run', language), interactive=True, prompts=4)
            require(len(api.data['squads']) == 2 and len(api.data['agents']) == 10,
                    'First installation did not create exactly the two Squads, nine roles and one personal Intake bot.')
            saved_setup = json.loads((root / '.cache/setup.local.json').read_text(encoding='utf-8'))
            prefix = saved_setup.get('name_prefix', '')
            require(bool(prefix) and all(item['name'].startswith(prefix + '-') for item in api.data['squads'].values())
                    and all(item['name'].startswith(prefix + '-') for item in api.data['agents'].values()),
                    'Created Squads and Agents did not carry the expected user-host name prefix.')
            intake_name = prefix + '-Intake'
            intake_agents = [item for item in api.data['agents'].values() if item['name'] == intake_name]
            squad_agents = [item for item in api.data['agents'].values() if item['name'] != intake_name]
            require(len(intake_agents) == 1 and intake_agents[0].get('permission_mode') == 'public_to',
                    'Personal Intake bot was not created with workspace-visible public_to permission_mode.')
            require(len(squad_agents) == 9 and all(item.get('permission_mode') == 'private'
                                                   and item.get('visibility') == 'private'
                                                   for item in squad_agents),
                    'Created Squad member Agents were not set to private (only for me) permission_mode.')
            require(rows[-1]['prompts'] == ['product', 'masked-token', 'selection', 'selection'],
                    'First installation question sequence changed.')
            run(STAGES[2], fixed(['--mode', 'dry-run']), readonly=True)
            existing = json.loads(json.dumps(api.data))
            settings = (root / '.cache/config.local.json').read_bytes()
            setup_bytes = (root / '.cache/setup.local.json').read_bytes()
            product_files = fingerprint(product)
            run(STAGES[3], printed_command(installed, 'run', language), interactive=True, prompts=0)
            require(api.data == existing and settings == (root / '.cache/config.local.json').read_bytes()
                    and setup_bytes == (root / '.cache/setup.local.json').read_bytes()
                    and product_files == fingerprint(product),
                    'Cached repeat changed roles, skills, Squads, configuration or product files.')
            run(STAGES[4], printed_command(installed, 'start', language, daemon=True), readonly=True)
            require(guard.daemon and 'daemon-start' in guard.actions,
                    'Printed daemon startup command did not invoke local daemon start.')
            require(api.counts()['external_attempts'] == 0 and
                    not any(request.get('unsupported') or not request['authorized'] for request in api.requests),
                    'Unexpected endpoint or authentication failure during replay.')
            require(tuple(row['name'] for row in rows) == STAGES, 'Incomplete guidance stage chain.')
            return dict(language=language, stages=rows, counts=api.counts(),
                        intercepted_service_actions=guard.actions,
                        requests_all_loopback=True)
    except GuidanceError as error:
        raise GuidanceError('%s/%s: %s' % (language, stage, error)) from None
    except Exception:
        raise GuidanceError('%s/%s: replay failed; raw subprocess/credential details suppressed.' %
                            (language, stage)) from None


def verify_guidance(cli, folder, asset_version=None):
    try:
        output = subprocess.check_output([str(cli), '--version'], stderr=subprocess.PIPE, timeout=20).decode('utf-8')
        onboarding.validate_cli_version(output, asset_version)
    except Exception:
        raise GuidanceError('cli-version: native CLI version check failed.') from None
    version = re.match(r'^multica\s+v?(\d+\.\d+\.\d+)', output).group(1)
    return dict(system=platform.system(), architecture=platform.machine(), python=platform.python_version(),
                cli_version=version, cases=[verify_case(folder / language, cli, language) for language in ('chs', 'en')],
                limitations=['Native daemon start intercepted.',
                             'Loopback API only; no model/product execution.',
                             'Actual runtime execution and independent human G0/G4 remain unverified.'])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument('--cli-path', type=Path, help='Existing native CLI >=0.14.0 (required on Windows).')
    choice.add_argument('--cli-version', choices=tuple(onboarding.ARCHIVES),
                        help='Download a checksum-pinned POSIX asset (default: 0.14.0).')
    parser.add_argument('--output', type=Path, required=True, help='Sanitized JSON evidence destination.')
    args = parser.parse_args(argv)
    try:
        with tempfile.TemporaryDirectory(prefix='multica-guidance-') as temporary:
            folder = Path(temporary)
            if args.cli_path:
                cli, asset = discover_cli(args.cli_path), None
            else:
                asset = args.cli_version or '0.14.0'
                require(platform.system() in ('Darwin', 'Linux'), 'cli-selection: Windows requires --cli-path.')
                try:
                    cli = onboarding.download_cli(folder, asset)
                except Exception:
                    raise GuidanceError('cli-download: pinned asset download/checksum validation failed.') from None
            report = verify_guidance(cli, folder, asset)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print('Guidance replay passed: chs=%d stages, en=%d stages.' % (len(STAGES), len(STAGES)))
        return 0
    except GuidanceError as error:
        print('Guidance replay failed: ' + str(error), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
