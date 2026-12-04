"""Offline context initialization. Never import or execute product-repo code."""

import argparse
import configparser
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat
import sys
import tempfile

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
    # Compare canonical paths when OS ancestors are aliases (/var on macOS).
    # Root and descendant links remain subject to their existing checks.
    root = checked_repo(root)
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
    if (re.search(r'[A-Za-z][A-Za-z0-9+.-]*://|[A-Za-z]:[\\/]|(?:^|[\s=\x22\x27])(?:/|\\\\)\S+', value, re.I)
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


# A field can have multiple representations, but each representation occurs
# at most once. In particular the unit table and command share one answer.
CONTEXT_ROWS = {
    'layout': ('layout',), 'service': ('服务名', 'Service name'),
    'related_repos': ('关联仓库', 'Related repos'),
    'ui_test_path': ('UI E2E（Playwright）', 'UI E2E (Playwright)'),
    'api_test_path': ('API manifest',), 'unit_test': ('单元测试', 'Unit tests'),
    'local_draft_path': ('本地用例草稿', 'Local case draft'),
    'project_id': ('默认 projectId', 'Default projectId'),
    'manifest_path': ('manifest 路径', 'Manifest path'),
    'deploy_branch': ('deploy branch',), 'feature_branch': ('feature branch',),
    'ui_login': ('UI 登录', 'UI login'),
    'api_credentials': ('API 测试平台', 'API test platform'),
}
REQUIRED_CONTEXT = ('layout', 'service', 'ui_test_path', 'api_test_path', 'unit_test',
                    'deploy_branch', 'feature_branch')
OPTIONAL_CONTEXT = ('related_repos', 'local_draft_path', 'project_id', 'install', 'lint',
                    'build', 'e2e', 'ui_login', 'api_credentials')
CONTEXT_FIELDS = REQUIRED_CONTEXT + OPTIONAL_CONTEXT


def context_slots(text):
    """Known value spans only; never interpret arbitrary Markdown as executable data."""
    result = {key: [] for key in CONTEXT_FIELDS + ('manifest_path',)}
    for line in re.finditer(r'^[^\r\n]*', text, re.M):
        cells = list(re.finditer(r'(?<!\\)\|', line.group()))
        if len(cells) < 3 or line.group()[:cells[0].start()].strip():
            continue
        label = line.group()[cells[0].end():cells[1].start()].strip()
        label = re.sub(r'\*\*([^*]+)\*\*.*', r'\1', label)
        for key, labels in CONTEXT_ROWS.items():
            if label in labels:
                start, end = line.start() + cells[1].end(), line.start() + cells[2].start()
                result[key].append((start, end, text[start:end].strip(), 'row'))
    for key in COMMANDS:
        for match in re.finditer(r'^' + key + r':[ \t]*([^\r\n]*)', text, re.M):
            result[key].append((match.start(1), match.end(1), match.group(1).strip(), 'command'))
    for key, slots in result.items():
        kinds = [slot[3] for slot in slots]
        if len(kinds) != len(set(kinds)):
            raise SetupError('Duplicate standard context definitions; no context changes were made.')
    return result


def layout_alternatives(raw):
    candidate = r'`(?:' + '|'.join(LAYOUTS) + r')`'
    # Template choices start with a candidate, an optional parenthetical
    # description, then a pipe. Layout names inside notes are not choices.
    return bool(re.match(r'\s*' + candidate + r'\s*(?:(?:\([^)]*\)|（[^）]*）)\s*)*'
                         + r'\\?\|\s*' + candidate, raw))


def context_value(raw, key=None):
    if key == 'layout' and layout_alternatives(raw):
        return raw.strip()
    # Template explanations after a single backtick value are not part of it.
    match = re.fullmatch(r'`([^`]+)`(?:[^`]*|[^`]*`[^`]*`[^`]*)', raw)
    if match:
        return match.group(1).replace(r'\|', '|')
    return raw.strip().strip('`').replace(r'\|', '|')


def slot_value(slot, key=None):
    return slot[2] if slot[3] == 'command' else context_value(slot[2], key)


def pending_context(value):
    value = value.strip().strip('`').strip()
    return (not value or value in ('-', '...') or '<!--' in value
            or bool(re.fullmatch(r'(?:PENDING|TODO|TBD)(?:\s*[:：].*)?', value, re.I)))


def validate_context_value(root, key, value):
    value = explicit_text(value.strip())
    if pending_context(value) or '<!--' in value or '-->' in value or re.search(r'<\s*/?\s*(?:script|iframe)\b', value, re.I):
        raise SetupError('Supply a concrete value without pending or Markdown control markup.')
    if key == 'layout' and value not in LAYOUTS:
        raise SetupError('Layout must be monorepo, frontend, backend, fullstack or other.')
    if key == 'local_draft_path' and re.search(r'[<>]', value):
        raise SetupError('Use a concrete relative draft directory, or N/A with a reason.')
    if key in ('ui_test_path', 'api_test_path', 'local_draft_path') and not not_applicable(value):
        path = safe_path(root, value)
        if key != 'local_draft_path' and not path.is_dir():
            raise SetupError('An automation path must be an existing directory, or N/A with a reason.')
        value = value.replace('\\', '/').rstrip('/') + '/'
    if key == 'unit_test' and (value.upper().startswith('N/A') or re.search(
            r'no test specified|no tests? (?:found|configured)|^\s*(?:true|false|exit\s+\d+)\s*$', value, re.I)):
        raise SetupError('A real unit-test command is required for G2; N/A is not sufficient.')
    if key in ('deploy_branch', 'feature_branch') and (value.upper().startswith('N/A') or re.fullmatch(r'<[^>]+>', value)):
        raise SetupError('A concrete branch convention is required.')
    if key in ('ui_login', 'api_credentials') and not not_applicable(value):
        names = re.split(r'[\s,;/]+', value)
        if not names or any(not re.fullmatch(r'[A-Z][A-Z0-9_]*', name) for name in names):
            raise SetupError('Credentials accept uppercase environment variable names only, never values.')
    return value


def checked_repo(repo):
    path = Path(os.path.abspath(repo))
    # Canonicalize OS ancestor aliases (e.g. macOS /tmp -> /private/tmp).
    # The selected root itself must still be a real directory; safe_path checks
    # every descendant before reading or writing product context.
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
        raise SetupError('Product repo links and reparse points are not supported.')
    if not path.is_dir():
        raise SetupError('Repo must be an existing directory.')
    return path.resolve(strict=True)


def plan_completion(repo, language='zh_CN'):
    """Read-only completion plan. Values stay in process, never in a second cache."""
    root = checked_repo(repo)
    target = safe_path(root, 'MULTICA.md')
    existing = read_text(root, 'MULTICA.md')
    original = target.read_bytes() if existing is not None else None
    if original is not None:
        if len(original) > MAX_BYTES:
            raise SetupError('A scanned configuration must be a regular file under 2 MiB.')
        text = original.decode('utf-8-sig')
        detected = None
    else:
        detected, _ = detect(root, argparse.Namespace())
        text = generate(language, detected)
    slots = context_slots(text)
    values, missing = {}, []
    for key in CONTEXT_FIELDS:
        valid = []
        for slot in slots[key]:
            value = slot_value(slot, key)
            if pending_context(value):
                continue
            try:
                valid.append(validate_context_value(root, key, value))
            except SetupError:
                # A link or unsafe path is never silently repaired.
                if (key.endswith('_path') and not value.upper().startswith('N/A')
                        and not (key == 'local_draft_path' and re.search(r'[<>]', value))):
                    safe_path(root, value)
        if len(set(valid)) > 1:
            raise SetupError('Conflicting standard context representations; no context changes were made.')
        if valid:
            values[key] = valid[0]
        else:
            missing.append(key)
    for slot in slots['manifest_path']:
        raw = context_value(slot[2])
        reference = bool(re.match(r'(?:见上表|see\b)', raw, re.I))
        if not reference and not pending_context(raw):
            value = validate_context_value(root, 'api_test_path', raw)
            if 'api_test_path' in values and value != values['api_test_path']:
                raise SetupError('Conflicting API path representations; no context changes were made.')
            values['api_test_path'] = value
            if 'api_test_path' in missing:
                missing.remove('api_test_path')
    # Merge every existing representation before config detection can propose a
    # value. A secondary manifest path is just as authoritative as the main row.
    if original is not None and missing:
        detected, _ = detect(root, argparse.Namespace())
        for key in tuple(missing):
            if key == 'layout' and any(layout_alternatives(slot[2]) for slot in slots[key]):
                continue
            if key in detected and detected[key]['status'] != 'PENDING':
                values[key] = validate_context_value(root, key, detected[key]['value'])
                missing.remove(key)
    return dict(root=root, original=original, text=text, slots=slots, values=values,
                missing=missing, language=language)


def collect_completion(plan, interactive, index=1):
    """Collect all answers without persistence; prompts contain fixed field metadata."""
    required = [key for key in plan['missing'] if key in REQUIRED_CONTEXT]
    optional = [key for key in plan['missing'] if key in OPTIONAL_CONTEXT]
    if not interactive and required:
        raise SetupError('Missing required product context; run setup in a terminal before any setup writes.')
    # Existing unattended declarations may intentionally leave optional facts open.
    if not interactive:
        return plan

    def ask(key):
        while True:
            hint = (' [monorepo/frontend/backend/fullstack/other]' if key == 'layout' else
                    ' [environment variable names only / 仅环境变量名]' if key in ('ui_login', 'api_credentials') else
                    ' [branch convention / 分支命名约定]' if key in ('deploy_branch', 'feature_branch') else
                    ' [real command, not executed / 真实命令，不执行]' if key == 'unit_test' else
                    ' [value or N/A: reason / 值或 N/A: 原因]')
            answer = input('Repo #%d %s%s: ' % (index, key, hint))
            try:
                plan['values'][key] = validate_context_value(plan['root'], key, answer)
                plan['missing'].remove(key)
                return
            except SetupError as error:
                print('Invalid / 无效: ' + str(error))

    for key in required:
        ask(key)
    if optional:
        while True:
            choice = input('Repo #%d optional context / 可选上下文 (%s): configure / 配置 [y], not configured / 未配置 [n, Enter]: '
                           % (index, ', '.join(optional))).strip().lower()
            if choice in ('', 'y', 'yes', 'n', 'no'):
                break
            print('Choose y or n / 请输入 y 或 n。')
        if choice in ('y', 'yes'):
            for key in optional:
                ask(key)
        else:
            for key in optional:
                plan['values'][key] = 'N/A: not configured during onboarding'
                plan['missing'].remove(key)
    return plan


def render_completion(plan):
    text, edits, additions = plan['text'], [], []
    for key, value in plan['values'].items():
        for start, end, raw, kind in plan['slots'][key]:
            try:
                existing = validate_context_value(plan['root'], key, raw if kind == 'command' else context_value(raw, key))
            except SetupError:
                existing = None
            if existing is not None:
                continue
            replacement = value.replace('|', r'\|') if kind == 'row' else value
            edits.append((start, end, ' ' + replacement + ' ' if kind == 'row' else replacement))
        kinds = {slot[3] for slot in plan['slots'][key]}
        if key in CONTEXT_ROWS and 'row' not in kinds:
            labels = CONTEXT_ROWS[key]
            label = labels[0] if plan['language'] == 'zh_CN' else labels[-1]
            bold = key in ('layout', 'service', 'related_repos', 'ui_test_path', 'api_test_path', 'unit_test', 'local_draft_path')
            additions.append('| ' + ('**' + label + '**' if bold else label) + ' | ' + value.replace('|', r'\|') + ' |')
        if key in COMMANDS and 'command' not in kinds:
            additions.append('```text\n' + key + ': ' + value + '\n```')
    api = plan['values'].get('api_test_path')
    if api:
        for start, end, raw, _ in plan['slots']['manifest_path']:
            if pending_context(raw):
                edits.append((start, end, ' ' + api.replace('|', r'\|') + ' '))
        if not plan['slots']['manifest_path']:
            label = CONTEXT_ROWS['manifest_path'][0 if plan['language'] == 'zh_CN' else -1]
            additions.append('| ' + label + ' | ' + api.replace('|', r'\|') + ' |')
    for start, end, replacement in sorted(edits, reverse=True):
        text = text[:start] + replacement + text[end:]
    newline = '\r\n' if '\r\n' in plan['text'] else '\n'
    if additions:
        text += newline + '## Context completion / 上下文补全' + newline + newline + (newline + newline).join(
            item.replace('\n', newline) for item in additions) + newline
    original = plan['original']
    bom = b'\xef\xbb\xbf' if original and original.startswith(b'\xef\xbb\xbf') else b''
    return bom + text.encode('utf-8')


def validate_completion_revision(plan):
    root = checked_repo(plan['root'])
    target = safe_path(root, 'MULTICA.md')
    for key, value in plan['values'].items():
        validate_context_value(root, key, value)
    current = target.read_bytes() if target.exists() else None
    if current != plan['original']:
        raise SetupError('Product context changed concurrently; no overwrite was attempted.')
    return target


def write_completion(plan):
    """Atomic file replacement after optimistic revision and link validation."""
    target = validate_completion_revision(plan)
    content = render_completion(plan)
    if content == plan['original']:
        return False
    fd, temporary = tempfile.mkstemp(prefix='.multica-context-', dir=str(plan['root']))
    try:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        if plan['original'] is not None:
            os.chmod(temporary, stat.S_IMODE(target.stat().st_mode))
        validate_completion_revision(plan)
        if plan['original'] is None:
            # Atomic exclusive publication: a concurrent creator always wins.
            try:
                os.link(temporary, target)
            except FileExistsError:
                raise SetupError('Product context changed concurrently; no overwrite was attempted.') from None
        else:
            os.replace(temporary, target)
        return True
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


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
        value = raw.strip() if raw and name in COMMANDS else context_value(raw or '', name)
        if pending_context(value):
            destination = optional if name in COMMANDS and name != 'unit_test' else issues
            destination.append(name + ': missing or pending; fill the field when applicable')
            continue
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
        cells = re.split(r'(?<!\\)\|', line)[1:-1]
        if line.lstrip().startswith('|') and any(pending_context(context_value(cell.strip())) for cell in cells):
            optional.append('context: pending table field at line ' + str(number) + '; review applicability')
    service = context_value(row_value(text, '服务名') or row_value(text, 'Service name') or '')
    if pending_context(service):
        issues.append('service: fill the service name or N/A with a reason (for example no deployment)')
    elif service.upper().startswith('N/A') and not not_applicable(service):
        issues.append('service: N/A requires an explicit reason')
    related = context_value(row_value(text, '关联仓库') or row_value(text, 'Related repos') or '')
    if pending_context(related):
        optional.append('related_repos: declare linked repos when split; otherwise N/A with a reason')
    for branch in ('deploy branch', 'feature branch'):
        cells = re.findall(r'^\|[ \t]*' + branch + r'[ \t]*\|([^|\r\n]*)\|', text, re.M)
        value = context_value(cells[0].strip()) if len(cells) == 1 else ''
        if (pending_context(value)
                or value.upper().startswith('N/A') or re.fullmatch(r'<[^>]+>', value)):
            issues.append('branches: ' + branch + ' needs a nonempty convention without pending placeholders')
    # Completion and standalone inspection share the same standard field model.
    slots = context_slots(text)
    for key in CONTEXT_FIELDS:
        valid = []
        for slot in slots[key]:
            try:
                valid.append(validate_context_value(root, key, slot_value(slot, key)))
            except SetupError:
                continue
        destination = issues if key in REQUIRED_CONTEXT else optional
        if len(set(valid)) > 1:
            issues.append(key + ': conflicting standard context representations')
        elif not valid and not any(item.startswith(key + ':') for item in destination):
            destination.append(key + ': missing or invalid standard context field')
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
    note = ('> 本地静态初始化；所有命令仅为候选，未执行。PENDING 可通过统一入口终端补齐。'
            '平台连通性与逐角色实际运行时隔离均 UNVERIFIED；开工 BLOCKED。保留 G0/G4、独立评审和 in_review。'
            if language == 'zh_CN' else
            '> Local static initialization only; commands are unexecuted candidates. Complete PENDING fields through the unified terminal entry. '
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
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
