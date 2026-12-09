#!/usr/bin/env python3
"""Offline checks for repository documentation and template/config consistency.

Uses only public repository files; never loads local configuration or credentials.
Run from any directory: python -B /path/to/repo/scripts/check_docs.py
"""
import collections
import ast
import fnmatch
import html
import json
from pathlib import Path
import re
import subprocess
import sys
import unicodedata
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/multica-sync'))
from starter_names import STARTER_NAMES, STARTER_STEMS  # noqa: E402

LINK = re.compile(r'!?\[[^\]\n]*\]\((<[^>\n]+>|[^\s)]+)(?:\s+"[^"]*")?\)')
SKILL_ROW = re.compile(r'^\| `(?P<name>multica-[a-z0-9-]+)` \|', re.M)


def markdown_anchors(text):
    """GitHub-style heading anchors, including Unicode and duplicate headings."""
    counts = collections.Counter()
    anchors = set(re.findall(r'<a\s+(?:name|id)=["\']([^"\']+)', text, re.I))
    fence = None
    for line in text.splitlines():
        marker = re.match(r'^\s{0,3}(`{3,}|~{3,})', line)
        if marker:
            token = marker[1]
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence):
                fence = None
            continue
        heading = re.match(r'^ {0,3}#{1,6} (.*)', line)
        if fence or not heading:
            continue
        title = re.sub(r'\s+#+\s*$', '', heading[1].strip())
        title = re.sub(r'<[^>]+>', '', title)
        title = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', title)
        title = html.unescape(title).lower()
        slug = ''.join(c for c in title if c in '-_ ' or unicodedata.category(c)[0] in 'LN')
        slug = slug.replace(' ', '-')
        anchors.add(slug + (f'-{counts[slug]}' if counts[slug] else ''))
        counts[slug] += 1
    return anchors


def check_links(root, documents):
    errors = []
    anchors = {}
    for relative in documents:
        path = root / relative
        # Historical changelogs may intentionally preserve retired paths.
        if path.name == 'CHANGELOG.md':
            continue
        for match in LINK.finditer(path.read_text(encoding='utf-8-sig')):
            link = match[1].strip('<>')
            parts = urlsplit(link)
            if parts.scheme or parts.netloc:
                continue
            name, fragment = unquote(parts.path), unquote(parts.fragment)
            # Templates deliberately contain paths such as <PRODUCT_REPO>.
            if any(c in name for c in '<>{}'):
                continue
            target = (path.parent / name).resolve() if name else path.resolve()
            if not target.exists():
                errors.append(f'{relative}: missing link target: {link}')
            elif fragment and target.suffix == '.md':
                if target not in anchors:
                    anchors[target] = markdown_anchors(target.read_text(encoding='utf-8-sig'))
                if fragment not in anchors[target]:
                    errors.append(f'{relative}: missing heading: {link}')
    return errors


def check_versions(text):
    versions = re.findall(r'^## (v\d+\.\d+\.\d+)\b', text, re.M)
    errors = [f'CHANGELOG.md: duplicate version {v}'
              for v, count in collections.Counter(versions).items() if count > 1]
    numeric = [tuple(map(int, v[1:].split('.'))) for v in versions]
    if numeric != sorted(numeric, reverse=True):
        errors.append('CHANGELOG.md: versions must be newest first')
    return errors


def check_inventory(root):
    errors = []
    names_by_lang = {}
    for lang in ('zh_CN', 'en_US'):
        base = root / 'templates' / lang
        names = []
        for skill in sorted((base / 'skills').rglob('SKILL.md')):
            match = re.search(r'^name:\s*([^\s]+)\s*$', skill.read_text(encoding='utf-8-sig'), re.M)
            name = match[1].strip('"\'') if match else ''
            if name != skill.parent.name or not re.fullmatch(r'multica-[a-z0-9]+(?:-[a-z0-9]+)*', name):
                errors.append(f'{skill.relative_to(root)}: name must match its multica-* directory')
            names.append(name)
        names_by_lang[lang] = set(names)
        if len(names) != len(set(names)):
            errors.append(f'{lang}: duplicate skill names')
        index = base / 'skills/README.md'
        rows = SKILL_ROW.findall(index.read_text(encoding='utf-8-sig')) if index.exists() else []
        if collections.Counter(rows) != collections.Counter(names):
            errors.append(f'{lang}: skill index must list every shared skill exactly once')
        architecture = root / f'docs/{lang}/role-skills-architecture.md'
        text = architecture.read_text(encoding='utf-8-sig')
        section = text.split('## 3.', 1)[1].split('## 4.', 1)[0]
        if set(SKILL_ROW.findall(section)) != set(names):
            errors.append(f'{lang}: architecture inventory does not match skill files')
        for match in re.finditer(r'(\d+)\s*(?:个[，。]?共享技能|个 Skill|Skills?\b|shared skills\b)',
                                 index.read_text(encoding='utf-8-sig'), re.I):
            if int(match[1]) != len(names):
                errors.append(f'{lang}: stale shared skill count in inventory')
    if names_by_lang['zh_CN'] != names_by_lang['en_US']:
        errors.append('shared skill names differ between languages')

    config = json.loads((root / 'scripts/multica-sync/squad-bootstrap.example.json').read_text(encoding='utf-8'))
    specs = config['agents']
    stems = [a['stem'] for a in specs]
    if len(stems) != len(set(stems)):
        errors.append('bootstrap example: duplicate agent stems')
    for lang in names_by_lang:
        base = root / 'templates' / lang
        architecture = (root / f'docs/{lang}/role-skills-architecture.md').read_text(encoding='utf-8-sig')
        matrix = architecture.split('## 4.', 1)[1].split('## 5.', 1)[0]
        rows = {line.split('|')[1].strip(): line for line in matrix.splitlines()
                if line.startswith('| ') and len(line.split('|')) >= 6}
        for agent in specs:
            if not (base / 'agents' / (agent['stem'] + '.md')).is_file():
                errors.append(f'{lang}: missing agent template {agent["stem"]}')
            for skill in agent.get('skills', []):
                if skill not in names_by_lang[lang]:
                    errors.append(f'{lang}: unknown configured skill {skill}')
            if agent['stem'] in STARTER_STEMS['software-development']:
                patterns = re.findall(r'`(multica-[a-z0-9*-]+)`', rows.get(agent['name'], ''))
                documented = {name for name in names_by_lang[lang]
                              if any(fnmatch.fnmatchcase(name, pattern) for pattern in patterns)}
                if documented != set(agent.get('skills', [])):
                    errors.append(f'{lang}: role matrix bindings differ from config: {agent["name"]}')
        if not (base / config['squad']['instructions_file']).is_file():
            errors.append(f'{lang}: missing configured Squad instructions')
        for starter, roster in STARTER_STEMS.items():
            if not set(roster).issubset(stems):
                errors.append(f'{starter}: configured agent pool cannot supply the roster')
            folder = base / 'squad' / starter
            for filename in ('README.md', 'squad.md', 'issue.md'):
                if not (folder / filename).is_file():
                    errors.append(f'{lang}/{starter}: missing {filename}')
            readme = (folder / 'README.md').read_text(encoding='utf-8-sig')
            if f'`{STARTER_NAMES[starter]}`' not in readme:
                errors.append(f'{lang}/{starter}: default Squad name missing in README')
    roadmap = (root / 'ROADMAP.md').read_text(encoding='utf-8-sig')
    for starter, roster in STARTER_STEMS.items():
        row = f'| `{starter}` | `{STARTER_NAMES[starter]}` | {len(roster)} |'
        if row not in roadmap:
            errors.append(f'ROADMAP.md: stale Starter name/count: {starter}')
    return errors


def check_mirrors(root):
    errors = []
    for left, right in [('README.md', 'README.en.md'), ('GET-STARTED.md', 'GET-STARTED.en.md'),
                        ('QUICK-START.md', 'QUICK-START.en.md')]:
        for source, target in ((left, right), (right, left)):
            if not (root / source).is_file() or f'./{target}' not in (root / source).read_text(encoding='utf-8-sig'):
                errors.append(f'{source}: missing bilingual file/switcher to {target}')
    for folder in ('docs', 'templates'):
        # Skills receive a stricter complete-asset check below.
        subtrees = ('',) if folder == 'docs' else ('agents', 'squad')
        for subtree in subtrees:
            sets = [{p.relative_to(root / folder / lang).as_posix()
                     for p in (root / folder / lang / subtree).rglob('*.md')}
                    for lang in ('zh_CN', 'en_US')]
            if sets[0] != sets[1]:
                errors.append(f'{folder}/{subtree}: missing language mirrors: {sorted(sets[0] ^ sets[1])}')
    return errors


ENGLISH_PROTOCOL_LITERALS = {
    'templates/en_US/agents/bridge-intake.md': ('接单',),
    'templates/en_US/skills/tester/multica-test-t1-design/references/output-format.md':
        ('全量场景', '边界场景', '页面检查'),
}
for _relative in (
        'tester/multica-test-t1-design/references/agent-instructions.md',
        'tester/multica-test-t1-design/references/generation-workflow.md',
        'tester/multica-test-t1-design/references/import-contract.md',
        'reviewer/multica-review-test/checklist.md',
        'reviewer/multica-review-test/references/agent-instructions.md'):
    ENGLISH_PROTOCOL_LITERALS['templates/en_US/skills/' + _relative] = ('审核通过，导入 JIRA',)


def check_skill_assets(root, files):
    """Require complete packages and translated English prose, preserving wire tokens."""
    errors = []
    prefixes = ('templates/zh_CN/skills/', 'templates/en_US/skills/')
    mirrors = [{name[len(prefix):] for name in files if name.startswith(prefix)}
               for prefix in prefixes]
    for relative in sorted(mirrors[0] ^ mirrors[1]):
        missing = 'en_US' if relative in mirrors[0] else 'zh_CN'
        errors.append(f'templates/{missing}/skills/{relative}: missing skill asset mirror')
    for relative in sorted(mirrors[0] & mirrors[1]):
        if not relative.endswith('.md'):
            paths = [root / (prefix + relative) for prefix in prefixes]
            if paths[0].read_bytes() != paths[1].read_bytes():
                errors.append(f'skills/{relative}: machine asset differs between languages')
    for name in files:
        if name.startswith('templates/en_US/') and name.endswith('.md'):
            text = (root / name).read_text(encoding='utf-8-sig')
            for literal in ENGLISH_PROTOCOL_LITERALS.get(name, ()):
                text = text.replace(literal, '')
            if re.search(r'[\u3400-\u9fff]', text):
                errors.append(f'{name}: untranslated Chinese prose in English template')
    return errors


def repository_files(root):
    result = subprocess.run(['git', '-C', str(root), 'ls-files', '-z', '--cached', '--others',
                             '--exclude-standard'], check=True, capture_output=True)
    return sorted({name for name in result.stdout.decode('utf-8').split('\0')
                   if name and (root / name).is_file()})


def check_python_files(root, files):
    errors = []
    for name in files:
        if name.endswith('.py'):
            try:
                ast.parse((root / name).read_text(encoding='utf-8-sig'), filename=name)
            except SyntaxError as exc:
                errors.append(f'{name}:{exc.lineno}: invalid Python syntax: {exc.msg}')
    return errors


def main():
    try:
        files = repository_files(ROOT)
        documents = [name for name in files if name.endswith('.md')]
        errors = (check_links(ROOT, documents) + check_inventory(ROOT) + check_mirrors(ROOT)
                  + check_versions((ROOT / 'CHANGELOG.md').read_text(encoding='utf-8-sig'))
                  + check_python_files(ROOT, files) + check_skill_assets(ROOT, files))
    except (OSError, ValueError, KeyError, IndexError, subprocess.CalledProcessError) as exc:
        print(f'Documentation check could not finish: {exc}', file=sys.stderr)
        return 1
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        print(f'FAIL: {len(errors)} documentation consistency errors.', file=sys.stderr)
        return 1
    print(f'PASS: {len(documents)} Markdown files; links/anchors, bilingual entry points, '
          'skill inventories/assets, English prose, bindings, Starter rosters, changelog versions and Python syntax.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
