"""Offline context initialization. Never import or execute product-repo code."""

import argparse
import configparser
import hashlib
import itertools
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


def literal_test_directories(content):
    """Read one supported exported object, never unrelated examples or overrides."""
    token_pattern = re.compile(
        r'(?P<comment>/\*.*?\*/|//[^\r\n]*)|'
        r'(?P<string>\x22(?:\\.|[^\x22\\])*\x22|\x27(?:\\.|[^\x27\\])*\x27)|'
        r'(?P<template>`(?:\\.|[^`\\])*`)|(?P<word>[A-Za-z_$][A-Za-z0-9_$]*)|(?P<other>\S)', re.S)
    tokens = [(match.lastgroup, match.group()) for match in token_pattern.finditer(content)
              if match.lastgroup != 'comment']
    values = [value for _, value in tokens]
    exports, depth = [], 0
    for index, (kind, value) in enumerate(tokens):
        if depth == 0 and values[index:index + 2] == ['export', 'default']:
            exports.append(index + 2)
        if depth == 0 and values[index:index + 4] == ['module', '.', 'exports', '=']:
            exports.append(index + 4)
        if kind == 'other' and value in ('{', '[', '('):
            depth += 1
        elif kind == 'other' and value in ('}', ']', ')'):
            depth -= 1
    if len(exports) != 1 or depth != 0:
        return []
    start = exports[0]
    wrapped = values[start:start + 2] == ['defineConfig', '(']
    if wrapped:
        start += 2
    if start >= len(tokens) or values[start] != '{':
        return []
    properties, current, stack = [], [], []
    end = None
    for index in range(start + 1, len(tokens)):
        kind, value = tokens[index]
        if kind == 'other' and value == '}' and not stack:
            if current:
                properties.append(current)
            end = index + 1
            break
        if kind == 'other' and value == ',' and not stack:
            properties.append(current)
            current = []
            continue
        current.append(tokens[index])
        if kind == 'other' and value in ('{', '[', '('):
            stack.append(value)
        elif kind == 'other' and value in ('}', ']', ')'):
            if not stack or stack.pop() != {'}': '{', ']': '[', ')': '('}[value]:
                return []
    if end is None:
        return []
    if wrapped:
        if values[end:end + 1] != [')']:
            return []  # Additional merge arguments can override testDir.
        end += 1
    if any(value != ';' for value in values[end:]):
        return []  # Unsupported export expressions or later mutations.
    result = []
    for prop in properties:
        if not prop:
            continue
        if prop[0][1] in ('.', '['):
            return []  # Root spreads/computed keys can override the path.
        key = prop[0][1].strip('\x22\x27')
        if key in ('get', 'set') and len(prop) > 1 and prop[1][1] == 'testDir':
            return []
        if key != 'testDir':
            continue
        if (len(prop) != 3 or prop[1][1] != ':' or prop[2][0] != 'string'
                or '\\' in prop[2][1]):
            return []
        result.append(prop[2][1][1:-1])
    return result if len(result) == 1 else []


def detect_component(root, args, repo_root=None):
    repo_root = checked_repo(repo_root or root)
    fields = {name: entry() for name in ('layout', 'ui_test_path', 'api_test_path') + COMMANDS}
    warnings = []

    def configured_directory(relative):
        """Resolve a static config literal against its component, within the repo."""
        try:
            if (not relative or Path(relative).is_absolute() or PureWindowsPath(relative).drive
                    or ':' in relative or any(ord(character) < 32 for character in relative)):
                raise SetupError('Unsafe configured test directory.')
            # Check each lexical segment before collapsing '..': a symlink/..
            # follows the link's target under OS path semantics.
            current = root
            for part in re.split(r'[/\\]', relative):
                if not part or part == '.':
                    continue
                current = current.parent if part == '..' else current / part
                current.relative_to(repo_root)
                info = current.lstat()
                if (not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode)
                        or getattr(info, 'st_file_attributes', 0) & 0x400):
                    raise SetupError('Unsafe configured test directory.')
            contained = current.relative_to(repo_root).as_posix()
            path = safe_path(repo_root, contained)
            if path.is_dir():
                return Path(os.path.relpath(path, root)).as_posix().rstrip('/') + '/'
        except (SetupError, OSError, ValueError):
            pass
        warnings.append('A configured test directory is unavailable, unsafe or outside the product repo; confirm its scope.')
        return None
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
    test_roots = []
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
                if parser.has_option(section, 'testpaths'):
                    test_roots.extend((value, filename + ':' + section + '.testpaths')
                                      for value in parser.get(section, 'testpaths').split())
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
                paths = pytest['ini_options'].get('testpaths', [])
                if isinstance(paths, list) and all(isinstance(value, str) for value in paths):
                    test_roots.extend((value, 'pyproject.toml:tool.pytest.ini_options.testpaths') for value in paths)
    existing_roots = []
    for relative, source in test_roots:
        directory = configured_directory(relative)
        if directory:
            existing_roots.append(directory)
    if existing_roots:
        pytest_sources.append('existing testpaths: ' + ', '.join(existing_roots))
    if pytest_sources and fields['unit_test']['status'] == 'PENDING':
        fields['unit_test'] = entry('python -m pytest', ', '.join(pytest_sources))
    for name, candidate in (('ui_test_path', 'tests/e2e'), ('api_test_path', 'tests/api')):
        path = safe_path(root, candidate)
        if path.is_dir():
            fields[name] = entry(candidate + '/', 'existing directory')
    ui_paths, configured_ui, unresolved_ui = [], False, False
    for filename in ('playwright.config.ts', 'playwright.config.js', 'playwright.config.mjs', 'playwright.config.cjs'):
        content = read_text(root, filename)
        if content is None:
            continue
        configured_ui = True
        # Only literal testDir values; imports/functions/env expressions are never evaluated.
        literals = literal_test_directories(content)
        if not literals:
            unresolved_ui = True
        for relative in literals:
            directory = configured_directory(relative)
            if directory:
                ui_paths.append(entry(directory, filename + ':testDir (literal)'))
            else:
                unresolved_ui = True
    unique_ui = {candidate['value']: candidate for candidate in ui_paths}
    if configured_ui:
        fields['ui_test_path'] = entry(source='configured UI test scope requires confirmation')
        fields['ui_test_path']['configured_ui'] = True
        fields['ui_test_path']['unresolved_config'] = unresolved_ui
    if len(unique_ui) == 1 and not unresolved_ui:
        fields['ui_test_path'] = next(iter(unique_ui.values()))
        fields['ui_test_path']['configured_ui'] = True
    elif unique_ui:
        fields['ui_test_path'] = entry(source='ambiguous configured UI test directories')
        fields['ui_test_path']['candidates'] = list(unique_ui.values())
        fields['ui_test_path']['configured_ui'] = True
        fields['ui_test_path']['unresolved_config'] = unresolved_ui
    if unresolved_ui:
        warnings.append('Configured UI test scope is unresolved; existing conventional directories are not a fallback.')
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


SCAN_DEPTH = 6
SCAN_LIMIT = 512
SCAN_EXCLUDES = frozenset(('node_modules', 'vendor', 'dist', 'build', 'coverage',
                           '__pycache__', 'venv', 'target', 'site-packages',
                           'fixtures', '__fixtures__', 'testdata', 'test-data'))
PROJECT_MARKERS = ('package.json', 'pyproject.toml', 'go.mod', 'Cargo.toml', 'pom.xml',
                   'build.gradle', 'build.gradle.kts', 'composer.json', 'Gemfile')
COMPONENT_MARKERS = ('package.json', 'pyproject.toml', 'pytest.ini', 'setup.cfg',
                     'tox.ini', 'go.mod', 'Cargo.toml', 'pom.xml', 'build.gradle',
                     'build.gradle.kts', 'composer.json', 'Gemfile', 'playwright.config.ts',
                     'playwright.config.js', 'playwright.config.mjs', 'playwright.config.cjs')


def discover_components(root):
    """Bounded static traversal; names of application directories are irrelevant."""
    root = checked_repo(root)
    queue, components, directories, warnings, projects = [(root, 0)], [], [], [], []
    visited = 0
    while queue and visited < SCAN_LIMIT:
        folder, depth = queue.pop(0)
        visited += 1
        relative = folder.relative_to(root).as_posix()
        directories.append(relative)
        if any(safe_path(root, (folder / name).relative_to(root).as_posix()).is_file() for name in PROJECT_MARKERS):
            projects.append(relative)
        if folder == root or any(safe_path(root, (folder / name).relative_to(root).as_posix()).is_file()
                                 for name in COMPONENT_MARKERS):
            components.append(relative)
        if depth >= SCAN_DEPTH:
            if any(child.is_dir() and not child.name.startswith('.') and child.name not in SCAN_EXCLUDES
                   for child in itertools.islice(folder.iterdir(), SCAN_LIMIT)):
                warnings.append('Nested discovery reached its depth limit; coverage is incomplete.')
            continue
        try:
            children = sorted(itertools.islice(folder.iterdir(), SCAN_LIMIT + 1), key=lambda path: path.name)
        except OSError:
            warnings.append('A nested directory could not be scanned; discovery coverage is incomplete.')
            continue
        if len(children) > SCAN_LIMIT:
            warnings.append('Nested discovery reached its entry limit; coverage is incomplete.')
            children = children[:SCAN_LIMIT]
        for child in children:
            if child.name.startswith('.') or child.name in SCAN_EXCLUDES:
                continue
            info = child.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
                continue
            if child.is_dir():
                if visited + len(queue) >= SCAN_LIMIT:
                    warnings.append('Nested discovery reached its directory limit; remaining facts need confirmation.')
                    break
                queue.append((child, depth + 1))
    if queue:
        warnings.append('Nested discovery reached its directory limit; remaining facts need confirmation.')
    return components, directories, warnings, projects


def detect(root, args):
    """Merge static candidates, retaining ambiguous component/test scopes."""
    root = checked_repo(root)
    components, directories, warnings, projects = discover_components(root)
    fields, own_warnings = detect_component(root, argparse.Namespace())
    warnings.extend(own_warnings)
    candidates = {key: [] for key in fields}
    configured_ui_scopes, unresolved_ui_scopes, scoped_ui = set(), set(), []

    def component_scope(relative):
        owners = [project for project in projects if project == '.' or relative == project
                  or relative.startswith(project + '/')]
        return max(owners, key=lambda project: 0 if project == '.' else len(project.split('/'))) if owners else '.'

    def add_candidate(key, candidate, scope):
        if key == 'ui_test_path':
            scoped_ui.append((scope, candidate))
        else:
            candidates[key].append(candidate)

    def record_ui_scope(scope, value):
        if value.get('configured_ui'):
            configured_ui_scopes.add(scope)
        if value.get('unresolved_config'):
            unresolved_ui_scopes.add(scope)

    record_ui_scope(component_scope('.'), fields['ui_test_path'])
    for key, value in fields.items():
        for candidate in value.get('candidates', []):
            add_candidate(key, candidate, component_scope('.'))
        if value['status'] != 'PENDING':
            add_candidate(key, value, component_scope('.'))
    for relative in components:
        if relative == '.':
            continue
        nested, notes = detect_component(safe_path(root, relative), argparse.Namespace(), repo_root=root)
        scope = component_scope(relative)
        record_ui_scope(scope, nested['ui_test_path'])
        warnings.extend(notes)
        for key, candidate in nested.items():
            if candidate.get('candidates'):
                for item in candidate['candidates']:
                    add_candidate(key, entry(Path(os.path.normpath(relative + '/' + item['value'])).as_posix().rstrip('/') + '/',
                                             relative + '/' + item['source']), scope)
            if candidate['status'] == 'PENDING' or key == 'layout':
                continue
            value = candidate['value']
            if key in COMMANDS:
                # These are recorded, never executed. Refuse shell metacharacters
                # in directory names rather than inventing platform-specific quoting.
                if not re.fullmatch(r'[A-Za-z0-9_./ -]+', relative):
                    warnings.append('A nested command path needs an explicit command.')
                    continue
                value = 'cd "' + relative + '" && ' + value
            else:
                value = Path(os.path.normpath(relative + '/' + value)).as_posix().rstrip('/') + '/'
            add_candidate(key, entry(value, relative + '/' + candidate['source']), scope)
    for key, suffix in (('ui_test_path', 'tests/e2e'), ('api_test_path', 'tests/api')):
        for relative in directories:
            scope = component_scope(relative)
            if key == 'ui_test_path' and scope in configured_ui_scopes:
                continue
            if relative == suffix or relative.endswith('/' + suffix):
                if not any(item['value'] == relative + '/' for item in candidates[key]):
                    add_candidate(key, entry(relative + '/', 'existing directory: ' + relative), scope)
    candidates['ui_test_path'] = [item for scope, item in scoped_ui if scope not in configured_ui_scopes
                                 or ':testDir (literal)' in item['source']]
    if len(projects) > 1 and fields['layout']['status'] == 'PENDING':
        candidates['layout'].append(entry('monorepo', 'multiple project manifests'))
    partial = any('limit' in warning or 'coverage is incomplete' in warning for warning in warnings)
    nested_count = len([relative for relative in components if relative != '.'])
    for key, options in candidates.items():
        if key == 'ui_test_path' and unresolved_ui_scopes:
            fields[key] = entry(source='configured UI test scope requires confirmation')
            if options:
                fields[key]['candidates'] = list({item['value']: item for item in options}.values())
            continue
        # Root commands can orchestrate nested projects. Test directories, however,
        # must remain ambiguous whenever multiple scopes are actually present.
        if key in COMMANDS and fields[key]['status'] != 'PENDING':
            options = [fields[key]]
        unique = {item['value']: item for item in options}
        uncertain_scope = (key in COMMANDS and nested_count > 1 and fields[key]['status'] == 'PENDING')
        if unique and (uncertain_scope or (partial and key in COMMANDS and fields[key]['status'] == 'PENDING')):
            fields[key] = entry(source='partial or ambiguous static scope')
            fields[key]['candidates'] = list(unique.values())
            warnings.append('Static scope for ' + key + ' needs confirmation.')
        elif len(unique) == 1:
            fields[key] = next(iter(unique.values()))
        elif len(unique) > 1:
            fields[key] = entry(source='ambiguous static candidates')
            fields[key]['candidates'] = list(unique.values())
            warnings.append('Multiple static candidates for ' + key + '; select the intended scope.')
    for key in fields:
        supplied = getattr(args, key if key not in COMMANDS else key + '_command', None)
        if supplied is not None:
            fields[key] = entry(validate_context_value(root, key, supplied), 'explicit argument (not executed)')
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

# Fixed public metadata only: shared by terminal guidance and root --help.
CONTEXT_HELP = {
    'layout': ('仓库结构 / Repository layout',
               'monorepo=多包或多项目同仓 / multiple packages or projects; '
               'frontend=前端仓 / frontend only; backend=后端仓 / backend only; '
               'fullstack=单个全栈应用同仓 / one app with frontend and backend; '
               'other=其他结构 / another layout', ('backend',)),
    'service': ('CI/部署服务标识 / CI/deployment service identifier',
                '供 CI --service 和部署流程识别本项目 / identifies this project in CI --service and deployment',
                ('user-service', 'N/A: 本项目不单独部署', 'N/A: this project has no deployment')),
    'ui_test_path': ('UI E2E 测试目录 / UI E2E test directory',
                     '仓库内已有的相对目录 / existing directory relative to this repo',
                     ('tests/e2e/', 'N/A: UI tests live in the frontend repo')),
    'api_test_path': ('API manifest 测试目录 / API manifest test directory',
                      '仓库内已有的相对目录 / existing directory relative to this repo',
                      ('tests/api/', 'N/A: API tests live in the backend repo')),
    'unit_test': ('单元测试命令 / Unit-test command',
                  'G2 使用的真实命令；这里只记录，不执行 / real G2 command; recorded, never executed here',
                  ('python -m unittest', 'npm test')),
    'deploy_branch': ('部署分支命名约定 / Deploy branch convention',
                      '与 Issue deploy branch 对齐的命名规则 / naming rule aligned with the Issue deploy branch',
                      ('release/<ISSUE-KEY>-<slug>',)),
    'feature_branch': ('功能分支命名约定 / Feature branch convention',
                       '开发分支的命名规则 / naming rule for development branches',
                       ('feature/<ISSUE-KEY>-<side>-<slug>',)),
    'related_repos': ('关联仓库 / Related repos',
                      '分仓协作的仓库名称；不填 URL 或绝对路径 / names of collaborating repos, no URLs or absolute paths',
                      ('frontend: user-web -> backend: user-api', 'N/A: single repo')),
    'local_draft_path': ('本地用例草稿目录 / Local case draft directory',
                         '具体的仓库内相对目录；可尚未创建 / concrete repo-relative directory; need not exist yet',
                         ('docs/test/APP-123/', 'N/A: drafts are kept on the team platform')),
    'project_id': ('API 测试平台项目索引 / API test platform project index',
                   '平台 projectId 或团队 registry 索引，不填凭据 / platform projectId or team registry index, no credentials',
                   ('user-service-api', 'N/A: no API test platform')),
    'install': ('依赖安装命令 / Dependency install command',
                '本项目的命令候选；这里只记录，不执行 / project command candidate; recorded, never executed here',
                ('npm ci', 'N/A: standard library only')),
    'lint': ('静态检查命令 / Lint command',
             '本项目的命令候选；这里只记录，不执行 / project command candidate; recorded, never executed here',
             ('npm run lint', 'N/A: no linter configured')),
    'build': ('构建命令 / Build command',
              '本项目的命令候选；这里只记录，不执行 / project command candidate; recorded, never executed here',
              ('npm run build', 'N/A: interpreted source')),
    'e2e': ('端到端测试命令 / End-to-end test command',
            '本项目的命令候选；这里只记录，不执行 / project command candidate; recorded, never executed here',
            ('npm run e2e', 'N/A: no end-to-end tests configured')),
    'ui_login': ('UI 登录环境变量名 / UI login environment variable names',
                 '只填大写环境变量名，绝不填真实值 / uppercase variable names only, never actual credential values',
                 ('APP_UI_USERNAME / APP_UI_PASSWORD', 'N/A: no UI login required')),
    'api_credentials': ('API 测试平台环境变量名 / API test platform environment variable names',
                        '只填大写环境变量名，绝不填真实值 / uppercase variable names only, never actual credential values',
                        ('API_TEST_TOKEN', 'N/A: no API test platform')),
}


def context_guidance(key, allow_defer=False):
    """Explain a field without consulting config, files, environment or user values."""
    label, meaning, examples = CONTEXT_HELP[key]
    rules = ('自定义输入；Enter 暂缓 / custom input; Enter defers. ' if allow_defer else
             '无默认值；Enter 无效 / no default; Enter is invalid. ')
    if key == 'layout':
        rules += '选择上述一个值；不接受 N/A / choose one listed value; N/A is invalid.'
    elif key in ('unit_test', 'deploy_branch', 'feature_branch'):
        rules += '不接受 N/A / N/A is invalid.'
    else:
        rules += '不适用须写 N/A: 原因；单独 N/A 无效 / use N/A: reason when inapplicable; bare N/A is invalid.'
    return ('%s — %s\n  %s\n  示例 / Examples: %s\n  %s'
            % (key, label, meaning, '; '.join(examples), rules))


def context_help_reference():
    return ('高级字段与执行要求 / Advanced fields and execution requirements\n'
            '执行前必需 / Required before execution: ' + ', '.join(REQUIRED_CONTEXT) + '\n'
            '普通初始化不要求填写此表；未知信息保留 PENDING / ordinary setup defers unknown facts as PENDING.\n'
            '默认初始化自动补齐证据明确的事实，并对剩余必需项提供编号引导 / initialization fills established facts and guides remaining required choices.\n\n'
            + '\n\n'.join(context_guidance(key) for key in CONTEXT_FIELDS))


def localized_guidance(key, console, allow_defer=False):
    label, meaning, examples = CONTEXT_HELP[key]
    label = label.split(' / ')[0 if console.language == 'chs' else 1]
    if key == 'layout':
        meaning = console.text('monorepo=多包或多项目同仓；frontend=前端仓；backend=后端仓；fullstack=单个全栈应用同仓；other=其他结构。',
                               'monorepo=multiple packages or projects; frontend=frontend only; backend=backend only; fullstack=one app with frontend and backend; other=another layout.')
    else:
        meaning = meaning.split(' / ')[0 if console.language == 'chs' else 1]
    chinese_na = {
        'service': '本项目不单独部署', 'ui_test_path': 'UI 测试由前端仓库负责',
        'api_test_path': 'API 测试由后端仓库负责', 'related_repos': '单仓库',
        'local_draft_path': '草稿保存在团队平台', 'project_id': '无 API 测试平台',
        'install': '仅标准库', 'lint': '未配置静态检查', 'build': '解释型源码',
        'e2e': '未配置端到端测试', 'ui_login': '无需 UI 登录',
        'api_credentials': '无 API 测试平台',
    }
    examples = [value for value in examples if not value.startswith('N/A:')]
    if key in chinese_na:
        examples.append('N/A: ' + chinese_na[key] if console.language == 'chs' else next(
            (value[5:] for value in CONTEXT_HELP[key][2] if value.startswith('N/A:') and not any('\u4e00' <= c <= '\u9fff' for c in value)), 'not applicable'))
        if console.language == 'en':
            examples[-1] = 'N/A: ' + examples[-1]

    rules = console.text('Enter 暂缓。' if allow_defer else '无默认值；Enter 无效。',
                         'Enter defers.' if allow_defer else 'No default; Enter is invalid.')
    rules += ' ' + (console.text('不适用时填写 N/A: 原因；单独 N/A 无效。', 'Use N/A: reason when inapplicable; bare N/A is invalid.')
                    if key not in ('layout', 'unit_test', 'deploy_branch', 'feature_branch') else
                    console.text('须填写具体值，不接受 N/A。', 'A concrete value is required; N/A is invalid.'))
    if key in ('ui_login', 'api_credentials'):
        rules += ' ' + console.text('仅填大写环境变量名，绝不填凭据值。', 'Uppercase environment variable names only, never actual credential values.')
    return key + ' — ' + label + '\n  ' + meaning + '\n  ' + rules + '\n' + '\n'.join('  ' + value for value in examples)


def localized_help(console):
    return console.text('高级字段与执行要求\n默认初始化补齐必需事实；明确暂缓的未知信息保留 PENDING。',
                        'Advanced fields and execution requirements\nInitialization completes required facts; explicitly deferred unknowns remain PENDING.') + '\n\n' + '\n\n'.join(localized_guidance(key, console) for key in CONTEXT_FIELDS)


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
    warnings = []
    if original is not None:
        if len(original) > MAX_BYTES:
            raise SetupError('A scanned configuration must be a regular file under 2 MiB.')
        text = original.decode('utf-8-sig')
        detected = None
    else:
        detected, warnings = detect(root, argparse.Namespace())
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
        detected, warnings = detect(root, argparse.Namespace())
        for key in tuple(missing):
            if key == 'layout' and any(layout_alternatives(slot[2]) for slot in slots[key]):
                continue
            if (key in detected and detected[key]['status'] != 'PENDING'
                    and replaceable_context(dict(slots=slots), key)):
                values[key] = validate_context_value(root, key, detected[key]['value'])
                missing.remove(key)
    return dict(root=root, original=original, text=text, slots=slots, values=values,
                missing=missing, language=language, warnings=warnings,
                sources={key: value['source'] for key, value in (detected or {}).items()
                         if value['status'] != 'PENDING'},
                candidates={key: value['candidates'] for key, value in (detected or {}).items()
                            if value.get('candidates')})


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
        print(context_guidance(key))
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
                print('无效 / Invalid: ' + str(error))
                print(context_guidance(key))

    for key in required:
        ask(key)
    if optional:
        print('可选信息用于关联仓库、草稿、平台索引、命令与凭据变量名 / '
              'Optional details cover related repos, drafts, platform indexes, commands and credential variable names.')
        print('默认 n；Enter 记录未配置；y 逐项填写，字段没有默认值 / '
              'Default n; Enter records not configured; y asks each field with no field defaults.')
        for key in optional:
            print('  %s — %s' % (key, CONTEXT_HELP[key][0]))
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


BRANCH_DEFAULTS = {'deploy_branch': 'release/<ISSUE-KEY>-<slug>',
                   'feature_branch': 'feature/<ISSUE-KEY>-<side>-<slug>'}


def onboarding_label(key, console=None):
    labels = {'layout': '仓库用途 / Repo purpose', 'service': '项目标识 / Project identifier',
              'deploy_branch': '部署分支约定 / Deploy branch convention',
              'feature_branch': '功能分支约定 / Feature branch convention'}
    label = labels.get(key, CONTEXT_HELP[key][0])
    return label.split(' / ')[0 if console.language == 'chs' else 1] if console else label


def project_recommendation(root):
    """A local naming proposal, never evidence of deployment or platform identity."""
    raw = read_text(root, 'package.json')
    package = json.loads(raw) if raw is not None else {}
    name = package.get('name') if isinstance(package, dict) else None
    name = name if isinstance(name, str) and name.strip() else root.name
    slug = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')[:64].rstrip('-')
    return slug or 'project-' + hashlib.sha256(name.encode('utf-8')).hexdigest()[:10]


def replaceable_context(plan, key):
    """Automatic completion fills placeholders, never a concrete declaration."""
    return not plan['slots'][key] or all(
        pending_context(slot_value(slot, key)) for slot in plan['slots'][key])


def recommended_completion(plan):
    proposals = dict(BRANCH_DEFAULTS)
    if 'service' in plan['missing'] and replaceable_context(plan, 'service'):
        proposals['service'] = project_recommendation(plan['root'])
    adopted = {}
    for key, value in proposals.items():
        if key in plan['missing'] and replaceable_context(plan, key):
            plan['values'][key] = validate_context_value(plan['root'], key, value)
            plan['missing'].remove(key)
            adopted[key] = value
        elif plan['original'] is None and key in BRANCH_DEFAULTS:
            plan['values'][key] = validate_context_value(plan['root'], key, value)
            adopted[key] = value
    plan['deferred'] = list(plan['missing'])
    return adopted


def guided_completion(plan, index=1, console=None):
    """Business choices; unknown never means not applicable or passing tests."""
    def text(chinese, english):
        return console.text(chinese, english) if console else (
            english if '%' in english else chinese + ' / ' + english)

    emit = console.print if console else print

    def prompt(chinese, english, values):
        if console:
            return console.prompt(chinese % values, english % values)
        return input(english % values)

    def choose(label, options):
        emit(label)
        for number, (description, _) in enumerate(options, 1):
            emit('  %d. %s' % (number, description))
        while True:
            answer = prompt('仓库 #%d 选择 [Enter=未知, q=取消]: ', 'Repo #%d choice [Enter=unknown, q=cancel]: ', index).strip().lower()
            if answer == 'q':
                raise KeyboardInterrupt()
            if not answer:
                return None
            if answer.isdigit() and 1 <= int(answer) <= len(options):
                return options[int(answer) - 1][1]
            emit(text('请选择一个编号', 'Choose one number.'))

    def custom(key):
        emit(localized_guidance(key, console, allow_defer=True) if console else context_guidance(key, allow_defer=True))
        while True:
            answer = prompt('仓库 #%d 自定义 %s [Enter=暂缓, q=取消]: ', 'Repo #%d custom %s [Enter=defer, q=cancel]: ', (index, key)).strip()
            if answer.lower() == 'q':
                raise KeyboardInterrupt()
            if not answer:
                return None
            try:
                return validate_context_value(plan['root'], key, answer)
            except SetupError as error:
                emit(text('无效: ', 'Invalid: ') + (console.error(str(error)) if console else str(error)))

    def adopt(key, value):
        if value == 'CUSTOM':
            value = custom(key)
        if value is not None:
            plan['values'][key] = validate_context_value(plan['root'], key, value)
            plan['missing'].remove(key)

    if 'layout' in plan['missing']:
        adopt('layout', choose(text('这个仓库主要做什么？', 'What does this repo contain?'), [
            (text('用户界面', 'UI'), 'frontend'), (text('API 或后端服务', 'API or backend'), 'backend'),
            (text('一个含前后端的应用', 'One integrated app'), 'fullstack'),
            (text('多个应用或包', 'Multiple apps or packages'), 'monorepo'),
            (text('其他结构', 'Other'), 'other'), (text('暂不确定', 'Unknown'), None)]))
    if 'service' in plan['missing']:
        recommendation = project_recommendation(plan['root'])
        adopt('service', choose(text('项目标识建议: ', 'Project identifier proposal: ') + recommendation, [
            (text('采用建议', 'Use proposal'), recommendation), (text('自定义', 'Custom'), 'CUSTOM'),
            (text('不单独部署', 'Not independently deployed'), 'N/A: this project is not independently deployed'),
            (text('暂不确定', 'Unknown'), None)]))
    for key, label in (('ui_test_path', text('UI 自动化测试', 'UI automation')),
                       ('api_test_path', text('API 测试', 'API tests'))):
        if key not in plan['missing']:
            continue
        options = []
        for candidate in plan.get('candidates', {}).get(key, []):
            options.append((candidate['value'] + ' (' + candidate['source'] + ')', candidate['value']))
        options += [(text('暂不知道目录', 'Directory unknown'), None),
                    (text('不由本仓库负责', 'Not this repo responsibility'),
                     'N/A: ' + ('UI automation' if key == 'ui_test_path' else 'API tests') + ' is outside this repo responsibility'),
                    (text('自定义已有目录', 'Custom existing directory'), 'CUSTOM')]
        adopt(key, choose(label, options))
    if 'unit_test' in plan['missing']:
        options = []
        for candidate in plan.get('candidates', {}).get('unit_test', []):
            options.append((candidate['value'] + ' (' + candidate['source'] + ')', candidate['value']))
        options += [(text('自定义真实命令', 'Custom real command'), 'CUSTOM'),
                    (text('暂不知道', 'Unknown'), None), (text('尚未配置', 'Not configured yet'), None)]
        adopt('unit_test', choose(text('单元测试（仅记录，不执行）', 'Unit tests (recorded, never executed)'), options))
    for key in BRANCH_DEFAULTS:
        if key in plan['missing']:
            adopt(key, choose(text('分支命名建议: ', 'Branch naming proposal: ') + BRANCH_DEFAULTS[key], [
                (text('采用约定', 'Adopt convention'), BRANCH_DEFAULTS[key]),
                (text('自定义', 'Custom'), 'CUSTOM'), (text('暂不确定', 'Unknown'), None)]))
    plan['deferred'] = list(plan['missing'])
    return plan


def onboard_completion(plan, interactive, index=1, cached=False, console=None):
    """Complete required facts in the same flow, including cached pending drafts."""
    if interactive and any(key in REQUIRED_CONTEXT for key in plan['missing']):
        if console is None:
            # Compatible public helper default; the root always supplies its UI locale.
            from setup_console import Console
            console = Console('en')
        console.section('仓库 #%d 扫描与建议' % index, 'Repo #%d scan and recommendations' % index)
        detected = [key for key in plan['values'] if key not in BRANCH_DEFAULTS]
        console.say('已有声明或静态候选:', 'Declared or detected:')
        for key in detected:
            console.item(onboarding_label(key, console), plan['values'][key])
            if key in plan.get('sources', {}):
                console.print('    ' + plan['sources'][key])
        if plan.get('warnings'):
            console.say('静态扫描存在覆盖限制或候选歧义；相关必需项仍须确认。',
                        'Static scanning has coverage limits or ambiguous candidates; affected required facts need confirmation.')
        defaults = dict(BRANCH_DEFAULTS)
        if 'service' in plan['missing'] and replaceable_context(plan, 'service'):
            defaults['service'] = project_recommendation(plan['root'])
        defaults = {key: value for key, value in defaults.items()
                    if (key in plan['missing'] and replaceable_context(plan, key))
                    or (plan['original'] is None and key in BRANCH_DEFAULTS)}
        console.say('默认提案（不证明部署事实）:', 'Defaults (not deployment evidence):')
        for key, value in defaults.items():
            console.item(onboarding_label(key, console), value)
        console.say('开工前待确认:', 'Pending before execution:')
        pending = [key for key in plan['missing'] if key in REQUIRED_CONTEXT and key not in defaults]
        for key in pending:
            console.print('  - ' + onboarding_label(key, console))
        optional = sum(key in OPTIONAL_CONTEXT for key in plan['missing'])
        if optional:
            console.say('高级可选信息暂缓: %d' % optional, 'Advanced optional details deferred: %d' % optional)
        console.say('未知事实保留 PENDING；执行仍 BLOCKED。', 'Unknown facts stay PENDING; execution remains BLOCKED.')
        plan['summary_shown'] = True
    recommended_completion(plan)
    if interactive and any(key in REQUIRED_CONTEXT for key in plan['missing']):
        return guided_completion(plan, index, console=console)
    return plan


def render_completion(plan):
    text, edits, additions = plan['text'], [], []
    rendered = dict(plan['values'])
    rendered.update((key, 'PENDING') for key in plan.get('deferred', [])
                    if plan['original'] is None or replaceable_context(plan, key))
    for key, value in rendered.items():
        for start, end, raw, kind in plan['slots'][key]:
            try:
                existing = validate_context_value(plan['root'], key, raw if kind == 'command' else context_value(raw, key))
            except SetupError:
                existing = None
            if existing is not None and not (plan['original'] is None and existing != value):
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
    template = re.sub(r'(^\| (?:UI 登录|UI login|API 测试平台|API test platform) \|)[^|\r\n]*',
                      r'\1 PENDING ', template, flags=re.M)
    for name in COMMANDS:
        template = re.sub(r'^' + name + r':[^\n]*', lambda _: name + ': ' + value(name), template, flags=re.M)
    template = re.sub(r'<!--.*?-->', 'PENDING', template, flags=re.S)
    # Keep source examples as instructions. Never splice an N/A explanation into
    # illustrative paths such as tests/api/<ISSUE-KEY>/manifest.json.
    template = template.replace('见上表 `tests/api/`', '见上表 API manifest').replace(
        'see `tests/api/` above', 'see API manifest above')
    note = ('> 本地静态初始化；所有命令仅为候选，未执行。PENDING 可通过统一入口终端补齐。'
            '平台连通性与实际运行时执行均 UNVERIFIED；开工 BLOCKED。保留 G0/G4、独立评审和 in_review。'
            if language == 'zh_CN' else
            '> Local static initialization only; commands are unexecuted candidates. Complete PENDING fields through the unified terminal entry. '
            'Platform connectivity and actual runtime execution are UNVERIFIED; execution is BLOCKED. '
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
              'runtime_verification': {'status': 'UNVERIFIED', 'execution_ready': False,
                                       'next_step': 'Start fresh actual execution sessions for every Leader, member, '
                                                    'Reviewer and optional interface; verify required multica-* bindings, '
                                                    'instructions and execution records. Do not modify personal global config.'},
              'overall': {'status': 'BLOCKED', 'execution_ready': False,
                          'reason': 'Actual runtime verification and independent G0/G4 verification are required.'},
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
            print('Runtime verification / 运行时核验: UNVERIFIED; ' + report['runtime_verification']['next_step'])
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
