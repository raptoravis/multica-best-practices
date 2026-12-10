"""Offline tests for the workspace-visible personal Intake bot (<prefix>-Intake)."""
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import uuid

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts/multica-sync'))
import agent_args
import intake_setup
import setup_cleanup as cleanup
import setup_wizard as wizard

WS, RT_CLAUDE, RT_CODEX, DEV_SQ, FIX_SQ, INTAKE_ID = [str(uuid.UUID(int=n)) for n in range(1, 7)]
URL = 'https://fixture.example.invalid'


class FakeIntakeCLI:
    def __init__(self):
        self.agents = {}
        self.squads = {
            DEV_SQ: dict(id=DEV_SQ, name='alice[pc-work]-DevSquad', workspace_id=WS),
            FIX_SQ: dict(id=FIX_SQ, name='alice[pc-work]-BugfixSquad', workspace_id=WS),
        }
        self.runtimes = [
            dict(id=RT_CLAUDE, name='Claude', provider='claude', workspace_id=WS),
            dict(id=RT_CODEX, name='Codex', provider='codex', workspace_id=WS),
        ]
        self.writes = []
        self.force_private_on_create = False

    def call(self, workspace, args, raw=False):
        if args == ['squad', 'list']:
            return copy.deepcopy(list(self.squads.values()))
        if args[:2] == ['squad', 'get']:
            return copy.deepcopy(self.squads[args[2]])
        if args == ['runtime', 'list']:
            return copy.deepcopy(self.runtimes)
        if args == ['agent', 'list']:
            return copy.deepcopy(list(self.agents.values()))
        if args[:2] == ['agent', 'get']:
            return copy.deepcopy(self.agents[args[2]])
        if args[:2] == ['agent', 'create']:
            self.writes.append(list(args))
            mode = args[args.index('--permission-mode') + 1] if '--permission-mode' in args else 'private'
            targets = [dict(target_type='workspace', target_id=workspace)] if '--public-to-workspace' in args else []
            if self.force_private_on_create:
                mode = 'private'
                targets = []
            record = dict(
                id=INTAKE_ID,
                workspace_id=workspace,
                name=args[args.index('--name') + 1],
                runtime_id=args[args.index('--runtime-id') + 1],
                instructions=args[args.index('--instructions') + 1],
                permission_mode=mode,
                invocation_targets=targets,
                custom_args=json.loads(args[args.index('--custom-args') + 1]) if '--custom-args' in args else [],
                model=args[args.index('--model') + 1] if '--model' in args else '',
                thinking_level=args[args.index('--thinking-level') + 1] if '--thinking-level' in args else '',
            )
            self.agents[INTAKE_ID] = record
            return copy.deepcopy(record)
        if args[:2] == ['agent', 'update']:
            self.writes.append(list(args))
            record = self.agents[args[2]]
            if '--instructions' in args:
                record['instructions'] = args[args.index('--instructions') + 1]
            if '--runtime-id' in args:
                record['runtime_id'] = args[args.index('--runtime-id') + 1]
            if '--custom-args' in args:
                record['custom_args'] = json.loads(args[args.index('--custom-args') + 1])
            if '--permission-mode' in args:
                record['permission_mode'] = args[args.index('--permission-mode') + 1]
            if '--public-to-workspace' in args:
                record['invocation_targets'] = [dict(target_type='workspace', target_id=workspace)]
            if '--model' in args:
                record['model'] = args[args.index('--model') + 1]
            if '--thinking-level' in args:
                record['thinking_level'] = args[args.index('--thinking-level') + 1]
            return copy.deepcopy(record)
        raise AssertionError(args)


class IntakeSetupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='intake-setup-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True, capture_output=True, env=os.environ.copy())
        (self.root / '.gitignore').write_text('.cache/\n*.local.json\n', encoding='utf-8')
        for lang in ('zh_CN', 'en_US'):
            target = self.root / 'templates' / lang / 'agents/intake.md'
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / 'templates' / lang / 'agents/intake.md', target)
        self.wizard = wizard.Wizard(wizard.parser(output_lang='en').parse_args(['--mode', 'run']), self.root)
        self.wizard.env['MULTICA_API_URL'] = URL
        self.cli = self.wizard.cli = FakeIntakeCLI()

    def run_ensure(self, provider='claude', runtime_id=RT_CLAUDE, language='zh_CN', dry_run=False):
        with contextlib.redirect_stdout(io.StringIO()):
            return intake_setup.ensure_intake(
                self.wizard, WS, runtime_id, provider, 'alice[pc-work]', language,
                'alice[pc-work]-DevSquad', 'alice[pc-work]-BugfixSquad', dry_run=dry_run,
            )

    def test_dry_run_previews_intake_without_writes(self):
        self.assertIsNone(self.run_ensure(dry_run=True))
        self.assertEqual(self.cli.writes, [])
        self.assertEqual(self.cli.agents, {})

    def test_run_creates_workspace_visible_intake_with_bound_routes_and_receipt(self):
        with patch.dict(os.environ, MULTICA_SETUP_TRACK_CREATES='1'):
            created_id = self.run_ensure()
        self.assertEqual(created_id, INTAKE_ID)
        record = self.cli.agents[INTAKE_ID]
        self.assertEqual(record['name'], 'alice[pc-work]-Intake')
        self.assertEqual(record['permission_mode'], 'public_to')
        self.assertEqual(record['invocation_targets'], [dict(target_type='workspace', target_id=WS)])
        self.assertIn('alice[pc-work]-DevSquad', record['instructions'])
        self.assertIn(DEV_SQ, record['instructions'])
        self.assertIn('alice[pc-work]-BugfixSquad', record['instructions'])
        self.assertIn(FIX_SQ, record['instructions'])
        self.assertEqual((record['model'], record['thinking_level']), ('sonnet', 'medium'))
        # Receipt recorded in isolated root's .cache/setup-owned.local.json.
        journal = cleanup.Journal(self.root).data['resources']
        self.assertEqual([(x['kind'], x['id'], x['name'], x['status']) for x in journal],
                         [('agent', INTAKE_ID, 'alice[pc-work]-Intake', 'created')])
        # Repeat run is completely idempotent (zero writes).
        self.cli.writes.clear()
        self.assertEqual(self.run_ensure(), INTAKE_ID)
        self.assertEqual(self.cli.writes, [])

    def test_readback_fails_closed_if_server_forces_intake_private(self):
        self.cli.force_private_on_create = True
        with self.assertRaisesRegex(wizard.SetupError, 'workspace visibility read-back'):
            self.run_ensure()

    def test_existing_private_intake_upgrades_to_workspace_public_and_switches_provider(self):
        self.run_ensure(provider='claude', runtime_id=RT_CLAUDE)
        # Simulate accidental private setting and switch to Codex runtime.
        self.cli.agents[INTAKE_ID]['permission_mode'] = 'private'
        self.cli.agents[INTAKE_ID]['invocation_targets'] = []
        self.cli.writes.clear()
        self.run_ensure(provider='codex', runtime_id=RT_CODEX)
        record = self.cli.agents[INTAKE_ID]
        self.assertEqual(record['permission_mode'], 'public_to')
        self.assertEqual(record['invocation_targets'], [dict(target_type='workspace', target_id=WS)])
        self.assertEqual(record['runtime_id'], RT_CODEX)
        self.assertEqual(record['custom_args'], agent_args.CODEX_ARGS)
        self.assertEqual((record['model'], record['thinking_level']), ('gpt-6.2-sol', 'medium'))
        # Unmanaged custom_args blocks switching back to Claude.
        self.cli.agents[INTAKE_ID]['custom_args'] = ['--custom-flag']
        with self.assertRaisesRegex(wizard.SetupError, 'unmanaged custom_args'):
            self.run_ensure(provider='claude', runtime_id=RT_CLAUDE)

    def test_legacy_cleanup_recovers_only_own_prefixed_intake_bot(self):
        sync = self.root / 'scripts/multica-sync'
        sync.mkdir(parents=True)
        shutil.copyfile(ROOT / 'scripts/multica-sync/squad-bootstrap.example.json',
                        sync / 'squad-bootstrap.example.json')
        bob_id = str(uuid.UUID(int=99))
        instructions = intake_setup.render_instructions(
            self.root, 'zh_CN', 'alice[pc-work]-DevSquad', DEV_SQ, 'alice[pc-work]-BugfixSquad', FIX_SQ)
        self.cli.agents[INTAKE_ID] = dict(
            id=INTAKE_ID, name='alice[pc-work]-Intake', workspace_id=WS,
            runtime_id=RT_CLAUDE, permission_mode='public_to', instructions=instructions)
        self.cli.agents[bob_id] = dict(
            id=bob_id, name='bob[mac]-Intake', workspace_id=WS,
            runtime_id=RT_CLAUDE, permission_mode='public_to', instructions=instructions)
        # Legacy recovery checks agent/squad/skill lists; add minimal handlers.
        orig_call = self.cli.call
        def extended(workspace, args, raw=False):
            if args == ['skill', 'list']:
                return []
            if args[:3] == ['agent', 'skills', 'list']:
                return []
            return orig_call(workspace, args, raw)
        self.cli.call = extended
        found = cleanup.legacy_resources(self.wizard, WS, URL, [], name_prefix='alice[pc-work]')
        self.assertEqual([(x['kind'], x['id'], x['name']) for x in found],
                         [('agent', INTAKE_ID, 'alice[pc-work]-Intake')])


if __name__ == '__main__':
    unittest.main()
