"""A crash between state/config writes is recoverable without losing mappings."""
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_bridge import bridge
from test_interface_bridge import V2
import config_transition


class TransitionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'bridge.local.json'
        self.runtime=bridge.runtime_path(self.path)
        self.before=copy.deepcopy(V2)
        self.after=dict(self.before,intake_agent_id=str(bridge.uuid.UUID(int=81)),intake_runtime_id=str(bridge.uuid.UUID(int=82)))
        bridge.atomic_json(self.path,self.before)
        worker=bridge.Bridge(self.before,self.runtime,None);worker.save();self.state=worker.state

    def interrupt(self):
        original=bridge.atomic_json
        def fail(path,value):
            original(path,value)
            if path==self.runtime/'state.json':raise OSError('simulated interruption')
        with patch.object(bridge,'atomic_json',side_effect=fail),self.assertRaises(OSError):
            config_transition.write(bridge,self.path,self.before,self.after,self.state)

    def test_preview_and_apply_recover_an_interrupted_pair_idempotently(self):
        self.interrupt()
        before=self.path.read_bytes();state=(self.runtime/'state.json').read_bytes()
        with self.assertRaisesRegex(bridge.BridgeError,'bridge-config'):
            bridge.config_load(self.path)
        self.assertTrue(config_transition.recover(bridge,self.path))
        self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual((self.runtime/'state.json').read_bytes(),state)
        self.assertTrue(config_transition.recover(bridge,self.path,apply=True))
        self.assertEqual(bridge.config_load(self.path),self.after)
        self.assertEqual(bridge.Bridge(self.after,self.runtime,None).state['mappings'],self.state['mappings'])
        self.assertFalse(config_transition.recover(bridge,self.path,apply=True))

    def test_concurrent_file_edits_block_recovery_without_resetting(self):
        self.interrupt()
        edited=dict(self.before,poll_seconds=300)
        bridge.atomic_json(self.path,edited)
        with self.assertRaisesRegex(bridge.BridgeError,'Concurrent edits'):
            config_transition.recover(bridge,self.path,apply=True)
        self.assertEqual(bridge.read_json(self.path),edited)
        self.assertTrue((self.runtime/config_transition.PENDING).exists())

    def test_legacy_omitted_defaults_are_not_mistaken_for_concurrent_edits(self):
        raw=dict(self.before);raw.pop('timeout_seconds');raw.pop('poll_seconds')
        bridge.atomic_json(self.path,raw)
        self.before=bridge.config_load(self.path)
        self.after=dict(self.before,intake_agent_id=self.after['intake_agent_id'],intake_runtime_id=self.after['intake_runtime_id'])
        self.interrupt()
        config_transition.recover(bridge,self.path,apply=True)
        self.assertEqual(bridge.config_load(self.path),self.after)


if __name__=='__main__':unittest.main()
