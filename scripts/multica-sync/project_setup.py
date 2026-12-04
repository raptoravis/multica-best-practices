"""Offline context initialization. Never import or execute product-repo code."""

import argparse
import configparser
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat
import sys

try:
    import tomllib
except ImportError:  # Python 3.9/3.10: never guess TOML structure from text.
    tomllib = None


ROOT = Path(__file__).resolve().parents[2]
PLATFORMS = ('jira', 'confluence', 'jenkins', 'apifox', 'figma', 'knowledge-base')
LAYOUTS = ('monorepo', 'frontend', 'backend', 'fullstack', 'other')
COMMANDS = ('install', 'lint', 'unit_test', 'build', 'e2e')
MAX_BYTES = 2 * 1024 * 1024


class SetupError(Exception):
    """A deliberately generic error, without untrusted file contents or values."""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise SetupError('Invalid arguments; use --help for supported options.')


def safe_path(root, relative):
    """Reject traversal, links/junctions and paths outside the selected root."""
    if (not relative or ':' in relative or Path(relative).is_absolute() or PureWindowsPath(relative).drive
            or '..' in re.split(r'[/\\]', relative)):
        raise SetupError('Expected a relative path contained in the product repo.')
    current = root
    for part in re.split(r'[/\\]', relative):
        if not part or part == '.':
            continue
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise SetupError('Symbolic links and reparse points are not supported for scanned paths.')
    try:
        current.resolve().relative_to(root)
    except ValueError:
        raise SetupError('A scanned path escapes the product repo.') from None
    return current


def read_text(root, relative):
    path = safe_path(root, relative)
    if not path.exists():
        return None
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise SetupError('A scanned configuration must be a regular file under 2 MiB.')
    try:
        return path.read_text(encoding='utf-8-sig')
    except UnicodeError:
        raise SetupError('A scanned configuration is not valid UTF-8.') from None


def entry(value=None, source=None):
    return {'status': 'PENDING' if value is None else 'CANDIDATE',
            'value': value if value is not None else 'PENDING',
            'source': source or 'manual input required'}


def not_applicable(value):
    match = re.fullmatch(r'N/A(\s+.+|\s*[:：（(].*)', value, re.I)
    return bool(match and match.group(1).strip(' :：（()）\t'))


def explicit_text(value):
    if not value or not value.strip() or any(ord(c) < 32 for c in value) or '```' in value:
        raise SetupError('Explicit values must be nonempty, single-line text.')
    if (re.search(r'https?://|[A-Za-z]:[\\/]|(?:^|[\s=\x22\x27])(?:/|\\\\)\S+', value, re.I)
            or re.search(r'(?:token|password|passwd|secret|api[_-]?key)\s*=', value, re.I)):
        raise SetupError('Do not record absolute paths, platform URLs or credential assignments.')
    if value.upper().startswith('N/A') and not not_applicable(value):
        raise SetupError('N/A requires an explicit reason.')
    return value


def detect(root, args):
    fields = {name: entry() for name in ('layout', 'ui_test_path', 'api_test_path') + COMMANDS}
    warnings = []
    package_text = read_text(root, 'package.json')
    if package_text is not None:
        try:
            package = json.loads(package_text)
        except (ValueError, TypeError):
            raise SetupError('package.json is not valid JSON.') from None
        if not isinstance(package, dict) or not isinstance(package.get('scripts', {}), dict):
            raise SetupError('package.json must contain an object and an object-valued scripts field.')
        scripts = package.get('scripts', {})
        if any(not isinstance(value, str) for value in scripts.values()):
            raise SetupError('package.json script values must be strings.')
        locks = []
        for filename, manager in (('package-lock.json', 'npm'), ('npm-shrinkwrap.json', 'npm'),
                                  ('pnpm-lock.yaml', 'pnpm'), ('yarn.lock', 'yarn'),
                                  ('bun.lock', 'bun'), ('bun.lockb', 'bun')):
            if safe_path(root, filename).exists():
                locks.append((filename, manager))
        manager_field = package.get('packageManager')
        manager = None
        source = None
        if manager_field is not None:
            if not isinstance(manager_field, str):
                raise SetupError('packageManager must be a string.')
            match = re.fullmatch(r'(npm|pnpm|yarn|bun)@[^\s]+', manager_field)
            if match:
                manager, source = match.group(1), 'package.json:packageManager'
            else:
                warnings.append('Unsupported packageManager; specify commands explicitly.')
        elif len(locks) == 1:
            source, manager = locks[0]
        else:
            warnings.append('No unique lockfile; specify packageManager or explicit commands.')
        if manager:
            fields['install'] = entry(manager + ' install', source)
            unit_script = 'test:unit' if scripts.get('test:unit', '').strip() else 'test'
            for name, script in (('unit_test', unit_script), ('lint', 'lint'), ('build', 'build'), ('e2e', 'e2e')):
                body = scripts.get(script, '')
                if body.strip() and not (name == 'unit_test' and re.search(
                        r'no test specified|no tests? (?:found|configured)|exit\s+1\s*$', body, re.I)):
                    fields[name] = entry(manager + ' run ' + script, 'package.json:scripts.' + script)
        if isinstance(package.get('workspaces'), (list, dict)) and package['workspaces']:
            fields['layout'] = entry('monorepo', 'package.json:workspaces')
    pytest_sources = []
    for filename, section in (('pytest.ini', 'pytest'), ('setup.cfg', 'tool:pytest'), ('tox.ini', 'pytest')):
        content = read_text(root, filename)
        if content is not None:
            parser = configparser.ConfigParser(interpolation=None, strict=False)
            try:
                parser.read_string(content)
            except configparser.Error:
                raise SetupError('A pytest configuration has invalid INI syntax.') from None
            if parser.has_section(section):
                pytest_sources.append(filename + ':' + section)
    content = read_text(root, 'pyproject.toml')
    if content is not None:
        if tomllib is None:
            warnings.append('TOML parser unavailable; pyproject.toml cannot establish pytest configuration. '
                            'Specify --unit-test-command explicitly or use an explicit pytest INI configuration.')
        else:
            try:
                config = tomllib.loads(content)
            except ValueError:
                raise SetupError('pyproject.toml is not valid TOML.') from None
            tool = config.get('tool', {})
            pytest = tool.get('pytest', {}) if isinstance(tool, dict) else {}
            if isinstance(pytest, dict) and isinstance(pytest.get('ini_options'), dict):
                pytest_sources.append('pyproject.toml:tool.pytest.ini_options')
    if pytest_sources and fields['unit_test']['status'] == 'PENDING':
        fields['unit_test'] = entry('python -m pytest', ', '.join(pytest_sources))
    for name, candidate in (('ui_test_path', 'tests/e2e'), ('api_test_path', 'tests/api')):
        path = safe_path(root, candidate)
        if path.is_dir():
            fields[name] = entry(candidate + '/', 'existing directory')
    for name in fields:
        supplied = getattr(args, name if name not in COMMANDS else name + '_command', None)
        if supplied is None:
            continue
        supplied = explicit_text(supplied)
        if name == 'layout' and supplied not in LAYOUTS:
            raise SetupError('Layout must be monorepo, frontend, backend, fullstack or other.')
        if name.endswith('_path') and not not_applicable(supplied):
            if not safe_path(root, supplied).is_dir():
                raise SetupError('An explicit automation path must be an existing directory, or N/A with a reason.')
            supplied = supplied.replace('\\', '/').rstrip('/') + '/'
        if name == 'unit_test' and not_applicable(supplied):
            raise SetupError('A unit-test command is required for G2; N/A is not sufficient.')
        fields[name] = entry(supplied, 'explicit argument (not executed)')
    return fields, warnings


def row_value(text, label):
    match = re.search(r'^\|\s*\*\*' + re.escape(label) + r'\*\*[^|]*\|\s*(.*?)\s*\|', text, re.M)
    return match.group(1) if match else None


def inspect_context(root, text):
    """Only return statuses; never echo existing context or potentially secret text."""
    issues = []
    optional = []
    values = {
        'layout': row_value(text, 'layout'),
        'ui_test_path': row_value(text, 'UI E2E（Playwright）') or row_value(text, 'UI E2E (Playwright)'),
        'api_test_path': row_value(text, 'API manifest'),
    }
    for name in COMMANDS:
        matches = re.findall(r'^' + name + r':[ \t]*([^\r\n]*?)[ \t]*\r?$', text, re.M)
        values[name] = matches[0] if len(matches) == 1 else None
    for name, raw in values.items():
        if not raw or '<!--' in raw or re.search(r'\bPENDING\b|\bTODO\b|\bTBD\b', raw, re.I):
            destination = optional if name in COMMANDS and name != 'unit_test' else issues
            destination.append(name + ': missing or pending; fill the field when applicable')
            continue
        value = raw.strip().strip('`')
        if name == 'layout':
            if value not in LAYOUTS:
                issues.append('layout: select one supported layout')
        elif name.endswith('_path'):
            if value.upper().startswith('N/A'):
                if not not_applicable(value):
                    issues.append(name + ': N/A requires a reason')
            elif not safe_path(root, value).is_dir():
                issues.append(name + ': declared directory does not exist')
        elif name == 'unit_test' and value.upper().startswith('N/A'):
            issues.append('unit_test: G2 needs a real command')
        elif value.upper().startswith('N/A') and not not_applicable(value):
            optional.append(name + ': N/A requires a reason')
    if '<!--' in text:
        optional.append('context: unfilled template comments remain; review applicability')
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith('|') and re.search(r'\bPENDING\b|\bTODO\b|\bTBD\b', line, re.I):
            optional.append('context: pending table field at line ' + str(number) + '; review applicability')
    service = row_value(text, '服务名') or row_value(text, 'Service name')
    if not service or re.search(r'PENDING|TODO|TBD|<!--', service, re.I):
        issues.append('service: fill the service name or N/A with a reason (for example no deployment)')
    elif service.strip().strip('`').upper().startswith('N/A') and not not_applicable(service.strip().strip('`')):
        issues.append('service: N/A requires an explicit reason')
    related = row_value(text, '关联仓库') or row_value(text, 'Related repos')
    if not related or re.search(r'PENDING|TODO|TBD|<!--', related, re.I):
        optional.append('related_repos: declare linked repos when split; otherwise N/A with a reason')
    for branch in ('deploy branch', 'feature branch'):
        cells = re.findall(r'^\|[ \t]*' + branch + r'[ \t]*\|([^|\r\n]*)\|', text, re.M)
        value = cells[0].strip().strip('`').strip() if len(cells) == 1 else ''
        if (not value or value in ('-', '...') or re.search(r'\bPENDING\b|\bTODO\b|\bTBD\b|<!--', value, re.I)
                or value.upper().startswith('N/A') or re.fullmatch(r'<[^>]+>', value)):
            issues.append('branches: ' + branch + ' needs a nonempty convention without pending placeholders')
    return {'status': 'BLOCKED' if issues else 'STATIC_OK', 'issues': issues, 'optional_pending': optional,
            'commands_executed': False}


def generate(language, fields):
    template = read_text(ROOT, 'templates/' + language + '/MULTICA.md')
    if template is None:
        raise SetupError('The language context template is missing.')
    value = lambda name: fields[name]['value']
    def replace_row(label, replacement):
        nonlocal template
        pattern = r'(^\|\s*\*\*' + re.escape(label) + r'\*\*[^|]*\|)[^\n]*'
        # Keep explanatory columns from the source template.
        def replace(match):
            cells = match.group(0).split('|')
            if label == 'layout':
                return cells[0] + '|' + cells[1] + '| ' + replacement + ' |'
            cells[2] = ' ' + replacement.replace('|', r'\|') + ' '
            return '|'.join(cells)
        template = re.sub(pattern, replace, template, flags=re.M)
    replace_row('layout', '`' + value('layout') + '`')
    replace_row('UI E2E（Playwright）' if language == 'zh_CN' else 'UI E2E (Playwright)', value('ui_test_path'))
    replace_row('API manifest', value('api_test_path'))
    replace_row('单元测试' if language == 'zh_CN' else 'Unit tests', value('unit_test'))
    replace_row('本地用例草稿' if language == 'zh_CN' else 'Local case draft', 'PENDING')
    for name in COMMANDS:
        template = re.sub(r'^' + name + r':[^\n]*', lambda _: name + ': ' + value(name), template, flags=re.M)
    template = re.sub(r'<!--.*?-->', 'PENDING', template, flags=re.S)
    # Keep source examples as instructions. Never splice an N/A explanation into
    # illustrative paths such as tests/api/<ISSUE-KEY>/manifest.json.
    template = template.replace('见上表 `tests/api/`', '见上表 API manifest').replace(
        'see `tests/api/` above', 'see API manifest above')
    note = ('> 本地静态初始化；所有命令仅为候选，未执行。PENDING 须人工补齐。'
            '平台连通性与逐角色实际运行时隔离均 UNVERIFIED；开工 BLOCKED。保留 G0/G4、独立评审和 in_review。'
            if language == 'zh_CN' else
            '> Local static initialization only; commands are unexecuted candidates. Fill every PENDING field. '
            'Platform connectivity and actual per-role runtime isolation are UNVERIFIED; execution is BLOCKED. '
            'Retain G0/G4, independent review and in_review.')
    sources = '\n'.join('- ' + name + ': ' + fields[name]['source'] for name in fields)
    return template.rstrip() + '\n\n' + note + '\n\n## Project setup evidence / 初始化来源\n\n' + sources + '\n'


def platform_report(language, selected):
    result = []
    for platform in dict.fromkeys(selected):
        relative = 'templates/' + language + '/skills/platform/multica-platform-' + platform
        files = []
        variables = set()
        for filename in ('SKILL.md', 'config.yaml', '.env.example'):
            if safe_path(ROOT, relative + '/' + filename).is_file():
                files.append(relative + '/' + filename)
        example = read_text(ROOT, relative + '/.env.example')
        for line in (example or '').splitlines():
            match = re.match(r'^\s*(?:#\s*)?([A-Z][A-Z0-9_]*)\s*=', line)
            if match:
                variables.add(match.group(1))
        result.append({'name': platform, 'adapter_files': files,
                       'environment': [{'name': name, 'present': bool(os.environ.get(name))}
                                       for name in sorted(variables)],
                       'connectivity': 'UNVERIFIED', 'status': 'BLOCKED',
                       'next_step': 'Review the adapter in a dedicated environment; independently verify connectivity.'})
    return {'status': 'BLOCKED' if selected else 'NOT_SELECTED', 'selected': result,
            'scope': 'Template files and environment presence only; no local secret files or network access.'}


def setup(args):
    root = Path(args.repo).resolve(strict=True)
    if not root.is_dir():
        raise SetupError('Repo must be an existing directory.')
    target = safe_path(root, 'MULTICA.md')
    existing = read_text(root, 'MULTICA.md')
    fields, warnings = detect(root, args)
    action = 'preserved' if existing is not None else ('planned' if args.mode == 'dry-run' else 'missing')
    content = existing
    if existing is None and args.mode != 'check':
        content = generate(args.language, fields)
        if args.mode == 'run':
            # O_EXCL ensures a concurrent creator wins without losing any bytes.
            try:
                fd = os.open(str(target), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666)
            except FileExistsError:
                content = read_text(root, 'MULTICA.md')
                action = 'preserved_concurrent'
            else:
                with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as handle:
                    handle.write(content)
                action = 'created'
    context = inspect_context(root, content) if content is not None else {
        'status': 'BLOCKED', 'issues': ['MULTICA.md: missing; use run to create it'],
        'optional_pending': [], 'commands_executed': False}
    context.update({'action': action, 'file': 'MULTICA.md', 'fields': fields,
                    'field_scope': 'proposal only; existing MULTICA.md remains authoritative'})
    report = {'mode': args.mode, 'language': args.language, 'context': context,
              'selected_platforms': platform_report(args.language, args.platform),
              'runtime_isolation': {'status': 'UNVERIFIED', 'execution_ready': False,
                                    'next_step': 'Start fresh actual execution sessions for every Leader, member, '
                                                 'Reviewer and optional interface; verify multica-* isolation, '
                                                 'instructions and execution records. Do not modify personal global config.'},
              'overall': {'status': 'BLOCKED', 'execution_ready': False,
                          'reason': 'Actual per-role host isolation and independent G0/G4 verification are required.'},
              'warnings': warnings, 'exit_semantics': '0 = preview/local initialization only; 2 = check BLOCKED; 1 = input/IO error'}
    return report


def main(argv=None):
    parser = Parser(description=__doc__)
    parser.add_argument('--repo', required=True)
    parser.add_argument('--mode', choices=('dry-run', 'run', 'check'), default='dry-run')
    parser.add_argument('--language', choices=('zh_CN', 'en_US'), default='zh_CN')
    parser.add_argument('--output', choices=('text', 'json'), default='text')
    parser.add_argument('--layout')
    for name in COMMANDS:
        parser.add_argument('--' + name.replace('_', '-') + '-command')
    parser.add_argument('--ui-test-path')
    parser.add_argument('--api-test-path')
    parser.add_argument('--platform', choices=PLATFORMS, action='append', default=[])
    try:
        args = parser.parse_args(argv)
        report = setup(args)
        if args.output == 'json':
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print('MULTICA project setup / 项目初始化')
            print('Context / 上下文: ' + report['context']['status'] + ' (' + report['context']['action'] + ')')
            for name, field in report['context']['fields'].items():
                print('  ' + name + ': ' + field['value'] + ' [' + field['source'] + '; not executed]')
            for issue in report['context']['issues']:
                print('  PENDING: ' + issue)
            for issue in report['context']['optional_pending']:
                print('  UNKNOWN (optional): ' + issue)
            print('Selected platforms / 所选平台: ' + report['selected_platforms']['status'])
            for platform in report['selected_platforms']['selected']:
                print('  ' + platform['name'] + ': connectivity UNVERIFIED')
                for filename in platform['adapter_files']:
                    print('    ' + filename)
                for variable in platform['environment']:
                    print('    ' + variable['name'] + ': ' + ('present' if variable['present'] else 'missing'))
            print('Runtime isolation / 运行时隔离: UNVERIFIED; ' + report['runtime_isolation']['next_step'])
            print('Overall / 总体: BLOCKED; execution_ready=false; G0/G4 + independent review required.')
            for warning in report['warnings']:
                print('  ' + warning)
            print(report['exit_semantics'])
        return 2 if args.mode == 'check' else 0
    except SetupError as error:
        print('project-setup: ' + str(error), file=sys.stderr)
    except (OSError, ValueError):
        print('project-setup: Could not safely read or create local context.', file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())
