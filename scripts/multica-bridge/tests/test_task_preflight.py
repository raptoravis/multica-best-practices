"""Automatic evidence binds one source/configuration without claiming execution readiness."""
import copy
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from test_single_task import SingleCLI, SINGLE_CONFIG, PRIVATE_INTAKE, RUNTIME
from test_bridge import bridge, TEAM, PRIVATE, SOURCE, AGENT
import task_preflight


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.runtime = Path(self.temp.name) / 'bridge.runtime'
        self.cli = SingleCLI()

    def collect_installed_pool(self, missing=False):
        config = copy.deepcopy(SINGLE_CONFIG)
        leader_skills = ['multica-verification', 'multica-manage-skills', 'multica-platform-knowledge-base']
        calls = []

        def call(workspace, args, body=None, raw=False):
            calls.append(args)
            if args[:2] == ['runtime', 'list']:
                return [dict(id=RUNTIME, workspace_id=PRIVATE, status='online')]
            if args[:2] == ['daemon', 'status']:
                raise bridge.BridgeError('Not observed')
            if args[:3] == ['squad', 'member', 'list']:
                return []
            if args[:3] == ['agent', 'skills', 'list']:
                names = ['multica-create-issue'] if args[3] == PRIVATE_INTAKE else leader_skills
                return [dict(name=name, enabled=not (missing and name == 'multica-verification')) for name in names]
            if args[:2] == ['agent', 'get']:
                actor = next(copy.deepcopy(x) for x in self.cli.agents if x['id'] == args[2])
                actor.update(runtime_id=RUNTIME, instructions='Follow Squad Instructions.',
                             name='PrivateIntake' if actor['id'] == PRIVATE_INTAKE else 'Leader')
                return actor
            return self.cli.call(workspace, args, body, raw)

        fake = type('ReadOnlyCLI', (), {'call': staticmethod(call)})()
        with patch.dict(os.environ, {}, clear=True):
            report = task_preflight.collect(config, dict(id=SOURCE), fake)
        self.assertTrue(all(args[1] in ('get', 'list', 'member', 'skills', 'status') for args in calls))
        return report

    def test_collection_checks_installed_pool_without_optional_reviewers_or_false_approval(self):
        report = self.collect_installed_pool()
        self.assertEqual(report['status'], 'COLLECTED')
        self.assertEqual(report['roles']['status'], 'DECLARED')
        self.assertEqual(report['roles']['role_count'], 3)
        self.assertEqual(report['inventory']['status'], 'UNOBSERVED')
        self.assertEqual(report['actual_task'], 'UNOBSERVED')
        self.assertNotIn('isolation', report)
        self.assertNotIn('allowed_task_skills', report)
        self.assertFalse(report['execution_ready'])
        self.assertNotIn('reviewer', json.dumps(report['roles']['details']).lower())

    def test_disabled_required_binding_remains_a_real_assessment_gap(self):
        report = self.collect_installed_pool(missing=True)
        self.assertEqual(report['roles']['status'], 'REQUIRES_TASK_ASSESSMENT')
        leaders = [x for x in report['roles']['details'] if x['role'] == 'leader']
        self.assertTrue(all(x['missing_skills'] == ['multica-verification'] for x in leaders))
        self.assertFalse(report['execution_ready'])

    def test_report_is_in_mirror_and_persisted_before_private_intake_assignment(self):
        original = self.cli.call
        observed = []

        def call(workspace, args, body=None, raw=False):
            if args[:2] == ['issue', 'assign']:
                mirror = self.cli.records[PRIVATE][0]
                report = task_preflight.extract(task_preflight.context(mirror, self.cli))
                self.assertEqual(report['source_id'], SOURCE)
                self.assertEqual(report['collection'], 'READ_ONLY')
                self.assertFalse(report['execution_ready'])
                state = bridge.read_json(self.runtime / 'state.json')
                self.assertEqual(state['mappings'][SOURCE]['preflight']['evidence_id'], report['evidence_id'])
                observed.append(True)
            return original(workspace, args, body, raw)

        self.cli.call = call
        with patch.dict(os.environ, {}, clear=True):
            bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli).cycle()
        self.assertEqual(observed, [True])
        self.assertEqual(len(self.cli.records[PRIVATE]), 1)
        bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli).cycle()
        self.assertEqual(len(self.cli.records[PRIVATE]), 1)

    def test_modified_mirror_evidence_and_corrupt_state_are_held(self):
        bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli).cycle()
        self.cli.documents[next(iter(self.cli.documents))]['content'] += '\nTampered'
        with self.assertRaisesRegex(bridge.BridgeError, 'preflight changed'):
            bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli).cycle()
        state = bridge.read_json(self.runtime / 'state.json')
        state['mappings'][SOURCE]['preflight']['source_id'] = AGENT
        bridge.atomic_json(self.runtime / 'state.json', state)
        with self.assertRaises(bridge.BridgeError):
            bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli)

    def test_source_text_cannot_forge_a_preflight_snapshot(self):
        fake = task_preflight.HEADER + json.dumps({'status': 'PASS'})
        self.assertIsNone(task_preflight.extract('brief\n' + task_preflight.SOURCE_HEADER + '\n' + fake))

    def test_json_document_preserves_context_through_markdown_whitespace_normalization(self):
        internal = '<!-- identity -->\nMULTICA_BRIDGE_SINGLE\n{"route_hint": null}\n中文\n'
        document = dict(id=SOURCE, content=task_preflight.document_content(internal))
        reference = task_preflight.document_reference(document)
        document['content'] = document['content'].rstrip() + '\n\n'
        self.assertEqual(task_preflight.document_context(document), internal)
        self.assertEqual(task_preflight.document_reference(document), reference)

    def test_context_is_hidden_before_dispatch_and_migration_is_idempotent(self):
        worker = bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli)
        worker.cycle()
        mirror = self.cli.records[PRIVATE][0]
        visible = mirror['description']
        self.assertNotIn('MULTICA_BRIDGE_SINGLE', visible)
        self.assertNotIn(task_preflight.HEADER, visible)
        self.assertNotIn('G0 策略', visible)
        self.assertNotIn(task_preflight.CONTEXT_START, visible)
        self.assertLess(len(mirror['metadata']['bridge_context'].encode()), 8192)
        self.assertIn(task_preflight.SOURCE_HEADER, visible)
        self.assertIn('MULTICA_BRIDGE_SINGLE', task_preflight.context(mirror, self.cli))
        updates = [args for _, args, _ in self.cli.calls if args[:2] == ['issue', 'update']]
        self.assertEqual(len(updates), 1)
        self.assertIn('--no-start', updates[0])
        worker.cycle()
        self.assertEqual([args for _, args, _ in self.cli.calls if args[:2] == ['issue', 'update']], updates)

    def test_active_legacy_body_migrates_without_losing_requirements_or_source(self):
        worker = bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli)
        worker.cycle()
        mirror = self.cli.records[PRIVATE][0]
        internal = task_preflight.context(mirror, self.cli)
        source = mirror['description'].split(task_preflight.SOURCE_HEADER, 1)[1]
        mirror['description'] = (internal + '\n' + task_preflight.FORMATTED_HEADER + '\n'
                                 '## Goal\nKeep this requirement.\n\n' + task_preflight.SOURCE_HEADER + source)
        before = mirror['description']
        worker.cycle(dry_run=True)
        self.assertEqual(mirror['description'], before)
        worker.cycle()
        self.assertEqual(task_preflight.context(mirror, self.cli), internal)
        self.assertIn('## Goal\nKeep this requirement.', mirror['description'])
        self.assertNotIn(task_preflight.FORMATTED_HEADER, mirror['description'])
        self.assertEqual(mirror['description'].split(task_preflight.SOURCE_HEADER, 1)[1], source)
        self.assertEqual(self.cli.create_count, 1)

    def test_hidden_context_escapes_nested_comments_and_preserves_source_verbatim(self):
        internal = 'marker\nMULTICA_BRIDGE_SINGLE\ninline <!-- marker --> & entity &gt;\n'
        visible = 'marker\n\n## Goal\nSource <!-- comment --> stays unchanged'
        hidden = task_preflight.hide(internal, visible)
        self.assertEqual(task_preflight.context({'description': hidden}), internal)
        self.assertEqual(hidden.split(task_preflight.CONTEXT_END, 1)[1], '\n'+visible.split('\n',1)[1])
        self.assertNotIn('-->', hidden.split(task_preflight.CONTEXT_START, 1)[1].split(task_preflight.CONTEXT_END, 1)[0])

    def test_lost_description_response_recovers_without_rewriting_or_recreating(self):
        original = self.cli.call
        failed = []

        def call(workspace, args, body=None, raw=False):
            result = original(workspace, args, body, raw)
            if args[:2] == ['issue', 'update'] and not failed:
                failed.append(True)
                raise bridge.BridgeError('Lost description response')
            return result

        self.cli.call = call
        with self.assertRaisesRegex(bridge.BridgeError, 'Lost description response'):
            bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli).cycle()
        bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli).cycle()
        self.assertEqual(self.cli.create_count, 1)
        self.assertEqual(sum(args[:2] == ['issue', 'update'] for _, args, _ in self.cli.calls), 1)

    def test_failed_description_write_retains_legacy_evidence_and_blocks_dispatch(self):
        original = self.cli.call

        def call(workspace, args, body=None, raw=False):
            if args[:2] == ['issue', 'update']:
                raise bridge.BridgeError('Description write failed')
            return original(workspace, args, body, raw)

        self.cli.call = call
        with self.assertRaisesRegex(bridge.BridgeError, 'Description write failed'):
            bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli).cycle()
        mirror = self.cli.records[PRIVATE][0]
        self.assertIn(task_preflight.HEADER, mirror['description'])
        self.assertNotIn(task_preflight.CONTEXT_START, mirror['description'])
        self.assertIsNone(mirror.get('assignee_id'))

    def test_existing_hidden_body_migrates_to_metadata_without_losing_source(self):
        worker = bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli)
        worker.cycle()
        mirror = self.cli.records[PRIVATE][0]
        internal = task_preflight.context(mirror, self.cli)
        mirror['metadata'].pop('bridge_context')
        visible = mirror['description']
        mirror['description'] = task_preflight.hide(internal, visible)
        worker.cycle(dry_run=True)
        self.assertIn(task_preflight.CONTEXT_START, mirror['description'])
        worker.cycle()
        self.assertEqual(mirror['description'].split('\n', 1)[1].lstrip('\n'),
                         visible.split('\n', 1)[1].lstrip('\n'))
        self.assertEqual(task_preflight.context(mirror, self.cli), internal)

    def test_metadata_failure_keeps_description_and_blocks_assignment(self):
        original = self.cli.call

        def call(workspace, args, body=None, raw=False):
            if args[:3] == ['issue', 'metadata', 'set'] and 'bridge_context' in args:
                raise bridge.BridgeError('Metadata write failed')
            return original(workspace, args, body, raw)

        self.cli.call = call
        with self.assertRaisesRegex(bridge.BridgeError, 'Metadata write failed'):
            bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli).cycle()
        mirror = self.cli.records[PRIVATE][0]
        self.assertIn(task_preflight.HEADER, mirror['description'])
        self.assertIsNone(mirror.get('assignee_id'))

    def test_lost_metadata_response_reuses_evidence_before_cleaning_body(self):
        original = self.cli.call
        failed = []

        def call(workspace, args, body=None, raw=False):
            result = original(workspace, args, body, raw)
            if args[:3] == ['issue', 'metadata', 'set'] and 'bridge_context' in args and not failed:
                failed.append(True)
                raise bridge.BridgeError('Lost metadata response')
            return result

        self.cli.call = call
        with self.assertRaisesRegex(bridge.BridgeError, 'Lost metadata response'):
            bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli).cycle()
        mirror = self.cli.records[PRIVATE][0]
        self.assertIn(task_preflight.HEADER, mirror['description'])
        bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli).cycle()
        self.assertNotIn(task_preflight.HEADER, mirror['description'])
        self.assertEqual(sum(args[:3] == ['issue', 'metadata', 'set'] and 'bridge_context' in args
                             for _, args, _ in self.cli.calls), 1)

    def test_metadata_readback_failure_retains_body_and_blocks_dispatch(self):
        original = self.cli.call

        def call(workspace, args, body=None, raw=False):
            if args[:3] == ['issue', 'metadata', 'set'] and 'bridge_context' in args:
                return {}
            return original(workspace, args, body, raw)

        self.cli.call = call
        with self.assertRaisesRegex(bridge.BridgeError, 'metadata read-back'):
            bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli).cycle()
        self.assertIn(task_preflight.HEADER, self.cli.records[PRIVATE][0]['description'])
        self.assertIsNone(self.cli.records[PRIVATE][0].get('assignee_id'))

    def test_uncertain_document_create_never_retries_or_removes_body(self):
        original = self.cli.call

        def call(workspace, args, body=None, raw=False):
            result = original(workspace, args, body, raw)
            if args[:2] == ['doc', 'create']:
                raise bridge.BridgeError('Lost document create response')
            return result

        self.cli.call = call
        with self.assertRaisesRegex(bridge.BridgeError, 'Lost document create response'):
            bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli).cycle()
        with self.assertRaisesRegex(bridge.BridgeError, 'explicit recovery'):
            bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli).cycle()
        self.assertEqual(len(self.cli.documents), 1)
        self.assertIn(task_preflight.HEADER, self.cli.records[PRIVATE][0]['description'])
        self.assertIsNone(self.cli.records[PRIVATE][0].get('assignee_id'))

    def test_foreign_document_is_rejected_even_when_content_and_digest_match(self):
        bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli).cycle()
        document = next(iter(self.cli.documents.values()))
        document['workspace_id'] = TEAM
        with self.assertRaisesRegex(bridge.BridgeError, 'preflight changed'):
            bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli).cycle()

    def test_history_keeps_its_original_evidence_across_completed_mode_change(self):
        bridge.Bridge(copy.deepcopy(SINGLE_CONFIG), self.runtime, self.cli).cycle()
        mirror_id = self.cli.records[PRIVATE][0]['id']
        report = dict(bridge.read_json(self.runtime / 'state.json')['mappings'][SOURCE]['preflight'], mirror_id=mirror_id)
        config = dict(SINGLE_CONFIG, label='another-opt-in')
        task_preflight.validate(report, config, mirror_id, bridge.BridgeError, SOURCE,
                                current_configuration=False)
        with self.assertRaises(bridge.BridgeError):
            task_preflight.validate(report, config, mirror_id, bridge.BridgeError, SOURCE)

    def test_real_cli_call_allows_daemon_status_and_preflight_records_it(self):
        import subprocess
        import sys
        client = bridge.CLI(sys.executable, 1)
        completed = subprocess.CompletedProcess([], 0, b'{"status":"running"}', b'')
        with patch.object(bridge.subprocess, 'run', return_value=completed) as run:
            result = client._call(None, ['daemon', 'status'])
            self.assertEqual(result, {'status': 'running'})
            self.assertEqual(run.call_args.args[0][1:], ['daemon', 'status', '--output', 'json'])
        with self.assertRaisesRegex(bridge.BridgeError, 'omit a workspace UUID'):
            client._call(None, ['issue', 'list'])
        # Collect through a wrapper delegating daemon status to real CLI._call.
        leader_skills = ['multica-verification', 'multica-manage-skills', 'multica-platform-knowledge-base']

        def call(workspace, args, body=None, raw=False):
            if workspace is None and args == ['daemon', 'status']:
                with patch.object(bridge.subprocess, 'run', return_value=completed):
                    return client._call(workspace, args, body, raw)
            if args[:2] == ['runtime', 'list']:
                return [dict(id=RUNTIME, workspace_id=PRIVATE, status='online')]
            if args[:3] == ['squad', 'member', 'list']:
                return []
            if args[:3] == ['agent', 'skills', 'list']:
                names = ['multica-create-issue'] if args[3] == PRIVATE_INTAKE else leader_skills
                return [dict(name=name, enabled=True) for name in names]
            if args[:2] == ['agent', 'get']:
                actor = next(copy.deepcopy(x) for x in self.cli.agents if x['id'] == args[2])
                actor.update(runtime_id=RUNTIME, instructions='Follow Squad Instructions.',
                             name='PrivateIntake' if actor['id'] == PRIVATE_INTAKE else 'Leader')
                return actor
            return self.cli.call(workspace, args, body, raw)

        fake = type('DaemonAwareCLI', (), {'call': staticmethod(call)})()
        with patch.dict(os.environ, {}, clear=True):
            report = task_preflight.collect(copy.deepcopy(SINGLE_CONFIG), dict(id=SOURCE), fake)
        self.assertEqual(report['status'], 'COLLECTED')
        self.assertEqual(report['daemon_status'], 'RUNNING')

    def test_collection_uses_local_squad_bootstrap_catalog_for_custom_agent_names(self):
        import local_state
        custom_catalog = Path(self.temp.name) / 'squad-bootstrap.json'
        custom_catalog.write_text(json.dumps({
            'agents': [{
                'stem': 'leader',
                'name': 'Leader-demo-u1024',
                'skills': ['multica-verification', 'multica-manage-skills'],
            }]
        }), encoding='utf-8')
        config = copy.deepcopy(SINGLE_CONFIG)

        def call(workspace, args, body=None, raw=False):
            if args[:2] == ['runtime', 'list']:
                return [dict(id=RUNTIME, workspace_id=PRIVATE, status='online')]
            if args[:2] == ['daemon', 'status']:
                return {'status': 'running'}
            if args[:3] == ['squad', 'member', 'list']:
                return []
            if args[:3] == ['agent', 'skills', 'list']:
                names = ['multica-create-issue'] if args[3] == PRIVATE_INTAKE else ['multica-verification', 'multica-manage-skills']
                return [dict(name=name, enabled=True) for name in names]
            if args[:2] == ['agent', 'get']:
                actor = next(copy.deepcopy(x) for x in self.cli.agents if x['id'] == args[2])
                actor.update(runtime_id=RUNTIME, instructions='Follow Squad Instructions.',
                             name='PrivateIntake' if actor['id'] == PRIVATE_INTAKE else 'Leader-demo-u1024')
                return actor
            return self.cli.call(workspace, args, body, raw)

        fake = type('CustomCatalogCLI', (), {'call': staticmethod(call)})()
        with patch.dict(os.environ, {}, clear=True), \
             patch.object(local_state, 'read_path', return_value=custom_catalog):
            report = task_preflight.collect(config, dict(id=SOURCE), fake)
        self.assertEqual(report['status'], 'COLLECTED')
        self.assertEqual(report['roles']['status'], 'DECLARED')
        leaders = [x for x in report['roles']['details'] if x['role'] == 'leader']
        self.assertEqual(len(leaders), 2)
        self.assertTrue(all(not x['missing_skills'] for x in leaders))


if __name__ == '__main__':
    unittest.main()
