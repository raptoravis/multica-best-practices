"""Public machine feedback must not wake the shared receipt Agent."""
import copy
import unittest

import test_agent_intake as fixtures
from test_bridge import bridge, SOURCE, PRIVATE, TEAM, MEMBER


class SourceNoteTests(unittest.TestCase):
    setUp=fixtures.AssignmentBridgeTests.setUp

    def test_deterministic_receipt_is_one_note_across_recovery_and_cycles(self):
        self.cli.lose_next=True
        with self.assertRaises(bridge.BridgeError):
            bridge.Bridge(self.config,self.runtime,self.cli).cycle()
        worker=bridge.Bridge(self.config,self.runtime,self.cli)
        worker.cycle();worker.cycle()
        rows=self.cli.issue_comments[SOURCE]
        self.assertEqual([x['content'] for x in rows],['/note\n已接单，等待后续处理'])
        self.assertTrue(worker.state['mappings'][SOURCE]['intake_receipt']['returned_id'])
        self.assertEqual(worker.state['mappings'][SOURCE]['inbound'],{})

    def test_upgraded_mapping_adopts_old_agent_receipt_instead_of_posting_again(self):
        old=self.cli.add_comment(SOURCE,'已收到，等待后续处理',author_id=fixtures.INTAKE,author_type='agent')
        worker=bridge.Bridge(self.config,self.runtime,self.cli);worker.cycle()
        self.assertEqual(worker.state['mappings'][SOURCE]['intake_receipt']['returned_id'],old['id'])
        self.assertEqual(len(self.cli.issue_comments[SOURCE]),1)

    def test_progress_uses_note_private_reply_remains_waking_and_notes_are_not_relayed(self):
        worker=bridge.Bridge(self.config,self.runtime,self.cli)
        worker.cycle()
        parent=self.cli.records[PRIVATE][0]
        self.cli.add_comment(parent['id'],'BRIDGE_UPDATE: {"kind":"progress","message":"Checks started"}')
        worker.cycle()
        source_comments=self.cli.issue_comments[SOURCE]
        self.assertEqual(source_comments[-1]['content'],'/note\nChecks started')
        self.cli.add_comment(SOURCE,'/NOTE Human-only observation',author_id=MEMBER,author_type='member')
        reply=self.cli.add_comment(SOURCE,'Please continue the checks',author_id=MEMBER,author_type='member')
        worker.cycle()
        entry=worker.state['mappings'][SOURCE]
        self.assertEqual(set(entry['inbound']),{reply['id']})
        forwarded=self.cli.issue_comments[parent['id']][-1]['content']
        self.assertFalse(bridge.is_note(forwarded))

    def test_final_note_is_neutral_and_retries_keep_exact_body(self):
        worker=bridge.Bridge(self.config,self.runtime,self.cli)
        worker.cycle()
        self.cli.dispatch(status='done')
        parent=self.cli.records[PRIVATE][0]
        parent['status']='done'
        self.cli.add_comment(parent['id'],'BRIDGE_RESULT: Delivered; acceptance recorded.')
        self.cli.lose_next=True
        with self.assertRaises(bridge.BridgeError):worker.cycle()
        before=copy.deepcopy(self.cli.keys)
        entry=bridge.read_json(self.runtime/'state.json')['mappings'][SOURCE]
        self.assertTrue(entry['result_public_content'].startswith('/note\nBridge completion summary (interface-reported;'))
        self.assertNotIn('independent verification still required',entry['result_public_content'])
        bridge.Bridge(self.config,self.runtime,self.cli).cycle()
        self.assertEqual(self.cli.keys,before)
        self.assertEqual(self.source['status'],'done')

    def test_note_prefix_has_native_token_semantics(self):
        for value in ['/note test','  /NOTE\ntext','/note']:
            self.assertTrue(bridge.is_note(value))
        for value in ['/notes','/ note','ordinary /note message']:
            self.assertFalse(bridge.is_note(value))

    def test_pre_upgrade_pending_feedback_keeps_its_original_bytes(self):
        worker=bridge.Bridge(self.config,self.runtime,self.cli);worker.cycle()
        parent=self.cli.records[PRIVATE][0]
        comment=self.cli.add_comment(parent['id'],'BRIDGE_UPDATE: {"kind":"progress","message":"Original feedback"}')
        entry=worker.state['mappings'][SOURCE]
        entry['outbound'][comment['id']]={'content':'Original feedback'}
        worker.save()
        bridge.Bridge(self.config,self.runtime,self.cli).cycle()
        self.assertEqual(self.cli.issue_comments[SOURCE][-1]['content'],'Original feedback')
        self.assertNotIn('transport_content',bridge.read_json(self.runtime/'state.json')['mappings'][SOURCE]['outbound'][comment['id']])

    def test_pre_upgrade_pending_final_retries_the_old_header_and_body(self):
        worker=bridge.Bridge(self.config,self.runtime,self.cli);worker.cycle()
        self.cli.dispatch(status='done')
        parent=self.cli.records[PRIVATE][0];parent['status']='done'
        comment=self.cli.add_comment(parent['id'],'BRIDGE_RESULT: Original accepted result')
        entry=worker.state['mappings'][SOURCE]
        entry.update(phase='result_pending',result='Original accepted result',result_comment_id=comment['id'])
        worker.save();self.cli.lose_next=True
        with self.assertRaises(bridge.BridgeError):worker.cycle()
        expected='Bridge completion summary (producer-reported; independent verification still required):\n\nOriginal accepted result'
        self.assertEqual(self.cli.issue_comments[SOURCE][-1]['content'],expected)
        before=copy.deepcopy(self.cli.keys)
        bridge.Bridge(self.config,self.runtime,self.cli).cycle()
        self.assertEqual(self.cli.keys,before)
        self.assertEqual(self.source['status'],'done')


if __name__=='__main__':unittest.main()
