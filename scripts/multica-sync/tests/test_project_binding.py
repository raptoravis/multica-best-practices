"""Project identity, repository attachment and uncertain-write recovery, offline."""
import copy
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import project_binding as binding
import setup_wizard as setup

WS, PID, DAEMON = ['%08d-1111-1111-1111-111111111111' % n for n in (1, 2, 3)]


class CLI:
    def __init__(self):
        self.projects, self.resources, self.writes = [], [], []
        self.lose_create = self.lose_resource = self.drop_create = False

    def call(self, workspace, args):
        if args[:2] == ['daemon', 'status']:
            return dict(status='stopped')
        if args[:2] == ['project', 'list']:
            return copy.deepcopy([x for x in self.projects if bool(x.get('archived_at')) == ('--archived' in args)])
        if args[:2] == ['project', 'get']:
            return copy.deepcopy(next(x for x in self.projects if x['id'] == args[2]))
        if args[:3] == ['project', 'resource', 'list']:
            return copy.deepcopy(self.resources)
        self.writes.append(args)
        if args[:2] == ['project', 'create']:
            value = dict(id=PID, workspace_id=workspace, title=args[args.index('--title') + 1],
                         description=args[args.index('--description') + 1])
            if not self.drop_create:
                self.projects.append(value)
            if self.lose_create or self.drop_create:
                self.lose_create = False
                raise setup.SetupError('Uncertain creation')
            return copy.deepcopy(value)
        if args[:3] == ['project', 'resource', 'add']:
            value = dict(id=DAEMON, project_id=args[3], workspace_id=workspace,
                         resource_type=args[args.index('--type') + 1],
                         resource_ref=json.loads(args[args.index('--ref') + 1]))
            self.resources.append(value)
            if self.lose_resource:
                self.lose_resource = False
                raise setup.SetupError('Uncertain resource creation')
            return copy.deepcopy(value)
        raise AssertionError(args)


class ProjectBindingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True, capture_output=True, env=os.environ.copy())
        (self.root / '.gitignore').write_text('.cache/\n', encoding='utf-8')
        self.repo = self.root / 'product'; self.repo.mkdir()
        self.wizard = setup.Wizard(setup.parser().parse_args([]), self.root)
        self.wizard.env['MULTICA_API_URL'] = 'https://example.invalid'
        self.cli = self.wizard.cli = CLI()
        self.runtime = dict(id=DAEMON, daemon_id=DAEMON, metadata=dict(launched_by='desktop'),
                            device_info=socket.gethostname() + ' runtime')
        # The real project lock, without requiring a second template checkout.
        self.bridge_patch = patch.object(setup, 'load_bridge_module', return_value=setup.load_bridge_module(setup.ROOT))
        self.bridge_patch.start(); self.addCleanup(self.bridge_patch.stop)

    def plan(self, selector=None, cached=None):
        return binding.plan(self.wizard, WS, self.runtime, [str(self.repo)], selector, cached,
                            ['https://github.com/example/product'])

    def provision(self):
        return binding.provision(self.wizard, self.plan())

    def test_preview_writes_nothing_and_run_reuses_project_and_resource(self):
        plan = self.plan()
        self.assertEqual(plan['project_id'], None)
        self.assertFalse((self.root / '.cache').exists())
        self.assertFalse(self.cli.writes)
        self.assertEqual(self.provision(), PID)
        self.assertEqual(self.provision(), PID)
        self.assertEqual(len(self.cli.writes), 3)
        self.assertEqual(self.cli.resources[0]['resource_ref']['daemon_id'], DAEMON)

    def test_existing_manual_project_and_repository_are_preserved(self):
        self.provision()
        self.cli.projects[0]['description'] = 'manual description'
        self.cli.resources[0]['resource_ref']['execution_mode'] = 'worktree'
        self.cli.writes.clear()
        self.assertEqual(self.provision(), PID)
        self.assertEqual(self.cli.writes, [])
        self.assertEqual(self.cli.projects[0]['description'], 'manual description')

    def test_ambiguous_foreign_archived_or_missing_cached_project_is_blocked(self):
        self.provision()
        original = copy.deepcopy(self.cli.projects[0])
        for change in (dict(workspace_id=DAEMON), dict(archived_at='now')):
            self.cli.projects[0] = dict(original, **change)
            with self.assertRaises(setup.SetupError): self.plan()
        self.cli.projects = [original, dict(original, id=DAEMON)]
        with self.assertRaisesRegex(setup.SetupError, 'ambiguous'): self.plan()
        self.cli.projects = []
        with self.assertRaisesRegex(setup.SetupError, 'not found'): self.plan(cached=PID)

    def test_lost_project_response_recovers_only_owned_matching_project(self):
        self.cli.lose_create = True
        with self.assertRaises(setup.SetupError): self.provision()
        self.assertEqual(self.provision(), PID)
        self.assertEqual(sum(x[:2] == ['project', 'create'] for x in self.cli.writes), 1)

    def test_unobserved_creation_and_unowned_title_never_create_again(self):
        self.cli.drop_create = True
        with self.assertRaises(setup.SetupError): self.provision()
        self.cli.drop_create = False
        with self.assertRaisesRegex(setup.SetupError, 'uncertain'): self.provision()
        self.cli.projects = [dict(id=PID, workspace_id=WS, title='product', description='unrelated')]
        with self.assertRaisesRegex(setup.SetupError, 'ownership marker'): self.provision()
        self.assertEqual(len(self.cli.writes), 1)

    def test_lost_resource_response_recovers_without_duplicate_attachment(self):
        self.cli.lose_resource = True
        with self.assertRaises(setup.SetupError): self.provision()
        self.assertEqual(self.provision(), PID)
        self.assertEqual(len(self.cli.resources), 2)

    def test_duplicate_resources_and_project_retarget_are_blocked(self):
        self.provision()
        self.cli.resources *= 2
        with self.assertRaisesRegex(setup.SetupError, 'Duplicate'): self.plan()
        self.cli.resources = self.cli.resources[:2]
        self.cli.projects[0]['id'] = DAEMON
        for resource in self.cli.resources: resource['project_id'] = DAEMON
        with self.assertRaisesRegex(setup.SetupError, 'recovery ID'): self.provision()

    def test_local_path_cannot_be_attached_to_remote_runtime(self):
        self.runtime['device_info'] = 'another-device runtime'
        with self.assertRaisesRegex(setup.SetupError, 'same-device'): self.plan()
        self.assertFalse(self.cli.writes)

    def test_git_origin_is_canonical_and_git_repo_uses_worktree_locally(self):
        subprocess.run(['git', 'init', '-q', str(self.repo)], check=True, capture_output=True, env=os.environ.copy())
        self.assertEqual(self.plan()['resources'][0]['resource_ref']['execution_mode'], 'worktree')
        subprocess.run(['git', '-C', str(self.repo), 'remote', 'add', 'origin',
                        'git@github.com:example/product.git'], check=True, capture_output=True, env=os.environ.copy())
        value = binding.plan(self.wizard, WS, self.runtime, [str(self.repo)])['resources'][1]
        self.assertEqual(value, dict(resource_type='github_repo', resource_ref=dict(url='https://github.com/example/product')))
        self.assertIsNone(binding.github_url('https://secret@github.com/example/product'))
        self.assertEqual(binding.github_url('ssh://git@github.com/example/product.git'), 'https://github.com/example/product')
        with self.assertRaisesRegex(setup.SetupError, 'differs from the local Git origin'):
            binding.plan(self.wizard, WS, self.runtime, [str(self.repo)], repo_urls=['https://github.com/example/other'])

    def test_multiple_repositories_share_one_project(self):
        other = self.root / 'backend'; other.mkdir()
        plan = binding.plan(self.wizard, WS, self.runtime, [str(self.repo), str(other)],
                            repo_urls=['https://github.com/example/product', 'https://github.com/example/backend'])
        self.assertEqual(binding.provision(self.wizard, plan), PID)
        self.assertEqual(len(self.cli.projects), 1)
        self.assertEqual(len(self.cli.resources), 4)

    def test_same_device_preserves_local_product_context_even_with_github_origin(self):
        with patch.object(binding, 'git', return_value='https://github.com/example/product.git'):
            value = self.plan()['resources'][0]
        self.assertEqual(value['resource_type'], 'local_directory')
        self.assertEqual(value['resource_ref']['local_path'], str(self.repo))

    def test_url_and_directory_are_both_required_and_paired(self):
        for urls in ([], ['https://secret@github.com/example/product'], ['unsupported']):
            with self.assertRaises(setup.SetupError):
                binding.plan(self.wizard, WS, self.runtime, [str(self.repo)], repo_urls=urls)
        with self.assertRaisesRegex(setup.SetupError, 'URL missing'):
            binding.plan(self.wizard, WS, self.runtime, [str(self.repo)])
        value = self.plan()
        self.assertEqual({x['resource_type'] for x in value['resources']}, {'github_repo', 'local_directory'})
        self.assertEqual(value['repo_urls'], ['https://github.com/example/product'])

    def test_missing_origin_can_collect_and_preserve_the_explicit_url(self):
        self.wizard.args.mode = 'run'
        with patch.object(setup, 'stdin_terminal', return_value=True), \
                patch.object(self.wizard.console, 'prompt', return_value='https://github.com/example/product') as prompt:
            value = binding.plan(self.wizard, WS, self.runtime, [str(self.repo)])
        prompt.assert_called_once()
        self.assertEqual(value['repo_urls'], ['https://github.com/example/product'])
        self.assertEqual({x['resource_type'] for x in value['resources']}, {'local_directory', 'github_repo'})
        self.assertFalse(self.cli.writes)

    def test_concurrent_provision_is_locked_before_writing(self):
        lock = self.root / '.cache/project-bindings.runtime/process.lock'
        with setup.load_bridge_module(setup.ROOT).Lock(lock):
            with self.assertRaisesRegex(setup.SetupError, 'provisioning lock'): self.provision()
        self.assertFalse(self.cli.writes)

    def test_daemon_status_null_workspaces_runtimes_or_malformed_url_raise_setup_error_not_type_error(self):
        self.runtime['metadata'] = {}
        self.runtime['device_info'] = 'remote-host'
        for daemon_payload in (
            dict(status='running', daemon_id=DAEMON, server_url=self.wizard.env['MULTICA_API_URL'], workspaces=None),
            dict(status='running', daemon_id=DAEMON, server_url=self.wizard.env['MULTICA_API_URL'],
                 workspaces=[dict(id=WS, runtimes=None)]),
            dict(status='running', daemon_id=DAEMON, server_url='not-a-valid-url',
                 workspaces=[dict(id=WS, runtimes=[self.runtime['id']])]),
        ):
            with self.subTest(daemon=daemon_payload), \
                    patch.object(self.cli, 'call', return_value=daemon_payload):
                with self.assertRaisesRegex(setup.SetupError, 'same-device'):
                    binding.desired_resources(self.wizard, [str(self.repo)], self.runtime, WS,
                                              ['https://github.com/example/product'])


if __name__ == '__main__':
    unittest.main()
