"""Product Project/resource provisioning with read-only plans and durable recovery."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit
import setup_versions


def api():
    import setup_wizard
    return setup_wizard


def project(cli, workspace, identifier):
    s = api()
    value = cli.call(workspace, ['project', 'get', s.uid(identifier)])
    if (not isinstance(value, dict) or value.get('id') != identifier
            or value.get('workspace_id') != workspace or value.get('archived_at')
            or not s.printable(value.get('title'))):
        raise s.SetupError('Project identity/workspace changed or Project is archived.')
    return value


def github_url(value):
    """Only canonical, credential-free GitHub URLs are portable repo resources."""
    match = re.fullmatch(r'git@github\.com:([^/\s]+/[^/\s]+)', value or '')
    if match:
        value = 'https://github.com/' + match[1]
    parsed = urlsplit(value or '')
    if parsed.scheme == 'ssh' and parsed.netloc.lower() == 'git@github.com':
        parsed = urlsplit('https://github.com' + parsed.path)
    if (parsed.scheme != 'https' or parsed.netloc.lower() != 'github.com'
            or parsed.query or parsed.fragment or parsed.username or parsed.password):
        return None
    path = parsed.path.rstrip('/')
    if path.endswith('.git'):
        path = path[:-4]
    if not re.fullmatch(r'/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', path):
        return None
    return 'https://github.com' + path


def git(repo, args):
    try:
        result = subprocess.run(['git', '-C', str(repo)] + args, capture_output=True,
                                timeout=15, env=os.environ.copy(),
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        return result.stdout.decode('utf-8', errors='replace').strip() if result.returncode == 0 else ''
    except (OSError, subprocess.TimeoutExpired):
        return ''


def desired_resources(wizard, repos, runtime, workspace, repo_urls=None):
    result = []
    resolved_urls = []
    if repo_urls is not None and len(repo_urls) != len(repos):
        raise api().SetupError('Supply one --repo-url per --repo, in the same order.')
    local = None
    import runtime_preflight
    desktop = runtime_preflight.desktop_same_device(runtime)
    if desktop and runtime.get('daemon_id'):
        local = api().uid(runtime.get('daemon_id'))
    else:
        try:
            daemon = wizard.cli.call(None, ['daemon', 'status'])
            workspaces = daemon.get('workspaces', []) if isinstance(daemon, dict) else []
            server_origin = runtime_preflight.origin(daemon.get('server_url')) if isinstance(daemon, dict) else None
            exact = (isinstance(daemon, dict) and daemon.get('status') == 'running'
                     and runtime.get('daemon_id') and daemon.get('daemon_id') == runtime['daemon_id']
                     and server_origin is not None
                     and server_origin == runtime_preflight.origin(wizard.env['MULTICA_API_URL'])
                     and isinstance(workspaces, list)
                     and any(isinstance(x, dict) and x.get('id') == workspace
                             and isinstance(x.get('runtimes'), list) and runtime['id'] in x['runtimes']
                             for x in workspaces))
            if exact:
                local = api().uid(runtime['daemon_id'])
        except api().ChildError:
            pass
    if local is None:
        raise api().SetupError('Repository directory requires a verified same-device runtime; select the local runtime.')
    for index, repo in enumerate(repos):
        origin = github_url(git(repo, ['remote', 'get-url', 'origin']))
        url = github_url(repo_urls[index]) if repo_urls is not None else origin
        while not url and repo_urls is None and wizard.args.mode == 'run' and not wizard.args.non_interactive and api().stdin_terminal():
            value = wizard.console.prompt('仓库 #%d 的无凭据 GitHub URL（q 取消）: ' % (index + 1),
                                           'Credential-free GitHub URL for repo #%d (q to cancel): ' % (index + 1)).strip()
            if value.lower() == 'q':
                raise KeyboardInterrupt()
            url = github_url(value)
        if not url:
            raise api().SetupError('Repository URL missing or unsupported; pass one credential-free GitHub --repo-url per --repo.')
        if origin and url.casefold() != origin.casefold():
            raise api().SetupError('Repository URL differs from the local Git origin; reconcile the URL/directory mapping.')
        resolved_urls.append(url)
        mode = 'worktree' if git(repo, ['rev-parse', '--is-inside-work-tree']) == 'true' else 'in_place'
        pair = [dict(resource_type='local_directory', resource_ref=dict(
                    local_path=str(Path(repo).resolve()), daemon_id=local, execution_mode=mode)),
                dict(resource_type='github_repo', resource_ref=dict(url=url))]
        for resource in pair:
            if resource not in result:
                result.append(resource)
    return result, resolved_urls


def resources(cli, workspace, identifier):
    values = api().records(cli.call(workspace, ['project', 'resource', 'list', identifier]))
    for value in values:
        if (value.get('project_id') != identifier or value.get('workspace_id') != workspace
                or not isinstance(value.get('resource_ref'), dict)):
            raise api().SetupError('Project resource identity/workspace mismatch.')
    return values


def matches(value, desired):
    if value.get('resource_type') != desired['resource_type']:
        return False
    ref, wanted = value['resource_ref'], desired['resource_ref']
    if desired['resource_type'] == 'github_repo':
        existing = github_url(ref.get('url'))
        return existing is not None and existing.casefold() == wanted['url'].casefold()
    return (ref.get('daemon_id') == wanted['daemon_id']
            and isinstance(ref.get('local_path'), str)
            and os.path.normcase(os.path.normpath(ref['local_path'])) ==
                os.path.normcase(os.path.normpath(wanted['local_path'])))


def validate_resources(values, desired):
    for item in desired:
        found = [x for x in values if matches(x, item)]
        if len(found) > 1:
            raise api().SetupError('Duplicate matching Project resources; reconcile before setup.')
        if found and item['resource_type'] == 'local_directory':
            # Existing execution semantics are user configuration; never overwrite them.
            mode = found[0]['resource_ref'].get('execution_mode', 'in_place')
            if mode not in ('in_place', 'worktree'):
                raise api().SetupError('Invalid existing local repository execution mode.')


def plan(wizard, workspace, runtime, repos, selector=None, cached_id=None, repo_urls=None):
    s = api()
    wanted, resolved_urls = desired_resources(wizard, repos, runtime, workspace, repo_urls)
    title = Path(repos[0]).name.removesuffix('.git')
    saved_id = cached_id if selector is None else None
    selector = selector or saved_id or title
    candidates = s.records(wizard.cli.call(workspace, ['project', 'list']))
    found = [x for x in candidates if selector in (x.get('id'), x.get('title'))]
    if len(found) > 1:
        raise s.SetupError('Project selector is ambiguous; supply an exact --project UUID.')
    if found:
        current = project(wizard.cli, workspace, s.uid(found[0].get('id')))
        title = current['title']
        values = resources(wizard.cli, workspace, current['id'])
        validate_resources(values, wanted)
        already_synced = all(any(matches(x, item) for x in values) for item in wanted)
    else:
        archived = s.records(wizard.cli.call(workspace, ['project', 'list', '--archived']))
        if any(selector in (x.get('id'), x.get('title')) for x in archived):
            raise s.SetupError('Project identity/workspace changed or Project is archived.')
        if saved_id or re.fullmatch(r'[0-9a-fA-F-]{36}', selector):
            raise s.SetupError('Saved/explicit Project was not found; no replacement was created.')
        if not s.printable(selector) or len(selector) > 200:
            raise s.SetupError('Project title must be printable and at most 200 characters.')
        title, current, already_synced = selector, None, False
    project_id = current['id'] if current else None
    return dict(workspace_id=workspace, title=title, project_id=project_id,
                resources=wanted, repos=list(repos),
                repo_urls=resolved_urls, api_url=wizard.env['MULTICA_API_URL'],
                already_synced=already_synced,
                version=setup_versions.project_version(workspace, project_id, title, wanted))


def provision(wizard, value):
    """Persist intent before each mutation. A lost response never permits blind creation."""
    lock = wizard.cache_dir / 'project-bindings.runtime' / 'process.lock'
    api().safe_target(lock, wizard.root)
    import local_state
    try:
        with local_state.Lock(lock):
            return _provision(wizard, value)
    except local_state.LocalStateError:
        raise api().SetupError('Another Project setup holds the provisioning lock; retry after it finishes.') from None


def _provision(wizard, value):
    s = api()
    path = wizard.cache_dir / 'project-bindings.local.json'
    s.safe_target(path, wizard.root)
    original = path.read_bytes() if path.exists() else None
    journal = s.read_object(path) if original is not None else dict(version=1, bindings={})
    if (set(journal) != {'version', 'bindings'} or journal['version'] != 1
            or not isinstance(journal['bindings'], dict)):
        raise s.SetupError('Invalid Project recovery journal; existing data was preserved.')
    key = hashlib.sha256(json.dumps([value['api_url'], value['workspace_id'], value['repos']], sort_keys=True).encode()).hexdigest()
    state = journal['bindings'].get(key)
    if state is not None and (not isinstance(state, dict) or set(state) - {'repo_urls'} != {'title', 'project_id', 'creating', 'pending_resource'}
                              or state['title'] != value['title'] or type(state['creating']) is not bool):
        raise s.SetupError('Project recovery identity changed; reconcile before setup.')
    if state is None:
        state = dict(title=value['title'], project_id=value['project_id'], creating=False, pending_resource=None)
        journal['bindings'][key] = state
    if 'repo_urls' in state and state['repo_urls'] != value['repo_urls']:
        raise s.SetupError('Repository URLs differ from Project recovery; reconcile before setup.')
    state['repo_urls'] = value['repo_urls']
    if state['project_id'] is not None:
        s.uid(state['project_id'])
    if state['pending_resource'] is not None and state['pending_resource'] not in value['resources']:
        raise s.SetupError('Project resource recovery differs from selected repositories; reconcile before setup.')
    if state['project_id'] and value['project_id'] != state['project_id']:
        raise s.SetupError('Project recovery ID differs; no silent retargeting is allowed.')

    def save():
        nonlocal original
        s.save_object(path, journal, wizard.root, original)
        original = path.read_bytes()

    ws, cli = value['workspace_id'], wizard.cli
    identifier = value['project_id']
    marker = '<!-- multica-project-setup:' + key + ' -->'
    if state['creating'] and identifier and not state['project_id']:
        previous = project(cli, ws, identifier)
        if previous.get('description') != marker:
            raise s.SetupError('Uncertain Project creation has no matching ownership marker; reconcile before retrying.')
    if (identifier and value.get('already_synced')
            and not state['creating'] and state['pending_resource'] is None):
        state.update(project_id=identifier, creating=False)
        save()
        value['project_id'] = identifier
        value['version'] = setup_versions.project_version(ws, identifier, value['title'], value['resources'])
        value['early_exit'] = True
        return identifier
    if not identifier:
        if state['creating']:
            raise s.SetupError('Project creation outcome is uncertain; verify server persistence before retrying.')
        # Catch concurrent creation after planning, without guessing a duplicate.
        found = [x for x in s.records(cli.call(ws, ['project', 'list'])) if x.get('title') == value['title']]
        if len(found) > 1:
            raise s.SetupError('Project title became ambiguous; no creation performed.')
        if found:
            identifier = s.uid(found[0].get('id'))
        else:
            archived = s.records(cli.call(ws, ['project', 'list', '--archived']))
            if any(x.get('title') == value['title'] for x in archived):
                raise s.SetupError('Project identity/workspace changed or Project is archived.')
            state['creating'] = True
            save()
            created = cli.call(ws, ['project', 'create', '--title', value['title'], '--description', marker])
            identifier = s.uid(created.get('id') if isinstance(created, dict) else None)
            state.update(project_id=identifier, creating=False)
            save()
    current = project(cli, ws, identifier)
    if current.get('title') != value['title']:
        raise s.SetupError('Project title changed during setup; no resources attached.')
    state.update(project_id=identifier, creating=False)
    save()
    for desired in value['resources']:
        values = resources(cli, ws, identifier)
        validate_resources(values, value['resources'])
        if any(matches(x, desired) for x in values):
            if state['pending_resource'] == desired:
                state['pending_resource'] = None
                save()
            continue
        if state['pending_resource'] is not None:
            raise s.SetupError('Project resource creation outcome is uncertain; verify server persistence before retrying.')
        state['pending_resource'] = desired
        save()
        project(cli, ws, identifier)
        cli.call(ws, ['project', 'resource', 'add', identifier, '--type', desired['resource_type'],
                      '--ref', json.dumps(desired['resource_ref'], ensure_ascii=False)])
        fresh = resources(cli, ws, identifier)
        validate_resources(fresh, value['resources'])
        if not any(matches(x, desired) for x in fresh):
            raise s.SetupError('Project repository resource read-back failed; setup stopped.')
        state['pending_resource'] = None
        save()
    project(cli, ws, identifier)
    value['project_id'] = identifier
    value['version'] = setup_versions.project_version(ws, identifier, value['title'], value['resources'])
    value['early_exit'] = False
    return identifier
