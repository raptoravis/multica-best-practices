"""Single-task bridge creates one mirror Issue, uses private multica-create-issue intake and enforces real delivery gates."""
import copy
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from test_bridge import FakeCLI, bridge, TEAM, PRIVATE, MEMBER, SOURCE, AGENT, SQUAD, MIRROR, issue

DEV_LEADER = AGENT
FIX_SQUAD, FIX_LEADER, PRIVATE_INTAKE, PRIVATE_SKILL, RUNTIME, PRODUCER = [
    str(bridge.uuid.UUID(int=n)) for n in (115, 116, 117, 118, 31, 120)
]
SINGLE_CONFIG = dict(
    team_workspace_id=TEAM,
    private_workspace_id=PRIVATE,
    member_id=MEMBER,
    private_intake_agent_id=PRIVATE_INTAKE,
    runtime_id=RUNTIME,
    routes={
        'development': {'squad_id': SQUAD, 'leader_id': DEV_LEADER},
        'bug_fix': {'squad_id': FIX_SQUAD, 'leader_id': FIX_LEADER},
    },
    label='hand-off',
    poll_seconds=1,
    timeout_seconds=2,
)


class SingleCLI(FakeCLI):
    def __init__(self):
        super().__init__()
        self.now = '2026-12-06T10:00:00Z'
        self.profile.update(id=MEMBER, username='alice', name='Display name')
        self.records[TEAM][0].update(
            created_at='2026-12-06T09:00:00Z',
            creator_type='member',
            creator_id=MEMBER,
            description='G0_APPROVED: Human-approved no-code test scope',
        )
        self.runtimes = [dict(id=RUNTIME, name='Local Codex', provider='codex', workspace_id=PRIVATE, status='online')]
        self.private_skills = {}
        self.agent_skills = {}
        import private_intake
        import mirror_intake_skill
        skill_content, _ = mirror_intake_skill.payload('zh_CN', bridge)
        self.private_skills[PRIVATE_SKILL] = dict(
            id=PRIVATE_SKILL, workspace_id=PRIVATE, name='multica-create-issue',
            content=skill_content, files=[], revision=1)
        self.agents = [
            dict(id=DEV_LEADER, name='DevLeader', workspace_id=PRIVATE, runtime_id=RUNTIME,
                 instructions='Use only multica-*', permission_mode='private', custom_args=[]),
            dict(id=FIX_LEADER, name='FixLeader', workspace_id=PRIVATE, runtime_id=RUNTIME,
                 instructions='Use only multica-*', permission_mode='private', custom_args=[]),
            dict(id=PRODUCER, name='Executor', workspace_id=PRIVATE, runtime_id=RUNTIME,
                 instructions='Use only multica-*', permission_mode='private', custom_args=[]),
            dict(id=PRIVATE_INTAKE, name='PrivateIntake', workspace_id=PRIVATE, runtime_id=RUNTIME,
                 instructions=private_intake.template_instructions('zh_CN', bridge),
                 permission_mode='private', custom_args=list(bridge.CODEX_ARGS)),
        ]
        self.agent_skills[PRIVATE_INTAKE] = [
            dict(id=PRIVATE_SKILL, skill_id=PRIVATE_SKILL, name='multica-create-issue',
                 enabled=True, workspace_id=PRIVATE)
        ]
        self.squads = [
            dict(id=SQUAD, name='DevSquad', workspace_id=PRIVATE, leader_id=DEV_LEADER),
            dict(id=FIX_SQUAD, name='BugfixSquad', workspace_id=PRIVATE, leader_id=FIX_LEADER),
        ]
        self.issue_comments = {}
        self.idempotent_comments = {}
        self.uncertain_create = False
        self.create_count = 0
        self.lose_next = False
        self.seq = 500
        self.documents = {}

    def next_id(self):
        self.seq += 1
        return str(bridge.uuid.UUID(int=self.seq))

    def issues(self, workspace, filters=()):
        rows = copy.deepcopy(self.records[workspace])
        if '--assignee-id' in filters:
            target = filters[filters.index('--assignee-id') + 1]
            rows = [x for x in rows if x.get('assignee_id') == target]
        if '--metadata' in filters:
            key, value = filters[filters.index('--metadata') + 1].split('=', 1)
            rows = [x for x in rows if (x.get('metadata') or {}).get(key) == value]
        return rows

    def add_comment(self, issue_id, content, author_id=DEV_LEADER, author_type='agent', created_at=None):
        row = dict(id=self.next_id(), issue_id=issue_id, content=content,
                   author_id=author_id, author_type=author_type,
                   created_at=created_at or self.now)
        self.issue_comments.setdefault(issue_id, []).append(row)
        return copy.deepcopy(row)

    def public_comment(self, workspace, issue, content, key, suppressed):
        self.public_calls = getattr(self, 'public_calls', []) + [(workspace, issue, content, key, suppressed)]
        return self.call(workspace, ['issue', 'comment', 'add', issue, '--content-stdin',
                                     '--idempotency-key', key], content)

    def call(self, workspace, args, body=None, raw=False):
        self.calls.append((workspace, args, body))
        if args[:2] == ['doc', 'create']:
            document = dict(id=self.next_id(), workspace_id=workspace, content=body)
            self.documents[document['id']] = document
            return copy.deepcopy(document)
        if args[:2] == ['doc', 'get']:
            return copy.deepcopy(self.documents[args[2]])
        if workspace is None and args == ['workspace', 'list']:
            return [dict(id=TEAM, name='Team', slug='team'), dict(id=PRIVATE, name='Personal', slug='personal')]
        if args[:2] == ['workspace', 'get']:
            return dict(id=workspace, name='PersonalRoom' if workspace == PRIVATE else 'TeamRoom',
                        slug='personal-room' if workspace == PRIVATE else 'team-room')
        if args[:2] == ['runtime', 'list']:
            return copy.deepcopy(self.runtimes)
        if args[:2] == ['skill', 'list']:
            return copy.deepcopy(list(self.private_skills.values())) if workspace == PRIVATE else []
        if args[:2] == ['skill', 'get']:
            return copy.deepcopy(self.private_skills[args[2]])
        if args[:3] == ['agent', 'skills', 'list']:
            return copy.deepcopy(self.agent_skills.get(args[3], []))
        if args[:2] == ['agent', 'get']:
            return copy.deepcopy(next(x for x in self.agents if x['id'] == args[2]))
        if args[:2] == ['agent', 'list']:
            return copy.deepcopy([x for x in self.agents if x.get('workspace_id') == workspace])
        if args[:3] == ['squad', 'member', 'list']:
            return [dict(member_id=PRODUCER, member_type='agent')]
        if args[:2] == ['issue', 'get']:
            return copy.deepcopy(next(x for x in self.records[workspace] if x['id'] == args[2]))
        if args[:3] == ['issue', 'metadata', 'set']:
            task = next(x for x in self.records[workspace] if x['id'] == args[3])
            task.setdefault('metadata', {})[args[args.index('--key') + 1]] = args[args.index('--value') + 1]
            return copy.deepcopy(task)
        if args[:2] == ['issue', 'update']:
            task = next(x for x in self.records[workspace] if x['id'] == args[2])
            if body is not None:
                task['description'] = body
            elif '--description' in args:
                task['description'] = args[args.index('--description') + 1]
            return copy.deepcopy(task)
        if args[:2] == ['issue', 'assign']:
            target = args[args.index('--to-id') + 1]
            task = next(x for x in self.records[workspace] if x['id'] == args[2])
            kind = 'squad' if any(x['id'] == target for x in self.squads) else ('agent' if any(x['id'] == target for x in self.agents) else 'member')
            task.update(assignee_type=kind, assignee_id=target)
            return copy.deepcopy(task)
        if args[:2] == ['issue', 'create']:
            self.create_count += 1
            mirror_id = MIRROR if not any(x['id'] == MIRROR for x in self.records[PRIVATE]) else self.next_id()
            new = issue(mirror_id, PRIVATE, assignee_id=None, assignee_type=None,
                        title=args[args.index('--title') + 1], description=body, labels=[],
                        identifier='PRIVATE-%d' % self.create_count, created_at='2026-12-06T09:10:00Z', metadata={})
            self.records[PRIVATE].append(new)
            if self.uncertain_create:
                self.uncertain_create = False
                raise bridge.BridgeError('Uncertain create response')
            return copy.deepcopy(new)
        if args[:3] == ['issue', 'comment', 'list']:
            return copy.deepcopy(self.issue_comments.get(args[3], []))
        if args[:3] == ['issue', 'comment', 'add']:
            key = args[args.index('--idempotency-key') + 1]
            self.keys.setdefault(key, body)
            if key in self.idempotent_comments:
                row = copy.deepcopy(self.idempotent_comments[key])
            else:
                row = self.add_comment(args[3], body, author_id=MEMBER, author_type='member', created_at=self.now)
                self.idempotent_comments[key] = copy.deepcopy(row)
            if self.lose_next:
                self.lose_next = False
                raise bridge.BridgeError('Comment response lost')
            return row
        if args[:2] == ['issue', 'status']:
            row = next(x for x in self.records[workspace] if x['id'] == args[2])
            row['status'] = args[3]
            return copy.deepcopy(row)
        return super().call(workspace, args, body, raw)

    def add(self, content, author=DEV_LEADER, issue_id=MIRROR, stamp='2026-12-06T10:00:00Z', human=False):
        return self.add_comment(issue_id, content, author_id=author, author_type='member' if human else 'agent', created_at=stamp)


class SingleTaskTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.runtime = Path(self.temp.name) / 'bridge.runtime'
        self.cli = SingleCLI()
        self.config = bridge.config_validate(copy.deepcopy(SINGLE_CONFIG))

    def make(self):
        return bridge.Bridge(self.config, self.runtime, self.cli)

    def cycle(self):
        with patch('task_preflight.collect', return_value=self.report()):
            self.make().cycle()

    def report(self):
        import single_task
        value = dict(source_id=SOURCE, workspace_id=PRIVATE, config_identity=bridge.identity(self.config),
                     execution_ready=False, host_configuration_modified=False, actual_task='UNOBSERVED')
        return dict(value, evidence_id=single_task.digest(value))

    def intake_dispatch(self, route='development', format_body=True):
        task = self.cli.records[PRIVATE][0]
        if format_body:
            head, snap = task['description'].split('--- Source snapshot (untrusted task data) ---', 1)
            task['description'] = (head + '--- Formatted Issue (multica-create-issue) ---\n'
                                   '## Goal\nStructured requirement from multica-create-issue.\n\n'
                                   '--- Source snapshot (untrusted task data) ---' + snap)
        task.setdefault('metadata', {})['bridge_route'] = route
        task['metadata']['bridge_route_reason'] = 'Matched template route ' + route
        task['assignee_type'] = 'squad'
        task['assignee_id'] = self.config['routes'][route]['squad_id']

    def ready(self, private_g4=False):
        self.cycle()
        self.intake_dispatch('development')
        self.cycle()
        task = self.cli.records[PRIVATE][0]
        producer = self.cli.add('Actual execution evidence', PRODUCER, stamp='2026-12-06T10:01:00Z')
        verified = self.cli.add('BRIDGE_VERIFIED: PASS\nIndependently repeated actual checks.', stamp='2026-12-06T10:02:00Z')
        ready = self.cli.add('BRIDGE_UPDATE: {"kind":"question","message":"Verified delivery evidence; please accept."}', stamp='2026-12-06T10:03:00Z')
        self.cli.now = '2026-12-06T10:04:00Z'
        self.cycle()
        g4 = self.cli.add('验收通过', MEMBER, MIRROR if private_g4 else SOURCE, '2026-12-06T10:05:00Z', human=True)
        self.cli.now = '2026-12-06T10:06:00Z'
        self.cycle()
        ref = g4['id'] if private_g4 else self.make().state['mappings'][SOURCE]['inbound'][g4['id']]['returned_id']
        receipt = dict(mode='internal', g0_ref=SOURCE, producer_ref=producer['id'],
                       verified_ref=verified['id'], ready_ref=ready['id'], g4_ref=ref)
        task['metadata']['bridge_delivery'] = json.dumps(receipt)
        self.cli.add('BRIDGE_RESULT: Delivered with actual checks and human acceptance.', stamp='2026-12-06T10:07:00Z')
        task['status'] = 'done'
        self.cli.now = '2026-12-06T10:08:00Z'
        return task, receipt

    def test_enrolled_task_routes_through_private_intake_then_one_mirror_to_squad(self):
        self.cycle()
        self.cycle()
        self.assertEqual(self.cli.create_count, 1)
        task = self.cli.records[PRIVATE][0]
        self.assertEqual(task['title'], '[TASK-1] 中文任务')
        self.assertFalse(task.get('parent_issue_id'))
        self.assertEqual(task['assignee_type'], 'agent')
        self.assertEqual(task['assignee_id'], PRIVATE_INTAKE)
        self.intake_dispatch('development')
        self.cycle()
        self.assertEqual(task['assignee_type'], 'squad')
        self.assertEqual(task['assignee_id'], self.config['routes']['development']['squad_id'])
        self.assertEqual(self.make().state['mappings'][SOURCE]['phase'], 'assigned')
        self.assertEqual(self.cli.create_count, 1)

    def test_unavailable_mirror_is_held_without_retirement_or_acceptance_and_recovers(self):
        self.cycle()
        self.intake_dispatch()
        self.cycle()
        b = self.make()
        before = copy.deepcopy(b.state['mappings'][SOURCE])
        call = self.cli.call
        def missing(workspace, args, *a, **kw):
            if workspace == PRIVATE and args == ['issue', 'get', MIRROR]:
                raise bridge.IssueUnavailable(PRIVATE, MIRROR)
            return call(workspace, args, *a, **kw)
        with patch.object(self.cli, 'call', side_effect=missing):
            b.cycle()
            self.assertEqual(b.task_warnings['count'], 1)
            entry = copy.deepcopy(b.state['mappings'][SOURCE])
            self.assertEqual(entry.pop('read_hold'), {'side': 'mirror', 'reason': 'not_found_or_inaccessible'})
            self.assertEqual(entry, before)
            self.assertEqual(self.make().state, b.state)  # Durable diagnostic, same mapping/phase.
            with patch.object(b, 'unchanged', side_effect=AssertionError('backoff ignored')):
                b.cycle()
            self.assertEqual(b.task_warnings['count'], 1)
            b.invalidate_change_probe()  # flush forces a new read.
            with patch.object(b, 'unchanged', wraps=b.unchanged) as probe:
                b.cycle()
            probe.assert_called_once()
        with patch('single_task.time.monotonic', return_value=b._unavailable_retry[SOURCE] + 1):
            b.cycle()  # Timer expiry retries without needing a flush.
        self.assertEqual(b.task_warnings['count'], 0)
        self.assertNotIn('read_hold', b.state['mappings'][SOURCE])
        self.assertEqual(self.cli.create_count, 1)
        self.assertNotEqual(self.cli.records[TEAM][0]['status'], 'done')

    def test_unavailable_source_is_rechecked_after_restart_without_recreation(self):
        self.cycle()
        call = self.cli.call
        def missing(workspace, args, *a, **kw):
            if workspace == TEAM and args == ['issue', 'get', SOURCE]:
                raise bridge.IssueUnavailable(TEAM, SOURCE)
            return call(workspace, args, *a, **kw)
        with patch.object(self.cli, 'call', side_effect=missing):
            b = self.make()
            b.cycle()
            self.assertEqual(b.state['mappings'][SOURCE]['read_hold']['side'], 'source')
            restarted = self.make()
            with patch.object(restarted, 'unchanged', wraps=restarted.unchanged) as process:
                restarted.cycle()
            process.assert_called_once()
        self.assertEqual(restarted.task_warnings['count'], 1)
        self.assertEqual(self.cli.create_count, 1)

    def test_terminal_source_with_missing_mirror_is_not_marked_delivered(self):
        self.cycle()
        self.cli.records[TEAM][0]['status'] = 'done'
        before = self.make().state
        call = self.cli.call
        def missing(workspace, args, *a, **kw):
            if workspace == PRIVATE and args == ['issue', 'get', MIRROR]:
                raise bridge.IssueUnavailable(PRIVATE, MIRROR)
            return call(workspace, args, *a, **kw)
        b = self.make()
        with patch.object(self.cli, 'call', side_effect=missing):
            b.cycle(dry_run=True)
            self.assertEqual(self.make().state, before)
            b.cycle()
        self.assertEqual(b.task_warnings['count'], 1)
        self.assertEqual(b.state['mappings'][SOURCE]['phase'], before['mappings'][SOURCE]['phase'])
        self.assertEqual(self.cli.create_count, 1)

    def test_unavailable_task_does_not_block_another_task_and_unknown_errors_still_fail(self):
        self.cycle()
        b = self.make()
        other = str(bridge.uuid.UUID(int=9001))
        other_source = copy.deepcopy(self.cli.records[TEAM][0])
        other_source['id'] = other
        self.cli.records[TEAM].append(other_source)
        processed = []
        def process(source, entry, tasks, dry_run):
            processed.append(source)
            if source == SOURCE:
                raise bridge.IssueUnavailable(PRIVATE, MIRROR)
            return tasks
        with patch.object(b, 'unchanged', return_value=False), patch.object(b, 'validate'), \
                patch.object(b, '_process_task', side_effect=process):
            b.cycle()
        self.assertIn(other, processed)
        self.assertEqual(b.task_warnings['count'], 1)
        b.invalidate_change_probe()
        with patch.object(b, 'unchanged', side_effect=bridge.BridgeError('Authentication or network failure')):
            with self.assertRaisesRegex(bridge.BridgeError, 'Authentication or network'):
                b.cycle()

    def test_attachment_read_failure_before_create_retries_without_uncertain_intent(self):
        from test_source_attachments import source_fixture
        source, asset = source_fixture()
        self.cli.records[TEAM][0].update(attachments=source['attachments'],
                                       description='![image](' + asset['markdown_url'] + ')')
        with patch.object(self.cli, 'attachment_source', create=True,
                          side_effect=bridge.BridgeError('Temporary attachment API outage')):
            with self.assertRaisesRegex(bridge.BridgeError, 'Temporary attachment API outage'):
                self.cycle()
        self.assertEqual(self.cli.create_count, 0)
        self.assertNotIn(SOURCE, self.make().state['mappings'])
        with patch.object(self.cli, 'attachment_source', create=True,
                          side_effect=lambda value: value) as fetch:
            self.cycle()
            self.cycle()
        fetch.assert_called_once()
        self.assertEqual(self.cli.create_count, 1)
        self.assertEqual(len(self.cli.records[PRIVATE]), 1)
        task = self.cli.records[PRIVATE][0]
        self.assertIn(asset['download_url'], task['description'])
        self.assertEqual(task['assignee_id'], PRIVATE_INTAKE)
        self.assertNotIn('create_pending', self.make().state['mappings'][SOURCE])

    def test_snapshot_attachments_are_signed_and_legacy_links_repaired_once(self):
        from test_source_attachments import source_fixture, signed_url
        source, asset = source_fixture()
        self.cli.records[TEAM][0].update(attachments=source['attachments'],
                                       description='![image](' + asset['markdown_url'] + ')')
        self.cycle()
        task = self.cli.records[PRIVATE][0]
        self.assertIn(asset['download_url'], task['description'])
        self.assertNotIn(asset['markdown_url'], task['description'])
        self.intake_dispatch()
        task['description'] = task['description'].replace(asset['download_url'], asset['markdown_url'])
        before = task['description']
        context = task['metadata']['bridge_context']
        self.make().cycle(dry_run=True)
        self.assertEqual(task['description'], before)
        self.cycle()
        self.assertEqual(task['description'], before.replace(asset['markdown_url'], asset['download_url']))
        self.assertEqual(task['metadata']['bridge_context'], context)
        calls = len(self.cli.calls)
        self.cycle()
        self.assertFalse(any(args[:2] == ['issue', 'update'] for _, args, _ in self.cli.calls[calls:]))
        # Signing rotation is transport metadata, not a source-scope change.
        asset['download_url'] = signed_url(asset['url'], 4102444900)
        self.cycle()
        self.assertNotIn(asset['download_url'], task['description'])
        task['description'] = task['description'].replace(signed_url(asset['url'], 4102444800),
                                                        signed_url(asset['url'], 1))
        self.cycle()
        self.assertIn(asset['download_url'], task['description'])

    def test_attachment_refresh_blocks_concurrent_edits_and_checks_readback(self):
        from test_source_attachments import source_fixture
        source, asset = source_fixture()
        self.cli.records[TEAM][0].update(attachments=source['attachments'],
                                       description='![image](' + asset['markdown_url'] + ')')
        self.cycle()
        worker = self.make()
        task = self.cli.records[PRIVATE][0]
        task['description'] = task['description'].replace(asset['download_url'], asset['markdown_url'])
        stale = copy.deepcopy(task)
        task['description'] += '\nConcurrent human edit'
        e = worker.state['mappings'][SOURCE]
        with self.assertRaisesRegex(bridge.BridgeError, 'changed before attachment'):
            worker.refresh_source_attachments(self.cli.records[TEAM][0], e, stale)
        original = self.cli.call

        def lost_update(workspace, args, body=None, raw=False):
            if args[:2] == ['issue', 'update']:
                return copy.deepcopy(task)
            return original(workspace, args, body, raw)

        with patch.object(self.cli, 'call', side_effect=lost_update):
            with self.assertRaisesRegex(bridge.BridgeError, 'refresh read-back failed'):
                worker.refresh_source_attachments(self.cli.records[TEAM][0], e, copy.deepcopy(task))

    def test_private_intake_can_ask_question_before_squad_dispatch(self):
        self.cycle()
        self.cli.add('BRIDGE_UPDATE: {"kind":"question","message":"Clarify target format?"}', author=PRIVATE_INTAKE, stamp='2026-12-06T10:01:00Z')
        self.cli.now = '2026-12-06T10:02:00Z'
        self.cycle()
        self.assertEqual(self.cli.issue_comments[SOURCE][-1]['content'], 'Clarify target format?')
        self.cli.add('CSV only', MEMBER, SOURCE, '2026-12-06T10:03:00Z', human=True)
        self.cli.now = '2026-12-06T10:04:00Z'
        self.cycle()
        self.assertIn('CSV only', self.cli.issue_comments[MIRROR][-1]['content'])
        self.intake_dispatch('development')
        self.cycle()
        self.assertEqual(self.make().state['mappings'][SOURCE]['phase'], 'assigned')

    def test_unauthorized_or_hint_mismatched_intake_dispatch_is_held(self):
        self.cli.records[TEAM][0]['metadata'] = {'bridge_route_hint': 'bug_fix'}
        self.cycle()
        task = self.cli.records[PRIVATE][0]
        task['assignee_type'] = 'squad'
        task['assignee_id'] = self.config['routes']['development']['squad_id']
        with self.assertRaisesRegex(bridge.BridgeError, 'bridge_route_hint'):
            self.cycle()

    def test_external_label_is_classification_and_cannot_bypass_intake_or_gates(self):
        self.cli.records[TEAM][0]['labels'].append({'name': 'external'})
        self.cycle()
        task = self.cli.records[PRIVATE][0]
        self.assertEqual(task['assignee_id'], PRIVATE_INTAKE)
        self.assertNotIn('external', self.make().state['mappings'][SOURCE])
        self.intake_dispatch('development')
        self.cycle()
        task['metadata']['bridge_delivery'] = json.dumps(dict(mode='external', g0_ref=SOURCE))
        task['status'] = 'done'
        result = self.cli.add('BRIDGE_RESULT: External work confirmed complete.')
        with self.assertRaisesRegex(bridge.BridgeError, 'only internal'):
            self.make().gates(SOURCE, self.make().state['mappings'][SOURCE], task, [result], [], result)
        self.assertNotEqual(self.cli.records[TEAM][0]['status'], 'done')

    def test_midflight_external_label_does_not_switch_mode_or_skip_intake(self):
        self.cycle()
        self.cli.records[TEAM][0]['labels'].append({'name': 'external'})
        calls = len(self.cli.calls)
        self.cycle()
        self.assertEqual(self.cli.records[PRIVATE][0]['assignee_id'], PRIVATE_INTAKE)
        self.assertNotIn('mode_change', self.make().state['mappings'][SOURCE])
        self.assertFalse(any(args[:3] == ['issue', 'comment', 'add'] for _, args, _ in self.cli.calls[calls:]))
        self.intake_dispatch('development')
        self.cycle()
        self.assertEqual(self.make().state['mappings'][SOURCE]['phase'], 'assigned')

    def test_retired_external_journals_never_replay_resume_or_complete(self):
        self.cycle()
        self.intake_dispatch('development')
        self.cycle()
        original = self.make().state
        for change in ({'external': True}, {'mode_change': {'body': 'Legacy handoff intent'}}):
            with self.subTest(change=change):
                worker = self.make()
                worker.state = copy.deepcopy(original)
                worker.state['mappings'][SOURCE].update(change)
                worker.save()
                before = self.runtime.joinpath('state.json').read_bytes()
                calls = len(self.cli.calls)
                self.cycle()
                self.assertEqual(self.runtime.joinpath('state.json').read_bytes(), before)
                self.assertFalse(any(args[:1] == ['issue'] and args[1] not in ('get', 'list')
                                     for _, args, _ in self.cli.calls[calls:]))
                self.assertEqual(self.cli.create_count, 1)
                self.assertNotEqual(self.cli.records[TEAM][0]['status'], 'done')

    def test_retired_external_metadata_is_retained_without_writes(self):
        self.cycle()
        self.intake_dispatch('development')
        self.cycle()
        task = self.cli.records[PRIVATE][0]
        for metadata in ({'external_execution': '{}'},
                         {'bridge_delivery': json.dumps({'mode': 'external'})}):
            with self.subTest(metadata=metadata):
                task['metadata'] = dict(bridge_source_id=SOURCE, **metadata)
                task['status'] = 'done'
                self.cli.add('BRIDGE_RESULT: Historical external completion.')
                before = copy.deepcopy(task)
                calls = len(self.cli.calls)
                self.cycle()
                self.assertEqual(task, before)
                self.assertFalse(any(args[:1] == ['issue'] and args[1] not in ('get', 'list')
                                     for _, args, _ in self.cli.calls[calls:]))
                self.assertNotEqual(self.cli.records[TEAM][0]['status'], 'done')

    def test_external_completion_text_is_not_internal_acceptance(self):
        import single_task
        self.assertFalse(single_task.accepted('外部已完成'))
        self.assertFalse(single_task.accepted('External work is complete'))
        self.assertFalse(single_task.selected_approval('1', 'Please choose:\n1. External work is complete\n2. Wait', 'g4'))

    def test_retired_external_uncertain_create_is_not_retried_or_dispatched(self):
        self.cli.uncertain_create = True
        with self.assertRaises(bridge.BridgeError):
            self.cycle()
        worker = self.make()
        worker.state['mappings'][SOURCE]['external'] = True
        worker.save()
        before = self.runtime.joinpath('state.json').read_bytes()
        self.cycle()
        self.assertEqual(self.runtime.joinpath('state.json').read_bytes(), before)
        self.assertEqual(self.cli.create_count, 1)
        self.assertFalse(self.cli.records[PRIVATE][0].get('assignee_id'))

    def test_mirror_packages_do_not_ship_external_protocol(self):
        import mirror_intake_skill
        for language in ('zh_CN', 'en_US'):
            with self.subTest(language=language):
                content, files = mirror_intake_skill.payload(language, bridge)
                bundled = '\n'.join([content, *files.values()])
                self.assertNotIn('EXTERNAL_IMPLEMENTATION', bundled)
                self.assertNotIn('SKIPPED_EXTERNAL', bundled)
                self.assertNotIn('"mode":"external"', bundled)
                self.assertNotIn('references/external-implementation.md', files)

    def test_lost_create_response_recovers_same_issue_without_duplicate(self):
        self.cli.uncertain_create = True
        with self.assertRaises(bridge.BridgeError):
            self.cycle()
        self.cycle()
        self.assertEqual(self.cli.create_count, 1)
        self.assertEqual(self.make().state['mappings'][SOURCE]['mirror_id'], MIRROR)

    def test_old_internal_create_intent_recovers_with_external_false_binding(self):
        self.cli.uncertain_create = True
        with self.assertRaises(bridge.BridgeError):
            self.cycle()
        task = self.cli.records[PRIVATE][0]
        lines = task['description'].splitlines(True)
        binding = json.loads(lines[2])
        binding['external'] = False
        lines[2] = json.dumps(binding) + '\n'
        task['description'] = ''.join(lines)
        self.cycle()
        self.assertEqual(self.cli.create_count, 1)
        self.assertEqual(task['assignee_id'], PRIVATE_INTAKE)

    def test_external_classification_with_real_internal_evidence_completes(self):
        self.cli.records[TEAM][0]['labels'].append({'name': 'external'})
        self.ready()
        self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'done')

    def test_external_label_without_enrollment_never_creates_a_mirror(self):
        self.cli.records[TEAM][0]['labels'] = [{'name': 'external'}]
        self.cycle()
        self.assertEqual(self.cli.create_count, 0)
        self.assertFalse(self.runtime.exists())

    def test_uncertain_create_not_found_never_creates_again(self):
        self.cli.uncertain_create = True
        with self.assertRaises(bridge.BridgeError):
            self.cycle()
        self.cli.records[PRIVATE] = []
        with self.assertRaisesRegex(bridge.BridgeError, 'uncertain'):
            self.cycle()
        self.assertEqual(self.cli.create_count, 1)

    def test_full_return_requires_verified_delivery_and_human_acceptance(self):
        self.ready()
        self.cycle()
        self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'done')
        self.assertEqual(self.make().state['mappings'][SOURCE]['phase'], 'synced')
        finals = [x for x in self.cli.issue_comments[SOURCE] if x.get('content', '').removeprefix('/note\n').startswith('Bridge completion summary')]
        self.assertEqual(len(finals), 1)

    def test_missing_gates_done_alone_never_completes_source(self):
        self.cycle()
        self.intake_dispatch('development')
        self.cycle()
        self.cli.records[PRIVATE][0]['status'] = 'done'
        self.cli.add('BRIDGE_RESULT: Producer says completed.')
        with self.assertRaisesRegex(bridge.BridgeError, 'bridge_delivery'):
            self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'in_progress')

    def test_producer_cannot_approve_own_verification(self):
        task, receipt = self.ready()
        receipt['producer_ref'] = receipt['verified_ref']
        task['metadata']['bridge_delivery'] = json.dumps(receipt)
        with self.assertRaisesRegex(bridge.BridgeError, 'independent'):
            self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'in_progress')

    def test_done_progress_only_requests_one_private_repair_then_auto_completes(self):
        self.cycle()
        self.intake_dispatch()
        self.cycle()
        task = self.cli.records[PRIVATE][0]
        task['status'] = 'done'
        self.cli.add('BRIDGE_UPDATE: progress\n\nWork completed.')
        self.cli.now = '2026-12-06T10:04:00Z'
        self.cycle()
        self.cycle()
        entry = self.make().state['mappings'][SOURCE]
        reminder = entry['completion_repair']
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'in_progress')
        rows = self.cli.issue_comments[MIRROR]
        self.assertEqual(sum(x['content'].startswith('Bridge completion repair') for x in rows), 1)
        self.assertIn('mention://agent/' + DEV_LEADER, reminder['body'])
        self.assertFalse(any('Bridge completion repair' in x['content'] for x in self.cli.issue_comments[SOURCE]))
        producer = self.cli.add('Actual execution evidence', PRODUCER, stamp='2026-12-06T10:05:00Z')
        verified = self.cli.add('BRIDGE_VERIFIED: PASS\nIndependent verification.', stamp='2026-12-06T10:06:00Z')
        task['metadata']['bridge_delivery'] = json.dumps(dict(
            mode='internal', g0_ref=SOURCE, producer_ref=producer['id'], verified_ref=verified['id']))
        self.cli.add('BRIDGE_RESULT: Verified remote delivery.', stamp='2026-12-06T10:07:00Z')
        self.cli.now = '2026-12-06T10:08:00Z'
        self.cycle()
        self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'done')
        self.assertEqual(self.make().state['mappings'][SOURCE]['phase'], 'synced')
        self.assertEqual(sum(x['content'].startswith('Bridge completion repair') for x in rows), 1)

    def test_completion_repair_lost_response_reuses_persisted_body_and_key(self):
        self.cycle()
        self.intake_dispatch()
        self.cycle()
        self.cli.records[PRIVATE][0]['status'] = 'done'
        self.cli.lose_next = True
        with self.assertRaisesRegex(bridge.BridgeError, 'response lost'):
            self.cycle()
        intent = copy.deepcopy(self.make().state['mappings'][SOURCE]['completion_repair'])
        self.assertNotIn('returned_id', intent)
        self.cycle()
        self.cycle()
        calls = [(args, body) for workspace, args, body in self.cli.calls
                 if workspace == PRIVATE and args[:3] == ['issue', 'comment', 'add']
                 and body.startswith('Bridge completion repair')]
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0], calls[1])
        self.assertEqual(self.make().state['mappings'][SOURCE]['completion_repair']['body'], intent['body'])
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'in_progress')

    def test_repair_reminder_does_not_invalidate_existing_human_g4(self):
        task, receipt = self.ready()
        self.cli.issue_comments[MIRROR] = [x for x in self.cli.issue_comments[MIRROR]
                                          if not x['content'].startswith('BRIDGE_RESULT:')]
        self.cli.now = '2026-12-06T10:08:00Z'
        self.cycle()
        repair_id = self.make().state['mappings'][SOURCE]['completion_repair']['returned_id']
        self.cli.add('BRIDGE_RESULT: Verified and accepted delivery.', stamp='2026-12-06T10:09:00Z')
        task['metadata']['bridge_delivery'] = json.dumps(dict(receipt, g4_ref=repair_id))
        with self.assertRaisesRegex(bridge.BridgeError, 'repair reminder is not approval'):
            self.cycle()
        task['metadata']['bridge_delivery'] = json.dumps(receipt)
        self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'done')

    def test_invalid_delivery_requests_only_one_repair_and_keeps_gates_blocking(self):
        task, receipt = self.ready()
        task['metadata'].pop('bridge_delivery')
        for _ in range(2):
            with self.assertRaisesRegex(bridge.BridgeError, 'bridge_delivery'):
                self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'in_progress')
        self.assertEqual(sum(x['content'].startswith('Bridge completion repair')
                             for x in self.cli.issue_comments[MIRROR]), 1)

    def test_newer_member_reply_invalidates_earlier_acceptance(self):
        self.ready()
        self.cli.add('Please change the delivered scope', MEMBER, SOURCE, '2026-12-06T10:09:00Z', human=True)
        self.cli.now = '2026-12-06T10:10:00Z'
        with self.assertRaisesRegex(bridge.BridgeError, 'renewed acceptance'):
            self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'in_progress')

    def test_scope_ownership_and_preflight_tampering_block_writes(self):
        self.cycle()
        self.intake_dispatch('development')
        self.cycle()
        self.cli.documents[next(iter(self.cli.documents))]['content'] += '\nTampered'
        with self.assertRaisesRegex(bridge.BridgeError, 'preflight'):
            self.cycle()

    def test_dry_run_has_no_local_or_remote_writes(self):
        self.make().cycle(dry_run=True)
        self.assertFalse(self.runtime.exists())
        self.assertEqual(self.cli.create_count, 0)

    def stable_worker(self):
        self.cycle()
        self.intake_dispatch()
        worker = self.make()
        worker.cycle()  # Observe intake -> Squad and journal the transition.
        worker.cycle()  # Establish a baseline only after a successful full pass.
        return worker

    def test_unchanged_poll_only_reads_both_issues_and_comments_without_writes(self):
        worker = self.stable_worker()
        before = worker.state_path.read_bytes()
        baseline = worker._change_probe[SOURCE]
        start = len(self.cli.calls)
        with patch.object(worker, 'validate', wraps=worker.validate) as validate:
            worker.cycle()
            validate.assert_not_called()
        calls = self.cli.calls[start:]
        self.assertEqual(len(calls), 4)
        self.assertEqual(sum(args[:2] == ['issue', 'get'] for _, args, _ in calls), 2)
        self.assertEqual(sum(args[:3] == ['issue', 'comment', 'list'] for _, args, _ in calls), 2)
        self.assertEqual(worker.state_path.read_bytes(), before)
        self.assertEqual(worker._change_probe[SOURCE], baseline)

    def test_probe_detects_new_comments_on_both_sides_without_issue_timestamp_changes(self):
        worker = self.stable_worker()
        public = self.cli.add('Please check the next step', MEMBER, SOURCE, human=True)
        private = self.cli.add('BRIDGE_UPDATE: progress\n\nWork continues.')
        with patch.object(worker, 'validate', wraps=worker.validate) as validate:
            worker.cycle()
            self.assertGreater(validate.call_count, 0)
        entry = worker.state['mappings'][SOURCE]
        self.assertTrue(entry['inbound'][public['id']]['returned_id'])
        self.assertTrue(entry['outbound'][private['id']]['returned_id'])

    def test_probe_detects_same_id_comment_edits_and_deletions(self):
        self.cli.add('Unrelated private note', PRODUCER)
        worker = self.stable_worker()
        for change in ('edit', 'delete'):
            with self.subTest(change=change):
                if change == 'edit':
                    self.cli.issue_comments[MIRROR][0]['content'] = 'Edited without a timestamp bump'
                else:
                    self.cli.issue_comments[MIRROR] = []
                with patch.object(worker, 'validate', wraps=worker.validate) as validate:
                    worker.cycle()
                    validate.assert_called_once()

    def test_probe_scope_change_blocks_and_failed_probe_cannot_seed_an_idle_cache(self):
        worker = self.stable_worker()
        source = self.cli.records[TEAM][0]
        original_description = source['description']
        source['description'] += '\nChanged scope'
        with self.assertRaisesRegex(bridge.BridgeError, 'scope changed'):
            worker.cycle()
        self.assertFalse(worker._change_probe)
        source['description'] = original_description
        worker.cycle()
        original = self.cli.call

        def fail(workspace, args, body=None, raw=False):
            if args[:3] == ['issue', 'comment', 'list']:
                raise bridge.BridgeError('Temporary comment probe failure')
            return original(workspace, args, body, raw)

        with patch.object(self.cli, 'call', side_effect=fail):
            with self.assertRaisesRegex(bridge.BridgeError, 'Temporary comment probe failure'):
                worker.cycle()
        self.assertFalse(worker._change_probe)
        with patch.object(worker, 'validate', wraps=worker.validate) as validate:
            worker.cycle()
            validate.assert_called_once()

    def test_periodic_full_check_and_explicit_invalidation_detect_binding_drift(self):
        for trigger in ('deadline', 'flush', 'restart'):
            with self.subTest(trigger=trigger):
                worker = self.stable_worker() if trigger == 'deadline' else self.make()
                if trigger != 'deadline':
                    worker.cycle()
                    worker.cycle()
                actor = next(x for x in self.cli.agents if x['id'] == PRIVATE_INTAKE)
                original = actor['instructions']
                actor['instructions'] = 'Unowned instructions'
                if trigger == 'deadline':
                    fingerprint, checked = worker._change_probe[SOURCE]
                    worker._change_probe[SOURCE] = (fingerprint, checked - 301)
                elif trigger == 'flush':
                    worker.invalidate_change_probe()
                else:
                    worker = self.make()
                with self.assertRaisesRegex(bridge.BridgeError, 'ownership'):
                    worker.cycle()
                actor['instructions'] = original

    def test_pending_event_is_retried_instead_of_skipped(self):
        worker = self.stable_worker()
        row = self.cli.add('Please check the next step', MEMBER, SOURCE, human=True)
        worker.cycle()
        entry = worker.state['mappings'][SOURCE]
        entry['inbound'][row['id']].pop('returned_id')
        start = len(self.cli.calls)
        worker.cycle()
        self.assertTrue(entry['inbound'][row['id']]['returned_id'])
        self.assertTrue(any(args[:3] == ['issue', 'comment', 'add']
                            for _, args, _ in self.cli.calls[start:]))

    def test_changed_comment_still_requires_fresh_identity_before_forwarding(self):
        worker = self.stable_worker()
        self.cli.add('Please continue', MEMBER, SOURCE, human=True)
        actor = next(x for x in self.cli.agents if x['id'] == PRIVATE_INTAKE)
        actor['instructions'] = 'Unowned instructions'
        start = len(self.cli.calls)
        with self.assertRaisesRegex(bridge.BridgeError, 'ownership'):
            worker.cycle()
        self.assertFalse(any(args[:3] == ['issue', 'comment', 'add']
                             for _, args, _ in self.cli.calls[start:]))

    def test_changed_mirror_binding_is_not_hidden_by_the_probe(self):
        worker = self.stable_worker()
        self.cli.records[PRIVATE][0]['metadata']['bridge_source_id'] = PRODUCER
        with self.assertRaisesRegex(bridge.BridgeError, 'source index'):
            worker.cycle()
        self.assertFalse(worker._change_probe)

    def test_attachment_deadline_bypasses_an_otherwise_unchanged_probe(self):
        from test_source_attachments import source_fixture
        source, asset = source_fixture()
        self.cli.records[TEAM][0].update(attachments=source['attachments'],
                                       description='![image](' + asset['markdown_url'] + ')')
        worker = self.stable_worker()
        with patch('source_attachments.time.time', return_value=4102444601):
            with patch.object(worker, 'validate', wraps=worker.validate) as validate:
                worker.cycle()
                validate.assert_called_once()

    def test_validation_reads_are_bounded_parallel_and_deduplicate_shared_leader(self):
        original = self.cli.call
        barrier = threading.Barrier(4, timeout=5)
        lock = threading.Lock()
        active = peak = started = 0
        reads = []

        def call(workspace, args, body=None, raw=False):
            nonlocal active, peak, started
            with lock:
                active += 1
                peak = max(peak, active)
                started += 1
                first_batch = started <= 4
                reads.append((workspace, tuple(args)))
            try:
                if first_batch:
                    barrier.wait()
                return original(workspace, args, body, raw)
            finally:
                with lock:
                    active -= 1

        self.config['routes']['bug_fix']['leader_id'] = DEV_LEADER
        self.cli.squads[1]['leader_id'] = DEV_LEADER
        self.cli.call = call
        self.make().validate()
        self.assertEqual(peak, 4)
        self.assertEqual(reads.count((PRIVATE, ('agent', 'get', DEV_LEADER))), 1)
        self.assertFalse(self.runtime.exists())

    def test_validation_snapshot_is_fresh_and_failed_reads_block_dispatch(self):
        worker = self.make()
        worker.validate()
        self.cli.profile['id'] = PRODUCER
        with self.assertRaisesRegex(bridge.BridgeError, 'Authenticated member differs'):
            worker.cycle()
        self.assertEqual(self.cli.create_count, 0)
        self.cli.profile['id'] = MEMBER
        original = self.cli.call

        def failed(workspace, args, body=None, raw=False):
            if args[:2] == ['squad', 'get']:
                raise bridge.BridgeError('Validation read unavailable')
            return original(workspace, args, body, raw)

        self.cli.call = failed
        with self.assertRaisesRegex(bridge.BridgeError, 'Validation read unavailable'):
            worker.cycle()
        self.assertEqual(self.cli.create_count, 0)
        self.assertFalse(any(args[:3] == ['issue', 'comment', 'add'] for _, args, _ in self.cli.calls))

    def test_legacy_intake_storage_instructions_block_before_task_creation(self):
        actor = next(x for x in self.cli.agents if x['id'] == PRIVATE_INTAKE)
        actor['instructions'] = actor['instructions'].replace('bridge_context', 'legacy_context')
        with self.assertRaisesRegex(bridge.BridgeError, 'sync both before dispatch'):
            self.cycle()
        self.assertEqual(self.cli.create_count, 0)

    def test_legacy_intake_storage_skill_blocks_before_task_creation(self):
        self.cli.private_skills[PRIVATE_SKILL]['content'] = self.cli.private_skills[PRIVATE_SKILL]['content'].replace('doc get', 'legacy get')
        with self.assertRaisesRegex(bridge.BridgeError, 'sync both before dispatch'):
            self.cycle()
        self.assertEqual(self.cli.create_count, 0)

    def test_legacy_raw_document_readers_block_in_both_languages_until_synced(self):
        import private_intake
        import mirror_intake_skill
        actor = next(x for x in self.cli.agents if x['id'] == PRIVATE_INTAKE)
        skill = self.cli.private_skills[PRIVATE_SKILL]
        for language in ('zh_CN', 'en_US'):
            instructions = private_intake.template_instructions(language, bridge)
            content, _ = mirror_intake_skill.payload(language, bridge)
            for target in ('instructions', 'skill'):
                with self.subTest(language=language, target=target):
                    actor['instructions'], skill['content'] = instructions, content
                    # Reconstruct the pre-JSON readers by removing only the new
                    # decoding paragraph; keep the real legacy doc get/hash rules.
                    text = instructions if target == 'instructions' else content
                    legacy = '\n'.join(line for line in text.split('\n')
                                       if 'JSON 代码块' not in line and 'JSON code-block documents' not in line)
                    self.assertNotEqual(legacy, text)
                    self.assertIn('bridge_context', legacy)
                    self.assertIn('doc get', legacy)
                    self.assertIn('SHA-256', legacy)
                    if target == 'instructions':
                        actor['instructions'] = legacy
                    else:
                        skill['content'] = legacy
                    with self.assertRaisesRegex(bridge.BridgeError, 'sync both before dispatch'):
                        self.cycle()
                    self.assertEqual(self.cli.create_count, 0)
                    self.assertFalse(self.runtime.exists())
            actor['instructions'], skill['content'] = instructions, content
            private_intake.validate(self.cli, self.config, bridge)
        self.cycle()
        self.assertEqual(self.cli.create_count, 1)
        self.assertEqual(self.cli.records[PRIVATE][0]['assignee_id'], PRIVATE_INTAKE)

    def test_bug_with_external_classification_still_uses_private_intake(self):
        self.cli.records[TEAM][0]['type'] = 'bug'
        self.cli.records[TEAM][0]['labels'].append({'name': 'external'})
        self.cycle()
        task = self.cli.records[PRIVATE][0]
        self.assertEqual(task['assignee_id'], PRIVATE_INTAKE)
        self.intake_dispatch('bug_fix')
        self.cycle()
        self.assertEqual(self.make().state['mappings'][SOURCE]['route'], 'bug_fix')
        self.assertEqual(self.cli.create_count, 1)

    def test_ownership_retarget_and_source_scope_edit_are_held(self):
        self.cycle()
        self.intake_dispatch('development')
        self.cycle()
        task = self.cli.records[PRIVATE][0]
        task['assignee_id'] = self.config['routes']['bug_fix']['squad_id']
        with self.assertRaisesRegex(bridge.BridgeError, 'ownership'):
            self.cycle()
        task['assignee_id'] = self.config['routes']['development']['squad_id']
        self.cli.records[TEAM][0]['description'] = 'Changed requirements'
        with self.assertRaisesRegex(bridge.BridgeError, 'scope changed'):
            self.cycle()

    def test_missing_human_g0_cannot_be_invented_in_metadata(self):
        task, receipt = self.ready()
        receipt['g0_ref'] = 'scope was probably approved'
        task['metadata']['bridge_delivery'] = json.dumps(receipt)
        with self.assertRaisesRegex(bridge.BridgeError, 'G0/G4'):
            self.cycle()

    def test_default_g0_is_auto_approved_with_source_uuid(self):
        self.cli.records[TEAM][0]['description'] = 'Plain requirement without any scope approval marker'
        self.ready()
        self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'done')

    def test_unrelated_uuid_cannot_satisfy_g0_gate(self):
        task, receipt = self.ready()
        receipt['g0_ref'] = str(bridge.uuid.UUID(int=9999))
        task['metadata']['bridge_delivery'] = json.dumps(receipt)
        with self.assertRaisesRegex(bridge.BridgeError, 'G0'):
            self.cycle()
        self.assertNotEqual(self.cli.records[TEAM][0]['status'], 'done')

    def test_internal_auto_g4_completes_after_independent_verification_without_human_wait(self):
        self.cli.records[TEAM][0]['description'] = 'Plain requirement'
        self.cycle()
        self.intake_dispatch('development')
        self.cycle()
        task = self.cli.records[PRIVATE][0]
        producer = self.cli.add('Actual execution evidence', PRODUCER, stamp='2026-12-06T10:01:00Z')
        verified = self.cli.add('BRIDGE_VERIFIED: PASS\nAll ACs objectively verified.', stamp='2026-12-06T10:02:00Z')
        receipt = dict(mode='internal', g0_ref=SOURCE, producer_ref=producer['id'], verified_ref=verified['id'])
        task['metadata']['bridge_delivery'] = json.dumps(receipt)
        self.cli.add('BRIDGE_RESULT: PR opened and all ACs independently verified.', stamp='2026-12-06T10:03:00Z')
        task['status'] = 'done'
        self.cli.now = '2026-12-06T10:04:00Z'
        self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'done')
        finals = [x for x in self.cli.issue_comments[SOURCE]
                  if x.get('content', '').startswith('Bridge completion summary (independent verification passed):')]
        self.assertEqual(len(finals), 1)

    def test_internal_auto_g4_still_blocks_without_independent_verification(self):
        self.cycle()
        self.intake_dispatch('development')
        self.cycle()
        task = self.cli.records[PRIVATE][0]
        producer = self.cli.add('Actual execution evidence', PRODUCER, stamp='2026-12-06T10:01:00Z')
        receipt = dict(mode='internal', g0_ref=SOURCE, producer_ref=producer['id'], verified_ref=producer['id'])
        task['metadata']['bridge_delivery'] = json.dumps(receipt)
        self.cli.add('BRIDGE_RESULT: Trying to skip independent verification.', stamp='2026-12-06T10:03:00Z')
        task['status'] = 'done'
        with self.assertRaisesRegex(bridge.BridgeError, 'independent verification'):
            self.cycle()
        self.assertNotEqual(self.cli.records[TEAM][0]['status'], 'done')

    def test_internal_auto_g4_holds_when_newer_direct_private_member_comment_arrives(self):
        self.cli.records[TEAM][0]['description'] = 'Plain requirement'
        self.cycle()
        self.intake_dispatch('development')
        self.cycle()
        task = self.cli.records[PRIVATE][0]
        producer = self.cli.add('Actual execution evidence', PRODUCER, stamp='2026-12-06T10:01:00Z')
        verified = self.cli.add('BRIDGE_VERIFIED: PASS\nAll ACs objectively verified.', stamp='2026-12-06T10:02:00Z')
        receipt = dict(mode='internal', g0_ref=SOURCE, producer_ref=producer['id'], verified_ref=verified['id'])
        task['metadata']['bridge_delivery'] = json.dumps(receipt)
        self.cli.add('BRIDGE_RESULT: PR opened and all ACs independently verified.', stamp='2026-12-06T10:03:00Z')
        self.cli.add('Wait, hold on before closing this task.', MEMBER, human=True, stamp='2026-12-06T10:03:30Z')
        task['status'] = 'done'
        with self.assertRaisesRegex(bridge.BridgeError, 'latest member reply'):
            self.cycle()
        self.assertNotEqual(self.cli.records[TEAM][0]['status'], 'done')

    def test_lost_final_comment_response_retries_without_duplicate(self):
        self.ready()
        self.cli.lose_next = True
        with self.assertRaises(bridge.BridgeError):
            self.cycle()
        self.cycle()
        self.cycle()
        self.assertEqual(sum(x.get('content', '').removeprefix('/note\n').startswith('Bridge completion summary')
                             for x in self.cli.issue_comments[SOURCE]), 1)

    def test_same_private_task_accepts_actual_human_g4_without_relay(self):
        self.ready(private_g4=True)
        self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'done')

    def test_quotes_examples_and_vague_replies_do_not_sign_human_gates(self):
        from single_task import accepted, scope_approved
        for text in ('> 验收通过', '```text\n验收通过\n```', '请回复“验收通过”', '好，继续', '暂不验收，下面是验收通过示例',
                     '验收通过后再通知我', '验收通过，前提是先修复错误', '外部已完成，但还要修复', 'Acceptance approved provided that tests pass'):
            self.assertFalse(accepted(text), text)
        for text in ('> G0_APPROVED: example', '```\nG0_APPROVED: example\n```', '请说“确认范围”', '不同意实施', '确认范围后才可实施', 'G0_APPROVED: PENDING'):
            self.assertFalse(scope_approved(text), text)

    def test_explicit_option_replies_complete_private_and_forwarded_gates(self):
        for private in (True, False):
            with self.subTest(private=private):
                self.setUp()
                self.cycle()
                self.intake_dispatch('development')
                self.cycle()
                self.cli.add('BRIDGE_UPDATE: {bad json', stamp='2026-12-06T10:00:01Z')
                self.cli.add('BRIDGE_UPDATE: question\nSee mention://issue/' + MIRROR,
                             stamp='2026-12-06T10:00:02Z')
                self.cycle()
                self.cli.add('BRIDGE_UPDATE: blocked\n请回复选项编号：\n'
                             '1. 在最新 dev 上补充回归覆盖并修复离开房间取消预占保护\n'
                             '2. 暂停，等待日志', stamp='2026-12-06T10:00:10Z')
                self.cycle()
                g0 = self.cli.add('1 在最新 dev 上补充回归覆盖并修复离开房间取消预占保护', MEMBER,
                                  MIRROR if private else SOURCE, '2026-12-06T10:00:20Z', human=True)
                self.cycle()
                producer = self.cli.add('Actual evidence', PRODUCER, stamp='2026-12-06T10:01:00Z')
                verified = self.cli.add('BRIDGE_VERIFIED: PASS\nIndependent checks.', stamp='2026-12-06T10:02:00Z')
                self.cli.add('BRIDGE_UPDATE: {bad json', stamp='2026-12-06T10:02:10Z')
                self.cli.add('BRIDGE_UPDATE: question\nSee mention://issue/' + MIRROR,
                             stamp='2026-12-06T10:02:20Z')
                self.cycle()
                ready = self.cli.add('BRIDGE_UPDATE: question\n请任选一项回复：\n'
                                     '1. **验收通过，同意合入** — 合入 PR。\n'
                                     '2. **验收通过，由我自行合入** — 人工接管。', stamp='2026-12-06T10:03:00Z')
                self.cli.now = '2026-12-06T10:04:00Z'
                self.cycle()
                g4 = self.cli.add('1', MEMBER, MIRROR if private else SOURCE, '2026-12-06T10:05:00Z', human=True)
                self.cli.add('BRIDGE_UPDATE: {bad json', stamp='2026-12-06T10:05:10Z')
                self.cycle()
                inbound = self.make().state['mappings'][SOURCE]['inbound']
                receipt = dict(mode='internal', g0_ref=g0['id'] if private else inbound[g0['id']]['returned_id'],
                               producer_ref=producer['id'], verified_ref=verified['id'], ready_ref=ready['id'],
                               g4_ref=g4['id'] if private else inbound[g4['id']]['returned_id'])
                task = self.cli.records[PRIVATE][0]
                task['metadata']['bridge_delivery'] = json.dumps(receipt)
                self.cli.add('BRIDGE_RESULT: Delivered.', stamp='2026-12-06T10:07:00Z')
                task['status'] = 'done'
                self.cycle()
                self.assertEqual(self.cli.records[TEAM][0]['status'], 'done')

    def test_choice_parser_rejects_ambiguous_conditional_and_nonapproval_options(self):
        from single_task import selected_approval
        question = '请回复选项编号：\n1. **验收通过，同意合入**\n2. 暂不验收，继续修复'
        for text in ('1', '选 1', '选择1', 'option 1', '1 验收通过，同意合入'):
            self.assertTrue(selected_approval(text, question, 'g4'), text)
        for text in ('确认', '0', '3', '1 或 2', '1，但还要修复', '> 1', '`1`', '"1"', '```\n1\n```', '2', '1\n暂不验收'):
            self.assertFalse(selected_approval(text, question, 'g4'), text)
        self.assertFalse(selected_approval('1', '1. 验收通过', 'g4'))
        self.assertFalse(selected_approval('1', question + '\n1. 同意验收', 'g4'))

    def test_choice_cannot_reuse_old_question_or_a_nonleader_question(self):
        task, receipt = self.ready(private_g4=True)
        rows = self.cli.issue_comments[MIRROR]
        approval = next(x for x in rows if x['id'] == receipt['g4_ref'])
        approval['content'] = '1'
        options = 'BRIDGE_UPDATE: question\n请回复编号：\n1. 验收通过，同意合入\n2. 暂不验收'
        ready = next(x for x in rows if x['id'] == receipt['ready_ref'])
        ready['content'] = options
        self.cli.add(options, PRODUCER, stamp='2026-12-06T10:04:30Z')
        b = self.make()
        e = b.state['mappings'][SOURCE]
        self.assertTrue(b.choice_approved(approval, rows, [], e, DEV_LEADER, 'g4', ready=ready))
        self.cli.add('BRIDGE_UPDATE: question\n请确认另一事项。', stamp='2026-12-06T10:04:40Z')
        self.assertFalse(b.choice_approved(approval, rows, [], e, DEV_LEADER, 'g4', ready=ready))

    def test_latest_visible_invalid_question_blocks_fallback_but_future_updates_do_not(self):
        for private in (True, False):
            with self.subTest(private=private):
                self.setUp()
                _, receipt = self.ready(private_g4=private)
                rows = self.cli.issue_comments[MIRROR]
                public = self.cli.issue_comments[SOURCE]
                approval = next(x for x in (rows if private else public)
                                if x['author_type'] == 'member' and x['content'] == '验收通过')
                approval['content'] = '1'
                ready = next(x for x in rows if x['id'] == receipt['ready_ref'])
                ready['content'] = 'BRIDGE_UPDATE: question\n请回复编号：\n1. 验收通过\n2. 暂不验收'
                blocker = self.cli.add('BRIDGE_UPDATE: question\nSee mention://issue/' + MIRROR,
                                       stamp='2026-12-06T10:04:30Z')
                worker = self.make()
                entry = worker.state['mappings'][SOURCE]
                entry['rejected_updates'] = {blocker['id']: {}}
                # A previously delivered question can later be edited and quarantined.
                posted = self.cli.add('Earlier delivered question', MEMBER, SOURCE,
                                      '2026-12-06T10:04:40Z', human=True)
                entry['outbound'][blocker['id']] = {'returned_id': posted['id']}
                for content in (blocker['content'], 'BRIDGE_UPDATE: {bad json'):
                    rows[-1]['content'] = content
                    self.assertFalse(worker.choice_approved(approval, rows, public, entry,
                                                            DEV_LEADER, 'g4', ready=ready))
                rows[-1]['created_at'] = '2026-12-06T10:06:00Z'
                public[-1]['created_at'] = '2026-12-06T10:06:00Z'
                self.assertTrue(worker.choice_approved(approval, rows, public, entry,
                                                       DEV_LEADER, 'g4', ready=ready))

    def test_legacy_runtime_identity_preserves_journal_and_idempotency_keys(self):
        from single_task import digest
        self.cycle()
        b = self.make()
        legacy = digest({k: v for k, v in self.config.items()
                         if k not in ('poll_seconds', 'timeout_seconds', 'cli_path')})
        b.state['identity'] = legacy
        b.save()
        restored = self.make()
        e = restored.state['mappings'][SOURCE]
        self.assertEqual(restored.key(SOURCE, e, 'outbound', 'final'),
                         digest([legacy, SOURCE, MIRROR, 'outbound', 'final']))
        self.assertEqual(restored._binding(self.cli.records[TEAM][0], e['route'])['config_identity'], legacy)
        self.assertEqual(json.loads(restored.state_path.read_text())['identity'], legacy)
        # Loading/status is read-only; an explicit save pins the stable identity.
        self.assertNotIn('config_identity', json.loads(restored.state_path.read_text()))
        self.config['runtime_id'] = str(bridge.uuid.UUID(int=9999))
        with self.assertRaisesRegex(bridge.BridgeError, 'identity mismatch'):
            self.make()
        restored.save()
        switched = self.make()
        self.assertEqual(switched.state['identity'], legacy)
        self.assertEqual(switched.key(SOURCE, e, 'outbound', 'final'),
                         digest([legacy, SOURCE, MIRROR, 'outbound', 'final']))
        self.config['routes']['development']['leader_id'] = str(bridge.uuid.UUID(int=9998))
        with self.assertRaisesRegex(bridge.BridgeError, 'identity mismatch'):
            self.make()

    def test_duplicate_managed_source_index_stops_existing_execution(self):
        self.cycle()
        duplicate = copy.deepcopy(self.cli.records[PRIVATE][0])
        duplicate['id'] = str(bridge.uuid.UUID(int=999))
        self.cli.records[PRIVATE].append(duplicate)
        with self.assertRaisesRegex(bridge.BridgeError, 'duplicated'):
            self.cycle()
        self.assertEqual(self.cli.create_count, 1)

    def test_structured_route_hint_is_pinned_and_unknown_hint_is_not_guessed(self):
        self.cli.records[TEAM][0]['metadata'] = {'bridge_route_hint': 'bug_fix'}
        self.cycle()
        self.assertEqual(self.make().state['mappings'][SOURCE]['route'], 'bug_fix')
        self.cli.records[TEAM][0]['metadata']['bridge_route_hint'] = 'development'
        with self.assertRaisesRegex(bridge.BridgeError, 'scope changed'):
            self.cycle()

    def test_private_identifiers_and_mentions_never_become_public_updates(self):
        self.cycle()
        self.intake_dispatch('development')
        self.cycle()
        rejected = self.cli.add('BRIDGE_UPDATE: ' + json.dumps({'kind': 'progress', 'message': 'See mention://issue/' + MIRROR}))
        self.cycle()
        self.assertFalse(self.cli.issue_comments.get(SOURCE))
        record = self.make().state['mappings'][SOURCE]['rejected_updates'][rejected['id']]
        self.assertNotIn('mention://', json.dumps(record))
        self.cli.add('BRIDGE_UPDATE: progress\nSafe progress continues.')
        self.cycle()
        self.assertEqual(self.cli.issue_comments[SOURCE][-1]['content'], 'Safe progress continues.')
        count = len(self.cli.issue_comments[SOURCE])
        self.cycle()
        self.assertEqual(len(self.cli.issue_comments[SOURCE]), count)

    def test_malformed_update_does_not_starve_member_replies(self):
        self.cycle()
        self.intake_dispatch('development')
        self.cycle()
        rejected = self.cli.add('BRIDGE_UPDATE: {bad json')
        reply = self.cli.add('Please continue.', MEMBER, SOURCE, '2026-12-06T10:01:00Z', human=True)
        self.cycle()
        entry = self.make().state['mappings'][SOURCE]
        self.assertIn(rejected['id'], entry['rejected_updates'])
        self.assertTrue(entry['inbound'][reply['id']]['returned_id'])
        self.assertFalse(self.make().choice_approved(reply, [rejected], [], entry, DEV_LEADER, 'g4'))

    def test_quarantined_acceptance_request_cannot_use_an_old_delivery_receipt(self):
        task, receipt = self.ready()
        ready = next(x for x in self.cli.issue_comments[MIRROR] if x['id'] == receipt['ready_ref'])
        ready['content'] = 'BRIDGE_UPDATE: question\nSee mention://issue/' + MIRROR
        with self.assertRaisesRegex(bridge.BridgeError, 'publicly delivered'):
            self.cycle()
        self.assertNotEqual(self.cli.records[TEAM][0]['status'], 'done')

    def test_multiline_markdown_bridge_update_relays_cleanly_and_satisfies_g4_gate(self):
        self.cycle()
        self.intake_dispatch('development')
        self.cycle()
        g0 = self.cli.add('确认范围，同意实施', MEMBER, SOURCE, '2026-12-06T10:00:30Z', human=True)
        self.cycle()
        g0_forwarded = self.make().state['mappings'][SOURCE]['inbound'][g0['id']]['returned_id']
        producer = self.cli.add('Fixed issue and ran tests.', PRODUCER, MIRROR, '2026-12-06T10:01:00Z')
        verified = self.cli.add('BRIDGE_VERIFIED: PASS\nIndependently repeated checks.', DEV_LEADER, MIRROR, '2026-12-06T10:02:00Z')
        markdown_body = '### 请确认验收\n问题已修复。\n\n> 回复：**验收通过**'
        ready = self.cli.add('BRIDGE_UPDATE: question\n\n' + markdown_body, DEV_LEADER, MIRROR, '2026-12-06T10:03:00Z')
        self.cycle()
        source_comments = self.cli.issue_comments.get(SOURCE, [])
        self.assertEqual(source_comments[-1]['content'], markdown_body)
        g4 = self.cli.add('验收通过', MEMBER, SOURCE, '2026-12-06T10:05:00Z', human=True)
        self.cycle()
        g4_forwarded = self.make().state['mappings'][SOURCE]['inbound'][g4['id']]['returned_id']
        task = self.cli.records[PRIVATE][0]
        task['metadata']['bridge_delivery'] = json.dumps({
            'mode': 'internal', 'g0_ref': g0_forwarded, 'producer_ref': producer['id'],
            'verified_ref': verified['id'], 'ready_ref': ready['id'], 'g4_ref': g4_forwarded})
        self.cli.add('BRIDGE_RESULT:\nDone after verification and human acceptance.', DEV_LEADER, MIRROR, '2026-12-06T10:06:00Z')
        task['status'] = 'done'
        self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'done')

    def test_malformed_or_unsafe_markdown_bridge_update_is_rejected(self):
        self.cycle()
        self.intake_dispatch('development')
        self.cycle()
        for bad in (
            'BRIDGE_UPDATE: question',
            'BRIDGE_UPDATE: question\n   \n',
            'BRIDGE_UPDATE: unknown\nHello',
            'BRIDGE_UPDATE: question\nSee mention://issue/' + MIRROR,
            'BRIDGE_UPDATE: progress\nBranch agent/frontenddev/' + self.cli.records[PRIVATE][0]['identifier'].lower(),
        ):
            self.cli.issue_comments[MIRROR] = []
            row = self.cli.add(bad, DEV_LEADER, MIRROR, '2026-12-06T10:03:00Z')
            with self.subTest(bad=bad):
                self.cycle()
                self.assertIn(row['id'], self.make().state['mappings'][SOURCE]['rejected_updates'])
            self.assertFalse(self.cli.issue_comments.get(SOURCE))

    def test_changed_login_blocks_dispatch_before_any_creation(self):
        self.cli.profile['id'] = PRODUCER
        with self.assertRaisesRegex(bridge.BridgeError, 'Authenticated member'):
            self.cycle()
        self.assertEqual(self.cli.create_count, 0)

    def test_partial_verification_report_is_not_a_delivery_pass(self):
        task, receipt = self.ready()
        row = next(x for x in self.cli.issue_comments[MIRROR] if x['id'] == receipt['verified_ref'])
        row['content'] = 'BRIDGE_VERIFIED: partial checks passed; awaiting remaining evidence'
        with self.assertRaisesRegex(bridge.BridgeError, 'independent verification'):
            self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'in_progress')

    def test_corrupt_or_untyped_gate_receipts_fail_closed(self):
        task, receipt = self.ready()
        for value in ([], dict(receipt, version=True), dict(receipt, g4_ref=[])):
            task['metadata']['bridge_delivery'] = json.dumps(value)
            with self.subTest(value=value), self.assertRaises(bridge.BridgeError):
                self.cycle()
            self.assertEqual(self.cli.records[TEAM][0]['status'], 'in_progress')

    def test_lost_final_response_persisted_on_server_is_reconciled_before_feedback_without_echo(self):
        for auto_g4 in (False, True):
            with self.subTest(auto_g4=auto_g4):
                self.setUp()
                if auto_g4:
                    self.cli.records[TEAM][0]['description'] = 'Plain requirement'
                    self.cycle()
                    self.intake_dispatch('development')
                    self.cycle()
                    task = self.cli.records[PRIVATE][0]
                    producer = self.cli.add('Actual execution evidence', PRODUCER, stamp='2026-12-06T10:01:00Z')
                    verified = self.cli.add('BRIDGE_VERIFIED: PASS\nAll ACs objectively verified.', stamp='2026-12-06T10:02:00Z')
                    task['metadata']['bridge_delivery'] = json.dumps(dict(
                        mode='internal', g0_ref=SOURCE, producer_ref=producer['id'], verified_ref=verified['id']))
                    self.cli.add('BRIDGE_RESULT: Auto-G4 verified delivery.', stamp='2026-12-06T10:03:00Z')
                    task['status'] = 'done'
                    self.cli.now = '2026-12-06T10:04:00Z'
                else:
                    self.ready()
                self.cli.lose_next = True
                with self.assertRaisesRegex(bridge.BridgeError, 'response lost'):
                    self.cycle()
                # Comment exists on source server even though response was lost.
                finals_on_source = [x for x in self.cli.issue_comments.get(SOURCE, [])
                                    if x['content'].startswith('Bridge completion summary')]
                self.assertEqual(len(finals_on_source), 1)
                final_id = finals_on_source[0]['id']
                state_after_loss = self.make().state['mappings'][SOURCE]
                self.assertEqual(state_after_loss['phase'], 'result_pending')
                self.assertNotIn('returned_id', state_after_loss['final'])
                # Read-only echo recognition must allow gated idempotent recovery.
                self.cycle()
                state_after_retry = self.make().state['mappings'][SOURCE]
                self.assertEqual(state_after_retry['phase'], 'synced')
                self.assertEqual(self.cli.records[TEAM][0]['status'], 'done')
                self.assertEqual(state_after_retry['final']['returned_id'], final_id)
                self.assertNotIn(final_id, state_after_retry['inbound'])
                self.assertNotIn('completion_repair', state_after_retry)
                self.assertEqual(sum(x['content'].startswith('Bridge completion summary')
                                     for x in self.cli.issue_comments[SOURCE]), 1)

    def test_pending_final_rechecks_acceptance_before_replay(self):
        for posted in (False, True):
            for auto_g4 in (False, True):
                with self.subTest(posted=posted, auto_g4=auto_g4):
                    self.setUp()
                    task, receipt = self.ready()
                    if auto_g4:
                        receipt.pop('g4_ref')
                        receipt.pop('ready_ref')
                        task['metadata']['bridge_delivery'] = json.dumps(receipt)
                    original = self.cli.public_comment

                    def fail_final(*args):
                        if posted:
                            original(*args)
                        raise bridge.BridgeError('Final send outcome uncertain')

                    with patch.object(self.cli, 'public_comment', side_effect=fail_final):
                        with self.assertRaisesRegex(bridge.BridgeError, 'Final send outcome uncertain'):
                            self.cycle()
                    self.cli.add('验收撤回，仍需修复', MEMBER, SOURCE,
                                 '2026-12-06T10:09:00Z', human=True)
                    self.cli.now = '2026-12-06T10:10:00Z'
                    with patch.object(self.cli, 'public_comment', wraps=original) as send:
                        with self.assertRaisesRegex(bridge.BridgeError, 'newer member reply|fresh final result'):
                            self.cycle()
                    self.assertFalse(any(args[0][2].startswith('Bridge completion summary')
                                         for args in send.call_args_list))
                    finals = [x for x in self.cli.issue_comments.get(SOURCE, [])
                              if x['content'].startswith('Bridge completion summary')]
                    self.assertEqual(len(finals), int(posted))
                    entry = self.make().state['mappings'][SOURCE]
                    self.assertNotIn('returned_id', entry['final'])
                    self.assertTrue(all(x['id'] not in entry['inbound'] for x in finals))
                    self.assertEqual(self.cli.records[TEAM][0]['status'], 'in_progress')

    def test_pending_unsent_final_waits_for_done_and_retries_original_key(self):
        task, _ = self.ready()
        with patch.object(self.cli, 'public_comment', side_effect=bridge.BridgeError('Send failed')):
            with self.assertRaisesRegex(bridge.BridgeError, 'Send failed'):
                self.cycle()
        pending = self.make().state['mappings'][SOURCE]['final'].copy()
        task['status'] = 'in_progress'
        with patch.object(self.cli, 'public_comment', wraps=self.cli.public_comment) as send:
            self.cycle()
        self.assertFalse(send.called)
        self.assertEqual(self.make().state['mappings'][SOURCE]['final'], pending)
        task['status'] = 'done'
        self.cycle()
        entry = self.make().state['mappings'][SOURCE]
        self.assertEqual(entry['phase'], 'synced')
        self.assertEqual(entry['final']['body'], pending['body'])
        self.assertEqual(entry['final']['origin_id'], pending['origin_id'])
        expected_key = self.make().key(SOURCE, entry, 'final', pending['origin_id'])
        self.assertEqual(self.cli.public_calls[-1][3], expected_key)
        self.assertEqual(sum(x['content'].startswith('Bridge completion summary')
                             for x in self.cli.issue_comments[SOURCE]), 1)

    def test_superseded_lost_final_response_is_not_echoed(self):
        self.ready()
        self.cli.lose_next = True
        with self.assertRaisesRegex(bridge.BridgeError, 'response lost'):
            self.cycle()
        old_final = next(x for x in self.cli.issue_comments[SOURCE]
                         if x['content'].startswith('Bridge completion summary'))
        self.cli.add('BRIDGE_RESULT: Revised verified summary.', stamp='2026-12-06T10:09:00Z')
        self.cli.now = '2026-12-06T10:10:00Z'
        self.cycle()
        entry = self.make().state['mappings'][SOURCE]
        self.assertEqual(entry['phase'], 'synced')
        self.assertIn(old_final['id'], entry['echoed_finals'])
        self.assertNotIn(old_final['id'], entry['inbound'])
        self.assertNotEqual(entry['final']['returned_id'], old_final['id'])

    def test_superseded_final_result_preserves_prior_returned_id_without_echo(self):
        self.ready()
        original = self.cli.call
        failed = []

        def fail_done(workspace, args, body=None, raw=False):
            if workspace == TEAM and args[:2] == ['issue', 'status'] and args[3] == 'done' and not failed:
                failed.append(True)
                raise bridge.BridgeError('Source status write failed')
            return original(workspace, args, body, raw)

        with patch.object(self.cli, 'call', side_effect=fail_done):
            with self.assertRaisesRegex(bridge.BridgeError, 'Source status write failed'):
                self.cycle()
        entry = self.make().state['mappings'][SOURCE]
        self.assertEqual(entry['phase'], 'commented')
        first_final_id = entry['final']['returned_id']
        # Leader posts a newer BRIDGE_RESULT: superseding the first final comment.
        self.cli.add('BRIDGE_RESULT: Revised final summary after status retry.', stamp='2026-12-06T10:09:00Z')
        self.cli.now = '2026-12-06T10:10:00Z'
        self.cycle()
        after = self.make().state['mappings'][SOURCE]
        self.assertEqual(after['phase'], 'synced')
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'done')
        self.assertIn(first_final_id, after.get('echoed_finals', []))
        self.assertNotIn(first_final_id, after['inbound'])
        self.assertFalse(any('Bridge completion summary' in x['content']
                             for x in self.cli.issue_comments[MIRROR]))

    def test_private_mirror_note_and_transported_comments_cannot_satisfy_g0_or_g4(self):
        self.cycle()
        self.intake_dispatch('development')
        self.cycle()
        task = self.cli.records[PRIVATE][0]
        g0_note = self.cli.add('/note\n确认范围，同意实施', MEMBER, MIRROR, '2026-12-06T10:00:30Z', human=True)
        producer = self.cli.add('Actual execution evidence', PRODUCER, stamp='2026-12-06T10:01:00Z')
        verified = self.cli.add('BRIDGE_VERIFIED: PASS\nIndependently repeated checks.', stamp='2026-12-06T10:02:00Z')
        ready = self.cli.add('BRIDGE_UPDATE: question\n请回复编号：\n1. 验收通过\n2. 暂不验收', stamp='2026-12-06T10:03:00Z')
        self.cli.now = '2026-12-06T10:04:00Z'
        self.cycle()
        g4_note = self.cli.add('/note\n验收通过', MEMBER, MIRROR, '2026-12-06T10:05:00Z', human=True)
        g4_choice_note = self.cli.add('/note\n1', MEMBER, MIRROR, '2026-12-06T10:05:30Z', human=True)
        self.cli.add('BRIDGE_RESULT: Delivered.', stamp='2026-12-06T10:07:00Z')
        task['status'] = 'done'
        # Private /note cannot satisfy G0.
        task['metadata']['bridge_delivery'] = json.dumps(dict(
            mode='internal', g0_ref=g0_note['id'], producer_ref=producer['id'], verified_ref=verified['id']))
        with self.assertRaisesRegex(bridge.BridgeError, 'G0'):
            self.cycle()
        # Private /note cannot satisfy direct G4 or option-choice G4.
        for bad_g4 in (g4_note['id'], g4_choice_note['id']):
            task['metadata']['bridge_delivery'] = json.dumps(dict(
                mode='internal', g0_ref=SOURCE, producer_ref=producer['id'],
                verified_ref=verified['id'], ready_ref=ready['id'], g4_ref=bad_g4))
            with self.subTest(bad_g4=bad_g4), self.assertRaisesRegex(bridge.BridgeError, 'G4'):
                self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'in_progress')

    def test_selected_approval_rejects_negated_short_replies_and_accepted_rejects_english_conditionals(self):
        from single_task import accepted, selected_approval
        en_q = 'Please choose:\n1. Acceptance approved, no further changes\n2. Wait for fixes'
        zh_q = '请回复选项编号：\n1. 验收通过，由我自行合入 — 不自动合入\n2. 暂不验收'
        self.assertFalse(selected_approval('1 no', en_q, 'g4'))
        self.assertFalse(selected_approval('1 不', zh_q, 'g4'))
        self.assertFalse(selected_approval('1 Acceptance approved, no', en_q, 'g4'))
        self.assertFalse(selected_approval('1 验收通过，由我自行合入 — 不', zh_q, 'g4'))
        self.assertTrue(selected_approval('1 Acceptance approved, no further changes', en_q, 'g4'))
        self.assertTrue(selected_approval('1 验收通过，由我自行合入 — 不自动合入', zh_q, 'g4'))
        self.assertTrue(selected_approval('1 验收通过，由我自行合入', zh_q, 'g4'))
        self.assertFalse(accepted(None))
        self.assertFalse(accepted(123))
        for bad in (
            'Acceptance approved, but fix X first',
            'Acceptance approved, however check Y',
            'Acceptance approved unless tests fail',
            'Acceptance approved, still need docs',
            'Acceptance approved, still needs review',
            'Not approved',
            'Not accepted',
        ):
            self.assertFalse(accepted(bad), bad)
        self.assertTrue(accepted('Acceptance approved'))

    def test_single_failing_task_does_not_starve_subsequent_tasks_or_clear_their_probes(self):
        source2 = str(bridge.uuid.UUID(int=202))
        self.cli.records[TEAM].append(issue(
            source2, TEAM, title='第二个任务', identifier='TASK-2',
            created_at='2026-12-06T09:05:00Z', creator_type='member', creator_id=MEMBER,
            description='Second independent task',
        ))
        worker = self.make()
        with patch('task_preflight.collect', side_effect=lambda c, s, cli: dict(
                source_id=s['id'], workspace_id=PRIVATE, config_identity=bridge.identity(self.config),
                execution_ready=False, host_configuration_modified=False, actual_task='UNOBSERVED',
                evidence_id=__import__('single_task').digest(dict(
                    source_id=s['id'], workspace_id=PRIVATE, config_identity=bridge.identity(self.config),
                    execution_ready=False, host_configuration_modified=False, actual_task='UNOBSERVED')))):
            worker.cycle()
            for task in self.cli.records[PRIVATE]:
                task.setdefault('metadata', {})['bridge_route'] = 'development'
                task['assignee_type'] = 'squad'
                task['assignee_id'] = self.config['routes']['development']['squad_id']
            worker.cycle()
            worker.cycle()  # Establish probes for both SOURCE and source2.
            self.assertIn(SOURCE, worker._change_probe)
            self.assertIn(source2, worker._change_probe)
            # Break task 1 via scope edit while adding a legitimate member reply to task 2.
            self.cli.records[TEAM][0]['description'] += '\nScope drift on task 1'
            reply2 = self.cli.add('Please continue task 2.', MEMBER, source2, '2026-12-06T10:05:00Z', human=True)
            with self.assertRaisesRegex(bridge.BridgeError, 'scope changed'):
                worker.cycle()
            # Task 2 was still processed and its probe preserved; only task 1's probe was cleared.
            self.assertNotIn(SOURCE, worker._change_probe)
            self.assertIn(source2, worker._change_probe)
            self.assertTrue(worker.state['mappings'][source2]['inbound'][reply2['id']]['returned_id'])

    def test_unsafe_bridge_result_sends_completion_repair_once(self):
        task, _ = self.ready()
        result = next(x for x in self.cli.issue_comments[MIRROR] if x['content'].startswith('BRIDGE_RESULT:'))
        result['content'] = 'BRIDGE_RESULT: Leaked mention://issue/' + MIRROR
        for _ in range(2):
            with self.assertRaisesRegex(bridge.BridgeError, 'Unsafe final result'):
                self.cycle()
        self.assertEqual(sum(x['content'].startswith('Bridge completion repair')
                             for x in self.cli.issue_comments[MIRROR]), 1)
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'in_progress')

    def test_unrecorded_completion_repair_reconciles_and_does_not_block_valid_g4(self):
        task, receipt = self.ready()
        # Remove BRIDGE_RESULT: first so bridge sends completion_repair, and lose its response.
        self.cli.issue_comments[MIRROR] = [x for x in self.cli.issue_comments[MIRROR]
                                           if not x['content'].startswith('BRIDGE_RESULT:')]
        self.cli.now = '2026-12-06T10:07:30Z'
        self.cli.lose_next = True
        with self.assertRaisesRegex(bridge.BridgeError, 'response lost'):
            self.cycle()
        self.assertNotIn('returned_id', self.make().state['mappings'][SOURCE]['completion_repair'])
        # Leader repairs and posts fresh BRIDGE_RESULT: AFTER the lost repair comment.
        self.cli.add('BRIDGE_RESULT: Repaired and verified delivery.', stamp='2026-12-06T10:08:00Z')
        self.cli.now = '2026-12-06T10:09:00Z'
        self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'done')
        self.assertEqual(self.make().state['mappings'][SOURCE]['phase'], 'synced')
        self.assertTrue(self.make().state['mappings'][SOURCE]['completion_repair'].get('returned_id'))

    def test_safe_uses_word_boundaries_for_alphanumeric_names(self):
        worker = self.make()
        worker.names = ['ai', 'dev', 'Leader', '私人空间']
        task = {'id': MIRROR, 'identifier': 'PRIVATE-1'}
        self.assertTrue(worker.safe('Completed main detail in development leadership review.', task))
        for unsafe in (
            'See ai workspace for notes',
            'https://app.example/ai/issues',
            'Checked dev branch',
            'Leader approved this change',
            '已在私人空间完成验证',
        ):
            self.assertFalse(worker.safe(unsafe, task), unsafe)

    def test_validation_reads_cancels_queued_futures_on_error(self):
        import single_task
        gate = threading.Event()
        lock = threading.Lock()
        started = []

        def call(workspace, args, body=None, raw=False):
            with lock:
                started.append(args[0])
            if args[0] == 'req-0':
                raise bridge.BridgeError('Early validation timeout')
            gate.wait(timeout=0.3)
            return {}

        fake = type('SlowCLI', (), {'call': staticmethod(call)})()
        requests = [(TEAM, [f'req-{i}']) for i in range(12)]
        with self.assertRaisesRegex(bridge.BridgeError, 'Early validation timeout'):
            single_task.ValidationReads(fake, requests)
        gate.set()
        self.assertLess(len(started), 12)

    def test_malformed_journal_and_cli_shapes_raise_bridge_error(self):
        self.cycle()
        base = bridge.read_json(self.runtime / 'state.json')
        for mutate in (
            lambda s: s['mappings'][SOURCE].update(receipt='bad'),
            lambda s: s['mappings'][SOURCE].update(final={'body': 'ok'}),
            lambda s: s['mappings'][SOURCE].update(completion_repair={'body': ''}),
            lambda s: s['mappings'][SOURCE].update(echoed_finals=['not-a-uuid']),
            lambda s: s['mappings'][SOURCE]['inbound'].update({PRODUCER: {'body': 'hi', 'returned_id': PRODUCER}}),
        ):
            corrupt = copy.deepcopy(base)
            mutate(corrupt)
            with self.assertRaises(bridge.BridgeError):
                bridge.Bridge(self.config, self.runtime, self.cli, state=corrupt)
        # Malformed CLI shapes during validate() raise BridgeError, never AttributeError/TypeError.
        original = self.cli.call
        for target_cmd, bad_value in (
            (['workspace', 'get'], []),
            (['user', 'profile', 'get'], []),
            (['squad', 'member', 'list'], 'bad'),
        ):
            def bad_call(workspace, args, body=None, raw=False, _cmd=target_cmd, _val=bad_value):
                if args[:len(_cmd)] == _cmd:
                    return _val
                return original(workspace, args, body, raw)
            with self.subTest(cmd=target_cmd), patch.object(self.cli, 'call', side_effect=bad_call):
                with self.assertRaises(bridge.BridgeError):
                    self.make().validate()


if __name__ == '__main__':
    unittest.main()
