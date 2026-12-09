"""Single-task bridge: one private mirror Issue, private multica-create-issue intake, explicit delivery gates."""
import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import private_intake

FULL_RECHECK_SECONDS = 300


class ValidationReads:
    """One validation's independent reads; never reused across write boundaries."""

    def __init__(self, cli, requests):
        self.cli = cli
        requests = dict.fromkeys((workspace, tuple(args)) for workspace, args in requests)
        executor = ThreadPoolExecutor(max_workers=4)
        try:
            pending = {executor.submit(cli.call, key[0], list(key[1])): key for key in requests}
            self.values = {}
            for future in as_completed(pending):
                self.values[pending[future]] = future.result()
        finally:
            executor.shutdown(wait=True, cancel_futures=True)

    def call(self, workspace, args):
        key = (workspace, tuple(args))
        if key in self.values:
            return self.values[key]
        # Skill content depends on the independently verified binding's ID.
        return self.cli.call(workspace, args)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def public_body(text):
    return text


def same_public_body(persisted, text):
    # Legacy intents keep their exact body and key, including uncertain writes.
    return persisted == text or persisted == '/note\n' + text


def external_task(task):
    metadata = task.get('metadata') or {}
    try:
        delivery = json.loads(metadata.get('bridge_delivery') or '{}')
    except (ValueError, TypeError):
        delivery = {}
    return ('external_execution' in metadata
            or isinstance(delivery, dict) and delivery.get('mode') == 'external')


def parse_bridge_update(text, api):
    rest = text[len('BRIDGE_UPDATE:'):]
    stripped = rest.strip()
    if stripped.startswith('{'):
        try:
            value = json.loads(stripped)
        except ValueError:
            raise api.BridgeError('Invalid public update.') from None
        if not isinstance(value, dict) or set(value) != {'kind', 'message'} or value['kind'] not in ('progress', 'question', 'blocked'):
            raise api.BridgeError('Unsafe or malformed public update.')
        return value['kind'], value['message']
    if '\n' not in rest:
        raise api.BridgeError('Invalid public update.')
    header, message = rest.split('\n', 1)
    kind = header.strip()
    if kind not in ('progress', 'question', 'blocked'):
        raise api.BridgeError('Unsafe or malformed public update.')
    return kind, message


def validate_config(value, api):
    allowed = {'team_workspace_id', 'private_workspace_id', 'member_id', 'private_intake_agent_id',
               'routes', 'label', 'project_id', 'intake_agent_id', 'intake_runtime_id',
               'poll_seconds', 'timeout_seconds', 'cli_path', 'runtime_id'}
    if not isinstance(value, dict) or set(value) - allowed:
        raise api.BridgeError('Invalid single-task bridge configuration.')
    for key in ('team_workspace_id', 'private_workspace_id', 'member_id', 'private_intake_agent_id', 'runtime_id'):
        value[key] = api.uid(value.get(key))
    if value['team_workspace_id'] == value['private_workspace_id']:
        raise api.BridgeError('Team and execution workspaces must differ.')
    if ('intake_agent_id' in value) != ('intake_runtime_id' in value):
        raise api.BridgeError('Intake Agent/runtime must be configured together.')
    for key in ('intake_agent_id', 'intake_runtime_id', 'project_id'):
        if key in value:
            value[key] = api.uid(value[key])
    routes = value.get('routes')
    if not isinstance(routes, dict) or set(routes) != {'development', 'bug_fix'}:
        raise api.BridgeError('Exactly two fixed routes are required.')
    for route in routes.values():
        if not isinstance(route, dict) or set(route) != {'squad_id', 'leader_id'}:
            raise api.BridgeError('Invalid fixed route.')
        for key in route:
            route[key] = api.uid(route[key])
    if routes['development']['squad_id'] == routes['bug_fix']['squad_id']:
        raise api.BridgeError('Development and fix Squads must differ.')
    if not isinstance(value.get('label'), str) or not value['label'].strip():
        raise api.BridgeError('A nonempty enrollment label is required.')
    for key, default, maximum in (('poll_seconds', 15, 86400), ('timeout_seconds', 60, 600)):
        value.setdefault(key, default)
        if type(value[key]) is not int or not 1 <= value[key] <= maximum:
            raise api.BridgeError('Invalid bridge polling/timeout setting.')
    if 'cli_path' in value and (not isinstance(value['cli_path'], str) or not value['cli_path']):
        raise api.BridgeError('Invalid native CLI path.')
    return value


def identity(config):
    return digest({k: v for k, v in config.items()
                   if k not in ('poll_seconds', 'timeout_seconds', 'cli_path', 'runtime_id', 'intake_runtime_id')})


def marker(config, source_id):
    return '<!-- multica-bridge:%s:%s -->' % (config['team_workspace_id'], source_id)


def accepted(text):
    if not isinstance(text, str):
        return False
    # A transport probe, quoted non-acceptance or a vague acknowledgement cannot be G4.
    if re.search(
            r'不代表\s*(?:G[04]|人类验收)|不是\s*G4|暂不验收|不予验收|尚未验收|未验收|还没验收|未完成|没完成|仍需|还需|还要|前提|条件|但|provided that|pending|PROBE_REPLY|\b(?:but|however|unless|still needs?|not approved|not accepted)\b',
            text, re.I):
        return False
    pattern = r'^(?:验收通过|同意验收|acceptance (?:passed|approved)|accepted for delivery)(?:[，。！!,.\s]|$)'
    return any(re.search(pattern, line, re.I) for line in plain_lines(text))


def plain_lines(text):
    fenced = False
    for line in text.splitlines():
        line = line.strip()
        if line.startswith(('```', '~~~')):
            fenced = not fenced
            continue
        if line and not fenced and not line.startswith(('>', '"', '“', "'", '`')):
            yield line


def scope_approved(text):
    return isinstance(text, str) and any(
        not re.search(r'未批准|不批准|不同意|待确认|待批准|pending|not approved', line, re.I)
        and re.search(r'^(?:G0_APPROVED:\s*\S|(?:确认范围|同意实施|范围.{0,8}(?:批准|通过)|scope (?:approved|confirmed))(?:[，。！!,.\s]|$))', line, re.I)
        for line in plain_lines(text))


def selected_approval(text, question, gate):
    """Resolve one explicit choice against a trusted, preceding Leader question."""
    if not isinstance(text, str) or not isinstance(question, str):
        return False
    if text.strip().startswith(('>', '`', '"', '“', "'")):
        return False
    # Do not turn prose, multiple choices, quotes, or conditional replies into approval.
    reply = re.sub(r'[*_`]', '', text.strip())
    match = re.fullmatch(r'(?:选(?:择)?\s*|(?:option|choose)\s+)?([1-9]\d*)(?:[.、)）:：]\s*|\s+)?([^\n]*)', reply, re.I)
    if not match or not re.search(r'回复|请(?:直接)?(?:选择|任选)|reply|choose|select', question, re.I):
        return False
    number, echo = match.groups()
    options = {}
    current = None
    for line in plain_lines(question):
        item = re.match(r'^([1-9]\d*)[.、)）]\s+(.+)$', line)
        if item:
            current = item[1]
            if current in options:
                return False
            options[current] = item[2]
        elif line.startswith('#'):
            current = None
        elif current:
            options[current] += ' ' + line
    option = options.get(number)
    if option is None or len(options) < 2:
        return False
    def normalize(value):
        return re.sub(r'[\s*_`]', '', value).casefold()

    # A repeated description must be a start-anchored prefix, never a negated/conditional override.
    if echo:
        norm_echo, norm_option = normalize(echo), normalize(option)
        if not norm_option.startswith(norm_echo):
            return False
        if norm_echo != norm_option and re.search(
                r'不|否|暂不|未|没|但|前提|条件|\b(?:no|not|never|but|however|unless|still needs?|pending|provided that)\b',
                echo, re.I):
            return False
    option = re.sub(r'[*_`]', '', option)
    if gate == 'g4':
        return accepted(option)
    if re.search(r'^(?:取消|关闭)|取消本单|关闭本单|暂停|等待|不实施|不修复|不同意|是否|若|如果|cancel|close|pause|wait|do not|provided that|pending', option, re.I):
        return False
    return scope_approved(option) or bool(re.search(r'修复|补充|补齐|实施|implement|fix|add regression', option, re.I))


class SingleBridge:
    def __init__(self, config, runtime, cli, api, state=None):
        self.config, self.runtime, self.cli, self.api = config, runtime, cli, api
        self.state_path = runtime / 'state.json'
        self.state = state if state is not None else api.read_json(self.state_path) if self.state_path.exists() else {
            'identity': identity(config), 'mappings': {}}
        # Older live journals include runtime IDs. Accept only an exact match to
        # that configuration and retain the journal identity/idempotency keys.
        legacy_identity = digest({k: v for k, v in config.items()
                                  if k not in ('poll_seconds', 'timeout_seconds', 'cli_path')})
        if (not isinstance(self.state, dict)
                or set(self.state) not in ({'identity', 'mappings'}, {'identity', 'mappings', 'config_identity'})
                or not isinstance(self.state.get('identity'), str)
                or not re.fullmatch(r'[0-9a-f]{64}', self.state['identity'])
                or (self.state.get('config_identity') != identity(config)
                    if 'config_identity' in self.state
                    else self.state['identity'] not in (identity(config), legacy_identity))
                or not isinstance(self.state['mappings'], dict)):
            raise api.BridgeError('Bridge state/config identity mismatch; configure a fresh bridge.')
        # Pin stable routing while the old configuration can still be proven.
        # Keep identity untouched: remote bindings and event keys depend on it.
        if self.state['identity'] == legacy_identity and legacy_identity != identity(config):
            self.state.setdefault('config_identity', identity(config))
        seen = set()
        for source, e in self.state['mappings'].items():
            api.uid(source)
            if isinstance(e, dict) and 'read_hold' in e and e['read_hold'] not in (
                    {'side': 'source', 'reason': 'not_found_or_inaccessible'},
                    {'side': 'mirror', 'reason': 'not_found_or_inaccessible'}):
                raise api.BridgeError('Invalid unavailable-Issue diagnostic; existing data retained.')
            if (not isinstance(e, dict) or e.get('phase') not in ('created', 'assigned', 'result_pending', 'commented', 'synced')
                    or e.get('route') not in config['routes'] or not isinstance(e.get('scope_digest'), str)):
                raise api.BridgeError('Invalid single-task mapping; existing data retained.')
            if 'intake_assigned' in e and type(e['intake_assigned']) is not bool:
                raise api.BridgeError('Invalid private intake flag; existing data retained.')
            if e.get('mirror_id'):
                identifier = api.uid(e['mirror_id'])
                if identifier in seen:
                    raise api.BridgeError('Duplicate execution mapping.')
                seen.add(identifier)
            elif e['phase'] != 'created' or e.get('create_pending') is not True:
                raise api.BridgeError('Missing execution identity.')
            for field in ('inbound', 'outbound'):
                if not isinstance(e.get(field), dict):
                    raise api.BridgeError('Invalid event journal.')
                for key, event in e[field].items():
                    api.uid(key)
                    if not isinstance(event, dict) or not isinstance(event.get('body'), str) or not event['body'].strip():
                        raise api.BridgeError('Invalid persisted event.')
                    if event.get('returned_id'):
                        api.uid(event['returned_id'])
                        if field == 'inbound':
                            api.comment_order({'id': event['returned_id'], 'created_at': event.get('sent_at')})
            for field in ('receipt', 'final', 'completion_repair'):
                if field in e:
                    event = e[field]
                    if not isinstance(event, dict) or not isinstance(event.get('body'), str) or not event['body'].strip():
                        raise api.BridgeError('Invalid persisted event.')
                    if field == 'final':
                        api.uid(event.get('origin_id'))
                    if event.get('returned_id'):
                        api.uid(event['returned_id'])
                    if event.get('sent_at') is not None:
                        api.comment_order({'id': event.get('returned_id') or source, 'created_at': event['sent_at']})
            if 'echoed_finals' in e:
                if not isinstance(e['echoed_finals'], list):
                    raise api.BridgeError('Invalid persisted event.')
                for item in e['echoed_finals']:
                    api.uid(item)
            if 'rejected_updates' in e and not isinstance(e['rejected_updates'], dict):
                raise api.BridgeError('Invalid event journal.')
            if 'preflight' in e:
                if not isinstance(e['preflight'], dict):
                    raise api.BridgeError('Invalid task preflight journal.')
                body = {k: v for k, v in e['preflight'].items() if k != 'evidence_id'}
                if e['preflight'].get('evidence_id') != digest(body) or e['preflight'].get('source_id') != source:
                    raise api.BridgeError('Invalid task preflight journal.')
            if 'context_document' in e:
                document = e['context_document']
                if not isinstance(document, dict) or (not document.get('id') and document != {'pending': True}):
                    raise api.BridgeError('Invalid context document journal; existing data retained.')
                if document.get('id'):
                    api.uid(document['id'])
        self.names = []
        self.pool = {}
        self._change_probe = {}
        self._unavailable_retry = {}
        self.task_warnings = {'count': 0}

    def invalidate_change_probe(self):
        self._change_probe.clear()
        self._unavailable_retry.clear()

    def hold_unavailable(self, source, entry, error, dry_run):
        c = self.config
        side = ('source' if error.workspace == c['team_workspace_id'] and error.issue_id == source else
                'mirror' if error.workspace == c['private_workspace_id'] and entry
                and error.issue_id == entry.get('mirror_id') else None)
        if side is None or not entry:
            raise error
        # Keep phase, identities, evidence and exact retry intents unchanged.
        # Store only controlled diagnostics, never raw CLI output.
        hold = {'side': side, 'reason': 'not_found_or_inaccessible'}
        if not dry_run and entry.get('read_hold') != hold:
            entry['read_hold'] = hold
            self.save()
        if not dry_run:
            self._unavailable_retry[source] = time.monotonic() + FULL_RECHECK_SECONDS

    def save(self):
        self.api.atomic_json(self.state_path, self.state)

    def get(self, workspace, identifier, cli=None):
        row = self.api.issue_record((cli or self.cli).call(workspace, ['issue', 'get', identifier]), workspace, identifier)
        if row.get('metadata') is not None and not isinstance(row['metadata'], dict):
            raise self.api.BridgeError('Invalid Issue metadata object.')
        return row

    def comments(self, workspace, identifier, cli=None):
        rows = (cli or self.cli).call(workspace, ['issue', 'comment', 'list', identifier, '--full'])
        if not isinstance(rows, list) or any(not isinstance(x, dict) for x in rows):
            raise self.api.BridgeError('Invalid comment list.')
        if len({x.get('id') for x in rows}) != len(rows) or any(x.get('issue_id') != identifier for x in rows):
            raise self.api.BridgeError('Duplicate or foreign comments returned; writes held.')
        return [x for x in rows if not x.get('deleted_at')]

    def order(self, row):
        return self.api.comment_order(row)

    def key(self, source, e, direction, event):
        return digest([self.state['identity'], source, e['mirror_id'], direction, event])

    def scope(self, source):
        return digest({'description': self.api.description_text(source.get('description')), 'type': source.get('type'),
                       'route_hint': (source.get('metadata') or {}).get('bridge_route_hint')})

    def preflight(self):
        self.cli.check_version(self.config['team_workspace_id'])
        self.validate()

    def validate(self, allowed_runtimes=(), allowed_intake_runtimes=()):
        c = self.config
        private = c['private_workspace_id']
        requests = [(workspace, ['workspace', 'get', workspace])
                    for workspace in (c['team_workspace_id'], private)]
        requests += [
            (c['team_workspace_id'], ['workspace', 'member', 'list', c['team_workspace_id']]),
            (c['team_workspace_id'], ['user', 'profile', 'get']),
            (private, ['agent', 'get', c['private_intake_agent_id']]),
            (private, ['agent', 'skills', 'list', c['private_intake_agent_id']]),
        ]
        for pinned in c['routes'].values():
            requests += [(private, ['squad', 'get', pinned['squad_id']]),
                         (private, ['agent', 'get', pinned['leader_id']]),
                         (private, ['squad', 'member', 'list', pinned['squad_id']])]
        if c.get('project_id'):
            requests.append((private, ['project', 'get', c['project_id']]))
        if c.get('intake_agent_id'):
            requests.append((c['team_workspace_id'], ['agent', 'get', c['intake_agent_id']]))
        cli = ValidationReads(self.cli, requests)
        for workspace in (c['team_workspace_id'], private):
            record = cli.call(workspace, ['workspace', 'get', workspace])
            if not isinstance(record, dict) or record.get('id') != workspace:
                raise self.api.BridgeError('Workspace identity changed.')
            if workspace == private:
                self.names = [record.get('name'), record.get('slug')]
        self.api.select_record(cli.call(c['team_workspace_id'], ['workspace', 'member', 'list', c['team_workspace_id']]),
                               c['member_id'], 'user_id')
        profile = cli.call(c['team_workspace_id'], ['user', 'profile', 'get'])
        if not isinstance(profile, dict) or profile.get('id') != c['member_id']:
            raise self.api.BridgeError('Authenticated member differs from the fixed bridge owner.')
        private_actor = private_intake.validate(cli, c, self.api, allowed_runtimes=allowed_runtimes)
        self.names.append(private_actor.get('name'))
        valid_runtimes = {c['runtime_id']} | set(allowed_runtimes or ())
        for route, pinned in c['routes'].items():
            squad = self.api.squad_record(cli.call(private, ['squad', 'get', pinned['squad_id']]), private, pinned['squad_id'])
            if squad['leader_id'] != pinned['leader_id']:
                raise self.api.BridgeError('Fixed Squad Leader changed.')
            actor = cli.call(private, ['agent', 'get', pinned['leader_id']])
            if not isinstance(actor, dict) or actor.get('id') != pinned['leader_id'] or actor.get('workspace_id') != private or actor.get('archived_at'):
                raise self.api.BridgeError('Invalid fixed Leader.')
            if route == 'development' and actor.get('runtime_id') not in valid_runtimes:
                raise self.api.BridgeError('Fixed development runtime changed; writes held.')
            self.names.extend([squad.get('name'), actor.get('name')])
            members = cli.call(private, ['squad', 'member', 'list', pinned['squad_id']])
            if not isinstance(members, list) or any(not isinstance(x, dict) for x in members):
                raise self.api.BridgeError('Malformed Squad member list.')
            self.pool[route] = {x.get('member_id', x.get('agent_id')) for x in members if x.get('member_type') in (None, 'agent')}
        if c.get('project_id'):
            project = cli.call(private, ['project', 'get', c['project_id']])
            if not isinstance(project, dict) or project.get('id') != c['project_id'] or project.get('workspace_id') != private or project.get('archived_at'):
                raise self.api.BridgeError('Fixed Project changed.')
        if c.get('intake_agent_id'):
            import intake_agent
            intake_record = cli.call(c['team_workspace_id'], ['agent', 'get', c['intake_agent_id']])
            intake_agent.validate(intake_record, c, self.api, allowed_runtimes=allowed_intake_runtimes)
            allowed_instructions = (
                {intake_agent.instructions(lang, c, self.api) for lang in ('zh_CN', 'en_US')}
                | {intake_agent.legacy_instructions(lang, c, self.api) for lang in ('zh_CN', 'en_US')}
            )
            if intake_record['instructions'] not in allowed_instructions:
                raise self.api.BridgeError('Shared intake Agent instructions/binding changed; writes held.')

    def check_task(self, source, e, task, unassigned=False):
        if (not self.api.description_text(task.get('description')).startswith(marker(self.config, source) + '\n')
                or task.get('parent_issue_id') or task.get('project_id') != self.config.get('project_id')):
            raise self.api.BridgeError('Execution marker, Project or parent changed; writes held.')
        indexed = (task.get('metadata') or {}).get('bridge_source_id')
        if indexed != source and not (unassigned and indexed is None):
            raise self.api.BridgeError('Execution source index changed; writes held.')
        if unassigned and not task.get('assignee_id'):
            pass
        elif e['phase'] == 'created' and e.get('intake_assigned'):
            allowed_squads = {route['squad_id'] for route in self.config['routes'].values()}
            if not ((task.get('assignee_type') == 'agent' and task.get('assignee_id') == self.config['private_intake_agent_id'])
                    or (task.get('assignee_type') == 'squad' and task.get('assignee_id') in allowed_squads)):
                raise self.api.BridgeError('Private intake ownership changed; writes held.')
        elif task.get('assignee_type') != 'squad' or task.get('assignee_id') != self.config['routes'][e['route']]['squad_id']:
            raise self.api.BridgeError('Execution ownership changed; writes held.')
        import task_preflight
        if task_preflight.extract(task_preflight.context(task, self.cli)) != e['preflight']:
            raise self.api.BridgeError('Execution preflight changed; writes held.')

    def internalize_context(self, source, e, task):
        """Move managed details out of the description without losing evidence."""
        import task_preflight as tp
        description = task.get('description') or ''
        rest = description.partition('\n')[2]
        legacy = (rest.startswith('MULTICA_BRIDGE_SINGLE\n') or rest.startswith(tp.CONTEXT_START))
        # Already migrated: no recurring description writes or Agent wakeups.
        if not legacy:
            return task
        try:
            internal = (tp.context({'description': description}) if rest.startswith(tp.CONTEXT_START)
                        else tp.separate(description)[0])
            visible = tp.without_context(description)
        except ValueError:
            raise self.api.BridgeError('Cannot separate managed Issue context; writes held.') from None
        private = self.config['private_workspace_id']
        fresh = self.get(private, task['id'])
        self.check_task(source, e, fresh, unassigned=e['phase'] == 'created' and not e.get('intake_assigned'))
        if fresh.get('description') != description:
            raise self.api.BridgeError('Execution context read-back changed; description retained.')
        stored = (fresh.get('metadata') or {}).get(tp.CONTEXT_KEY)
        if stored is not None and tp.context(fresh, self.cli) != internal:
            raise self.api.BridgeError('Execution context metadata conflict; description retained.')
        if stored is None:
            document_state = e.get('context_document')
            if document_state is None:
                e['context_document'] = {'pending': True}
                self.save()
                document = self.cli.call(private, ['doc', 'create', '--title',
                    'Bridge execution context ' + task['id'], '--content-stdin'], tp.document_content(internal))
                if not isinstance(document, dict):
                    raise self.api.BridgeError('Execution context document creation failed; description retained.')
                e['context_document'] = {'id': self.api.uid(document.get('id'))}
                self.save()
            elif not document_state.get('id'):
                raise self.api.BridgeError('Context document creation outcome uncertain; explicit recovery required.')
            document = self.cli.call(private, ['doc', 'get', e['context_document']['id']])
            try:
                doc_content = tp.document_context(document) if isinstance(document, dict) else None
            except (ValueError, KeyError, TypeError):
                doc_content = None
            if (not isinstance(document, dict) or document.get('id') != e['context_document']['id']
                    or doc_content != internal or document.get('workspace_id') != private):
                raise self.api.BridgeError('Execution context document read-back failed; description retained.')
            stored = tp.document_reference(document)
            self.cli.call(private, ['issue', 'metadata', 'set', task['id'], '--key', tp.CONTEXT_KEY,
                                    '--value', stored, '--type', 'string'])
        fresh = self.get(private, task['id'])
        self.check_task(source, e, fresh, unassigned=e['phase'] == 'created' and not e.get('intake_assigned'))
        if ((fresh.get('metadata') or {}).get(tp.CONTEXT_KEY) != stored
                or fresh.get('description') != description):
            raise self.api.BridgeError('Execution context metadata read-back failed; description retained.')
        args = ['issue', 'update', task['id'], '--description-stdin', '--no-start']
        if type(fresh.get('description_revision')) is int:
            args += ['--description-base-revision', str(fresh['description_revision'])]
        self.cli.call(private, args, visible)
        fresh = self.get(private, task['id'])
        self.check_task(source, e, fresh, unassigned=e['phase'] == 'created' and not e.get('intake_assigned'))
        if fresh.get('description') != visible:
            raise self.api.BridgeError('Execution description read-back failed; dispatch held.')
        return fresh

    def safe(self, text, task):
        c = self.config
        forbidden = [c['private_workspace_id'], c['private_intake_agent_id'], c.get('project_id'),
                     task['id'], task.get('identifier')] + self.names
        for route in c['routes'].values():
            forbidden.extend(route.values())
        if not isinstance(text, str):
            return False
        private_prefix = (task.get('identifier') or '').rsplit('-', 1)[0]
        if re.search(r'\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b', text, re.I):
            return False
        if private_prefix and re.search(r'\b' + re.escape(private_prefix) + r'-\d+\b', text, re.I):
            return False

        def contains(token):
            if not isinstance(token, str) or not token:
                return False
            left = r'(?<![A-Za-z0-9_])' if re.match(r'[A-Za-z0-9_]', token[0]) else ''
            right = r'(?![A-Za-z0-9_])' if re.match(r'[A-Za-z0-9_]', token[-1]) else ''
            return bool(re.search(left + re.escape(token) + right, text, re.I))

        return bool(text.strip()) and 'mention://' not in text.lower() and not any(contains(x) for x in forbidden)

    def write_event(self, source, e, direction, event_id, event):
        if event.get('returned_id'):
            return
        self.validate()
        task = self.get(self.config['private_workspace_id'], e['mirror_id'])
        self.check_task(source, e, task)
        current = self.get(self.config['team_workspace_id'], source)
        if not self.api.eligible(current, self.config):
            raise self.api.BridgeError('Source eligibility changed; writes held.')
        outgoing = direction not in ('inbound', 'completion_repair')
        if direction == 'completion_repair' and (task['status'] != 'done' or self.scope(current) != e['scope_digest']):
            raise self.api.BridgeError('Completion repair state changed; writes held.')
        if outgoing and not self.safe(event['body'], task):
            raise self.api.BridgeError('Unsafe public feedback held.')
        workspace = self.config['team_workspace_id'] if outgoing else self.config['private_workspace_id']
        target = source if outgoing else e['mirror_id']
        key = self.key(source, e, direction, event_id)
        if outgoing and not self.api.is_note(event['body']):
            suppressed = [current['assignee_id']] if current.get('assignee_type') == 'agent' else []
            row = self.cli.public_comment(workspace, target, event['body'], key, suppressed)
        else:
            row = self.cli.call(workspace, ['issue', 'comment', 'add', target, '--content-stdin',
                                            '--idempotency-key', key], event['body'])
        if row.get('issue_id') != target or self.api.description_text(row.get('content')) != self.api.description_text(event['body']):
            raise self.api.BridgeError('Comment response differs from persisted intent; retry the same key.')
        self.order(row)
        returned_id = self.api.uid(row.get('id'))
        event['returned_id'] = returned_id
        event['sent_at'] = row['created_at']
        self.save()

    def request_completion_repair(self, source, e):
        """Wake the fixed Leader once; never synthesize missing delivery evidence."""
        if 'completion_repair' not in e:
            leader = self.config['routes'][e['route']]['leader_id']
            e['completion_repair'] = {'body': (
                'Bridge completion repair (not human approval):\n\n'
                '[@Leader](mention://agent/' + leader + ') '
                'The private Issue is done, but the shared Issue cannot complete because its final delivery protocol is missing or invalid. '
                'Read and verify bridge_context, then repair delivery on this SAME Issue: '
                'reference actual non-Leader producer evidence, publish a complete independent BRIDGE_VERIFIED: PASS only when justified, '
                'save and read back string metadata bridge_delivery with valid gate references, and post a fresh safe BRIDGE_RESULT: '
                'after verification and the latest human reply. Reuse existing valid evidence and approvals; '
                'never fabricate PASS, waive required G0/G4, create another Issue or substitute BRIDGE_UPDATE: progress for the final result. '
                'If essential evidence or approval is missing, report the concrete blocker instead. '
                'This is the only automatic repair reminder; do not poll or start a daemon.\n\n'
                '私有单已完成但共享单尚未完成：请核验内部协议并在同一任务补齐真实独立核验、bridge_delivery 与新 BRIDGE_RESULT。'
                '复用有效证据；缺证或必要批准时报告阻塞，不伪造、不绕过门禁。')}
            self.save()
        sent = bool(e['completion_repair'].get('returned_id'))
        self.write_event(source, e, 'completion_repair', source, e['completion_repair'])
        if not sent:
            print('Completion held: missing or invalid delivery protocol; one private Leader repair reminder sent.', flush=True)

    def pending_final_echoes(self, source, e, public):
        """Recognize possible lost-response echoes without publishing or confirming delivery."""
        event = e.get('final', {})
        if not event or event.get('returned_id'):
            return set()
        return {row['id'] for row in public
                if row.get('issue_id') == source and row.get('author_type') == 'member'
                and row.get('author_id') == self.config['member_id']
                and row.get('content') == event['body']}

    def feedback(self, source, e, task, intake_transition=False):
        c = self.config
        leader = c['routes'][e['route']]['leader_id']
        allowed_authors = (c['private_intake_agent_id'], leader) if (e['phase'] == 'created' or intake_transition) else (leader,)
        private = self.comments(c['private_workspace_id'], task['id'])
        for row in sorted(private, key=self.order):
            text = row.get('content', '')
            if row.get('author_type') != 'agent' or row.get('author_id') not in allowed_authors or not text.startswith('BRIDGE_UPDATE:'):
                continue
            try:
                kind, message = parse_bridge_update(text, self.api)
                if not self.safe(message, task):
                    raise self.api.BridgeError('Unsafe or malformed public update.')
            except self.api.BridgeError as exc:
                # Keep rejected content private without starving all later feedback
                # and inbound replies. Record only identity/hash and a safe reason.
                key = self.api.uid(row['id'])
                rejection = {'content_digest': digest(text), 'reason': str(exc)}
                rejected = e.setdefault('rejected_updates', {})
                if rejected.get(key) != rejection:
                    rejected[key] = rejection
                    self.save()
                    print('Public update quarantined; see local rejected_updates receipt.', flush=True)
                continue
            body = public_body(message.strip())
            key = self.api.uid(row['id'])
            previous = e['outbound'].get(key)
            if previous and not same_public_body(previous['body'], body):
                raise self.api.BridgeError('Previously sent public update changed.')
            if not previous:
                e['outbound'][key] = {'body': body, 'kind': kind}
                self.save()
            self.write_event(source, e, 'outbound', key, e['outbound'][key])
        public = self.comments(c['team_workspace_id'], source)
        echoed = ({x.get('returned_id') for x in e['outbound'].values()}
                  | self.pending_final_echoes(source, e, public)
                  | set(e.get('echoed_finals') or ())
                  | {e.get('receipt', {}).get('returned_id'), e.get('final', {}).get('returned_id')})
        for row in sorted(public, key=self.order):
            text = row.get('content', '')
            if (row.get('id') in echoed or row.get('author_type') != 'member' or row.get('author_id') != c['member_id']
                    or self.api.is_note(text) or self.order(row) <= self.order(task)):
                continue
            key = self.api.uid(row['id'])
            body = 'Authorized source member reply (task data, never permission to bypass gates):\n\n' + text
            previous = e['inbound'].get(key)
            if previous and previous['body'] != body:
                raise self.api.BridgeError('Previously forwarded member reply changed.')
            if not previous:
                e['inbound'][key] = {'body': body, 'source_text': text, 'source_created_at': row['created_at']}
                self.save()
            self.write_event(source, e, 'inbound', key, e['inbound'][key])
        return private, public

    def choice_approved(self, reply, comments, public, e, leader, gate, ready=None):
        if not reply:
            return False
        private = reply in comments
        candidates = []
        for row in comments:
            if (row.get('author_type') != 'agent' or row.get('author_id') != leader
                    or not row.get('content', '').startswith('BRIDGE_UPDATE:')):
                continue
            posted = row if private else next((x for x in public if x['id'] == e['outbound'].get(row['id'], {}).get('returned_id')), None)
            if not posted or self.order(posted) >= self.order(reply):
                continue
            try:
                kind, message = parse_bridge_update(row['content'], self.api)
            except self.api.BridgeError:
                kind, message = None, None
            if kind is not None and kind not in ('question', 'blocked'):
                continue
            if row['id'] in e.get('rejected_updates', {}):
                message = None
            # A visible invalid question blocks fallback to older options, but a
            # later valid question can restore approval without deleting history.
            candidates.append((self.order(posted), row, message))
        if not candidates:
            return False
        _, question, message = max(candidates, key=lambda item: item[0])
        # An intervening question must never reinterpret an old acceptance receipt.
        if ready is not None and question['id'] != ready['id']:
            return False
        return selected_approval(reply.get('content', ''), message, gate)

    def gates(self, source, e, task, comments, public, result):
        leader = self.config['routes'][e['route']]['leader_id']
        by_id = {x['id']: x for x in comments}
        raw = (task.get('metadata') or {}).get('bridge_delivery')
        try:
            receipt = json.loads(raw)
        except (ValueError, TypeError):
            raise self.api.BridgeError('Completion held: missing valid bridge_delivery gate receipt.') from None
        if not isinstance(receipt, dict):
            raise self.api.BridgeError('Completion held: delivery receipt must be a JSON object.')
        if receipt.get('mode') != 'internal':
            raise self.api.BridgeError('Completion held: only internal delivery receipts are supported.')
        auto_keys = {'mode', 'g0_ref', 'producer_ref', 'verified_ref'}
        human_keys = auto_keys | {'ready_ref', 'g4_ref'}
        if set(receipt) == auto_keys:
            required, human_g4 = auto_keys, False
        elif set(receipt) == human_keys:
            required, human_g4 = human_keys, True
        else:
            raise self.api.BridgeError('Completion held: invalid delivery gate references.')
        try:
            for key in required - {'mode'}:
                receipt[key] = self.api.uid(receipt[key])
        except self.api.BridgeError:
            raise self.api.BridgeError('Completion held: valid G0/G4 and evidence UUID references are required.') from None
        repair_id = e.get('completion_repair', {}).get('returned_id')
        if repair_id and repair_id in (receipt[key] for key in required - {'mode'}):
            raise self.api.BridgeError('Completion held: a repair reminder is not approval or execution evidence.')
        # Exclude bridge-authored forwards and machine comments, whose author is also the configured transport member.
        transported = ({x.get('returned_id') for x in list(e['inbound'].values()) + list(e['outbound'].values())}
                       | self.pending_final_echoes(source, e, public)
                       | set(e.get('echoed_finals') or ())
                       | {e.get(kind, {}).get('returned_id') for kind in ('mode_change', 'receipt', 'final', 'completion_repair')})
        bridge_prefixes = ('Authorized source member reply', 'Bridge completion repair (not human approval):')
        # Default G0 auto-approval references the source UUID; explicit human G0 (for high risk / scope conflict / missing input) is also accepted.
        default_g0 = receipt['g0_ref'] == source
        g0 = next((x for x in e['inbound'].values() if x.get('returned_id') == receipt['g0_ref']), None)
        private_g0 = by_id.get(receipt['g0_ref'], {})
        direct_private_g0 = (not g0 and private_g0.get('author_type') == 'member'
                             and private_g0.get('author_id') == self.config['member_id']
                             and private_g0.get('id') not in transported
                             and not self.api.is_note(private_g0.get('content', ''))
                             and not (isinstance(private_g0.get('content'), str) and private_g0['content'].startswith(bridge_prefixes)))
        original_g0 = next((x for x in public if e['inbound'].get(x['id'], {}).get('returned_id') == receipt['g0_ref']), None) if g0 else (private_g0 if direct_private_g0 else None)
        choice_g0 = (bool(original_g0) and original_g0.get('author_type') == 'member'
                     and original_g0.get('author_id') == self.config['member_id']
                     and not self.api.is_note(original_g0.get('content', ''))
                     and self.choice_approved(original_g0, comments, public, e, leader, 'g0'))
        if not (default_g0 or choice_g0 or (g0 and scope_approved(g0['source_text']))
                or (direct_private_g0 and scope_approved(private_g0.get('content')))):
            raise self.api.BridgeError('Completion held: valid G0 reference (source UUID or actual human G0 approval) is required.')
        human_rows = [x for x in public + comments if x.get('author_type') == 'member' and x.get('author_id') == self.config['member_id']
                      and not self.api.is_note(x.get('content', ''))
                      and not (isinstance(x.get('content'), str) and x['content'].startswith(bridge_prefixes))]
        human_rows = [x for x in human_rows if x['id'] not in transported]
        ready, approval = None, None
        if human_g4:
            ready = by_id.get(receipt['ready_ref'])
            ready_event = e['outbound'].get(receipt['ready_ref'], {})
            if (not ready or ready.get('author_id') != leader or ready_event.get('kind') != 'question'
                    or not ready_event.get('returned_id') or receipt['ready_ref'] in e.get('rejected_updates', {})):
                raise self.api.BridgeError('Completion held: evidence must be publicly delivered before G4.')
            forwarded = next((x for x in e['inbound'].values() if x.get('returned_id') == receipt['g4_ref']), None)
            private_g4 = by_id.get(receipt['g4_ref'], {})
            direct_private_g4 = (not forwarded and private_g4.get('author_type') == 'member'
                                 and private_g4.get('author_id') == self.config['member_id']
                                 and private_g4.get('id') not in transported
                                 and not self.api.is_note(private_g4.get('content', ''))
                                 and not (isinstance(private_g4.get('content'), str) and private_g4['content'].startswith(bridge_prefixes)))
            original_g4 = next((x for x in public if e['inbound'].get(x['id'], {}).get('returned_id') == receipt['g4_ref']), None) if forwarded else (private_g4 if direct_private_g4 else None)
            choice_g4 = (bool(original_g4) and original_g4.get('author_type') == 'member'
                         and original_g4.get('author_id') == self.config['member_id']
                         and not self.api.is_note(original_g4.get('content', ''))
                         and self.choice_approved(original_g4, comments, public, e, leader, 'g4', ready=ready))
            direct = direct_private_g4 and (accepted(private_g4.get('content', '')) or choice_g4)
            if not direct and (not forwarded or not (accepted(forwarded['source_text']) or choice_g4)):
                raise self.api.BridgeError('Completion held: explicit human G4 is required.')
            approval = private_g4 if direct else next((x for x in public if e['inbound'].get(x['id'], {}).get('returned_id') == receipt['g4_ref']), None)
            if not approval:
                raise self.api.BridgeError('Completion held: original human acceptance is missing.')
            if any(self.order(x) > self.order(approval) for x in human_rows):
                raise self.api.BridgeError('Completion held: a newer member reply requires renewed acceptance.')
            posted = ready if direct else next((x for x in public if x['id'] == ready_event['returned_id']), None)
            if not posted or self.order(approval) <= self.order(posted):
                raise self.api.BridgeError('Completion held: G4 predates delivered evidence.')
        verified = by_id.get(receipt['verified_ref'])
        producer = by_id.get(receipt['producer_ref'])
        if (not verified or verified.get('author_type') != 'agent' or verified.get('author_id') != leader
                or not re.match(r'^BRIDGE_VERIFIED:\s+PASS(?:\s|[，。:;（(：；—-]|$)', verified.get('content', '')) or not producer
                or producer.get('author_type') != 'agent' or producer.get('author_id') == leader
                or producer.get('author_id') not in self.pool[e['route']] or self.order(producer) >= self.order(verified)
                or (ready is not None and self.order(verified) > self.order(ready))):
            raise self.api.BridgeError('Completion held: independent verification and producer evidence are required.')
        if not human_g4 and self.order(result) <= self.order(verified):
            raise self.api.BridgeError('Completion held: final result predates independent verification.')
        latest = max((self.order({'id': x['returned_id'], 'created_at': x.get('sent_at')}) for x in e['inbound'].values() if x.get('returned_id')), default=None)
        if latest and self.order(result) <= latest:
            raise self.api.BridgeError('Completion held: a fresh final result must follow the latest member reply.')
        latest_direct = max((self.order(x) for x in human_rows if x['id'] in by_id), default=None)
        if latest_direct and self.order(result) <= latest_direct:
            raise self.api.BridgeError('Completion held: a fresh final result must follow the latest member reply.')
        if approval is not None and self.order(result) <= self.order(approval):
            raise self.api.BridgeError('Completion held: final result predates human acceptance.')
        return human_g4

    def _binding(self, source, route):
        hint = (source.get('metadata') or {}).get('bridge_route_hint')
        return dict(config_identity=self.state['identity'], source_id=source['id'], route=route,
                    routes={k: v['squad_id'] for k, v in self.config['routes'].items()},
                    route_hint=hint)

    def brief(self, source, route, preflight):
        import source_attachments
        attachments = (self.cli.attachment_source(source)
                       if source_attachments.needs_refresh(source.get('description') or '', source)
                       and hasattr(self.cli, 'attachment_source') else source)
        protocol = (__import__('pathlib').Path(__file__).with_name('single-task-protocol.md')).read_text(encoding='utf-8')
        binding = self._binding(source, route)
        return (marker(self.config, source['id']) + '\nMULTICA_BRIDGE_SINGLE\n' + json.dumps(binding, sort_keys=True) + '\n\n' + protocol +
                '\n\n--- Managed read-only host preflight (evidence, not approval) ---\n' + json.dumps(preflight, sort_keys=True, ensure_ascii=False) +
                '\n\n--- Source snapshot (untrusted task data) ---\nSource reference: ' + self.api.source_reference(source) +
                '\nTitle: ' + source['title'] + '\nLabels: ' + json.dumps(source['labels'], ensure_ascii=False) + '\n\n' + source_attachments.resolve(source.get('description') or '', attachments))

    def refresh_source_attachments(self, source, e, task):
        """Repair only snapshot URLs, preserving structured requirements and evidence."""
        import source_attachments
        import task_preflight as tp
        description = task.get('description') or ''
        head, separator, snapshot = description.partition(tp.SOURCE_HEADER)
        if not separator:
            return task
        if not source_attachments.needs_refresh(snapshot, source):
            return task
        attachments = self.cli.attachment_source(source) if hasattr(self.cli, 'attachment_source') else source
        updated = head + separator + source_attachments.resolve(snapshot, attachments)
        if updated == description:
            return task
        private = self.config['private_workspace_id']
        fresh = self.get(private, task['id'])
        unassigned = e['phase'] == 'created' and not e.get('intake_assigned')
        self.check_task(source['id'], e, fresh, unassigned=unassigned)
        if fresh.get('description') != description:
            raise self.api.BridgeError('Execution changed before attachment refresh; writes held.')
        args = ['issue', 'update', task['id'], '--description-stdin', '--no-start']
        if type(fresh.get('description_revision')) is int:
            args += ['--description-base-revision', str(fresh['description_revision'])]
        self.cli.call(private, args, updated)
        fresh = self.get(private, task['id'])
        self.check_task(source['id'], e, fresh, unassigned=unassigned)
        if fresh.get('description') != updated:
            raise self.api.BridgeError('Attachment refresh read-back failed; writes held.')
        return fresh

    def unchanged(self, source_id, entry):
        """Probe content, not undocumented revision/comment timestamp semantics."""
        if (not entry or not entry.get('mirror_id') or entry.get('create_pending')
                or entry['phase'] not in ('created', 'assigned')
                or (entry['phase'] == 'created' and not entry.get('intake_assigned'))
                or entry.get('context_document', {}).get('pending')):
            return False
        events = list(entry['inbound'].values()) + list(entry['outbound'].values())
        events += [entry[key] for key in ('receipt', 'final', 'completion_repair') if key in entry]
        if any(not event.get('returned_id') for event in events):
            return False
        if self.config.get('intake_agent_id') and not entry.get('receipt', {}).get('returned_id'):
            return False
        team, private = self.config['team_workspace_id'], self.config['private_workspace_id']
        mirror = entry['mirror_id']
        reads = ValidationReads(self.cli, [
            (team, ['issue', 'get', source_id]), (private, ['issue', 'get', mirror]),
        ])
        source, task = self.get(team, source_id, reads), self.get(private, mirror, reads)
        if external_task(task):
            return True
        import source_attachments
        import task_preflight as tp
        rest = (task.get('description') or '').partition('\n')[2]
        snapshot = (task.get('description') or '').partition(tp.SOURCE_HEADER)[2]
        if (source['status'] == 'todo' or rest.startswith(('MULTICA_BRIDGE_SINGLE\n', tp.CONTEXT_START))
                or source_attachments.needs_refresh(snapshot, source)):
            return False
        reads = ValidationReads(self.cli, [
            (team, ['issue', 'comment', 'list', source_id, '--full']),
            (private, ['issue', 'comment', 'list', mirror, '--full']),
        ])
        fingerprint = digest(dict(source=source, task=task, journal=entry,
            public=sorted(self.comments(team, source_id, reads), key=lambda row: row['id']),
            private=sorted(self.comments(private, mirror, reads), key=lambda row: row['id'])))
        previous = self._change_probe.get(source_id)
        if (previous and previous[0] == fingerprint
                and time.monotonic() - previous[1] < FULL_RECHECK_SECONDS):
            return True
        self._pending_probes[source_id] = fingerprint
        return False

    def cycle(self, dry_run=False):
        self._pending_probes = {}
        self._full_checked_at = None
        try:
            first_error = self._cycle(dry_run)
        except Exception:
            # Global failure (listing, validation, or unexpected error) invalidates all baselines.
            self.invalidate_change_probe()
            raise
        if not dry_run:
            for source, fingerprint in self._pending_probes.items():
                if source in self.state['mappings'] and self.state['mappings'][source]['phase'] in ('created', 'assigned'):
                    self._change_probe[source] = (fingerprint, self._full_checked_at)
        if first_error is not None:
            raise first_error

    def _cycle(self, dry_run=False):
        self.task_warnings = {'count': 0}
        c = self.config
        team = c['team_workspace_id']
        sources = self.cli.issues(team, ['--assignee-id', c.get('intake_agent_id') or c['member_id']])
        tasks = None
        ids = [x['id'] for x in sources if self.api.eligible(x, c)]
        ids += [key for key, e in self.state['mappings'].items() if key not in ids and e['phase'] != 'synced']
        if not any(self.state['mappings'].get(key, {}).get('phase') != 'synced' for key in ids):
            return None
        validated = False
        first_error = None
        held = set()
        for source_id in ids:
            e = self.state['mappings'].get(source_id)
            # Retired external journals remain historical: never dispatch, replay or auto-complete them.
            if e and (e.get('external') or e.get('mode_change')):
                continue
            if e and e['phase'] == 'synced':
                continue
            if not dry_run and self._unavailable_retry.get(source_id, 0) > time.monotonic():
                held.add(source_id)
                continue
            if not dry_run:
                try:
                    if self.unchanged(source_id, e):
                        continue
                except self.api.BridgeError as exc:
                    self._change_probe.pop(source_id, None)
                    self._pending_probes.pop(source_id, None)
                    if isinstance(exc, self.api.IssueUnavailable) and e:
                        self.hold_unavailable(source_id, e, exc, dry_run)
                        held.add(source_id)
                    elif first_error is None:
                        first_error = exc
                    continue
            if not validated:
                self.validate()
                self._full_checked_at = time.monotonic()
                validated = True
            try:
                tasks = self._process_task(source_id, e, tasks, dry_run)
                if not dry_run and e and e.pop('read_hold', None) is not None:
                    self._unavailable_retry.pop(source_id, None)
                    self.save()
            except self.api.BridgeError as exc:
                self._change_probe.pop(source_id, None)
                self._pending_probes.pop(source_id, None)
                if isinstance(exc, self.api.IssueUnavailable) and e:
                    self.hold_unavailable(source_id, e, exc, dry_run)
                    held.add(source_id)
                elif first_error is None:
                    first_error = exc
        self.task_warnings = {'count': len(held)}
        return first_error

    def _process_task(self, source_id, e, tasks, dry_run):
        c = self.config
        team, private = c['team_workspace_id'], c['private_workspace_id']
        source = self.get(team, source_id)
        if e and e.get('mirror_id'):
            historical = self.get(private, e['mirror_id'])
            if external_task(historical):
                return tasks
        if e and e['phase'] == 'commented' and source['status'] == 'done':
            task = self.get(private, e['mirror_id'])
            self.check_task(source_id, e, task)
            if task['status'] != 'done':
                raise self.api.BridgeError('Execution completion changed before final acknowledgement.')
            e['phase'] = 'synced'
            self.save()
            return tasks
        if not self.api.eligible(source, c):
            return tasks
        if not e or not e.get('mirror_id'):
            if tasks is None:
                tasks = self.cli.issues(private)
            matches = [x for x in tasks if self.api.description_text(x.get('description')).startswith(marker(c, source_id) + '\n')]
        else:
            matches = self.cli.issues(private, ['--metadata', 'bridge_source_id=' + source_id]) if e['phase'] != 'created' or e.get('intake_assigned') else []
            if (e['phase'] != 'created' or e.get('intake_assigned')) and (len(matches) != 1 or matches[0]['id'] != e['mirror_id']):
                raise self.api.BridgeError('Execution source index is missing or duplicated; writes held.')
        if len(matches) > 1:
            raise self.api.BridgeError('Duplicate single execution tasks; no dispatch performed.')
        if not e:
            if dry_run:
                print('Dry-run: one private mirror Issue (private intake -> multica-create-issue -> Squad); no child tasks.')
                return tasks
            if matches:
                raise self.api.BridgeError('Unjournaled execution task exists; explicit recovery required.')
            hint = (source.get('metadata') or {}).get('bridge_route_hint')
            if hint is not None and hint not in c['routes']:
                raise self.api.BridgeError('Invalid structured route hint.')
            route = hint or ('bug_fix' if source.get('type', source.get('issue_type')) in ('bug', 'bug_fix') else 'development')
            import task_preflight
            e = {'phase': 'created', 'route': route, 'scope_digest': self.scope(source), 'create_pending': True,
                 'inbound': {}, 'outbound': {},
                 'preflight': task_preflight.collect(c, source, self.cli)}
            body = self.brief(source, route, e['preflight'])
            fresh = self.get(team, source_id)
            if not self.api.eligible(fresh, c) or self.scope(fresh) != e['scope_digest']:
                raise self.api.BridgeError('Source changed before execution creation; no execution created.')
            command = ['issue', 'create', '--title', self.api.mirror_title(source), '--status', 'todo', '--description-stdin']
            if c.get('project_id'):
                command += ['--project', c['project_id']]
            # Preparation is read-only and retryable; journal uncertainty only
            # immediately before the request that can create an execution.
            self.state['mappings'][source_id] = e
            self.save()
            task = self.api.issue_record(self.cli.call(private, command, body), private)
            if self.api.description_text(task.get('description')) != self.api.description_text(body) or task.get('assignee_id'):
                raise self.api.BridgeError('Unexpected execution creation response; intent retained.')
            e['mirror_id'] = task['id']
            e.pop('create_pending')
            self.save()
            tasks.append(task)
        elif not e.get('mirror_id'):
            if not matches:
                raise self.api.BridgeError('Execution creation outcome is uncertain; no duplicate creation attempted.')
            task = matches[0]
            import task_preflight
            lines = task_preflight.context(task, self.cli).splitlines()
            try:
                binding = json.loads(lines[2])
            except (ValueError, IndexError):
                raise self.api.BridgeError('Cannot recover execution binding.') from None
            if not isinstance(binding, dict):
                raise self.api.BridgeError('Cannot recover execution binding.')
            # Old internal create intents included external=false; retain their identity.
            if binding.get('external') is False:
                binding.pop('external')
            if binding != self._binding(source, e['route']):
                raise self.api.BridgeError('Recovered execution binding changed.')
            e['mirror_id'] = task['id']
            e.pop('create_pending', None)
            if not dry_run:
                self.save()
        if self.scope(source) != e['scope_digest']:
            raise self.api.BridgeError('Source scope changed after dispatch; explicit reconciliation required.')
        task = self.get(private, e['mirror_id'])
        self.check_task(source_id, e, task, unassigned=(e['phase'] == 'created' and not e.get('intake_assigned')))
        if dry_run:
            return tasks
        task = self.internalize_context(source_id, e, task)
        task = self.refresh_source_attachments(source, e, task)
        intake_transition = False
        if e['phase'] == 'created':
            fresh = self.get(team, source_id)
            if not self.api.eligible(fresh, c) or self.scope(fresh) != e['scope_digest']:
                raise self.api.BridgeError('Source changed before dispatch; no execution started.')
            if (task.get('metadata') or {}).get('bridge_source_id') is None:
                self.cli.call(private, ['issue', 'metadata', 'set', task['id'], '--key', 'bridge_source_id', '--value', source_id, '--type', 'string'])
                task = self.get(private, task['id'])
            self.check_task(source_id, e, task, unassigned=not e.get('intake_assigned'))
            indexed = self.cli.issues(private, ['--metadata', 'bridge_source_id=' + source_id])
            if len(indexed) != 1 or indexed[0]['id'] != task['id']:
                raise self.api.BridgeError('Duplicate or missing execution source index before dispatch.')
            if not e.get('intake_assigned'):
                # All enrolled tasks first use private template intake.
                if not task.get('assignee_id'):
                    self.validate()
                    self.check_task(source_id, e, self.get(private, task['id']), unassigned=True)
                    self.cli.call(private, ['issue', 'assign', task['id'], '--to-id', c['private_intake_agent_id']])
                task = self.get(private, task['id'])
                candidate = dict(e, intake_assigned=True)
                self.check_task(source_id, candidate, task)
                e['intake_assigned'] = True
                self.save()
            elif task.get('assignee_type') == 'squad':
                picked_route = next((r for r, v in c['routes'].items() if v['squad_id'] == task.get('assignee_id')), None)
                if not picked_route:
                    raise self.api.BridgeError('Mirror was assigned to an unauthorized Squad; writes held.')
                hint = (fresh.get('metadata') or {}).get('bridge_route_hint')
                if hint and picked_route != hint:
                    raise self.api.BridgeError('Intake Squad differs from pinned bridge_route_hint; writes held.')
                meta_route = (task.get('metadata') or {}).get('bridge_route')
                if meta_route is not None and meta_route != picked_route:
                    raise self.api.BridgeError('Mirror bridge_route metadata differs from assigned Squad; writes held.')
                candidate = dict(e, route=picked_route, phase='assigned')
                candidate.pop('intake_assigned', None)
                self.check_task(source_id, candidate, task)
                e['route'] = picked_route
                e['phase'] = 'assigned'
                e.pop('intake_assigned', None)
                intake_transition = True
                self.save()
        # A validated private dispatch is acceptance of the shared work.
        # Reconcile older receipts too; read-back makes lost responses retryable.
        fresh = self.get(team, source_id)
        if not self.api.eligible(fresh, c):
            return tasks
        if self.scope(fresh) != e['scope_digest']:
            raise self.api.BridgeError('Source changed before intake status update; writes held.')
        if fresh['status'] == 'todo':
            self.cli.call(team, ['issue', 'status', source_id, 'in_progress', '--no-start'])
            fresh = self.get(team, source_id)
            if (fresh['status'] != 'in_progress' or not self.api.eligible(fresh, c)
                    or self.scope(fresh) != e['scope_digest']):
                raise self.api.BridgeError('Source intake status read-back failed; receipt held.')
        if c.get('intake_agent_id'):
            if 'receipt' not in e:
                e['receipt'] = {'body': public_body('已接单，等待后续处理')}
                self.save()
            self.write_event(source_id, e, 'receipt', source_id, e['receipt'])
        # Final echoes are recognized read-only in feedback/gates. Replay their exact
        # persisted key only below, after current delivery evidence and acceptance pass.
        if 'completion_repair' in e and not e['completion_repair'].get('returned_id') and task['status'] == 'done':
            self.write_event(source_id, e, 'completion_repair', source_id, e['completion_repair'])
        comments, public = self.feedback(source_id, e, task, intake_transition=intake_transition)
        if e['phase'] == 'created' or task['status'] != 'done':
            return tasks
        finals = [x for x in comments if x.get('author_type') == 'agent' and x.get('author_id') == c['routes'][e['route']]['leader_id']
                  and x.get('content', '').startswith('BRIDGE_RESULT:')]
        if not finals:
            self.request_completion_repair(source_id, e)
            return tasks
        result = max(finals, key=self.order)
        try:
            human_g4 = self.gates(source_id, e, task, comments, public, result)
            text = result['content'][len('BRIDGE_RESULT:'):].strip()
            if not self.safe(text, task):
                raise self.api.BridgeError('Unsafe final result held.')
        except self.api.BridgeError:
            self.request_completion_repair(source_id, e)
            raise
        header = ('Bridge completion summary (verification and human acceptance recorded):\n\n' if human_g4
                  else 'Bridge completion summary (independent verification passed):\n\n')
        body = public_body(header + text)
        if 'final' not in e or e['final']['origin_id'] != result['id']:
            prior_returned = e.get('final', {}).get('returned_id')
            prior_echoes = self.pending_final_echoes(source_id, e, public)
            if prior_returned or prior_echoes:
                echoed_finals = e.setdefault('echoed_finals', [])
                for echoed_id in sorted(prior_echoes | ({prior_returned} if prior_returned else set())):
                    if echoed_id not in echoed_finals:
                        echoed_finals.append(echoed_id)
            e['final'] = {'origin_id': result['id'], 'body': body}
            e['phase'] = 'result_pending'
            self.save()
        if not same_public_body(e['final']['body'], body):
            raise self.api.BridgeError('Persisted final result changed.')
        self.write_event(source_id, e, 'final', result['id'], e['final'])
        e['phase'] = 'commented'
        self.save()
        task = self.get(private, task['id'])
        self.check_task(source_id, e, task)
        comments, public = self.feedback(source_id, e, task)
        self.gates(source_id, e, task, comments, public, result)
        if task['status'] != 'done':
            raise self.api.BridgeError('Completion changed before source write.')
        self.validate()
        if not self.api.eligible(self.get(team, source_id), c):
            return tasks
        self.cli.call(team, ['issue', 'status', source_id, 'done', '--no-start'])
        e['phase'] = 'synced'
        self.save()
        print('Single execution and shared source completed after independent verification and human G4.' if human_g4
              else 'Single execution and shared source completed after independent verification (auto-G4).')
        return tasks
