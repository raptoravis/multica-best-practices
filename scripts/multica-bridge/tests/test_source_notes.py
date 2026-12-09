"""Public machine feedback must not wake the shared receipt Agent."""
import copy
import http.client
import json
import unittest
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

import test_agent_intake as fixtures
from test_single_task import DEV_LEADER, PRIVATE_INTAKE, PRODUCER
from test_bridge import bridge, SOURCE, PRIVATE, TEAM, MEMBER


class SourceNoteTests(unittest.TestCase):
    setUp = fixtures.AssignmentBridgeTests.setUp

    def test_deterministic_receipt_is_one_note_across_recovery_and_cycles(self):
        self.cli.lose_next = True
        with self.assertRaises(bridge.BridgeError):
            bridge.Bridge(self.config, self.runtime, self.cli).cycle()
        worker = bridge.Bridge(self.config, self.runtime, self.cli)
        worker.cycle()
        worker.cycle()
        rows = self.cli.issue_comments[SOURCE]
        self.assertEqual([x['content'] for x in rows], ['已接单，等待后续处理'])
        self.assertTrue(worker.state['mappings'][SOURCE]['receipt']['returned_id'])
        self.assertEqual(worker.state['mappings'][SOURCE]['inbound'], {})
        self.assertTrue(self.cli.public_calls)
        self.assertTrue(all(x[4] == [self.config['intake_agent_id']] for x in self.cli.public_calls))

    def test_progress_uses_note_private_reply_remains_waking_and_notes_are_not_relayed(self):
        worker = bridge.Bridge(self.config, self.runtime, self.cli)
        worker.cycle()
        mirror = self.cli.records[PRIVATE][0]
        self.cli.add_comment(mirror['id'], 'BRIDGE_UPDATE: {"kind":"progress","message":"Checks started"}', author_id=PRIVATE_INTAKE)
        worker.cycle()
        source_comments = self.cli.issue_comments[SOURCE]
        self.assertEqual(source_comments[-1]['content'], 'Checks started')
        self.assertEqual(self.cli.public_calls[-1][4], [self.config['intake_agent_id']])
        self.cli.add_comment(SOURCE, '/NOTE Human-only observation', author_id=MEMBER, author_type='member')
        reply = self.cli.add_comment(SOURCE, 'Please continue the checks', author_id=MEMBER, author_type='member')
        worker.cycle()
        entry = worker.state['mappings'][SOURCE]
        self.assertEqual(set(entry['inbound']), {reply['id']})
        forwarded = self.cli.issue_comments[mirror['id']][-1]['content']
        self.assertFalse(bridge.is_note(forwarded))

    def test_all_update_kinds_use_clean_silent_comments(self):
        worker = bridge.Bridge(self.config, self.runtime, self.cli)
        worker.cycle()
        mirror = self.cli.records[PRIVATE][0]
        for kind in ('progress', 'question', 'blocked'):
            self.cli.add_comment(mirror['id'], 'BRIDGE_UPDATE: %s\n### Status\n%s' % (kind, kind), author_id=PRIVATE_INTAKE)
            worker.cycle()
            self.assertEqual(self.cli.public_calls[-1][2], '### Status\n' + kind)
            self.assertEqual(self.cli.public_calls[-1][4], [self.config['intake_agent_id']])

    def test_legacy_outbound_keeps_original_body_and_key(self):
        worker = bridge.Bridge(self.config, self.runtime, self.cli)
        worker.cycle()
        mirror = self.cli.records[PRIVATE][0]
        update = self.cli.add_comment(mirror['id'], 'BRIDGE_UPDATE: progress\nChecks started', author_id=PRIVATE_INTAKE)
        entry = worker.state['mappings'][SOURCE]
        entry['outbound'][update['id']] = {'body': '/note\nChecks started', 'kind': 'progress'}
        worker.save()
        worker.cycle()
        self.assertEqual(self.cli.issue_comments[SOURCE][-1]['content'], '/note\nChecks started')
        before = copy.deepcopy(self.cli.keys)
        bridge.Bridge(self.config, self.runtime, self.cli).cycle()
        self.assertEqual(self.cli.keys, before)

    def test_final_note_is_neutral_and_retries_keep_exact_body(self):
        worker = bridge.Bridge(self.config, self.runtime, self.cli)
        worker.cycle()
        mirror = self.cli.records[PRIVATE][0]
        mirror['assignee_type'] = 'squad'
        mirror['assignee_id'] = self.config['routes']['development']['squad_id']
        worker.cycle()
        producer = self.cli.add('Actual execution evidence', PRODUCER, mirror['id'], stamp='2026-12-06T10:01:00Z')
        verified = self.cli.add('BRIDGE_VERIFIED: PASS\nVerified checks.', DEV_LEADER, mirror['id'], stamp='2026-12-06T10:02:00Z')
        ready = self.cli.add('BRIDGE_UPDATE: {"kind":"question","message":"Verified; please accept."}', DEV_LEADER, mirror['id'], stamp='2026-12-06T10:03:00Z')
        self.cli.now = '2026-12-06T10:04:00Z'
        worker.cycle()
        g4 = self.cli.add('验收通过', MEMBER, SOURCE, '2026-12-06T10:05:00Z', human=True)
        self.cli.now = '2026-12-06T10:06:00Z'
        worker.cycle()
        ref = worker.state['mappings'][SOURCE]['inbound'][g4['id']]['returned_id']
        mirror['metadata']['bridge_delivery'] = json.dumps(dict(
            mode='internal', g0_ref=SOURCE, producer_ref=producer['id'],
            verified_ref=verified['id'], ready_ref=ready['id'], g4_ref=ref))
        mirror['status'] = 'done'
        self.cli.add_comment(mirror['id'], 'BRIDGE_RESULT: Delivered; acceptance recorded.', author_id=DEV_LEADER, created_at='2026-12-06T10:07:00Z')
        self.cli.lose_next = True
        with self.assertRaises(bridge.BridgeError):
            worker.cycle()
        before = copy.deepcopy(self.cli.keys)
        entry = bridge.read_json(self.runtime / 'state.json')['mappings'][SOURCE]
        self.assertTrue(entry['final']['body'].startswith('Bridge completion summary (verification and human acceptance recorded):'))
        self.assertNotIn('independent verification still required', entry['final']['body'])
        bridge.Bridge(self.config, self.runtime, self.cli).cycle()
        self.assertEqual(self.cli.keys, before)
        self.assertEqual(self.source['status'], 'done')
        self.assertFalse(self.cli.public_calls[-1][2].startswith('/note'))
        self.assertEqual(self.cli.public_calls[-1][4], [self.config['intake_agent_id']])


class PublicCommentTransportTests(unittest.TestCase):
    def test_api_keeps_content_key_and_suppression_out_of_body(self):
        cli = object.__new__(bridge.CLI)
        cli.timeout = 2
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {
                'MULTICA_TASK_CONFIG_ROOT': folder, 'MULTICA_API_URL': 'https://fixture.invalid',
                'MULTICA_API_TOKEN': 'FIXTURE_SECRET'}, clear=True), patch('urllib.request.urlopen') as request:
            response = request.return_value.__enter__.return_value
            response.read.return_value = json.dumps({'id': SOURCE}).encode()
            response.status = 201
            cli.public_comment(TEAM, SOURCE, '### Status\n已接单', 'stable-key', [MEMBER])
            sent = request.call_args.args[0]
            self.assertEqual(sent.full_url, 'https://fixture.invalid/api/issues/%s/comments' % SOURCE)
            self.assertEqual(sent.method, 'POST')
            headers = {k.lower(): v for k, v in sent.header_items()}
            self.assertEqual(headers['idempotency-key'], 'stable-key')
            self.assertEqual(headers['x-workspace-id'], TEAM)
            self.assertEqual(headers['authorization'], 'Bearer FIXTURE_SECRET')
            self.assertEqual(json.loads(sent.data.decode()),
                {'content': '### Status\n已接单', 'suppress_agent_ids': [MEMBER]})

    def test_native_login_and_redacted_failure(self):
        cli = object.__new__(bridge.CLI)
        cli.timeout = 2
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {'MULTICA_TASK_CONFIG_ROOT': folder}, clear=True):
            Path(folder, 'config.json').write_text(json.dumps({'server_url': 'https://fixture.invalid', 'token': 'FIXTURE_SECRET'}))
            def fail(client, *args, **kwargs):
                self.assertEqual(client._headers['Idempotency-Key'], 'stable-key')
                self.assertEqual(client.token, 'FIXTURE_SECRET')
                raise bridge.MulticaError('FIXTURE_SECRET raw remote error')
            with patch.object(bridge.MulticaClient, '_request', fail):
                with self.assertRaises(bridge.BridgeError) as error:
                    cli.public_comment(TEAM, SOURCE, '已接单', 'stable-key', [])
                self.assertNotIn('FIXTURE_SECRET', str(error.exception))
            with patch.object(bridge.MulticaClient, '_request',
                              side_effect=http.client.RemoteDisconnected('Remote end closed')):
                with self.assertRaisesRegex(bridge.BridgeError, 'Silent public comment failed'):
                    cli.public_comment(TEAM, SOURCE, '已接单', 'stable-key', [])

    def test_api_client_strips_whitespace_and_isolates_token_across_hosts(self):
        cli = object.__new__(bridge.CLI)
        cli.timeout = 2
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, 'config.json').write_text(json.dumps({
                'server_url': '  https://fixture.invalid  ', 'token': '  FIXTURE_SECRET  '}))
            # Whitespace-only env vars fall back cleanly and strip file values.
            with patch.dict(os.environ, {
                    'MULTICA_TASK_CONFIG_ROOT': folder,
                    'MULTICA_API_URL': '   ', 'MULTICA_API_TOKEN': '   '}, clear=True):
                client = cli.api_client()
                self.assertEqual(client.token, 'FIXTURE_SECRET')
            # Overriding MULTICA_API_URL to a different host must NOT reuse config.json token.
            with patch.dict(os.environ, {
                    'MULTICA_TASK_CONFIG_ROOT': folder,
                    'MULTICA_API_URL': 'https://other.invalid'}, clear=True):
                with self.assertRaisesRegex(bridge.BridgeError, 'Bridge API access requires'):
                    cli.api_client()
            # Same origin override may still reuse config.json token.
            with patch.dict(os.environ, {
                    'MULTICA_TASK_CONFIG_ROOT': folder,
                    'MULTICA_API_URL': 'https://fixture.invalid/'}, clear=True):
                client = cli.api_client()
                self.assertEqual(client.token, 'FIXTURE_SECRET')


if __name__ == '__main__':
    unittest.main()
