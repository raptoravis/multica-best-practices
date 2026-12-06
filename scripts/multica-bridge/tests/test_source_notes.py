"""Public machine feedback must not wake the shared receipt Agent."""
import copy
import json
import unittest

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
        self.assertEqual([x['content'] for x in rows], ['/note\n已接单，等待后续处理'])
        self.assertTrue(worker.state['mappings'][SOURCE]['receipt']['returned_id'])
        self.assertEqual(worker.state['mappings'][SOURCE]['inbound'], {})

    def test_progress_uses_note_private_reply_remains_waking_and_notes_are_not_relayed(self):
        worker = bridge.Bridge(self.config, self.runtime, self.cli)
        worker.cycle()
        mirror = self.cli.records[PRIVATE][0]
        self.cli.add_comment(mirror['id'], 'BRIDGE_UPDATE: {"kind":"progress","message":"Checks started"}', author_id=PRIVATE_INTAKE)
        worker.cycle()
        source_comments = self.cli.issue_comments[SOURCE]
        self.assertEqual(source_comments[-1]['content'], '/note\nChecks started')
        self.cli.add_comment(SOURCE, '/NOTE Human-only observation', author_id=MEMBER, author_type='member')
        reply = self.cli.add_comment(SOURCE, 'Please continue the checks', author_id=MEMBER, author_type='member')
        worker.cycle()
        entry = worker.state['mappings'][SOURCE]
        self.assertEqual(set(entry['inbound']), {reply['id']})
        forwarded = self.cli.issue_comments[mirror['id']][-1]['content']
        self.assertFalse(bridge.is_note(forwarded))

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
            version=1, mode='internal', g0_ref=SOURCE, producer_ref=producer['id'],
            verified_ref=verified['id'], ready_ref=ready['id'], g4_ref=ref))
        mirror['status'] = 'done'
        self.cli.add_comment(mirror['id'], 'BRIDGE_RESULT: Delivered; acceptance recorded.', author_id=DEV_LEADER, created_at='2026-12-06T10:07:00Z')
        self.cli.lose_next = True
        with self.assertRaises(bridge.BridgeError):
            worker.cycle()
        before = copy.deepcopy(self.cli.keys)
        entry = bridge.read_json(self.runtime / 'state.json')['mappings'][SOURCE]
        self.assertTrue(entry['final']['body'].startswith('/note\nBridge completion summary (verification and human acceptance recorded):'))
        self.assertNotIn('independent verification still required', entry['final']['body'])
        bridge.Bridge(self.config, self.runtime, self.cli).cycle()
        self.assertEqual(self.cli.keys, before)
        self.assertEqual(self.source['status'], 'done')


if __name__ == '__main__':
    unittest.main()
