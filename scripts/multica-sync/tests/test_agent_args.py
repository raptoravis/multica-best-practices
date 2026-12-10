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
from agent_args import CODEX_ARGS, default_model, model_settings, target_model, switch_runtime_and_args, verify_or_fill
from multica_client import MulticaClient, MulticaError
from onboarding_fixture import Fixture, PRIVATE, RUNTIME, RUNTIME2, RUNTIMES, TOKEN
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

    def run_bootstrap(self, fixture, *flags, prefix=False):
        env = {key: value for key, value in os.environ.items() if not key.startswith('MULTICA_')}
        env.update(MULTICA_API_URL=fixture.url, MULTICA_API_TOKEN=TOKEN)
        command = [sys.executable, '-B', str(ROOT / 'scripts/multica-sync/bootstrap_squad.py'),
                   '--workspace', PRIVATE, '--runtime', RUNTIME, '--starter', 'bug-fix']
        if not prefix and '--name-prefix' not in flags and '--no-name-prefix' not in flags:
            command.append('--no-name-prefix')
        command.extend(flags)
        return subprocess.run(command, env=env, capture_output=True, text=True, encoding='utf-8', timeout=60)

    def test_default_user_host_prefix_applies_to_created_agents_and_squad(self):
        with Fixture() as fixture:
            result = self.run_bootstrap(fixture, prefix=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            import socket
            expected_prefix = f'Audit user[{socket.gethostname()}]'
            squad_names = [item['name'] for item in fixture.data['squads'].values()]
            agent_names = {item['name'] for item in fixture.data['agents'].values()}
            self.assertEqual(squad_names, [expected_prefix + '-BugfixSquad'])
            self.assertEqual(agent_names, {
                expected_prefix + '-' + role
                for role in ('Leader', 'FrontendDev', 'BackendDev', 'Tester', 'Reviewer')
            })
            # Custom --name-prefix creates a separate isolated set in the same workspace.
            custom = self.run_bootstrap(fixture, '--name-prefix', 'bob[laptop]')
            self.assertEqual(custom.returncode, 0, custom.stdout + custom.stderr)
            self.assertEqual(len(fixture.data['squads']), 2)
            self.assertEqual(len(fixture.data['agents']), 10)
            self.assertIn('bob[laptop]-BugfixSquad', [item['name'] for item in fixture.data['squads'].values()])
            self.assertIn('bob[laptop]-Leader', [item['name'] for item in fixture.data['agents'].values()])

    def test_new_agents_are_private_only_for_me_and_readback_enforces_it(self):
        with Fixture() as fixture:
            result = self.run_bootstrap(fixture)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(len(fixture.data['agents']), 5)
            for agent in fixture.data['agents'].values():
                self.assertEqual(agent.get('visibility'), 'private')
                self.assertEqual(agent.get('permission_mode'), 'private')
            client = MulticaClient(fixture.url, token=TOKEN)
            source = clone_squad.SourceSquad('clone', '', '', 'Cloned', [
                clone_squad.SourceAgent('Cloned', 'Leader', '', 'instructions', [])])
            with contextlib.redirect_stdout(io.StringIO()):
                identifiers = clone_squad.ensure_target_agents(client, PRIVATE, source, {}, RUNTIME, False, False)
            cloned = client.get_agent(PRIVATE, identifiers['Cloned'])
            self.assertEqual(cloned.get('visibility'), 'private')
            self.assertEqual(cloned.get('permission_mode'), 'private')
        # A server overriding private creation back to public_to must fail closed before squad creation.
        with Fixture() as fixture:
            original = fixture.route
            def force_public(method, path, body, scope):
                result = original(method, path, body, scope)
                if method == 'POST' and path == '/api/agents' and isinstance(result, dict):
                    result['permission_mode'] = 'public_to'
                    result['visibility'] = 'workspace'
                return result
            fixture.route = force_public
            result = self.run_bootstrap(fixture)
            self.assertEqual(result.returncode, 1)
            self.assertIn('private permission_mode read-back verification failed', result.stderr)
            self.assertEqual(fixture.data['squads'], {})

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

    def test_non_codex_runtime_assigns_role_models_and_keeps_empty_arguments(self):
        expected = {
            'claude': (('opus', 'high'), ('sonnet', 'high'), ('sonnet', 'high')),
            'antigravity': (('gemini-4-neon-high', ''), ('gemini-4-carbon-high', ''), ('gemini-4-carbon-high', '')),
            'grok': (('grok-4.6', 'high'), ('grok-4.6', 'high'), ('grok-4.6', 'high')),
            'omp': (('openai-codex/gpt-5.5', 'high'), ('openai-codex/gpt-5.4', 'high'),
                    ('openai-codex/gpt-5.4', 'high')),
        }
        for provider, settings in expected.items():
            with self.subTest(provider=provider), patch.dict(RUNTIMES[0], provider=provider), Fixture() as fixture:
                result = self.run_bootstrap(fixture)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertTrue(all(x['custom_args'] == [] for x in fixture.data['agents'].values()))
                agents = {agent['name']: agent for agent in fixture.data['agents'].values()}
                self.assertEqual(tuple(model_settings(agents[name]) for name in ('Leader', 'BackendDev', 'Tester')),
                                 settings)
                before = fixture.snapshot()
                writes = fixture.counts()['writes']
                self.assertEqual(self.run_bootstrap(fixture).returncode, 0)
                self.assertEqual(fixture.counts()['writes'], writes)
                self.assertEqual(fixture.snapshot(), before)

    def test_antigravity_preserves_existing_custom_args_without_switch(self):
        with patch.dict(RUNTIMES[0], provider='antigravity'), Fixture() as fixture:
            client = MulticaClient(fixture.url, token=TOKEN)
            custom = ['--effort', 'high']
            existing = client.create_agent(PRIVATE, dict(name='Leader', runtime_id=RUNTIME, custom_args=custom))
            result = self.run_bootstrap(fixture)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(client.get_agent(PRIVATE, existing['id'])['custom_args'], custom)
            self.assertEqual(model_settings(client.get_agent(PRIVATE, existing['id'])), ('', ''))
            self.assertTrue(all(x['custom_args'] == [] for x in client.list_agents(PRIVATE) if x['name'] != 'Leader'))

    def test_switch_codex_to_antigravity_and_back_clears_managed_args_and_leaves_unrelated_agents(self):
        with patch.dict(RUNTIMES[1], name='Audit Antigravity', provider='antigravity'), Fixture() as fixture:
            client = MulticaClient(fixture.url, token=TOKEN)
            client.create_agent(PRIVATE, dict(name='Unrelated', runtime_id=RUNTIME, custom_args=CODEX_ARGS))
            # Initial setup on Codex
            result = self.run_bootstrap(fixture)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(all(x['runtime_id'] == RUNTIME and x['custom_args'] == CODEX_ARGS
                                for x in fixture.data['agents'].values()))
            # Dry-run switch to Antigravity must not mutate anything
            before = fixture.snapshot()
            result = self.run_bootstrap(fixture, '--runtime', RUNTIME2, '--dry-run')
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn('switch -> ' + RUNTIME2, result.stdout)
            self.assertIn('gemini-4-neon-high', result.stdout)
            self.assertEqual(fixture.snapshot(), before)
            # Execute switch to Antigravity
            result = self.run_bootstrap(fixture, '--runtime', RUNTIME2)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for agent in fixture.data['agents'].values():
                if agent['name'] == 'Unrelated':
                    self.assertEqual(agent['runtime_id'], RUNTIME)
                    self.assertEqual(agent['custom_args'], CODEX_ARGS)
                else:
                    self.assertEqual(agent['runtime_id'], RUNTIME2)
                    self.assertEqual(agent['custom_args'], [])
                    self.assertEqual(agent['thinking_level'], '')
            # Repeat on Antigravity is idempotent
            writes = fixture.counts()['writes']
            self.assertEqual(self.run_bootstrap(fixture, '--runtime', RUNTIME2).returncode, 0)
            self.assertEqual(fixture.counts()['writes'], writes)
            # Switch back to Codex fills managed CODEX_ARGS again
            result = self.run_bootstrap(fixture, '--runtime', RUNTIME)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for agent in fixture.data['agents'].values():
                self.assertEqual(agent['runtime_id'], RUNTIME)
                self.assertEqual(agent['custom_args'], CODEX_ARGS)
                if agent['name'] == 'Leader':
                    self.assertEqual(model_settings(agent), ('gpt-6.2-sol', 'high'))

    def test_existing_astra_all_squad_roles_migrate_to_sol_on_codex_setup(self):
        roles = ('Leader', 'Architect', 'Reviewer', 'ProductReviewer', 'ArchReviewer',
                 'DesignReviewer', 'FrontendReviewer', 'BackendReviewer', 'TestReviewer',
                 'Designer', 'FrontendDev', 'BackendDev', 'Tester', 'ProductManager', 'DevOps')
        flags = ('--starter', 'software-development-reviewed')
        for effort in ('high', 'medium', ''):
            with self.subTest(effort=effort), Fixture() as fixture:
                client = MulticaClient(fixture.url, token=TOKEN)
                existing = [client.create_agent(PRIVATE, dict(
                    name=role, runtime_id=RUNTIME, custom_args=CODEX_ARGS,
                    model='gpt-6.2-astra', thinking_level=effort)) for role in roles]
                unrelated = client.create_agent(PRIVATE, dict(
                    name='Unrelated', runtime_id=RUNTIME, custom_args=[],
                    model='gpt-6.2-astra', thinking_level='high'))
                before = fixture.snapshot()
                preview = self.run_bootstrap(fixture, *flags, '--dry-run')
                self.assertEqual(preview.returncode, 0, preview.stdout + preview.stderr)
                self.assertIn('gpt-6.2-sol', preview.stdout)
                self.assertEqual(fixture.snapshot(), before)
                result = self.run_bootstrap(fixture, *flags)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                for agent in existing:
                    self.assertEqual(model_settings(client.get_agent(PRIVATE, agent['id'])),
                                     ('gpt-6.2-sol', 'high' if agent['name'] == 'Tester' else
                                      effort or default_model('codex', agent['name'])[1]), agent['name'])
                self.assertEqual(client.get_agent(PRIVATE, unrelated['id']), unrelated)
                before = fixture.snapshot()
                writes = fixture.counts()['writes']
                result = self.run_bootstrap(fixture, *flags)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(fixture.counts()['writes'], writes)
                self.assertEqual(fixture.snapshot(), before)

    def test_legacy_tester_defaults_upgrade_and_switch_across_providers(self):
        presets = {'codex': ('gpt-6.2-sol', 'medium'),
                   'antigravity': ('gemini-4-carbon-medium', ''), 'claude': ('sonnet', 'medium')}
        for old_provider, before in presets.items():
            for provider in presets:
                with self.subTest(old=old_provider, target=provider):
                    record = dict(model=before[0], thinking_level=before[1])
                    self.assertEqual(target_model(record, provider, 'Tester', old_provider=old_provider,
                                                  switching_provider=old_provider != provider),
                                     default_model(provider, 'Tester'))

    def test_medium_roles_astra_and_custom_overrides_never_silently_survive(self):
        for role in ('ProductManager', 'DevOps'):
            record = dict(model='gpt-6.2-astra', thinking_level='')
            self.assertEqual(target_model(record, 'codex', role), default_model('codex', role))
        for provider in ('codex', 'antigravity', 'claude'):
            with self.subTest(provider=provider):
                record = dict(model='gpt-6.2-astra', thinking_level='high')
                self.assertEqual(target_model(record, provider, 'BackendDev', old_provider='codex',
                                              switching_provider=provider != 'codex'),
                                 default_model(provider, 'BackendDev'))
                self.assertEqual(target_model(record, provider, 'ProductManager', switching_provider=True),
                                 default_model(provider, 'ProductManager') if provider != 'codex' else
                                 ('gpt-6.2-sol', 'high'))
                with self.assertRaisesRegex(MulticaError, 'Astra model overrides'):
                    target_model({}, provider, 'BackendDev', custom_args=['--model=gpt-6.2-astra'])

    def test_manual_model_is_preserved_and_blocks_cross_provider_switch(self):
        with patch.dict(RUNTIMES[1], provider='claude'), Fixture() as fixture:
            client = MulticaClient(fixture.url, token=TOKEN)
            # A valid default for a different role still counts as a manual selection.
            settings = 'gpt-6.2-sol', 'medium'
            leader = client.create_agent(PRIVATE, dict(name='Leader', runtime_id=RUNTIME,
                                                        model=settings[0], thinking_level=settings[1]))
            result = self.run_bootstrap(fixture)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            before = fixture.snapshot()
            for flags in (('--dry-run',), ()):
                result = self.run_bootstrap(fixture, '--runtime', RUNTIME2, *flags)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('unmanaged model or thinking_level', result.stderr)
                self.assertEqual(fixture.snapshot(), before)
            self.assertEqual(model_settings(client.get_agent(PRIVATE, leader['id'])), settings)

    def test_dropped_effort_write_stops_bootstrap(self):
        with Fixture() as fixture:
            route = fixture.route

            def drop_effort(method, path, body, scope):
                if method == 'POST' and path == '/api/agents':
                    body = {key: value for key, value in body.items() if key != 'thinking_level'}
                return route(method, path, body, scope)

            fixture.route = drop_effort
            result = self.run_bootstrap(fixture)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('model read-back verification failed', result.stderr)
            self.assertFalse(fixture.data['squads'])
            fixture.route = route
            result = self.run_bootstrap(fixture)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            recovered = next(iter(fixture.data['agents'].values()))
            self.assertTrue(recovered['thinking_level'])

    def test_switch_runtime_blocks_on_unmanaged_custom_args_in_dry_run_and_run(self):
        with patch.dict(RUNTIMES[1], name='Audit Antigravity', provider='antigravity'), Fixture() as fixture:
            client = MulticaClient(fixture.url, token=TOKEN)
            custom = ['-c', 'model="custom-model"']
            client.create_agent(PRIVATE, dict(name='BackendDev', runtime_id=RUNTIME, custom_args=CODEX_ARGS))
            client.create_agent(PRIVATE, dict(name='Leader', runtime_id=RUNTIME, custom_args=custom))
            before_full = fixture.snapshot()
            before_agents = json.dumps(fixture.data['agents'], sort_keys=True)
            result = self.run_bootstrap(fixture, '--runtime', RUNTIME2, '--dry-run')
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('unmanaged custom_args', result.stderr)
            self.assertEqual(fixture.snapshot(), before_full)
            result = self.run_bootstrap(fixture, '--runtime', RUNTIME2)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('unmanaged custom_args', result.stderr)
            self.assertEqual(json.dumps(fixture.data['agents'], sort_keys=True), before_agents)
            self.assertEqual(fixture.data['squads'], {})

    def test_switch_runtime_detects_concurrent_change_and_failed_readback(self):
        with patch.dict(RUNTIMES[1], name='Audit Antigravity', provider='antigravity'), Fixture() as fixture:
            client = MulticaClient(fixture.url, token=TOKEN)
            snapshot = client.create_agent(PRIVATE, dict(name='Leader', runtime_id=RUNTIME, custom_args=CODEX_ARGS))
            fixture.data['agents'][snapshot['id']]['custom_args'] = ['--concurrent']
            writes = fixture.counts()['writes']
            with self.assertRaises(MulticaError):
                switch_runtime_and_args(client, PRIVATE, snapshot, RUNTIME2, 'codex', 'antigravity', [])
            self.assertEqual(fixture.counts()['writes'], writes)
            self.assertEqual(client.get_agent(PRIVATE, snapshot['id'])['runtime_id'], RUNTIME)
            # Simulate dropped runtime_id update on server
            fixture.data['agents'][snapshot['id']]['custom_args'] = list(CODEX_ARGS)
            original = fixture.route
            def route(method, path, body, scope):
                if method == 'PUT' and path == '/api/agents/' + snapshot['id']:
                    body = {k: v for k, v in body.items() if k != 'runtime_id'}
                return original(method, path, body, scope)
            fixture.route = route
            with self.assertRaises(MulticaError):
                switch_runtime_and_args(client, PRIVATE, snapshot, RUNTIME2, 'codex', 'antigravity', [])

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
