"""Provision only the mirror-intake branch of multica-create-issue using native CLI."""
from pathlib import Path

NAME = 'multica-create-issue'
MARKER = 'MULTICA_CREATE_ISSUE_MIRROR_V1'


def payload(language, api):
    root = Path(__file__).resolve().parents[2]
    suffix = {'zh_CN': 'zh_CN', 'en_US': 'en'}[language]
    try:
        content = (root / '.agents/skills' / NAME / 'references' /
                   ('mirror-intake.' + suffix + '.md')).read_text(encoding='utf-8-sig')
        content = (
            content
            .replace('intake-inference.' + suffix + '.md', 'references/intake-inference.md')
            .replace('../../../../templates/' + language + '/skills/leader/multica-verification/references/external-implementation.md',
                     'references/external-implementation.md')
        )
        files = {}
        files['references/intake-inference.md'] = (
            root / '.agents/skills' / NAME / 'references' / ('intake-inference.' + suffix + '.md')
        ).read_text(encoding='utf-8-sig')
        files['references/external-implementation.md'] = (
            root / 'templates' / language / 'skills/leader/multica-verification/references/external-implementation.md'
        ).read_text(encoding='utf-8-sig')
        for starter in ('software-development', 'software-development-reviewed', 'bug-fix'):
            source = (root / 'templates' / language / 'squad' / starter / 'issue.md').read_text(encoding='utf-8-sig')
            template = source.split('```markdown\n', 1)[1].split('\n```', 1)[0]
            files['templates/' + starter + '.issue.md'] = template
    except (OSError, UnicodeError, IndexError):
        raise api.BridgeError('Cannot load the mirror Issue-intake skill and templates.') from None
    if MARKER not in content or ('name: ' + NAME) not in content:
        raise api.BridgeError('Invalid mirror Issue-intake skill source.')
    return content, files


def inspect(cli, workspace, api):
    skills = cli.call(workspace, ['skill', 'list'])
    if not isinstance(skills, list) or any(not isinstance(x, dict) for x in skills):
        raise api.BridgeError('Malformed workspace skill list.')
    matches = [x for x in skills if x.get('name') == NAME]
    if len(matches) > 1:
        raise api.BridgeError('Mirror Issue-intake skill name is ambiguous.')
    if not matches:
        return None
    identifier = api.uid(matches[0].get('id'))
    current = cli.call(workspace, ['skill', 'get', identifier, '--with-content'])
    validate(current, workspace, identifier, api)
    return current


def validate(current, workspace, identifier, api):
    if (not isinstance(current, dict) or current.get('id') != identifier
            or current.get('workspace_id') != workspace or current.get('name') != NAME
            or current.get('archived_at') or not isinstance(current.get('content'), str)
            or MARKER not in current['content']):
        raise api.BridgeError('Same-name Issue-intake skill is not an owned mirror-intake package; no overwrite allowed.')


def contents(current, api):
    files = current.get('files', [])
    if not isinstance(files, list) or any(not isinstance(x, dict) for x in files):
        raise api.BridgeError('Malformed mirror-intake skill file list.')
    result = {}
    for item in files:
        name = item.get('path')
        if name in result or not isinstance(name, str):
            raise api.BridgeError('Ambiguous mirror-intake skill file paths.')
        result[name] = item.get('content')
    return result


def provision(cli, workspace, language, api, dry_run=False):
    content, files = payload(language, api)
    current = inspect(cli, workspace, api)
    if dry_run:
        return current['id'] if current else None
    if not current:
        # Re-discover immediately before writing so a concurrent setup is reusable.
        current = inspect(cli, workspace, api)
    if not current:
        created = cli.call(workspace, ['skill', 'create', '--name', NAME, '--content', content,
                                       '--description', 'Owned v3 mirror Issue intake'])
        if not isinstance(created, dict):
            raise api.BridgeError('Mirror-intake skill creation outcome is uncertain; rediscover before retrying.')
        identifier = api.uid(created.get('id'))
        current = cli.call(workspace, ['skill', 'get', identifier, '--with-content'])
        validate(current, workspace, identifier, api)
    identifier = current['id']
    if current.get('content') != content:
        command = ['skill', 'update', identifier, '--content', content]
        if type(current.get('revision')) is int:
            command += ['--base-revision', str(current['revision'])]
        cli.call(workspace, command)
    for name, body in files.items():
        # Read fresh revision before each conditional file write.
        current = cli.call(workspace, ['skill', 'get', identifier, '--with-content'])
        validate(current, workspace, identifier, api)
        if contents(current, api).get(name) == body:
            continue
        command = ['skill', 'files', 'upsert', identifier, '--path', name, '--content', body]
        if type(current.get('revision')) is int:
            command += ['--base-revision', str(current['revision'])]
        cli.call(workspace, command)
    current = cli.call(workspace, ['skill', 'get', identifier, '--with-content'])
    validate(current, workspace, identifier, api)
    if current.get('content') != content or any(contents(current, api).get(name) != body for name, body in files.items()):
        raise api.BridgeError('Mirror Issue-intake skill read-back differs; no bridge config saved.')
    from setup_cleanup import recover_owned_skill
    recover_owned_skill(current, workspace)
    return identifier


def matches(cli, workspace, language, agent_id, api):
    content, files = payload(language, api)
    current = inspect(cli, workspace, api)
    if not current or current.get('content') != content:
        return False
    if any(contents(current, api).get(name) != body for name, body in files.items()):
        return False
    values = cli.call(workspace, ['agent', 'skills', 'list', agent_id])
    return isinstance(values, list) and any(
        isinstance(x, dict) and x.get('skill_id', x.get('id')) == current['id']
        and x.get('enabled') is not False and x.get('name') == NAME for x in values)


def bind(cli, workspace, agent_id, skill_id, api):
    def read():
        values = cli.call(workspace, ['agent', 'skills', 'list', agent_id])
        if not isinstance(values, list) or any(not isinstance(x, dict) for x in values):
            raise api.BridgeError('Malformed mirror-intake skill bindings.')
        return values

    def enabled(values):
        return any(item.get('skill_id', item.get('id')) == skill_id and item.get('enabled') is not False
                   and item.get('name') == NAME and item.get('workspace_id', workspace) == workspace
                   for item in values)

    if not enabled(read()):
        cli.call(workspace, ['agent', 'skills', 'add', agent_id, '--skill-ids', skill_id])
    if not enabled(read()):
        raise api.BridgeError('Mirror Issue-intake binding read-back failed; no bridge config saved.')
