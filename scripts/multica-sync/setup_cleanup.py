"""Creation receipts and explicitly requested setup cleanup (stdlib only).

The ownership journal is recovery data, not a disposable selection cache.
Legacy template/relationship evidence is presented separately for confirmation.
"""
from contextlib import contextmanager, ExitStack
import hashlib
import json
import os
from pathlib import Path
import re
import uuid
import local_state


KINDS = ('autopilot', 'squad', 'agent', 'skill')
JOURNAL = 'setup-owned.local.json'


def helpers():
    # Lazy to avoid a cycle in the shared HTTP client and setup entry point.
    import setup_wizard
    return setup_wizard


class Journal:
    def __init__(self, root):
        self.root = Path(root)
        self.path = self.root / '.cache' / JOURNAL
        self.legacy = self.root / 'scripts/multica-sync' / JOURNAL
        api = helpers()
        api.safe_target(self.path, self.root)
        source = local_state.read_path(self.path, self.legacy, self.root)
        self.source, self.source_bytes = source, source.read_bytes() if source.exists() else None
        self.original = self.path.read_bytes() if self.path.exists() else None
        self.data = api.read_object(source) if source.exists() else dict(version=1, resources=[])
        if (set(self.data) != {'version', 'resources'} or type(self.data['version']) is not int
                or self.data['version'] != 1 or not isinstance(self.data['resources'], list)):
            raise api.SetupError('Invalid ownership journal; existing data was preserved.')
        seen, receipts = set(), set()
        for entry in self.data['resources']:
            if (not isinstance(entry, dict)
                    or set(entry) - {'receipt', 'api_url', 'workspace_id', 'kind', 'id', 'name', 'status', 'legacy_fingerprint', 'execution_workspace_id'}
                    or not {'receipt', 'api_url', 'workspace_id', 'kind', 'id', 'name', 'status'} <= set(entry)
                    or entry['kind'] not in KINDS or entry['status'] not in ('pending', 'created', 'deleted')
                    or not api.printable(entry['name']) or not api.printable(entry['api_url'])
                    or ('legacy_fingerprint' in entry and (not isinstance(entry['legacy_fingerprint'], str)
                        or not re.fullmatch(r'[0-9a-f]{64}', entry['legacy_fingerprint'])))):
                raise api.SetupError('Invalid ownership journal; existing data was preserved.')
            api.uid(entry['workspace_id'])
            if 'execution_workspace_id' in entry:
                api.uid(entry['execution_workspace_id'])
            api.uid(entry['receipt'])
            if entry['receipt'] in receipts:
                raise api.SetupError('Invalid ownership journal; existing data was preserved.')
            receipts.add(entry['receipt'])
            if entry['status'] != 'pending' or entry['id'] is not None:
                api.uid(entry['id'])
            key = (entry['api_url'], entry['workspace_id'], entry['kind'], entry['id'] or entry['receipt'])
            if key in seen:
                raise api.SetupError('Invalid ownership journal; existing data was preserved.')
            seen.add(key)

    def save(self):
        if (self.source.read_bytes() if self.source.exists() else None) != self.source_bytes:
            raise helpers().SetupError('Local settings changed concurrently; retry without resetting existing data.')
        local_state.migrate_file(self.path, self.legacy, self.root)
        if self.original is None and self.path.exists():
            self.original = self.source_bytes
        helpers().save_object(self.path, self.data, self.root, self.original)
        self.original = self.path.read_bytes()
        self.source, self.source_bytes = self.path, self.original


@contextmanager
def creation(kind, workspace, url, name, root=None):
    """Journal before a create and persist its returned ID before later steps.

Failed/ambiguous creates retain pending receipts, preventing unsafe cleanup.
Standalone sync calls do not enroll resources into setup ownership.
"""
    if os.environ.get('MULTICA_SETUP_TRACK_CREATES') != '1':
        yield lambda record: None
        return
    api = helpers()
    root = Path(root) if root is not None else Path(__file__).resolve().parents[2]
    journal = Journal(root)
    if kind not in KINDS or not api.printable(name) or not api.printable(url):
        raise api.SetupError('Invalid creation receipt; no resource was created.')
    receipt = str(uuid.uuid4())
    entry = dict(receipt=receipt, api_url=url.rstrip('/'),
        workspace_id=api.uid(workspace), kind=kind, id=None, name=name, status='pending')
    execution = os.environ.get('MULTICA_SETUP_EXECUTION_WORKSPACE')
    if execution and execution != workspace:
        entry['execution_workspace_id'] = api.uid(execution)
    journal.data['resources'].append(entry)
    journal.save()

    def finish(record):
        identifier = api.uid(record.get('id') if isinstance(record, dict) else None)
        name_key = 'title' if kind == 'autopilot' else 'name'
        if (isinstance(record, dict) and (record.get('workspace_id') not in (None, workspace)
                                         or record.get(name_key) not in (None, name))):
            raise api.SetupError('Creation identity mismatch; pending receipt retained.')
        current = Journal(root)
        entry = next(x for x in current.data['resources'] if x['receipt'] == receipt)
        entry.update(id=identifier, status='created')
        current.save()

    yield finish


def recover_owned_resource(kind, record, workspace):
    """Finish an uncertain create only after the caller verifies managed identity/binding."""
    if os.environ.get('MULTICA_SETUP_TRACK_CREATES') != '1':
        return
    journal = Journal(Path(__file__).resolve().parents[2])
    matches = [x for x in journal.data['resources'] if x['status'] == 'pending' and x['kind'] == kind
               and x['workspace_id'] == workspace and x['api_url'] == os.environ.get('MULTICA_API_URL', '').rstrip('/')
               and x['name'] == record.get('title' if kind == 'autopilot' else 'name')]
    if len(matches) > 1:
        raise helpers().SetupError(f'Ambiguous pending {kind.capitalize()} creation receipts; no recovery was guessed.')
    if matches:
        matches[0].update(id=helpers().uid(record.get('id')), status='created')
        journal.save()


def recover_owned_agent(record, workspace):
    recover_owned_resource('agent', record, workspace)


def rename_owned_agent_receipt(record, workspace, previous_name):
    """Reconcile a verified in-place rename, including a retry after a lost response."""
    root = Path(__file__).resolve().parents[2]
    if not any(p.exists() for p in (root / '.cache' / JOURNAL, root / 'scripts/multica-sync' / JOURNAL)):
        return
    journal = Journal(root)
    changed = False
    for entry in journal.data['resources']:
        if (entry['status'] == 'created' and entry['kind'] == 'agent'
                and entry['id'] == record.get('id') and entry['workspace_id'] == workspace
                and entry['api_url'] == os.environ.get('MULTICA_API_URL', '').rstrip('/')
                and entry['name'] == previous_name and entry['name'] != record.get('name')):
            entry['name'] = record['name']
            changed = True
    if changed:
        journal.save()


def recover_owned_skill(record, workspace):
    recover_owned_resource('skill', record, workspace)


def confirm(wizard):
    api, args, ui = helpers(), wizard.args, wizard.console
    if args.mode != 'run':
        ui.say('只读预览；执行清理需 --mode run。', 'Read-only preview; use --mode run to clean.')
        return False
    if args.yes:
        return True
    if not api.stdin_terminal():
        raise api.SetupError('Cleanup requires confirmation; inspect the preview then use --mode run --yes.')
    answer = ui.prompt('确认清理以上范围？输入 CLEAN 确认，其他输入取消: ',
                       'Clean the scope above? Type CLEAN to confirm; anything else cancels: ')
    if answer != 'CLEAN':
        raise KeyboardInterrupt()
    return True


def cache_plan(wizard):
    api = helpers()
    result = []
    # Reset only setup's active configuration, never native CLI/host settings.
    # Ownership and Issue recovery remain usable for later resource cleanup.
    targets = [
        wizard.settings_path, wizard.cache_path, wizard.preflight_path, wizard.versions_path,
        wizard.cache_dir / 'config.local.env',
        wizard.cache_dir / 'squad-bootstrap.json', wizard.sync / 'squad-bootstrap.json',
        wizard.legacy_cache_path, wizard.legacy_preflight_path, wizard.legacy_settings_path,
        wizard.sync / 'config.local.env', wizard.cache_dir / 'bridge.local.json',
    ]
    for path in targets:
        api.safe_target(path, wizard.root)
        result.append((path, path.read_bytes() if path.exists() else None))
        if path.exists():
            wizard.console.print('  ' + path.relative_to(wizard.root).as_posix())
    legacy_bridge_state = wizard.cache_dir / 'bridge.local.runtime' / 'state.json'
    api.safe_target(legacy_bridge_state, wizard.root)
    result.append((legacy_bridge_state, legacy_bridge_state.read_bytes() if legacy_bridge_state.exists() else None))
    if legacy_bridge_state.exists():
        wizard.console.say('  转存旧桥接映射: ' + legacy_bridge_state.relative_to(wizard.root).as_posix(),
                           '  Archive legacy bridge mappings: ' + legacy_bridge_state.relative_to(wizard.root).as_posix())
    return result


@contextmanager
def reset_guard(wizard):
    """Serialize with any leftover legacy runtime lock, without a CLI or credentials."""
    api = helpers()
    legacy_config = wizard.cache_dir / 'bridge.local.json'
    runtime = legacy_config.with_suffix('.runtime')
    if not legacy_config.exists() and not runtime.exists():
        yield
        return
    locks = [runtime / name for name in ('start.lock', 'process.lock')]
    for path in locks:
        api.safe_target(path, wizard.root)
    try:
        with ExitStack() as stack:
            for path in locks:
                stack.enter_context(local_state.Lock(path))
            yield
    except local_state.LocalStateError:
        raise api.SetupError('Another process holds this local state lock.') from None


def remove_caches(wizard, plan):
    api = helpers()
    with reset_guard(wizard):
        for path, original in plan:
            api.safe_target(path, wizard.root)
            if (path.read_bytes() if path.exists() else None) != original:
                raise api.SetupError('Cache changed concurrently; cleanup stopped.')
        legacy_config = wizard.cache_dir / 'bridge.local.json'
        legacy_state = legacy_config.with_suffix('.runtime') / 'state.json'
        if any(path == legacy_state and original is not None for path, original in plan):
            backup = wizard.cache_dir / ('config.reset-' + uuid.uuid4().hex + '.runtime')
            # Both absolute file targets are verified inside the repository before
            # any move. Never recursively move or delete the runtime directory.
            destination = backup / 'state.json'
            api.safe_target(destination, wizard.root)
            saved_config = backup / 'config.local.json'
            api.safe_target(saved_config, wizard.root)
            backup.mkdir(parents=True)
            config_bytes = next((data for path, data in plan if path == legacy_config), None)
            if config_bytes is not None:
                descriptor = os.open(str(saved_config), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(descriptor, 'wb') as stream:
                    stream.write(config_bytes)
                    stream.flush()
                    os.fsync(stream.fileno())
            api.safe_target(legacy_state, wizard.root)
            api.safe_target(destination, wizard.root)
            original = next(data for path, data in plan if path == legacy_state)
            if legacy_state.read_bytes() != original:
                raise api.SetupError('Cache changed concurrently; cleanup stopped.')
            legacy_state.replace(destination)
            wizard.console.say('旧桥接恢复数据已转存: ' + backup.relative_to(wizard.root).as_posix(),
                               'Legacy bridge recovery data archived: ' + backup.relative_to(wizard.root).as_posix())
        for path, original in plan:
            if path == legacy_state:
                continue
            api.safe_target(path, wizard.root)
            if (path.read_bytes() if path.exists() else None) != original:
                raise api.SetupError('Cache changed concurrently; cleanup stopped.')
            if original is None:
                continue
            path.unlink()
            wizard.console.say('已清理本地配置 / 缓存: ' + path.relative_to(wizard.root).as_posix(),
                               'Local configuration/cache cleared: ' + path.relative_to(wizard.root).as_posix())
        wizard.console.say('本地设置已重置；下次 run 从头配置。终端环境变量和原生 CLI 登录仍由宿主管理。',
                           'Local setup reset; the next run starts configuration afresh. Parent environment variables and native CLI login remain host-managed.')


def fingerprint(wizard, kind, record):
    fields = {'agent': ('instructions', 'runtime_id', 'permission_mode', 'custom_args'),
              'squad': ('instructions', 'leader_id'), 'skill': ('content', 'files'),
              'autopilot': ('title', 'description', 'project_id', 'assignee_type', 'assignee_id',
                            'created_by_type', 'created_by_id', 'status', 'execution_mode',
                            'issue_title_template', 'subscribers', 'collaborators', 'cleanup_triggers')}
    value = {key: record.get(key) for key in fields[kind]}
    if kind == 'squad':
        members = helpers().records(wizard.cli.call(record['workspace_id'],
            ['squad', 'member', 'list', record['id']]))
        value['members'] = sorted((json.dumps({key: x.get(key) for key in ('member_id', 'member_type', 'role')},
                                              sort_keys=True) for x in members))
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def autopilots(wizard, workspace):
    """The CLI returns an envelope; never treat an incomplete listing as empty."""
    api = helpers()
    result = wizard.cli.call(workspace, ['autopilot', 'list'])
    if (not isinstance(result, dict) or result.get('has_more')
            or type(result.get('total')) is not int):
        raise api.SetupError('Incomplete automation discovery; cleanup stopped.')
    values = api.records(result.get('autopilots'))
    if result['total'] != len(values):
        raise api.SetupError('Incomplete automation discovery; cleanup stopped.')
    seen = set()
    for value in values:
        identifier = api.uid(value.get('id'))
        if value.get('workspace_id') != workspace or identifier in seen:
            raise api.SetupError('Cleanup automation identity mismatch.')
        if value.get('assignee_type') not in ('agent', 'squad') or not api.printable(value.get('title')):
            raise api.SetupError('Cleanup automation identity mismatch.')
        api.uid(value.get('assignee_id'))
        seen.add(identifier)
    return values


def related_autopilots(wizard, workspace, url, entries, receipts):
    """Recover bot-created automations only with both creator and target evidence."""
    owned = {kind: {x['id'] for x in entries if x['kind'] == kind} for kind in KINDS}
    known = {x['id'] for x in receipts if x['kind'] == 'autopilot'}
    found = []
    for value in autopilots(wizard, workspace):
        if (value['id'] in known or value.get('created_by_type') != 'agent'
                or value.get('created_by_id') not in owned['agent']
                or value.get('assignee_type') not in ('agent', 'squad')
                or value.get('assignee_id') not in owned[value['assignee_type']]):
            continue
        entry = dict(receipt=str(uuid.uuid4()), api_url=url, workspace_id=workspace,
                     kind='autopilot', id=value['id'], name=value.get('title'), status='created')
        if not helpers().printable(entry['name']):
            raise helpers().SetupError('Cleanup automation identity mismatch.')
        record = live_record(wizard, entry)
        if record is None:
            continue
        # Recheck detail, not the potentially stale list used to find the candidate.
        if (record.get('created_by_type') != 'agent'
                or record.get('created_by_id') not in owned['agent']
                or record.get('assignee_type') not in ('agent', 'squad')
                or record.get('assignee_id') not in owned[record['assignee_type']]):
            raise helpers().SetupError('Cleanup automation identity changed; cleanup stopped.')
        entry['legacy_fingerprint'] = fingerprint(wizard, 'autopilot', record)
        found.append(entry)
    return found


def live_record(wizard, entry):
    api = helpers()
    try:
        command = [entry['kind'], 'get', entry['id']]
        if entry['kind'] == 'skill' and 'legacy_fingerprint' in entry:
            command.append('--with-content')
        value = wizard.cli.call(entry['workspace_id'], command)
        if entry['kind'] == 'autopilot':
            envelope = value
            value = envelope.get('autopilot') if isinstance(envelope, dict) else None
            if isinstance(value, dict):
                triggers = api.records(envelope.get('triggers'))
                trigger_keys = ('id', 'kind', 'enabled', 'cron_expression', 'timezone', 'event_filters', 'label', 'provider')
                value = dict(value, collaborators=envelope.get('collaborators'),
                             cleanup_triggers=sorted(
                                 (json.dumps({key: trigger.get(key) for key in trigger_keys}, sort_keys=True)
                                  for trigger in triggers)))
    except api.ChildError as error:
        if error.category == 'not-found':
            return None
        raise
    if (not isinstance(value, dict) or value.get('id') != entry['id']
            or value.get('workspace_id') != entry['workspace_id']
            or value.get('title' if entry['kind'] == 'autopilot' else 'name') != entry['name']):
        raise api.SetupError('Cleanup resource identity changed; no further deletion was attempted.')
    if value.get('archived_at'):
        return None
    if 'legacy_fingerprint' in entry and fingerprint(wizard, entry['kind'], value) != entry['legacy_fingerprint']:
        raise api.SetupError('Legacy cleanup evidence changed; inspect a fresh preview before retrying.')
    return value


def legacy_resources(wizard, workspace, url, receipts, name_prefix=None):
    """Recover older installs without fabricating historical creation certainty.

Names only narrow the search. Instructions, bindings and member relationships
must corroborate the candidate; confirmation authorizes these displayed IDs.
Only unprefixed legacy names or the current user's prefix are considered,
never another team member's prefixed bots or Squads.
"""
    api = helpers()
    from starter_names import STARTER_NAMES, STARTER_STEMS, agent_name, squad_name
    config_path = wizard.sync / 'squad-bootstrap.example.json'
    if not config_path.is_file():
        return []
    config = api.read_object(config_path)
    prefixes = [None] + ([name_prefix] if name_prefix else [])
    specs = {}
    for spec in config['agents']:
        for prefix in prefixes:
            specs[agent_name(spec, prefix)] = spec
    intake_names = {agent_name({'stem': 'intake', 'name': 'Intake'}, prefix) for prefix in prefixes}
    known = {(x['kind'], x['id']) for x in receipts}
    found, agents, bindings = [], {}, {}

    def listing(kind):
        values = api.records(wizard.cli.call(workspace, [kind, 'list']))
        result, seen = [], set()
        for value in values:
            if value.get('workspace_id') != workspace:
                raise api.SetupError('Cleanup discovery workspace mismatch.')
            identifier = api.uid(value.get('id'))
            if identifier in seen:
                raise api.SetupError('Ambiguous legacy resource identity; cleanup stopped.')
            seen.add(identifier)
            if not value.get('archived_at'):
                result.append(value)
        return result

    def details(kind, value):
        entry = dict(kind=kind, id=value['id'], name=value['name'], workspace_id=workspace)
        # Fetch content explicitly; skill list/get defaults can omit it.
        if kind == 'skill':
            record = wizard.cli.call(workspace, ['skill', 'get', value['id'], '--with-content'])
            if (not isinstance(record, dict) or any(record.get(key) != entry[key]
                    for key in ('id', 'name', 'workspace_id'))):
                raise api.SetupError('Cleanup resource identity changed; no further deletion was attempted.')
            return record
        return live_record(wizard, entry)

    def add(kind, value):
        if (kind, value['id']) not in known:
            found.append(dict(receipt=str(uuid.uuid4()), api_url=url, workspace_id=workspace,
                kind=kind, id=value['id'], name=value['name'], status='created',
                legacy_fingerprint=fingerprint(wizard, kind, value)))
            known.add((kind, value['id']))

    def template_body(path):
        if not path.is_file():
            return ''
        text = path.read_text(encoding='utf-8-sig')
        match = re.search(r'```text\s*\n(.*?)```', text, re.DOTALL)
        return match.group(1).strip() if match else ''

    for value in listing('agent'):
        spec = specs.get(value.get('name'))
        is_intake = value.get('name') in intake_names
        if not spec and not is_intake:
            continue
        record = details('agent', value)
        if record is None:
            continue
        text = record.get('instructions') or ''
        if is_intake and not spec:
            if 'MULTICA_PERSONAL_INTAKE' in text and ('【我是谁】' in text or '【WHO I AM】' in text):
                agents[record['id']], bindings[record['id']] = record, []
                add('agent', record)
            continue
        current = [template_body(wizard.root / 'templates' / language / 'agents' / (spec['stem'] + '.md'))
                   for language in ('zh_CN', 'en_US')]
        assigned = api.records(wizard.cli.call(workspace, ['agent', 'skills', 'list', record['id']]))
        expected = set(spec.get('skills', []))
        mentioned = set(re.findall(r'multica-[a-z0-9-]+', text)) & expected
        bound = {x.get('name') for x in assigned} & expected
        # Historical prompt revisions need not equal today's file bytes. A role
        # identity section plus its declared AND actually bound skills corroborates it.
        matches = text.strip() in [x for x in current if x]
        matches = matches or (bool(mentioned & bound) and ('【我是谁】' in text or '【WHO I AM】' in text))
        if matches:
            agents[record['id']], bindings[record['id']] = record, assigned
            add('agent', record)

    names = {}
    base = config.get('squad', {}).get('name')
    for starter, default in STARTER_NAMES.items():
        for prefix in prefixes:
            for name in (squad_name(base, starter, prefix=prefix), squad_name(default, starter, prefix=prefix),
                         default + ' [' + starter + ']', (base or default) + ' [' + starter + ']'):
                names.setdefault(name, set()).add(starter)
    for value in listing('squad'):
        starters = names.get(value.get('name'), set())
        if not starters or ('squad', value['id']) in known:
            continue
        record = details('squad', value)
        if record is None or record.get('leader_id') not in agents:
            continue
        members = api.records(wizard.cli.call(workspace, ['squad', 'member', 'list', record['id']]))
        stems = {stem for starter in starters for stem in STARTER_STEMS[starter]}
        allowed = {agent_name(spec, prefix) for spec in config['agents']
                   if spec['stem'] in stems for prefix in prefixes}
        members_match = all(x.get('member_type') in (None, 'agent') and x.get('member_id') in agents
                            and agents[x['member_id']]['name'] in allowed for x in members)
        text = record.get('instructions') or ''
        current = [template_body(wizard.root / 'templates' / language / 'squad' / starter / 'squad.md')
                   for starter in starters for language in ('zh_CN', 'en_US')]
        matches = text.strip() in [x for x in current if x]
        matches = matches or all(marker in text for marker in ('multica-verification', 'G0', 'G4'))
        if members_match and matches:
            add('squad', record)

    wanted = {name for spec in config['agents'] for name in spec.get('skills', [])}
    attached = {x.get('name') for values in bindings.values() for x in values}
    headings = {}
    for language in ('zh_CN', 'en_US'):
        for path in (wizard.root / 'templates' / language / 'skills').glob('**/SKILL.md'):
            content = path.read_text(encoding='utf-8-sig')
            name = re.search(r'^name:\s*[\'\"]?([a-z0-9-]+)', content, re.MULTILINE)
            heading = re.search(r'^# .+', content, re.MULTILINE)
            if name and heading:
                headings.setdefault(name.group(1), set()).add(heading.group(0).strip())
    for value in listing('skill'):
        name = value.get('name')
        if name not in wanted or ('skill', value['id']) in known:
            continue
        record = details('skill', value)
        content = record.get('content') or ''
        declared = re.search(r'^name:\s*[\'\"]?([a-z0-9-]+)', content, re.MULTILINE)
        heading = re.search(r'^# .+', content, re.MULTILINE)
        matches = (declared and declared.group(1) == name and heading
                   and (name in attached or heading.group(0).strip() in headings.get(name, set())))
        if matches:
            add('skill', record)
    return found


def check_references(wizard, workspace, entries):
    """Preserve owned resources that have since been shared with other objects."""
    api = helpers()
    owned = {kind: {x['id'] for x in entries if x['kind'] == kind} for kind in KINDS}
    for automation in autopilots(wizard, workspace):
        if automation['id'] in owned['autopilot']:
            entry = next(x for x in entries if x['kind'] == 'autopilot' and x['id'] == automation['id'])
            record = live_record(wizard, entry)
            if record is None:
                continue
            if (record.get('assignee_type') not in ('agent', 'squad')
                    or record.get('assignee_id') not in owned[record['assignee_type']]
                    or record.get('collaborators') or record.get('subscribers')):
                raise api.SetupError('Owned automation has unrelated targets or shared access; cleanup stopped: '
                                     + automation['id'])
        elif (automation.get('assignee_type') in ('agent', 'squad')
              and automation.get('assignee_id') in owned[automation['assignee_type']]
              or automation.get('created_by_type') == 'agent'
              and automation.get('created_by_id') in owned['agent']):
            raise api.SetupError('Unowned automation references cleanup resources; preserve or reassign it first: '
                                 + automation['id'])
    for squad in api.records(wizard.cli.call(workspace, ['squad', 'list'])):
        if squad.get('workspace_id') != workspace:
            raise api.SetupError('Cleanup discovery workspace mismatch.')
        if squad.get('archived_at') or squad.get('id') in owned['squad']:
            continue
        members = api.records(wizard.cli.call(workspace, ['squad', 'member', 'list', api.uid(squad.get('id'))]))
        if (squad.get('leader_id') in owned['agent']
                or any(x.get('member_type') in (None, 'agent') and x.get('member_id') in owned['agent'] for x in members)):
            raise api.SetupError('Owned resources are used by unrelated resources; cleanup stopped.')
    for agent in api.records(wizard.cli.call(workspace, ['agent', 'list'])):
        if agent.get('workspace_id') != workspace:
            raise api.SetupError('Cleanup discovery workspace mismatch.')
        if agent.get('archived_at') or agent.get('id') in owned['agent']:
            continue
        skills = api.records(wizard.cli.call(workspace, ['agent', 'skills', 'list', api.uid(agent.get('id'))]))
        if any(x.get('id') in owned['skill'] for x in skills):
            raise api.SetupError('Owned resources are used by unrelated resources; cleanup stopped.')


def run(wizard):
    api, args, ui = helpers(), wizard.args, wizard.console
    plan = []
    if args.cleancache:
        ui.section('本地配置与缓存重置范围', 'Local configuration and cache reset scope')
        plan = cache_plan(wizard)
    journal, entries, workspace, recovered = None, [], None, []
    automation_fingerprints = {}

    def checked_record(entry):
        record = live_record(wizard, entry)
        expected = automation_fingerprints.get((entry['workspace_id'], entry['id']))
        if (record is not None and entry['kind'] == 'autopilot' and expected is not None
                and fingerprint(wizard, 'autopilot', record) != expected):
            raise api.SetupError('Automation cleanup evidence changed; inspect a fresh preview before retrying.')
        return record
    if args.cleanup:
        cached = wizard.cache()
        journal = Journal(wizard.root)
        _, token, url = wizard.connection()
        if not token or not url:
            raise api.SetupError('Cleanup requires the configured API URL and Token.')
        wizard.cli = api.CLI(api.native_cli(args.cli_path or cached.get('cli_path')), wizard.env)
        wizard.cli.check_version()
        workspaces = api.records(wizard.cli.call(None, ['workspace', 'list']))
        selector = args.workspace or cached.get('workspace_id')
        if not selector:
            candidates = {x.get('execution_workspace_id', x['workspace_id'])
                          for x in journal.data['resources'] if x['api_url'] == url}
            if len(candidates) != 1:
                raise api.SetupError('Cleanup needs a configured workspace or an explicit --workspace selector.')
            selector = candidates.pop()
        workspace = api.uid(api.select(workspaces, selector, 'Workspace')['id'])
        record = wizard.cli.call(workspace, ['workspace', 'get', workspace])
        if not isinstance(record, dict) or record.get('id') != workspace:
            raise api.SetupError('Cleanup discovery workspace mismatch.')
        ui.section('资源清理范围', 'Resource cleanup scope')
        ui.item('API', url)
        ui.item('workspace_id', workspace)
        receipts = [x for x in journal.data['resources'] if x['api_url'] == url and
                    (x['workspace_id'] == workspace or x.get('execution_workspace_id') == workspace)]
        if not receipts and any(x['workspace_id'] == workspace and x['api_url'] != url
                                for x in journal.data['resources']):
            raise api.SetupError('Cleanup API differs from existing receipts; verify the configured API origin.')
        if any(x['status'] == 'pending' for x in receipts):
            raise api.SetupError('Uncertain creation receipts remain; verify remote outcomes before cleanup.')
        recovered = legacy_resources(wizard, workspace, url, receipts, name_prefix=cached.get('name_prefix'))
        recovered += related_autopilots(wizard, workspace, url,
            [x for x in receipts if x['status'] == 'created'] + recovered, receipts)
        entries = sorted([x for x in receipts if x['status'] == 'created'] + recovered,
                         key=lambda x: KINDS.index(x['kind']))
        if recovered:
            ui.say('旧资源候选：已核对模板、绑定或成员关系；历史创建 / 复用无法完全还原。确认表示授权清理以下候选 ID。',
                   'Legacy candidates: corroborated by templates, bindings or memberships; historical creation/reuse cannot be fully reconstructed. Confirmation authorizes these candidate IDs.')
        for entry in entries:
            ui.print('  ' + ('[legacy] ' if 'legacy_fingerprint' in entry else '')
                     + entry['kind'] + ' ' + entry['id'] + ' ' + entry['name'])
            record = live_record(wizard, entry)
            if record is not None and entry['kind'] == 'autopilot':
                automation_fingerprints[(entry['workspace_id'], entry['id'])] = fingerprint(wizard, 'autopilot', record)
        if not entries:
            ui.say('未发现待清理的创建记录或可核验旧资源。', 'No pending receipts or corroborated legacy resources to clean.')
        if entries:
            for target in {x['workspace_id'] for x in entries}:
                check_references(wizard, target, [x for x in entries if x['workspace_id'] == target])
        ui.say('先删除归属已核验的 Autopilot，再归档 Squad / Agent 并删除 Skill。保留任务、凭据和 runtime。',
               'Delete verified owned Autopilots first, archive Squads/Agents, then delete Skills. Keep Issues, credentials and runtimes.')
    if not confirm(wizard):
        return 0
    if recovered:
        # Recovery is saved only after confirmation, before the first deletion.
        # Retrying a partially completed cleanup keeps the same IDs/fingerprints.
        journal.data['resources'].extend(recovered)
        journal.save()
    for entry in entries:
        checked_record(entry)  # Revalidate all evidence after interactive confirmation.
    for entry in entries:
        # Persist each success. A timeout/failure retains the receipt for read-back
        # on a later run; never guess whether a remote write succeeded.
        for target in {x['workspace_id'] for x in entries}:
            check_references(wizard, target, [x for x in entries if x['workspace_id'] == target])
        if checked_record(entry) is not None:
            action = 'archive' if entry['kind'] == 'agent' else 'delete'
            command = [entry['kind'], action, entry['id']]
            if entry['kind'] == 'skill':
                command.append('--yes')
            wizard.cli.call(entry['workspace_id'], command, raw=True)
            if live_record(wizard, entry) is not None:
                raise api.SetupError('Cleanup read-back still shows an active resource; cleanup stopped.')
        entry['status'] = 'deleted'
        journal.save()
        ui.say('已清理: ' + entry['kind'] + ' ' + entry['id'], 'Cleaned: ' + entry['kind'] + ' ' + entry['id'])
    # Combined cleanup never erases the selection needed to retry a partial failure.
    if args.cleancache:
        remove_caches(wizard, plan)
    if args.cleanup:
        ui.say('资源清理完成；保留创建清单供核查。',
               'Resource cleanup complete; creation receipts retained.')
    return 0
