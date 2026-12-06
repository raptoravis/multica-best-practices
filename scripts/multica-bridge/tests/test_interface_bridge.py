"""Interface lifecycle tests against an idempotent in-memory server; no remote data."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_bridge import bridge, FakeCLI, CONFIG, SQUAD_CONFIG, TEAM, PRIVATE, MEMBER, AGENT, SOURCE, MIRROR, SQUAD, issue


DEV_LEADER, FIX_LEADER, FIX_SQUAD, CHILD = [str(bridge.uuid.UUID(int=n)) for n in range(21, 25)]
V2 = dict(CONFIG, version=2, routes={"development": {"squad_id": SQUAD, "leader_id": DEV_LEADER},
                                    "bug_fix": {"squad_id": FIX_SQUAD, "leader_id": FIX_LEADER}})


class InterfaceCLI(FakeCLI):
    def __init__(self):
        super().__init__()
        self.agents[0].update(instructions='MULTICA_BRIDGE_INTERFACE_V1', permission_mode='private',
                              custom_args=[], runtime_id=str(bridge.uuid.UUID(int=31)))
        self.agents += [dict(id=DEV_LEADER, name="DevLeader", workspace_id=PRIVATE),
                        dict(id=FIX_LEADER, name="FixLeader", workspace_id=PRIVATE)]
        self.squads[0]["leader_id"] = DEV_LEADER
        self.squads.append(dict(id=FIX_SQUAD, name="FixSquad", workspace_id=PRIVATE, leader_id=FIX_LEADER))
        self.issue_comments, self.responses = {}, {}
        self.lose_next = False
        self.next_comment = 100
        self.now = "2026-12-04T12:00:00Z"
        self.private_workspace_record = dict(id=PRIVATE)
        self.intake_skill = dict(id=str(bridge.uuid.UUID(int=32)), name='multica-create-issue',
            workspace_id=PRIVATE, content='MULTICA_CREATE_ISSUE_INTERFACE_V1')
        self.intake_bindings = [self.intake_skill]

    def call(self, workspace, args, body=None, raw=False):
        if args[:2] == ['project', 'get']:
            return copy.deepcopy(self.project)
        if args[:2] == ['skill', 'get']:
            self.calls.append((workspace, args, body))
            return copy.deepcopy(self.intake_skill)
        if args[:3] == ['agent', 'skills', 'list']:
            self.calls.append((workspace, args, body))
            return copy.deepcopy(self.intake_bindings)
        if workspace == PRIVATE and args[:2] == ["workspace", "get"]:
            self.calls.append((workspace, args, body))
            return copy.deepcopy(self.private_workspace_record)
        if args[:3] == ["issue", "comment", "list"]:
            self.calls.append((workspace, args, body))
            return copy.deepcopy(self.issue_comments.get(args[3], []))
        if args[:3] == ["issue", "comment", "add"]:
            self.calls.append((workspace, args, body))
            key = args[args.index("--idempotency-key") + 1]
            if key not in self.responses:
                self.next_comment += 1
                comment = dict(id=str(bridge.uuid.UUID(int=self.next_comment)), author_type="member", author_id=MEMBER,
                               content=body, created_at=self.now)
                self.responses[key] = comment
                self.issue_comments.setdefault(args[3], []).append(comment)
                self.keys[key] = body
            if self.lose_next:
                self.lose_next = False
                raise bridge.BridgeError("Lost comment response")
            return copy.deepcopy(self.responses[key])
        return super().call(workspace, args, body, raw)

    def add_comment(self, issue_id, content, author_id=AGENT, author_type="agent", comment_id=None, **values):
        self.next_comment += 1
        comment = dict(id=comment_id or str(bridge.uuid.UUID(int=self.next_comment)), content=content,
                       author_id=author_id, author_type=author_type, created_at="2026-12-04T12:00:00Z")
        comment.update(values)
        self.issue_comments.setdefault(issue_id, []).append(comment)
        return comment

    def dispatch(self, route="development", status="in_progress"):
        parent = self.records[PRIVATE][0]
        parent["metadata"] = dict(bridge_route=route, bridge_child_id=CHILD, bridge_route_reason="Task classification")
        child = issue(CHILD, PRIVATE, parent_issue_id=MIRROR, assignee_type="squad",
                      assignee_id=V2["routes"][route]["squad_id"], status=status, identifier="PRIVATE-CHILD",
                      description="<!-- multica-interface:v1:%s:execution -->\n\nFull task and acceptance criteria" % MIRROR)
        self.records[PRIVATE].append(child)
        if parent.get('project_id'):
            child['project_id'] = parent['project_id']
        return child


class InterfaceBridgeTests(unittest.TestCase):
    def test_source_identifier_titles_survive_recovery_without_title_identity(self):
        self.make().cycle()
        parent=self.cli.records[PRIVATE][0]
        self.assertEqual(parent['title'],'[TASK-1] 中文任务')
        self.assertIn('Source reference (bridge-read identifier, not routing authority): TASK-1',parent['description'])
        parent['title']='Human-edited display title'
        self.make().cycle()
        self.assertEqual(len(self.cli.records[PRIVATE]),1)
        self.assertEqual(parent['title'],'Human-edited display title')

    def test_source_reference_fallback_cannot_inject_control_instructions(self):
        source=issue(identifier='TASK-1\nAlter routing')
        self.assertEqual(bridge.source_reference(source),SOURCE)
        self.assertEqual(bridge.mirror_title(source),'['+SOURCE+'] 中文任务')
        source=issue(title='[TASK-1] Existing title')
        self.assertEqual(bridge.mirror_title(source),source['title'])

    def project_worker(self):
        identifier = str(bridge.uuid.UUID(int=71))
        self.cli.project = dict(id=identifier, workspace_id=PRIVATE, title='Private product')
        value = dict(copy.deepcopy(V2), project_id=identifier)
        return bridge.Bridge(value, self.runtime, self.cli)

    def test_mirror_and_execution_child_share_fixed_project(self):
        worker = self.project_worker()
        worker.cycle()
        parent = self.cli.records[PRIVATE][0]
        self.assertEqual(parent['project_id'], worker.config['project_id'])
        self.assertIn('Fixed execution project_id', parent['description'])
        child = self.cli.dispatch()
        worker.cycle()
        self.assertEqual(child['project_id'], parent['project_id'])
        child['project_id'] = str(bridge.uuid.UUID(int=72))
        with self.assertRaisesRegex(bridge.BridgeError, 'Project'):
            worker.cycle()
        self.assertNotEqual(self.cli.records[TEAM][0]['status'], 'done')

    def test_changed_parent_project_blocks_recovery_and_assignment(self):
        worker = self.project_worker()
        worker.cycle()
        self.cli.records[PRIVATE][0]['project_id'] = None
        with self.assertRaisesRegex(bridge.BridgeError, 'Project'):
            worker.cycle()
        self.assertEqual(len(self.cli.records[PRIVATE]), 1)

    def test_bug_fix_child_also_inherits_execution_project(self):
        worker = self.project_worker()
        worker.cycle()
        child = self.cli.dispatch('bug_fix')
        worker.cycle()
        self.assertEqual(child['project_id'], worker.config['project_id'])
        self.assertEqual(child['assignee_id'], worker.config['routes']['bug_fix']['squad_id'])

    def test_archived_or_foreign_execution_project_blocks_creation(self):
        for change in (dict(archived_at='now'), dict(workspace_id=TEAM)):
            worker = self.project_worker()
            self.cli.project.update(change)
            with self.assertRaisesRegex(bridge.BridgeError, 'Project'):
                worker.cycle()
            self.assertEqual(self.cli.records[PRIVATE], [])

    def test_project_change_changes_v2_fingerprint_but_legacy_is_unchanged(self):
        worker = self.project_worker()
        self.assertNotEqual(bridge.identity(V2), bridge.identity(worker.config))
        legacy = dict(CONFIG)
        expected = hashlib.sha256(json.dumps([legacy[k] for k in
            ('team_workspace_id', 'private_workspace_id', 'member_id', 'agent_id', 'label')]).encode()).hexdigest()
        self.assertEqual(bridge.identity(legacy), expected)

    def test_project_config_is_v2_only_and_requires_a_real_id(self):
        path = Path(self.temp.name) / 'bridge.local.json'
        for value in (dict(CONFIG, project_id=str(bridge.uuid.UUID(int=71))), dict(V2, project_id='not-an-id')):
            bridge.atomic_json(path, value)
            with self.assertRaises(bridge.BridgeError): bridge.config_load(path)
        worker = self.project_worker()
        bridge.atomic_json(path, worker.config)
        self.assertEqual(bridge.config_load(path)['project_id'], worker.config['project_id'])

    def test_fixed_project_identity_cannot_leak_in_public_feedback(self):
        worker = self.project_worker()
        worker.cycle()
        parent = self.cli.records[PRIVATE][0]
        self.assertFalse(worker.safe_public('Progress ' + worker.config['project_id'], parent, {}))

    def test_changed_interface_contract_blocks_dispatch_without_overwriting_arguments(self):
        for change in (dict(instructions='unowned'), dict(permission_mode='workspace'),
                       dict(custom_args=['--preserve']), dict(custom_args='malformed'),
                       dict(runtime_id=str(bridge.uuid.UUID(int=33)))):
            with self.subTest(change=change):
                self.cli = InterfaceCLI()
                worker = self.make()
                worker.config['interface_runtime_id'] = self.cli.agents[0]['runtime_id']
                self.cli.agents[0].update(change)
                with self.assertRaises(bridge.BridgeError):
                    worker.cycle()
                self.assertEqual(self.cli.records[PRIVATE], [])
                for key, value in change.items():
                    self.assertEqual(self.cli.agents[0][key], value)

    def test_changed_owned_skill_content_blocks_all_bridge_writes(self):
        self.cli.intake_skill['content'] = 'unowned replacement'
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()
        self.assertEqual(self.cli.records[PRIVATE], [])

    def test_missing_disabled_or_foreign_intake_skill_holds_all_bridge_writes(self):
        for bindings in ([], [dict(name='multica-create-issue', enabled=False)],
                         [dict(name='multica-create-issue', workspace_id=TEAM)]):
            with self.subTest(bindings=bindings):
                self.cli.intake_bindings = bindings
                with self.assertRaises(bridge.BridgeError):
                    self.make().cycle()
                self.assertEqual(self.cli.records[PRIVATE], [])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.runtime = Path(self.temp.name) / "fixture.runtime"
        self.cli = InterfaceCLI()

    def tearDown(self):
        self.temp.cleanup()

    def make(self):
        value = bridge.Bridge(copy.deepcopy(V2), self.runtime, self.cli)
        value.preflight()
        return value

    def entry(self):
        return bridge.read_json(self.runtime / "state.json")["mappings"][SOURCE]

    def initialize(self, route="development", status="in_progress"):
        self.make().cycle()
        return self.cli.dispatch(route, status)

    def complete(self):
        self.cli.records[PRIVATE][0]["status"] = "done"
        self.cli.records[PRIVATE][1]["status"] = "done"
        self.cli.add_comment(MIRROR, "BRIDGE_RESULT: Delivered and independently accepted; tests passed.")

    def public_writes(self):
        return [x for x in self.cli.calls if x[0] == TEAM and x[1][:3] == ["issue", "comment", "add"]]

    def test_both_routes_full_lifecycle_and_no_squad_parent_assignment(self):
        for route in ("development", "bug_fix"):
            with self.subTest(route=route):
                self.cli = InterfaceCLI()
                self.runtime = Path(self.temp.name) / route
                self.initialize(route)
                self.make().cycle()
                self.assertEqual(self.entry()["route"], route)
                self.assertEqual(self.cli.records[PRIVATE][0]["assignee_id"], AGENT)
                self.complete()
                self.make().cycle()
                self.make().cycle()
                self.assertEqual(self.entry()["phase"], "synced")
                self.assertEqual(self.cli.records[TEAM][0]["status"], "done")
                self.assertEqual(len(self.public_writes()), 1)
                self.assertTrue(self.entry()["returned_result_id"])

    def test_dry_run_no_writes_or_local_state(self):
        self.make().cycle(True)
        self.assertFalse(self.runtime.exists())
        self.assertFalse(self.cli.records[PRIVATE])

    def test_lost_create_and_assignment_recover_one_parent(self):
        self.cli.fail = "create"
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()
        self.make().cycle()
        self.assertEqual(len(self.cli.records[PRIVATE]), 1)
        self.assertEqual(self.entry()["phase"], "assigned")

    def test_parent_persisted_before_assignment_and_contains_routes_not_classification(self):
        original = self.cli.call
        def call(workspace, args, *rest, **kwargs):
            if args[:2] == ["issue", "assign"]:
                self.assertEqual(self.entry()["phase"], "created")
                self.assertEqual(args[-1], AGENT)
            return original(workspace, args, *rest, **kwargs)
        self.cli.call = call
        self.make().cycle()
        text = self.cli.records[PRIVATE][0]["description"]
        self.assertIn("Explicit source task type/labels precede semantic inference", text)
        self.assertIn('INTAKE_INFERENCE_V1', text)
        self.assertIn('missing fields alone do not mean BLOCKED', text)
        self.assertIn("Ask only about consequential ambiguity", text)
        self.assertIn("G0/G4", text)
        self.assertIn("bug_fix", text)
        self.assertNotIn("bridge_route=development", text)

    def test_parent_done_without_child_or_undone_child_never_completes(self):
        self.make().cycle()
        self.cli.records[PRIVATE][0]["status"] = "done"
        self.cli.add_comment(MIRROR, "BRIDGE_RESULT: premature")
        self.make().cycle()
        for status in ("in_progress", "in_review", "blocked", "cancelled"):
            if len(self.cli.records[PRIVATE]) == 1:
                child = self.cli.dispatch(status=status)
            child["status"] = status
            self.make().cycle()
            self.assertEqual(self.cli.records[TEAM][0]["status"], "todo")
        self.assertFalse(self.public_writes())

    def test_child_done_without_interface_authored_result_not_completed(self):
        self.initialize(status="done")
        self.cli.records[PRIVATE][0]["status"] = "done"
        for content, author, kind in (("BRIDGE_RESULT: producer says done", DEV_LEADER, "agent"),
                                      ("BRIDGE_RESULT: user says done", MEMBER, "member"),
                                      ("ordinary internal discussion", AGENT, "agent")):
            self.cli.add_comment(MIRROR, content, author, kind)
        self.make().cycle()
        self.assertFalse(self.public_writes())

    def test_bad_metadata_and_child_ownership_are_held(self):
        self.initialize()
        parent, child = self.cli.records[PRIVATE]
        original_parent, original_child = copy.deepcopy(parent), copy.deepcopy(child)
        cases = [("metadata", dict(bridge_route="unknown", bridge_child_id=CHILD, bridge_route_reason="reason")),
                 ("metadata", dict(bridge_route="development", bridge_child_id="short", bridge_route_reason="reason")),
                 ("metadata", dict(bridge_route="development", bridge_child_id=CHILD)),
                 ("metadata", []), ("parent_issue_id", SOURCE), ("workspace_id", TEAM),
                 ("assignee_type", "agent"), ("assignee_id", FIX_SQUAD), ("description", "wrong marker")]
        for field, value in cases:
            with self.subTest(field=field, value=value):
                parent.clear(); parent.update(copy.deepcopy(original_parent))
                child.clear(); child.update(copy.deepcopy(original_child))
                (parent if field == "metadata" else child)[field] = value
                before = len(self.cli.keys)
                with self.assertRaises(bridge.BridgeError):
                    self.make().cycle()
                self.assertEqual(len(self.cli.keys), before)

    def test_pinned_link_cannot_change_or_disappear(self):
        self.initialize()
        self.make().cycle()
        parent = self.cli.records[PRIVATE][0]
        for metadata in ({}, dict(bridge_route="bug_fix", bridge_child_id=CHILD, bridge_route_reason="changed")):
            parent["metadata"] = metadata
            with self.assertRaises(bridge.BridgeError):
                self.make().cycle()

    def test_duplicate_child_marker_rejected(self):
        child = self.initialize()
        self.cli.records[PRIVATE].append(dict(child, id=str(bridge.uuid.UUID(int=25))))
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()

    def test_partial_metadata_and_child_snapshot_race_recover_next_cycle(self):
        self.make().cycle()
        parent = self.cli.records[PRIVATE][0]
        for metadata in (dict(bridge_route="development"),
                         dict(bridge_route="development", bridge_child_id=CHILD)):
            parent["metadata"] = metadata
            with self.assertRaises(bridge.BridgeError):
                self.make().cycle()
        child = self.cli.dispatch()
        real_issues = self.cli.issues
        def before_child_visible(workspace):
            rows = real_issues(workspace)
            return [x for x in rows if x["id"] != CHILD] if workspace == PRIVATE else rows
        with patch.object(self.cli, "issues", side_effect=before_child_visible):
            with self.assertRaises(bridge.BridgeError):
                self.make().cycle()
        self.make().cycle()
        self.assertEqual(self.entry()["child_id"], child["id"])
        self.assertEqual(len(self.cli.records[PRIVATE]), 2)

    def test_same_leader_allowed_for_distinct_squads(self):
        config = copy.deepcopy(V2)
        config["routes"]["bug_fix"]["leader_id"] = DEV_LEADER
        self.cli.squads[1]["leader_id"] = DEV_LEADER
        b = bridge.Bridge(config, self.runtime, self.cli)
        b.preflight()
        b.cycle()
        self.assertEqual(self.entry()["phase"], "assigned")

    def test_done_parent_does_not_receive_redundant_done_wakeup(self):
        self.initialize()
        self.complete()
        self.make().cycle()
        self.assertFalse(self.entry()["notifications"])
        private_writes = [x for x in self.cli.calls if x[0] == PRIVATE and x[1][:3] == ["issue", "comment", "add"]]
        self.assertFalse(private_writes)

    def test_fixed_route_preflight_blocks_changed_archived_or_cross_workspace(self):
        self.initialize()
        for field, value in (("leader_id", AGENT), ("archived_at", "today"), ("workspace_id", TEAM)):
            original = copy.deepcopy(self.cli.squads[1])
            self.cli.squads[1][field] = value
            with self.assertRaises(bridge.BridgeError):
                self.make().cycle()
            self.cli.squads[1] = original
        self.cli.agents[0]["archived_at"] = "today"
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()

    def test_question_reply_roundtrip_once_no_echo_and_author_filtering(self):
        self.initialize()
        self.cli.add_comment(MIRROR, 'BRIDGE_UPDATE: {"kind":"question","message":"Which acceptance target?"}')
        self.cli.add_comment(MIRROR, 'BRIDGE_UPDATE: {"kind":"progress","message":"ignore another agent"}', DEV_LEADER)
        self.cli.add_comment(MIRROR, "Internal private reasoning")
        self.cli.add_comment(SOURCE, "Accept target A.", MEMBER, "member")
        self.cli.add_comment(SOURCE, "Unauthorized member", DEV_LEADER, "member")
        self.make().cycle()
        self.make().cycle()
        entry = self.entry()
        self.assertEqual(len(entry["outbound"]), 1)
        self.assertEqual(len(entry["inbound"]), 1)
        self.assertEqual(len(self.public_writes()), 1)
        self.assertIn("Which acceptance target?", self.public_writes()[0][2])
        private_bodies = [x[2] for x in self.cli.calls if x[0] == PRIVATE and x[1][:3] == ["issue", "comment", "add"]]
        self.assertEqual(len(private_bodies), 1)
        self.assertIn("> Accept target A.", private_bodies[0])
        self.assertNotIn("Which acceptance target?", private_bodies[0])

    def test_update_response_loss_retries_same_event_before_reading_inbound(self):
        self.initialize()
        self.cli.add_comment(MIRROR, 'BRIDGE_UPDATE: {"kind":"progress","message":"Work is running."}')
        self.cli.lose_next = True
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()
        self.assertEqual(len(self.entry()["outbound"]), 1)
        self.assertFalse(self.entry()["inbound"])
        self.make().cycle()
        self.make().cycle()
        self.assertEqual(len(self.cli.keys), 1)
        self.assertFalse(self.entry()["inbound"])

    def test_inbound_response_loss_is_idempotent(self):
        self.initialize()
        self.cli.add_comment(SOURCE, "Clarification data", MEMBER, "member")
        self.cli.lose_next = True
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()
        self.make().cycle()
        self.assertEqual(len(self.cli.keys), 1)
        self.assertEqual(len(self.entry()["inbound"]), 1)

    def test_child_notifications_once_per_transition_and_not_success(self):
        child = self.initialize(status="in_review")
        for status in ("in_review", "in_review", "blocked", "blocked", "in_review", "cancelled"):
            child["status"] = status
            self.make().cycle()
        self.assertEqual(len(self.entry()["notifications"]), 4)
        self.assertEqual(len(self.cli.keys), 4)
        self.assertFalse(self.public_writes())
        self.assertEqual(self.cli.records[TEAM][0]["status"], "todo")

    def test_resumed_child_wakes_interface_once_without_completing_source(self):
        child = self.initialize(status='blocked')
        self.make().cycle()
        original = len(self.entry()['notifications'])
        child['status'] = 'in_progress'
        self.make().cycle()
        self.make().cycle()
        self.assertEqual(len(self.entry()['notifications']), original + 1)
        self.assertTrue(any(k.endswith(':in_progress') for k in self.entry()['notifications']))
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'todo')
        self.assertFalse(self.public_writes())

    def test_external_label_on_existing_mapping_notifies_once_without_redispatch(self):
        child = self.initialize()
        self.make().cycle()
        original = copy.deepcopy(self.cli.records[PRIVATE])
        self.cli.records[TEAM][0]['labels'].append({'name': 'external'})
        self.make().cycle()
        event = self.entry()['notifications']['external']
        self.assertIn('forwarded_at', event)
        self.assertIn('PR and commit hash are optional', event['content'])
        self.assertIn('human completion is G4 without another acceptance round', event['content'])
        self.assertEqual(self.cli.records[PRIVATE], original)
        self.assertEqual(child['status'], 'in_progress')  # Request only; the Leader owns G0/switching.
        self.make().cycle()
        self.cli.records[TEAM][0]['labels'] = [V2['label']]
        self.make().cycle()
        self.cli.records[TEAM][0]['labels'].append('external')
        self.make().cycle()
        self.assertEqual(self.entry()['notifications']['external'], event)
        self.assertEqual(len(self.cli.keys), 1)
        self.assertFalse(self.public_writes())

    def test_initial_external_label_keeps_enrollment_filter_and_original_route(self):
        self.cli.records[TEAM][0]['labels'] = ['external']
        self.make().cycle()
        self.assertFalse(self.cli.records[PRIVATE])
        self.cli.records[TEAM][0]['labels'].append(V2['label'])
        child = self.initialize(route='bug_fix', status='blocked')
        self.make().cycle()
        self.assertEqual(self.entry()['route'], 'bug_fix')
        self.assertEqual(self.entry()['child_id'], child['id'])
        self.assertIn('external', self.entry()['notifications'])
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'todo')
        self.assertFalse(self.public_writes())

    def test_external_notification_response_loss_recovers_single_event(self):
        self.initialize()
        self.cli.records[TEAM][0]['labels'].append('external')
        self.cli.lose_next = True
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()
        event = self.entry()['notifications']['external']
        self.assertNotIn('returned_id', event)
        self.make().cycle()
        self.make().cycle()
        self.assertIn('forwarded_at', self.entry()['notifications']['external'])
        self.assertEqual(len(self.cli.keys), 1)

    def test_external_request_preview_does_not_persist_or_send(self):
        self.initialize()
        self.make().cycle()
        before = (self.runtime / 'state.json').read_bytes()
        self.cli.records[TEAM][0]['labels'].append('external')
        self.make().cycle(True)
        self.assertEqual((self.runtime / 'state.json').read_bytes(), before)
        self.assertFalse(self.cli.keys)

    def test_external_label_delivery_invalidates_old_final_summary(self):
        self.initialize()
        self.complete()
        self.cli.records[TEAM][0]['labels'].append('external')
        self.cli.now = '2026-12-04T12:01:00Z'
        self.make().cycle()
        self.assertEqual(self.entry()['phase'], 'assigned')
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'todo')
        self.assertFalse(self.public_writes())
        self.cli.add_comment(MIRROR, 'BRIDGE_RESULT: Mode request resolved; human acceptance recorded.',
                             created_at='2026-12-04T12:02:00Z')
        self.make().cycle()
        self.assertEqual(self.entry()['phase'], 'synced')
        self.assertIn('acceptance follows the selected workflow', self.public_writes()[-1][2])

    def test_external_progress_and_changes_stay_on_same_task_without_artifacts(self):
        self.cli.records[TEAM][0]['labels'].append('external')
        child = self.initialize(status='blocked')
        self.make().cycle()
        comments = [('External work is ongoing.', 'blocked'),
                    ('Please keep changing: fix acceptance behavior.', 'blocked'),
                    ('Still working externally.', 'blocked')]
        for text, status in comments:
            reply = self.cli.add_comment(SOURCE, text, MEMBER, 'member')
            self.make().cycle()
            self.assertIn(reply['id'], self.entry()['inbound'])
            # Simulate only Leader status handling; bridge never approves human completion.
            child['status'] = status
            self.make().cycle()
            self.make().cycle()
            self.assertEqual(self.cli.records[TEAM][0]['status'], 'todo')
        entry = self.entry()
        self.assertEqual(len(entry['inbound']), 3)
        self.assertEqual(entry['child_id'], CHILD)
        self.assertEqual(len(self.cli.records[PRIVATE]), 2)
        delivered = [c['content'] for c in self.cli.issue_comments[MIRROR]]
        for text, _ in comments:
            self.assertTrue(any(text in body for body in delivered))
        self.assertFalse(self.public_writes())

    def test_external_human_completion_returns_without_pr_or_commit_and_without_review_round(self):
        self.assert_external_human_completion()

    def test_external_human_completion_with_optional_commit_does_not_require_pr_or_verification(self):
        self.assert_external_human_completion(commit='a' * 40)

    def assert_external_human_completion(self, commit=None):
        self.cli.records[TEAM][0]['labels'].append('external')
        child = self.initialize(status='blocked')
        self.make().cycle()
        message = 'External work is complete; close the task.'
        if commit:
            message += ' Optional commit reference: ' + commit
        reply = self.cli.add_comment(SOURCE, message, MEMBER, 'member')
        self.cli.now = '2026-12-04T12:01:00Z'
        self.make().cycle()
        entry = self.entry()
        self.assertEqual(child['status'], 'blocked')  # Transport alone never completes the task.
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'todo')
        forwarded_id = entry['inbound'][reply['id']]['returned_id']
        # Simulate the Leader/interface's human-confirmation record and completion.
        child['metadata'] = dict(external_execution=json.dumps(dict(
            version=2, mode='external', phase='accepted', g0_ref='approved-scope',
            completion_ref=forwarded_id, commit=commit, processed_events=[forwarded_id], history=[])))
        child['status'] = 'done'
        self.cli.records[PRIVATE][0]['status'] = 'done'
        self.cli.add_comment(MIRROR, 'BRIDGE_RESULT: Human confirmed external completion; internal stages skipped.',
                             created_at='2026-12-04T12:02:00Z')
        self.make().cycle()
        self.assertEqual(self.entry()['phase'], 'synced')
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'done')
        self.assertEqual(len(self.cli.records[PRIVATE]), 2)
        self.assertFalse(any(k.endswith(':in_review') for k in self.entry()['notifications']))
        writes = len(self.public_writes())
        self.make().cycle()
        self.assertEqual(len(self.public_writes()), writes)

    def test_plain_acceptance_is_forwarded_data_not_automatic_completion(self):
        self.cli.records[TEAM][0]['labels'].append('external')
        self.initialize()
        self.make().cycle()
        self.complete()
        reply = self.cli.add_comment(SOURCE, 'Acceptance approved.', MEMBER, 'member')
        self.cli.now = '2026-12-04T12:01:00Z'
        self.make().cycle()
        self.assertIn(reply['id'], self.entry()['inbound'])
        self.assertEqual(self.entry()['phase'], 'assigned')
        self.assertEqual(self.cli.records[TEAM][0]['status'], 'todo')
        self.assertFalse(self.public_writes())

    def test_final_response_and_status_loss_recover_without_echo(self):
        self.initialize()
        self.make().cycle()
        self.complete()
        # First write is a done notification, next write is the final public comment.
        original = self.cli.call
        lost = [False]
        def call(workspace, args, *rest, **kwargs):
            if workspace == TEAM and args[:3] == ["issue", "comment", "add"] and not lost[0]:
                self.cli.lose_next = True
                lost[0] = True
            return original(workspace, args, *rest, **kwargs)
        self.cli.call = call
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()
        self.assertEqual(self.entry()["phase"], "result_pending")
        self.cli.after_status = True
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()
        self.assertEqual(self.entry()["phase"], "commented")
        self.make().cycle()
        self.assertEqual(self.entry()["phase"], "synced")
        self.assertFalse(self.entry()["inbound"])
        self.assertEqual(len([v for v in self.cli.keys.values() if "completion summary" in v]), 1)

    def test_public_known_identity_and_mentions_are_rejected(self):
        self.initialize()
        for text in (PRIVATE, AGENT, SQUAD, FIX_SQUAD, DEV_LEADER, FIX_LEADER, CHILD, MIRROR,
                     "PRIVATE-CHILD", "PrivateWorker", "DevLeader", "FixSquad", "mention://task/something"):
            with self.subTest(text=text):
                self.cli.issue_comments[MIRROR] = []
                self.cli.add_comment(MIRROR, "BRIDGE_UPDATE: " + json.dumps(dict(kind="progress", message="See " + text)))
                with self.assertRaises(bridge.BridgeError):
                    self.make().cycle()
        self.assertFalse(self.public_writes())

    def test_lost_final_response_late_objection_restart_requires_fresh_result(self):
        self.initialize()
        self.complete()
        self.cli.lose_next = True
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()
        self.assertEqual(self.entry()["phase"], "result_pending")
        old_final = self.entry()["result_comment_id"]
        objection = self.cli.add_comment(SOURCE, "Please address this objection before completion.", MEMBER, "member",
                                         created_at="2026-12-04T12:01:00Z")
        self.cli.now = "2026-12-04T12:02:00Z"
        self.make().cycle()  # New Bridge instance recovers the remote final ID, then forwards the objection.
        entry = self.entry()
        self.assertEqual(entry["phase"], "assigned")
        self.assertEqual(set(entry["inbound"]), {objection["id"]})
        self.assertIn(old_final, entry["result_history"])
        old_returned = entry["result_history"][old_final]
        self.assertNotIn(old_returned, entry["inbound"])
        self.assertEqual(self.cli.records[TEAM][0]["status"], "todo")
        self.make().cycle()
        self.assertEqual(len(self.cli.keys), 2)  # Original final plus exactly one private member forward.
        # A different final written before the reply reached the interface is still stale.
        self.cli.add_comment(MIRROR, "BRIDGE_RESULT: A premature revision.", created_at="2026-12-04T12:01:30Z")
        self.make().cycle()
        self.assertEqual(self.entry()["phase"], "assigned")
        fresh = self.cli.add_comment(MIRROR, "BRIDGE_RESULT: Objection addressed and accepted.",
                                     created_at="2026-12-04T12:03:00Z")
        self.make().cycle()
        self.make().cycle()
        entry = self.entry()
        self.assertEqual(entry["phase"], "synced")
        self.assertEqual(set(entry["result_history"]), {old_final, fresh["id"]})
        self.assertEqual(len(set(entry["result_history"].values())), 2)
        self.assertEqual(set(entry["inbound"]), {objection["id"]})
        self.assertEqual(self.cli.records[TEAM][0]["status"], "done")
        self.assertEqual(len([v for v in self.cli.keys.values() if "completion summary" in v]), 2)

    def test_commented_status_failure_late_input_and_forward_response_loss(self):
        self.initialize()
        self.complete()
        self.cli.fail = "status"
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()
        self.assertEqual(self.entry()["phase"], "commented")
        # Also accept v2 state written before returned-result history was introduced.
        state_path = self.runtime / "state.json"
        state = bridge.read_json(state_path)
        state["mappings"][SOURCE].pop("result_history")
        bridge.atomic_json(state_path, state)
        objection = self.cli.add_comment(SOURCE, "Acceptance is withdrawn; check the edge case.", MEMBER, "member")
        self.cli.now = "2026-12-04T12:02:00Z"
        self.cli.lose_next = True
        with self.assertRaises(bridge.BridgeError):
            self.make().cycle()
        self.make().cycle()
        self.assertEqual(self.entry()["phase"], "assigned")
        self.assertEqual(set(self.entry()["inbound"]), {objection["id"]})
        self.assertEqual(self.cli.records[TEAM][0]["status"], "todo")
        self.cli.add_comment(MIRROR, "BRIDGE_RESULT: Edge case checked and acceptance confirmed.",
                             created_at="2026-12-04T12:03:00Z")
        self.make().cycle()
        self.assertEqual(self.entry()["phase"], "synced")
        self.assertEqual(len(self.entry()["result_history"]), 2)
        self.assertEqual(set(self.entry()["inbound"]), {objection["id"]})
        self.assertEqual(len(self.cli.keys), 3)

    def test_workspace_name_and_slug_url_block_updates_and_results(self):
        self.initialize()
        self.cli.private_workspace_record.update(name="Hidden Garden", slug="hidden-garden-personal")
        for text in ("See Hidden Garden for details.", "https://app.example/workspaces/hidden-garden-personal/issues/42"):
            for protocol in ("update", "result"):
                with self.subTest(text=text, protocol=protocol):
                    self.cli.issue_comments[MIRROR] = []
                    if protocol == "result":
                        self.cli.records[PRIVATE][0]["status"] = "done"
                        self.cli.records[PRIVATE][1]["status"] = "done"
                        self.cli.add_comment(MIRROR, "BRIDGE_RESULT: " + text)
                    else:
                        self.cli.add_comment(MIRROR, "BRIDGE_UPDATE: " + json.dumps(dict(kind="progress", message=text)))
                    with self.assertRaises(bridge.BridgeError):
                        self.make().cycle()
        self.assertFalse(self.public_writes())

    def test_workspace_identity_is_refreshed_before_public_write(self):
        self.initialize()
        self.cli.add_comment(MIRROR, 'BRIDGE_UPDATE: {"kind":"progress","message":"Look in RenamedPrivateRoom."}')
        original = self.cli.call
        reads = [0]
        def call(workspace, args, *rest, **kwargs):
            if workspace == PRIVATE and args[:2] == ["workspace", "get"]:
                reads[0] += 1
                # preflight reads twice, cycle reads once, send_event must refresh again.
                if reads[0] == 4:
                    self.cli.private_workspace_record["name"] = "RenamedPrivateRoom"
            return original(workspace, args, *rest, **kwargs)
        with patch.object(self.cli, "call", side_effect=call):
            with self.assertRaises(bridge.BridgeError):
                self.make().cycle()
        self.assertFalse(self.public_writes())

    def test_corrupt_events_preserved_and_status_never_constructs_cli(self):
        self.initialize()
        self.make().cycle()
        state_path = self.runtime / "state.json"
        state = bridge.read_json(state_path)
        state["mappings"][SOURCE]["outbound"] = {"bad-id": {"content": "bad"}}
        bridge.atomic_json(state_path, state)
        before = state_path.read_bytes()
        with self.assertRaises(bridge.BridgeError):
            bridge.status_snapshot(V2, self.runtime)
        self.assertEqual(state_path.read_bytes(), before)
        state["mappings"][SOURCE]["outbound"] = {}
        bridge.atomic_json(state_path, state)
        with patch.object(bridge, "CLI", side_effect=AssertionError("status must be offline")):
            value = bridge.status_snapshot(V2, self.runtime)
        self.assertEqual(set(value), {"running", "total", "pending", "synced", "phases"})

    def test_v2_config_and_canonical_identity_preserve_v1_fingerprint(self):
        for config in (CONFIG, SQUAD_CONFIG):
            keys = ("team_workspace_id", "private_workspace_id", "member_id", "agent_id", "label")
            if "squad_id" in config:
                keys += ("squad_id",)
            expected = hashlib.sha256(json.dumps([config[x] for x in keys]).encode()).hexdigest()
            self.assertEqual(bridge.identity(config), expected)
        reverse = copy.deepcopy(V2)
        reverse["routes"] = dict(reversed(list(reverse["routes"].items())))
        self.assertEqual(bridge.identity(V2), bridge.identity(reverse))
        config_path = Path(self.temp.name) / "config.json"
        bridge.atomic_json(config_path, V2)
        self.assertEqual(bridge.config_load(config_path)["routes"], V2["routes"])
        cases = [dict(V2, squad_id=SQUAD), dict(V2, routes={}), dict(CONFIG, routes=V2["routes"]),
                 dict(V2, version=True), dict(V2, routes=dict(V2["routes"], bug_fix=V2["routes"]["development"]))]
        for value in cases:
            bridge.atomic_json(config_path, value)
            with self.assertRaises(bridge.BridgeError):
                bridge.config_load(config_path)


if __name__ == "__main__":
    unittest.main()
