#!/usr/bin/env python3
"""POSIX acceptance: real terminal + native CLI, isolated loopback API only."""
import argparse
import errno
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import select
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import time
from urllib.request import Request, urlopen

from onboarding_fixture import Fixture, TOKEN, REJECTED_TOKEN

ROOT = Path(__file__).resolve().parents[2]
RELEASE = 'https://github.com/multica-ai/multica/releases/download/v{version}/'
ARCHIVES = {
    '0.14.0': {
        ('Darwin', 'arm64'): ('darwin-arm64', '68afa5caf2830d9c88c6e8c4b38d6b44356d7cb16c911af2a7e9f589dd3ff87a'),
        ('Darwin', 'x86_64'): ('darwin-amd64', '524493d3c5323c91b2004f7b4c21314cf946c7a49026a2415d9f77dba229adac'),
        ('Linux', 'x86_64'): ('linux-amd64', '837440568d0b50220ef60647a8415546893ce6d75e0faede6d3a9be5aee36170'),
        ('Linux', 'aarch64'): ('linux-arm64', '1fd098d4841195771daad0c7867184163f7e8ca4b2471c4358c6aba9ff7b0516'),
    },
    '0.14.1': {
        ('Darwin', 'arm64'): ('darwin-arm64', 'f952be53b012c70fc7d80ba253dd7bf5a92dfdf8d6c538947f03d297bde13df7'),
        ('Darwin', 'x86_64'): ('darwin-amd64', '36b7cef862460c5dfdaa8cf29c94d436d49bac6ecd054549da607446e3f7e06e'),
        ('Linux', 'x86_64'): ('linux-amd64', '48969c8b75d12e8d833288286e4aaf0b51b234d8d52fdca1c1f3441c37751920'),
        ('Linux', 'aarch64'): ('linux-arm64', '049037b26b8db7c762229ed142b0e6f40aeaacd88c3b3da8b8a9759fa643963d'),
    },
}

PROMPTS = (b'Product repository path', b'choice [', b'custom ',
           b'Token (masked', b'Number (', b'[value or N/A:',
           '产品仓库路径'.encode('utf-8'), '选择编号'.encode('utf-8'),
           '推荐 ['.encode('utf-8'), '替换 API Token'.encode('utf-8'))


def sanitized(text):
    for secret in (TOKEN, REJECTED_TOKEN):
        text = text.replace(secret, '[redacted]')
    return text


def download_cli(folder, version='0.14.0'):
    target, digest = ARCHIVES[version][(platform.system(), platform.machine())]
    request = Request(RELEASE.format(version=version) + 'multica-cli-' + version + '-' + target + '.tar.gz', headers={'User-Agent': 'onboarding-acceptance'})
    with urlopen(request, timeout=60) as response:
        data = response.read(64 * 1024 * 1024 + 1)
    if len(data) > 64 * 1024 * 1024 or hashlib.sha256(data).hexdigest() != digest:
        raise RuntimeError('Official CLI archive checksum/size mismatch.')
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
        candidates = [x for x in archive.getmembers() if x.isfile() and Path(x.name).name == 'multica']
        if len(candidates) != 1 or candidates[0].size > 64 * 1024 * 1024:
            raise RuntimeError('Expected one native CLI in the official archive.')
        with archive.extractfile(candidates[0]) as source:
            binary = source.read()
    cli = folder / 'native-multica'
    cli.write_bytes(binary)
    cli.chmod(0o700)
    return cli


def validate_cli_version(output, asset_version=None):
    """Check the first-line SemVer; commit/build and runtime lines are evidence."""
    first_line = output.splitlines()[0] if output.splitlines() else ''
    match = re.match(r'^multica\s+v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?(?:\s|$)', first_line)
    core = tuple(int(part) for part in match.groups()[:3]) if match else None
    if core is None or core < (0, 14, 0) or (core == (0, 14, 0) and match.group(4)):
        raise RuntimeError('Acceptance check requires native CLI >=0.14.0.')
    if asset_version is not None and (core != tuple(int(part) for part in asset_version.split('.')) or match.group(4)):
        raise RuntimeError('Acceptance CLI version does not match the selected pinned asset version.')


def terminal(command, env, cwd, answers, expected=0):
    import pty
    master, slave = pty.openpty()
    process = subprocess.Popen(command, stdin=slave, stdout=slave, stderr=slave,
                               env=env, cwd=cwd, start_new_session=True)
    os.close(slave)
    transcript = bytearray()
    cursor = 0
    pending = list(answers)
    deadline = time.monotonic() + 120
    try:
        while time.monotonic() < deadline:
            ready, _, _ = select.select([master], [], [], 0.2)
            if ready:
                try:
                    chunk = os.read(master, 65536)
                except OSError as error:
                    if error.errno == errno.EIO:
                        break
                    raise
                if not chunk:
                    break
                transcript.extend(chunk)
                if len(transcript) > 2 * 1024 * 1024:
                    raise RuntimeError('Unexpectedly large terminal output.')
                if not answers and any(x in transcript for x in PROMPTS):
                    raise RuntimeError('Repeat/preview unexpectedly requested input.')
                while pending:
                    marker, answer = pending[0][:2]
                    index = transcript.find(marker, cursor)
                    if index < 0:
                        break
                    cursor = index + len(marker)
                    if len(pending[0]) == 3:
                        pending[0][2]()
                    os.write(master, (answer + '\n').encode('utf-8'))
                    pending.pop(0)
            elif process.poll() is not None:
                break
        else:
            raise RuntimeError('Onboarding terminal timed out.')
        status = process.wait(timeout=10)
        text = transcript.decode('utf-8', 'replace')
        if status != expected or pending:
            raise RuntimeError('Unexpected terminal exit/prompts: %d; %s' %
                               (status, sanitized(text[-4000:])))
        if any(secret in text for secret in (TOKEN, REJECTED_TOKEN)):
            raise RuntimeError('Masked fixture token appeared in terminal output.')
        return text
    finally:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait(timeout=5)
        os.close(master)


def prepare(folder, known=True):
    root, product, caller = (folder / name for name in ('模板 repo', '产品 repo', '调用目录'))
    for path in (root, product, caller):
        path.mkdir(parents=True)
    subprocess.run(['git', 'init', '-q', str(product)], check=True, capture_output=True, env=os.environ.copy())
    subprocess.run(['git', '-C', str(product), 'remote', 'add', 'origin', 'https://github.com/example/audit-product'],
                   check=True, capture_output=True, env=os.environ.copy())
    files = subprocess.check_output(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'],
                                    cwd=ROOT).decode('utf-8').split('\0')
    # Source-only checks must include the new helper before it is committed.
    files.extend(['scripts/multica-sync/setup_console.py', 'scripts/multica-sync/runtime_preflight.py',
                  'scripts/multica-sync/setup_cleanup.py', 'scripts/multica-sync/project_binding.py'])
    for name in sorted(set(filter(None, files))):
        source = ROOT / name
        if source.is_file():
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
    subprocess.run(['git', 'init', '-q', str(root)], check=True, capture_output=True)
    if known:
        (product / 'package.json').write_text(json.dumps(dict(name='audit-product', packageManager='pnpm@9.0.0',
            workspaces=['packages/*'], scripts={'test:unit': 'echo PRODUCT_COMMAND_MUST_NOT_RUN',
                                              'build': 'echo PRODUCT_COMMAND_MUST_NOT_RUN'})), encoding='utf-8')
        for path in ('tests/e2e', 'tests/api'):
            (product / path).mkdir(parents=True)
    return root, product, caller


def hashes(root, product):
    paths = {'product/MULTICA.md': product / 'MULTICA.md'}
    for name in ('.cache/config.local.json', '.cache/setup.local.json',
                 '.cache/bridge.local.json', '.cache/preflight.local.json', '.cache/project-bindings.local.json'):
        if (root / name).exists():
            paths[name] = root / name
    return {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in paths.items()}


def isolated_env(folder, cli, url):
    home = folder / 'isolated home'
    home.mkdir()
    env = {key: value for key, value in os.environ.items() if not key.startswith('MULTICA_')}
    env.update(MULTICA_CLI_PATH=str(cli), MULTICA_API_URL=url,
               HOME=str(home), XDG_CONFIG_HOME=str(home / '.config'),
               HTTP_PROXY=url, HTTPS_PROXY=url, ALL_PROXY=url,
               http_proxy=url, https_proxy=url, all_proxy=url,
               NO_PROXY='127.0.0.1,localhost', no_proxy='127.0.0.1,localhost',
               PYTHONUTF8='1', PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1')
    return env


def verify_case(folder, cli, bridge, known=True):
    root, product, caller = prepare(folder, known)
    def verify_host_report():
        report = json.loads((root / '.cache/preflight.local.json').read_text(encoding='utf-8'))
        if (report.get('inventory', {}).get('status') != 'COMPLETED'
                or report.get('inventory', {}).get('non_multica_count') != 1
                or report.get('roles', {}).get('status') != 'DECLARED'
                or report.get('actual_task') != 'UNOBSERVED'
                or report.get('isolation') != 'UNVERIFIED'
                or report.get('execution_ready') is not False
                or report.get('human_gates') != dict(G0='AWAITING_HUMAN_SCOPE', G4='AFTER_DELIVERY_HUMAN_ACCEPTANCE')):
            raise RuntimeError('Host report lost selected-role checks, preserved skill availability or evidence/human-gate boundaries.')
    with Fixture() as fixture:
        env = isolated_env(folder, cli, fixture.url)
        entry = [sys.executable, '-B', str(root / 'multica-setup.py'), '--output-lang', 'en']
        terminal(entry, env, caller, [], expected=2)
        if fixture.requests or any(root.rglob('*.local.json')) or (product / 'MULTICA.md').exists():
            raise RuntimeError('Cold preview wrote files or accessed the API.')
        answers = [(b'Product repository path', str(product))]
        if not known:
            answers += [(b'choice [', '')] * 4
        answers += [(b'Multica API Token', TOKEN),
                   (b'Number (', '1'), (b'Number (', '1')]
        if bridge:
            answers.append((b'Number (', '1'))
        first = terminal(entry + ['--mode', 'run'] + (['--bridge'] if bridge else []), env, caller, answers)
        if 'execution_ready=false' not in first or 'PRODUCT_COMMAND_MUST_NOT_RUN' in first:
            raise RuntimeError('Initialization claimed execution readiness or executed a product command.')
        verify_host_report()
        before_files, before_remote = hashes(root, product), fixture.snapshot()
        sys.path.insert(0, str(ROOT / 'scripts/multica-sync'))
        import project_setup
        context = project_setup.inspect_context(product.resolve(), (product / 'MULTICA.md').read_text(encoding='utf-8'))
        if context['status'] != ('STATIC_OK' if known else 'BLOCKED'):
            raise RuntimeError('First run context readiness does not match available facts.')
        if not known and (not any(item.startswith('unit_test:') for item in context['issues'])
                          or (product / 'tests').exists()):
            raise RuntimeError('Unknown testing facts were falsely resolved.')
        if len(before_files) != (6 if bridge else 5):
            raise RuntimeError('First run did not save the expected configuration files.')
        env.pop('MULTICA_API_URL')
        env.pop('MULTICA_CLI_PATH')
        terminal(entry + ['--mode', 'run'], env, caller, [] if known else [(b'choice [', '')] * 4)
        verify_host_report()
        if before_files != hashes(root, product) or before_remote != fixture.snapshot():
            raise RuntimeError('Repeat changed config/context, identities or bindings.')
        writes = fixture.counts()['writes']
        terminal(entry, env, caller, [], expected=0 if known else 2)
        if fixture.counts()['writes'] != writes or before_files != hashes(root, product):
            raise RuntimeError('Preview changed files or wrote to the API.')
        counts = fixture.counts()
        if counts['agents'] != (10 if bridge else 9) or counts['squads'] != 2:
            raise RuntimeError('Expected cold-run agents and squads were not provisioned.')
        if any(not x['authorized'] or x.get('unsupported') for x in fixture.requests):
            raise RuntimeError('Unexpected native CLI API requests.')
        return dict(mode='bridge' if bridge else 'regular', project='known' if known else 'pending',
                    first_run='passed', repeat='passed', repeat_prompts=0 if known else 4, context=context['status'],
                    required_gaps=len(context['issues']), optional_gaps=len(context['optional_pending']),
                    execution_ready=False, file_hashes=before_files,
                    identities_and_bindings_unchanged=True, preview_write_delta=0, counts=counts)


def verify_auth_recovery(folder, cli, origin):
    root, product, caller = prepare(folder)
    with Fixture() as fixture:
        env = isolated_env(folder, cli, fixture.url)
        settings_path = root / '.cache/config.local.json'
        if origin == 'saved':
            settings_path.write_text(json.dumps(dict(api_token=REJECTED_TOKEN, base_url=fixture.url,
                                                    unrelated={'keep': True})), encoding='utf-8')
        elif origin == 'environment':
            env['MULTICA_API_TOKEN'] = REJECTED_TOKEN
        entry = [sys.executable, '-B', str(root / 'multica-setup.py'), '--output-lang', 'en']
        args = ['--repo', str(product)]

        def snapshot():
            files = {'root/' + path.relative_to(root).as_posix(): path.read_bytes()
                     for path in root.rglob('*.local.json')}
            files.update({'product/' + path.relative_to(product).as_posix(): path.read_bytes()
                          for path in product.rglob('*') if path.is_file()})
            return files

        before = snapshot()

        def require_readonly():
            if snapshot() != before or fixture.counts()['writes']:
                raise RuntimeError('Rejected authentication wrote context/config/backend state before recovery.')
            if not any(not request['authorized'] and request['path'] == '/api/workspaces'
                       for request in fixture.requests):
                raise RuntimeError('Expected an actual native workspace-discovery rejection.')

        if origin != 'terminal':
            for mode in ('run', 'dry-run'):
                result = subprocess.run(entry + ['--mode', mode] + args, env=env, cwd=caller,
                                        stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
                text = (result.stdout + result.stderr).decode('utf-8', 'replace')
                if (result.returncode != 1 or 'workspace discovery' not in text
                        or 'Authentication rejected' not in text
                        or any(prompt in result.stdout + result.stderr for prompt in PROMPTS)
                        or any(secret in text for secret in (TOKEN, REJECTED_TOKEN))):
                    raise RuntimeError('Headless/preview authentication rejection was not safe and actionable.')
                require_readonly()
        answers = []
        if origin == 'terminal':
            answers.append((b'Multica API Token', REJECTED_TOKEN))
        terminal(entry + ['--mode', 'run'] + args, env, caller,
                 answers + [(b'Replacement API Token', 'q', require_readonly)], expected=130)
        require_readonly()
        first = terminal(entry + ['--mode', 'run'] + args, env, caller,
                         answers + [(b'Replacement API Token', TOKEN, require_readonly),
                                    (b'Number (', '1'), (b'Number (', '1')])
        if (first.count('choice [') != 0 or first.count('Replacement API Token') != 1
                or 'Authentication rejected' not in first or 'workspace discovery' not in first
                or 'execution_ready=false' not in first):
            raise RuntimeError('Native authentication recovery repeated context questions or lost diagnostics.')
        saved = json.loads(settings_path.read_text(encoding='utf-8'))
        if saved.get('api_token') != TOKEN or (origin == 'saved' and saved.get('unrelated') != {'keep': True}):
            raise RuntimeError('Validated replacement was not saved while preserving unrelated settings.')
        before_files, before_remote = hashes(root, product), fixture.snapshot()
        # The caller's stale environment remains untouched; a new invocation must
        # deliberately stop supplying it so the explicitly replaced local Token wins.
        if origin == 'environment' and env.get('MULTICA_API_TOKEN') != REJECTED_TOKEN:
            raise RuntimeError('Setup unexpectedly changed the caller environment.')
        repeat_env = dict(env)
        repeat_env.pop('MULTICA_API_TOKEN', None)
        terminal(entry + ['--mode', 'run'], repeat_env, caller, [])
        if before_files != hashes(root, product) or before_remote != fixture.snapshot():
            raise RuntimeError('Recovered repeat changed config/context, identities or bindings.')
        if fixture.counts()['external_attempts'] or any(request.get('unsupported') for request in fixture.requests):
            raise RuntimeError('Authentication acceptance reached an unexpected endpoint.')
        return dict(origin=origin, native_rejection='passed', cancellation_preserved_bytes=True,
                    headless_readonly=origin != 'terminal', recovery='passed', context_prompts=1,
                    repeat_prompts=0, identities_and_bindings_unchanged=True, execution_ready=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cli-path', type=Path)
    parser.add_argument('--cli-version', choices=tuple(ARCHIVES), default='0.14.0',
                        help='Pinned native acceptance asset version (default: 0.14.0).')
    parser.add_argument('--require-system', choices=('Darwin', 'Linux'))
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if platform.system() not in ('Darwin', 'Linux') or (args.require_system and platform.system() != args.require_system):
        parser.error('This check must run on the requested real POSIX system.')
    report = dict(system=platform.system(), release=platform.release(), architecture=platform.machine(),
                  python=platform.python_version(), revision=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip())
    with tempfile.TemporaryDirectory(prefix='multica-onboarding-') as temporary:
        folder = Path(temporary)
        cli = args.cli_path.resolve(strict=True) if args.cli_path else download_cli(folder, args.cli_version)
        report['cli_version'] = subprocess.check_output([str(cli), '--version'], timeout=20).decode().strip()
        validate_cli_version(report['cli_version'], None if args.cli_path else args.cli_version)
        report['cases'] = [verify_case(folder / (name + suffix), cli, bridge, known)
                           for name, bridge in (('regular', False), ('bridge', True))
                           for suffix, known in (('-known', True), ('-pending', False))]
        report['auth_recovery'] = [verify_auth_recovery(folder / ('auth-' + origin), cli, origin)
                                   for origin in ('terminal', 'saved', 'environment')]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    main()
