"""Offline regressions for bounded reads, unchanged reruns and write boundaries."""
import contextlib
import copy
import io
from pathlib import Path
import sys
import threading
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bootstrap_squad as bootstrap
from multica_client import MulticaError
from agent_args import verify_or_fill

WORKSPACE = '11111111-1111-1111-1111-111111111111'


class SetupReadBatchTests(unittest.TestCase):
    def fixture(self):
        templates = {f'multica-test-{n}': dict(name=f'multica-test-{n}', description='test',
                     content='body', files=[dict(path='reference.md', content='reference')]) for n in range(8)}
        records = {name: dict(payload, id=str(index), workspace_id=WORKSPACE)
                   for index, (name, payload) in enumerate(templates.items())}
        client = Mock()
        client.list_skills.return_value = list(records.values())
        by_id = {record['id']: record for record in records.values()}
        client.get_skill.side_effect = lambda ws, identifier: copy.deepcopy(by_id[identifier])
        return client, templates, by_id

    def sync(self, client, templates, dry_run=False):
        with contextlib.redirect_stdout(io.StringIO()):
            return bootstrap.ensure_skills(client, WORKSPACE, list(templates), templates, dry_run)

    def test_unchanged_reruns_preserve_ids_and_never_write(self):
        client, templates, records = self.fixture()
        # Server attachment IDs/order do not force updates.
        for record in records.values():
            record['files'][0]['id'] = 'server-attachment-id'
        first = self.sync(client, templates)
        self.assertEqual(self.sync(client, templates), first)
        self.assertEqual(client.get_skill.call_count, 16)  # Fresh reads on every invocation.
        client.update_skill.assert_not_called()
        client.create_skill.assert_not_called()

    def test_reads_overlap_but_never_exceed_four_and_finish_before_writes(self):
        client, templates, records = self.fixture()
        barrier = threading.Barrier(4)
        lock = threading.Lock()
        active, peak, finished = 0, 0, 0
        def read(ws, identifier):
            nonlocal active, peak, finished
            with lock:
                active += 1
                peak = max(peak, active)
            barrier.wait(timeout=5)
            with lock:
                active -= 1
                finished += 1
            return copy.deepcopy(records[identifier])
        client.get_skill.side_effect = read
        self.sync(client, templates)
        self.assertEqual((peak, finished), (4, 8))
        client.update_skill.assert_not_called()

    def test_unavailable_or_foreign_snapshot_stops_before_any_mutation(self):
        for failure in ('error', 'identity', 'attachments'):
            client, templates, records = self.fixture()
            # An earlier changed package must not be written before the batch validates.
            records['0']['content'] = 'old'
            if failure == 'identity':
                records['7']['workspace_id'] = 'foreign'
            elif failure == 'attachments':
                records['7']['files'] = None
            else:
                def read(ws, identifier):
                    if identifier == '7':
                        raise MulticaError('unavailable')
                    return copy.deepcopy(records[identifier])
                client.get_skill.side_effect = read
            with self.assertRaises(MulticaError):
                self.sync(client, templates)
            client.update_skill.assert_not_called()
            client.create_skill.assert_not_called()

    def test_changed_package_is_rechecked_and_updated_once(self):
        client, templates, records = self.fixture()
        records['0']['content'] = 'old'
        self.sync(client, templates)
        self.assertEqual(client.get_skill.call_count, 9)
        client.update_skill.assert_called_once_with(WORKSPACE, '0', {
            key: templates['multica-test-0'][key] for key in ('description', 'content', 'files')})

    def test_concurrent_change_after_prefetch_blocks_update(self):
        client, templates, records = self.fixture()
        records['0']['content'] = 'old'
        calls = 0
        def read(ws, identifier):
            nonlocal calls
            value = copy.deepcopy(records[identifier])
            if identifier == '0':
                calls += 1
                if calls > 1:
                    value['files'][0]['content'] = 'concurrent edit'
            return value
        client.get_skill.side_effect = read
        with self.assertRaisesRegex(MulticaError, 'Concurrent'):
            self.sync(client, templates)
        client.update_skill.assert_not_called()

    def test_preview_does_not_prefetch_or_write_packages(self):
        client, templates, records = self.fixture()
        self.sync(client, templates, dry_run=True)
        client.get_skill.assert_not_called()
        client.update_skill.assert_not_called()
        client.create_skill.assert_not_called()

    def test_unchanged_agent_settings_use_one_fresh_read_without_writes(self):
        client = Mock()
        snapshot = dict(id='agent', name='Leader', workspace_id=WORKSPACE,
                        runtime_id='runtime', custom_args=[], model='model', thinking_level='high')
        client.get_agent.return_value = copy.deepcopy(snapshot)
        self.assertEqual(verify_or_fill(client, WORKSPACE, snapshot, [], model=('model', 'high')), snapshot)
        client.get_agent.assert_called_once_with(WORKSPACE, 'agent')
        client.update_agent_runtime_settings.assert_not_called()

    def test_changed_agent_settings_still_require_post_write_readback(self):
        client = Mock()
        snapshot = dict(id='agent', name='Leader', workspace_id=WORKSPACE,
                        runtime_id='runtime', custom_args=[], model='old', thinking_level='high')
        client.get_agent.return_value = copy.deepcopy(snapshot)  # Server ignores the update.
        with self.assertRaisesRegex(MulticaError, 'read-back verification failed'):
            verify_or_fill(client, WORKSPACE, snapshot, [], model=('new', 'high'))
        self.assertEqual(client.get_agent.call_count, 2)
        client.update_agent_runtime_settings.assert_called_once()


if __name__ == '__main__':
    unittest.main()
