"""Offline migration and data-preservation checks for repository-local state."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts/multica-sync'))
import local_state
import setup_wizard as setup
import setup_cleanup


class LocalStateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='multica-local-state-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True,
                       capture_output=True, env=os.environ.copy())
        (self.root / '.gitignore').write_text('.cache/\n*.local.json\n*.local.env\n*.runtime/\nsquad-bootstrap.json\n')
        self.old = self.root / 'scripts/multica-sync/config.local.json'
        self.new = self.root / '.cache/config.local.json'
        self.old.parent.mkdir(parents=True)
        self.old.write_bytes(b'{"base_url":"https://fixture.example.invalid","api_token":"FIXTURE_SECRET"}')

    def test_readonly_discovery_and_file_migration(self):
        original = self.old.read_bytes()
        self.assertEqual(local_state.read_path(self.new, self.old, self.root), self.old)
        self.assertFalse(self.new.parent.exists())
        local_state.migrate_file(self.new, self.old, self.root)
        self.assertEqual(self.new.read_bytes(), original)
        self.assertFalse(self.old.exists())
        local_state.migrate_file(self.new, self.old, self.root)
        self.assertEqual(self.new.read_bytes(), original)

    def test_conflicts_and_links_are_not_overwritten(self):
        self.new.parent.mkdir()
        self.new.write_text('{}')
        old, new = self.old.read_bytes(), self.new.read_bytes()
        with self.assertRaises(local_state.LocalStateError):
            local_state.migrate_file(self.new, self.old, self.root)
        self.assertEqual((self.old.read_bytes(), self.new.read_bytes()), (old, new))
        with tempfile.TemporaryDirectory() as outside:
            try:
                (self.root / 'linked').symlink_to(outside, target_is_directory=True)
            except OSError:
                return
            with self.assertRaises(local_state.LocalStateError):
                local_state.migrate_directory(self.root / 'linked/state', self.old.parent, self.root)

    def test_lock_blocks_concurrent_intake_migration(self):
        old = self.old.parent / 'issue-intake'
        state = old / 'request.runtime/state.local.json'
        state.parent.mkdir(parents=True)
        state.write_bytes(b'{"phase":"assigned","issue_id":"fixture"}')
        current = self.root / '.cache/issue-intake'
        with local_state.Lock(old / 'request.runtime/lock.local.json'):
            with self.assertRaisesRegex(local_state.LocalStateError, 'active'):
                local_state.migrate_intake(current, old, self.root)
        self.assertFalse(current.exists())
        self.assertTrue(state.exists())

    def test_issue_recovery_and_ownership_journal_migrate_without_resetting(self):
        old = self.old.parent / 'issue-intake'
        state = old / 'request.runtime/state.local.json'
        state.parent.mkdir(parents=True)
        state.write_bytes(b'{"phase":"assigned","issue_id":"fixture"}')
        original = state.read_bytes()
        current = self.root / '.cache/issue-intake'
        self.assertEqual(local_state.read_path(current, old, self.root), old)
        local_state.migrate_intake(current, old, self.root)
        self.assertFalse(old.exists())
        self.assertEqual((current / 'request.runtime/state.local.json').read_bytes(), original)
        journal = self.old.parent / 'setup-owned.local.json'
        journal.write_text(json.dumps(dict(version=1, resources=[])))
        value = setup_cleanup.Journal(self.root)
        self.assertFalse(value.path.exists())
        value.save()
        self.assertEqual(value.path, self.root / '.cache/setup-owned.local.json')
        self.assertFalse(journal.exists())
