"""Argument setup against a loopback API, including server-side loss and races."""
import contextlib
import io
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
sys.path.insert(0, str(ROOT / 'scripts/tests'))
import bootstrap_squad as bootstrap
import clone_squad
from agent_args import CODEX_ARGS, verify_or_fill
from multica_client import MulticaClient, MulticaError
from onboarding_fixture import Fixture, PRIVATE, RUNTIME, RUNTIMES, TOKEN
import sync_skills


class ArgumentTests(unittest.TestCase):
    def test_reordered_skill_attachments_are_reused_and_changed_body_is_repaired(self):
        with Fixture() as fixture:
            result = self.run_bootstrap(fixture)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            skill = next(x for x in fixture.data['skills'].values() if len(x.get('files', [])) > 1)
            expected = {x['path']: x['content'] for x in skill['files']}
            skill['files'].reverse()
            before = fixture.counts()['writes']
            result = self.run_bootstrap(fixture)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(fixture.counts()['writes'], before)
            skill['files'][0]['content'] = 'Changed attachment body'
            start = len(fixture.requests)
            result = self.run_bootstrap(fixture)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            writes = [(x['method'], x['path']) for x in fixture.requests[start:] if x['method'] != 'GET']
            self.assertEqual(writes, [('PUT', '/api/skills/' + skill['id'])])
            self.assertEqual({x['path']: x['content'] for x in skill['files']}, expected)

    def test_repeat_repairs_only_changed_agent_without_rewriting_other_resources(self):
        with Fixture() as fixture:
            result = self.run_bootstrap(fixture)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            leader = next(x for x in fixture.data['agents'].values() if x['name'] == 'Leader')
            instructions = leader['instructions']
            leader['instructions'] = 'Changed remote instructions'
            before = len(fixture.requests)
            result = self.run_bootstrap(fixture)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            writes = [(x['method'], x['path']) for x in fixture.requests[before:] if x['method'] != 'GET']
            self.assertEqual(writes, [('PUT', '/api/agents/' + leader['id'])])
            self.assertEqual(leader['instructions'], instructions)

    def test_ambiguous_existing_agent_names_block_argument_writes(self):
        with Fixture() as fixture:
            client = MulticaClient(fixture.url, token=TOKEN)
            for _ in range(2):
                client.create_agent(PRIVATE, dict(name='Leader', runtime_id=RUNTIME,
                                                 instructions='preserve', custom_args=[]))
            before = json.dumps(fixture.data['agents'], sort_keys=True)
            result = self.run_bootstrap(fixture)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('ambiguous target Agent names', result.stderr)
            self.assertEqual(json.dumps(fixture.data['agents'], sort_keys=True), before)

    def test_creation_respects_configured_arguments_and_clone_sets_target_defaults(self):
        with tempfile.TemporaryDirectory() as folder, Fixture() as fixture:
            config = bootstrap.load_config(bootstrap.EXAMPLE_CONFIG)
            custom = ['-c', 'model="configured-model"', '--literal value']
            config['agents'][0]['custom_args'] = custom
            path = Path(folder) / 'config.json'
            path.write_text(json.dumps(config), encoding='utf-8')
            result = self.run_bootstrap(fixture, '--config', str(path))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(next(x for x in fixture.data['agents'].values() if x['name'] == 'Leader')['custom_args'], custom)
            client = MulticaClient(fixture.url, token=TOKEN)
            source = clone_squad.SourceSquad('clone', '', '', 'Cloned', [
                clone_squad.SourceAgent('Cloned', 'Leader', '', 'instructions', [])])
            with contextlib.redirect_stdout(io.StringIO()):
                identifiers = clone_squad.ensure_target_agents(client, PRIVATE, source, {}, RUNTIME, False, False)
            self.assertEqual(client.get_agent(PRIVATE, identifiers['Cloned'])['custom_args'], CODEX_ARGS)

    def test_changed_readback_identity_stops_before_any_argument_update(self):
        for key, value in (('runtime_id', 'different-runtime'), ('workspace_id', 'different-workspace'),
                           ('name', 'different-name')):
            with self.subTest(key=key), Fixture() as fixture:
                client = MulticaClient(fixture.url, token=TOKEN)
                snapshot = client.create_agent(PRIVATE, dict(name='Leader', runtime_id=RUNTIME, custom_args=[]))
                fixture.data['agents'][snapshot['id']][key] = value
                writes = fixture.counts()['writes']
                with self.assertRaises(MulticaError):
                    verify_or_fill(client, PRIVATE, snapshot, CODEX_ARGS)
                self.assertEqual(fixture.counts()['writes'], writes)

    def run_bootstrap(self, fixture, *flags):
        env = {key: value for key, value in os.environ.items() if not key.startswith('MULTICA_')}
        env.update(MULTICA_API_URL=fixture.url, MULTICA_API_TOKEN=TOKEN)
        return subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/multica-sync/bootstrap_squad.py'),
                               '--workspace', PRIVATE, '--runtime', RUNTIME, '--starter', 'bug-fix', *flags],
                              env=env, capture_output=True, text=True, encoding='utf-8', timeout=60)

    def test_new_agents_set_custom_args_preserve_existing_and_do_not_sweep_workspace(self):
        with Fixture() as fixture:
            client = MulticaClient(fixture.url, token=TOKEN)
            existing = client.create_agent(PRIVATE, dict(name='Leader', runtime_id=RUNTIME,
                instructions='old', custom_args=['-c', 'model="custom-model"', '--literal value']))
            unrelated = client.create_agent(PRIVATE, dict(name='Unrelated', runtime_id=RUNTIME, custom_args=[]))
            result = self.run_bootstrap(fixture)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            agents = client.list_agents(PRIVATE)
            self.assertEqual(len(agents), 6)
            self.assertEqual(client.get_agent(PRIVATE, existing['id'])['custom_args'], existing['custom_args'])
            self.assertEqual(client.get_agent(PRIVATE, unrelated['id'])['custom_args'], [])
            self.assertTrue(all(x['custom_args'] == CODEX_ARGS for x in agents
                                if x['name'] not in ('Leader', 'Unrelated')))
            before = fixture.snapshot()
            writes = fixture.counts()['writes']
            self.assertEqual(self.run_bootstrap(fixture).returncode, 0)
            self.assertEqual(fixture.counts()['writes'], writes)
            self.assertEqual(fixture.snapshot(), before)

    def test_existing_empty_and_null_arguments_are_filled_and_dry_run_is_read_only(self):
        for value in (None, []):
            with self.subTest(value=value), Fixture() as fixture:
                client = MulticaClient(fixture.url, token=TOKEN)
                existing = client.create_agent(PRIVATE, dict(name='Leader', runtime_id=RUNTIME, custom_args=value))
                before = fixture.snapshot()
                self.assertEqual(self.run_bootstrap(fixture, '--dry-run').returncode, 0)
                self.assertEqual(fixture.snapshot(), before)
                self.assertEqual(self.run_bootstrap(fixture).returncode, 0)
                self.assertEqual(client.get_agent(PRIVATE, existing['id'])['custom_args'], CODEX_ARGS)

    def test_dropped_create_arguments_are_repaired_and_failed_readback_blocks_squad_creation(self):
        for drop_update in (False, True):
            with self.subTest(drop_update=drop_update), Fixture() as fixture:
                original = fixture.route
                def route(method, path, body, scope):
                    if path == '/api/agents' and method == 'POST' or (
                            drop_update and path.startswith('/api/agents/') and method == 'PUT'):
                        body = {key: value for key, value in body.items() if key != 'custom_args'}
                    return original(method, path, body, scope)
                fixture.route = route
                result = self.run_bootstrap(fixture)
                self.assertEqual(result.returncode, 1 if drop_update else 0, result.stdout + result.stderr)
                if drop_update:
                    self.assertIn('read-back verification failed', result.stderr)
                    self.assertEqual(fixture.data['squads'], {})
                    self.assertEqual(len(fixture.data['agents']), 1)
                    fixture.route = original
                    self.assertEqual(self.run_bootstrap(fixture).returncode, 0)
                    self.assertEqual(len(fixture.data['agents']), 5)
                self.assertTrue(all(x['custom_args'] == CODEX_ARGS for x in fixture.data['agents'].values()))

    def test_non_codex_runtime_keeps_empty_arguments(self):
        with patch.dict(RUNTIMES[0], provider='claude'), Fixture() as fixture:
            result = self.run_bootstrap(fixture)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(all(x['custom_args'] == [] for x in fixture.data['agents'].values()))

    def test_concurrent_or_malformed_arguments_are_never_overwritten(self):
        for changed in (['--preserve-concurrent'], {'invalid': 'SECRET_SENTINEL'}):
            with self.subTest(changed=changed), Fixture() as fixture:
                client = MulticaClient(fixture.url, token=TOKEN)
                snapshot = client.create_agent(PRIVATE, dict(name='Leader', runtime_id=RUNTIME, custom_args=[]))
                fixture.data['agents'][snapshot['id']]['custom_args'] = changed
                with self.assertRaises(MulticaError) as error:
                    verify_or_fill(client, PRIVATE, snapshot, CODEX_ARGS)
                self.assertNotIn('SECRET_SENTINEL', str(error.exception))
                self.assertEqual(client.get_agent(PRIVATE, snapshot['id'])['custom_args'], changed)

    def test_explicit_token_works_without_environment_authentication(self):
        with patch.dict(os.environ, {'MULTICA_API_TOKEN': '', 'MULTICA_COOKIE': '', 'MULTICA_CSRF': ''}):
            client = MulticaClient.from_env('https://fixture.invalid', token='EXPLICIT_FIXTURE')
            self.assertEqual(client.token, 'EXPLICIT_FIXTURE')
            with self.assertRaises(MulticaError):
                MulticaClient.from_env('https://fixture.invalid')

    def test_missing_required_skill_stops_before_agent_mutations(self):
        client = unittest.mock.Mock()
        client.list_skills.return_value = []
        with self.assertRaisesRegex(MulticaError, 'BLOCKED'):
            bootstrap.ensure_skills(client, PRIVATE, ['multica-missing'], {}, False)
        client.create_skill.assert_not_called()
        client.create_agent.assert_not_called()
        with self.assertRaisesRegex(MulticaError, 'BLOCKED'):
            bootstrap.ensure_agents(client, PRIVATE, {'agents': [dict(stem='leader', skills=['multica-missing'])]},
                                    {}, RUNTIME, False, None)
        client.update_agent_instructions.assert_not_called()


class PackageSecretTests(unittest.TestCase):
    def test_payload_excludes_local_credentials_runtime_data_and_preserves_examples(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'SKILL.md').write_text('---\nname: multica-fixture\n---\n', encoding='utf-8')
            paths = ['config.local.env', 'config.local.json', 'nested/config.local.env',
                     '.env', 'nested/run.runtime/state.json', 'node_modules/token.txt']
            for relative in paths:
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('SECRET_SENTINEL', encoding='utf-8')
            (root / 'config.local.env.example').write_text('PLACEHOLDER', encoding='utf-8')
            payload = sync_skills.build_payload(root)
            self.assertNotIn('SECRET_SENTINEL', json.dumps(payload))
            self.assertIn('config.local.env.example', [x['path'] for x in payload['files']])

    def test_documented_local_credential_files_are_git_ignored(self):
        result = subprocess.run(['git', 'check-ignore', '--no-index',
            'templates/zh_CN/skills/tester/multica-test-t1-design/config.local.env',
            'templates/en_US/skills/tester/multica-test-t1-design/config.local.env'],
            cwd=ROOT, capture_output=True, text=True, timeout=10,
            env={key: value for key, value in os.environ.items() if not key.startswith('GIT_CONFIG_')})
        self.assertEqual(len(result.stdout.splitlines()), 2, result.stderr)


if __name__ == '__main__':
    unittest.main()
