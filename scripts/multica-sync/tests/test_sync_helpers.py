"""Unit tests for clone_squad, squad_mapping, bootstrap_squad, sync_skills, sync_agents, and single_configure."""
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch
import uuid

SYNC_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SYNC_DIR))

import bootstrap_squad
import clone_squad
import single_configure
import squad_mapping
import sync_agents
import sync_skills
from multica_client import MulticaError


def uid(n):
    return str(uuid.UUID(int=n))


class SquadMappingTests(unittest.TestCase):
    def test_resolve_reviewer_stem_distinguishes_general_and_specialist_reviewers(self):
        all_six = list(squad_mapping.REVIEWER_SKILL_TO_STEM)
        self.assertEqual(squad_mapping.resolve_reviewer_stem('Reviewer', all_six), 'reviewer')
        self.assertEqual(squad_mapping.resolve_reviewer_stem('QualityGate', all_six), 'reviewer')
        self.assertEqual(
            squad_mapping.resolve_reviewer_stem('Reviewer', ['multica-review-product']),
            'product-reviewer',
        )
        self.assertEqual(
            squad_mapping.resolve_reviewer_stem('ProductReviewer', ['multica-review-product', 'multica-review-test']),
            'product-reviewer',
        )
        self.assertEqual(
            squad_mapping.resolve_reviewer_stem('ArchReviewer', []),
            'arch-reviewer',
        )
        self.assertIsNone(squad_mapping.resolve_reviewer_stem('CustomHelper', []))

    def test_build_mapping_from_squad_avoids_general_reviewer_collision(self):
        client = MagicMock()
        general_id, product_id, leader_id = uid(10), uid(11), uid(12)
        client.list_squad_members.return_value = [
            {'member_type': 'agent', 'member_id': leader_id, 'role': 'Leader'},
            {'member_type': 'agent', 'member_id': general_id, 'role': 'Reviewer'},
            {'member_type': 'agent', 'member_id': product_id, 'role': 'Reviewer'},
        ]
        agents = {
            general_id: {'id': general_id, 'name': 'Reviewer'},
            product_id: {'id': product_id, 'name': 'ProductReviewer'},
        }
        skills = {
            general_id: [{'name': name} for name in squad_mapping.REVIEWER_SKILL_TO_STEM],
            product_id: [{'name': 'multica-review-product'}],
        }
        client.get_agent.side_effect = lambda ws, aid: agents[aid]
        client.list_agent_skills.side_effect = lambda ws, aid: skills[aid]

        mapping, warnings = squad_mapping.build_mapping_from_squad(client, uid(1), uid(2))
        self.assertEqual(warnings, [])
        self.assertEqual(mapping, {
            'leader': leader_id,
            'reviewer': general_id,
            'product-reviewer': product_id,
        })


class CloneSquadTests(unittest.TestCase):
    def test_ensure_target_skills_unpacks_create_skill_tuple(self):
        client = MagicMock()
        client.list_skills.return_value = []
        created_id = uid(20)
        client.create_skill.return_value = ({'id': created_id, 'name': 'multica-demo'}, 201)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            resolved = clone_squad.ensure_target_skills(
                client, uid(1), {'multica-demo': {'name': 'multica-demo', 'content': 'hi'}},
                dry_run=False, update=False,
            )
        self.assertEqual(resolved, {'multica-demo': created_id})
        self.assertIn('[CREATE] skill multica-demo', out.getvalue())

    def test_ensure_target_members_logs_skip_when_existing_role_differs(self):
        client = MagicMock(spec=['list_squad_members', 'add_squad_member'])
        existing_id, new_id = uid(30), uid(31)
        client.list_squad_members.return_value = [
            {'member_type': 'agent', 'member_id': existing_id, 'role': 'OldRole'},
        ]
        source = clone_squad.SourceSquad(
            name='DemoSquad', description='', instructions='', leader_name='Leader',
            agents=[
                clone_squad.SourceAgent('Leader', 'Leader', '', '', []),
                clone_squad.SourceAgent('Backend', 'BackendDev', '', '', []),
            ],
        )
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            clone_squad.ensure_target_members(
                client, uid(1), uid(2), source,
                {'Leader': existing_id, 'Backend': new_id}, dry_run=False,
            )
        self.assertIn('re-add skipped', out.getvalue())
        client.add_squad_member.assert_called_once_with(uid(1), uid(2), new_id, role='BackendDev')

    def test_ensure_target_agents_dry_run_previews_missing_runtime(self):
        client = MagicMock()
        client.list_agents.return_value = []
        client.list_runtimes.return_value = []
        source = clone_squad.SourceSquad(
            name='DemoSquad', description='', instructions='', leader_name='Leader',
            agents=[clone_squad.SourceAgent('Leader', 'Leader', '', 'inst', [], ['s1'])],
        )
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            resolved = clone_squad.ensure_target_agents(
                client, uid(1), source, {'s1': 'dry-run'}, runtime_id='', dry_run=True, update=False,
            )
        self.assertEqual(resolved, {'Leader': 'dry-run'})
        self.assertIn('runtime=MISSING', out.getvalue())


class BootstrapSlugWorkspaceTests(unittest.TestCase):
    def test_ensure_skills_and_squad_succeed_with_workspace_slug(self):
        ws_uuid, skill_id, squad_id, leader_id = uid(40), uid(41), uid(42), uid(43)
        client = MagicMock()
        client.list_skills.return_value = [{'id': skill_id, 'name': 'multica-verification'}]
        client.get_skill.return_value = {
            'id': skill_id, 'workspace_id': ws_uuid, 'name': 'multica-verification',
            'description': 'old', 'content': 'old', 'files': [],
        }
        client.list_squads.return_value = [{'id': squad_id, 'name': 'DevSquad'}]
        client.get_squad.return_value = {
            'id': squad_id, 'workspace_id': ws_uuid, 'name': 'DevSquad',
            'description': 'desc', 'instructions': 'inst', 'leader_id': leader_id,
        }
        templates = {
            'multica-verification': {
                'name': 'multica-verification',
                'description': 'old',
                'content': 'old',
                'files': [],
            }
        }
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            skills = bootstrap_squad.ensure_skills(
                client, 'my-team-slug', ['multica-verification'], templates, dry_run=False,
            )
            resolved_squad = bootstrap_squad.ensure_squad(
                client, 'my-team-slug',
                {'squad': {'name': 'DevSquad', 'description': 'desc', 'leader_stem': 'leader'}},
                {'leader': leader_id}, dry_run=False,
            )
        self.assertEqual(skills, {'multica-verification': skill_id})
        self.assertEqual(resolved_squad, squad_id)
        # UUID mismatch must still fail read-back.
        with self.assertRaises(MulticaError):
            bootstrap_squad.ensure_skills(
                client, uid(99), ['multica-verification'], templates, dry_run=False,
            )
        with self.assertRaises(MulticaError):
            bootstrap_squad.ensure_squad(
                client, uid(99),
                {'squad': {'name': 'DevSquad', 'description': 'desc', 'leader_stem': 'leader'}},
                {'leader': leader_id}, dry_run=False,
            )


class SyncSkillsAndAgentsDryRunTests(unittest.TestCase):
    def test_collect_files_allows_symlinked_ancestor_but_skips_internal_symlink(self):
        with tempfile.TemporaryDirectory(prefix='multica-sync-skills-') as folder:
            root = Path(folder)
            skill_dir = root / 'a' / 'b' / 'multica-sample'
            sub = skill_dir / 'references'
            sub.mkdir(parents=True)
            (skill_dir / 'SKILL.md').write_text('---\nname: multica-sample\n---\n', encoding='utf-8')
            (sub / 'guide.md').write_text('hello', encoding='utf-8')
            inner_link_dir = skill_dir / 'linked'
            inner_link_dir.mkdir()
            (inner_link_dir / 'secret.txt').write_text('skip me', encoding='utf-8')

            real_is_symlink = Path.is_symlink

            def fake_is_symlink(path_self):
                # Pretend an ancestor 2 levels above skill_dir AND an internal subdir are symlinks.
                if path_self == root / 'a' or path_self == inner_link_dir:
                    return True
                return real_is_symlink(path_self)

            with patch.object(Path, 'is_symlink', fake_is_symlink):
                files = sync_skills.collect_files(skill_dir)
            self.assertEqual([f['path'] for f in files], ['references/guide.md'])

    def test_sync_skills_dry_run_works_without_api_url_or_token(self):
        out = io.StringIO()
        clean_env = {k: v for k, v in os.environ.items() if not k.startswith('MULTICA_')}
        with patch.dict(os.environ, clean_env, clear=True), \
                patch.object(sync_skills, 'MulticaClient') as client_cls, \
                patch.object(sys, 'argv', ['sync_skills.py', '--workspace', 'demo', '--dry-run', '--only', 'multica-verification']), \
                contextlib.redirect_stdout(out):
            rc = sync_skills.main()
        self.assertEqual(rc, 0)
        client_cls.from_env.assert_not_called()
        self.assertIn('[DRY-RUN] sync multica-verification', out.getvalue())

    def test_sync_agents_mapping_dry_run_works_offline_without_listing_agents(self):
        with tempfile.TemporaryDirectory(prefix='multica-sync-agents-') as folder:
            mapping_file = Path(folder) / 'mapping.json'
            mapping_file.write_text(json.dumps({'leader': 'Leader-agent-name'}), encoding='utf-8')
            out = io.StringIO()
            clean_env = {k: v for k, v in os.environ.items() if not k.startswith('MULTICA_')}
            with patch.dict(os.environ, clean_env, clear=True), \
                    patch.object(sync_agents, 'MulticaClient') as client_cls, \
                    patch.object(sys, 'argv', ['sync_agents.py', '--workspace', 'demo',
                                               '--mapping', str(mapping_file), '--dry-run']), \
                    contextlib.redirect_stdout(out):
                rc = sync_agents.main()
        self.assertEqual(rc, 0)
        client_cls.from_env.assert_not_called()
        self.assertIn('[DRY-RUN] leader -> agent Leader-agent-name', out.getvalue())


class SingleConfigureTests(unittest.TestCase):
    def test_enabling_agent_intake_from_member_label_bridge_omits_none_intake_runtime(self):
        import setup_wizard as sw

        config = {
            'team_workspace_id': uid(50),
            'private_workspace_id': uid(51),
            'member_id': uid(52),
            'runtime_id': uid(53),
            'private_intake_agent_id': uid(54),
            'routes': {
                'development': {'squad_id': uid(55), 'leader_id': uid(56)},
                'bug_fix': {'squad_id': uid(57), 'leader_id': uid(58)},
            },
            'label': 'hand-off',
            'poll_seconds': 5,
            'cli_path': '/bin/multica',
        }
        w = MagicMock()
        w.args = sw.parser().parse_args(['--mode', 'bridge-config', '--agent-intake'])
        w.bridge_path = Path('bridge.local.json')
        w.bridge_script = Path('bridge.py')
        w.env = {}
        api = MagicMock()
        w.bridge_config.return_value = (api, config)
        w.cache.return_value = {'language': 'zh_CN'}
        sw.load_bridge_module(SYNC_DIR.parents[1])

        with patch.object(sw, 'native_cli', return_value='/bin/multica'), \
                patch.object(sw, 'executable', return_value=sys.executable), \
                patch.object(sw, 'run_child') as run_child:
            rc = single_configure.run(w)
        self.assertEqual(rc, 0)
        called_cmd = run_child.call_args.args[0]
        self.assertIn('--agent-intake', called_cmd)
        self.assertNotIn('--intake-runtime', called_cmd)
        self.assertNotIn('None', [str(x) for x in called_cmd])

    def test_readonly_reuse_rejects_drifted_shared_intake_runtime_or_custom_args(self):
        import setup_wizard as sw

        bridge_api = sw.load_bridge_module(SYNC_DIR.parents[1])
        import intake_agent
        import mirror_intake_skill
        import private_intake

        team, priv, member = uid(60), uid(61), uid(62)
        priv_rt, shared_rt, other_rt = uid(63), uid(64), uid(65)
        priv_agent, shared_agent = uid(66), uid(67)
        config = {
            'team_workspace_id': team, 'private_workspace_id': priv, 'member_id': member,
            'runtime_id': priv_rt, 'private_intake_agent_id': priv_agent,
            'intake_agent_id': shared_agent, 'intake_runtime_id': shared_rt,
            'routes': {
                'development': {'squad_id': uid(68), 'leader_id': uid(69)},
                'bug_fix': {'squad_id': uid(70), 'leader_id': uid(71)},
            },
            'label': 'hand-off', 'poll_seconds': 5, 'cli_path': '/bin/multica',
        }
        profile = {'id': member, 'username': 'alice'}
        shared_name = intake_agent.name_for(profile, member, bridge_api)
        shared_inst = intake_agent.instructions('zh_CN', config, bridge_api)
        priv_inst = private_intake.template_instructions('zh_CN', bridge_api)

        for drift_label, actor_patch in (
            ('runtime_id', {'runtime_id': other_rt}),
            ('custom_args', {'custom_args': ['--unexpected']}),
        ):
            with self.subTest(drift=drift_label), tempfile.TemporaryDirectory() as folder:
                runtime_dir = Path(folder) / 'rt'
                runtime_dir.mkdir()
                w = MagicMock()
                w.args = sw.parser().parse_args(['--mode', 'bridge-config', '--apply'])
                w.bridge_path = Path(folder) / 'bridge.local.json'
                w.bridge_script = Path('bridge.py')
                w.env = {}
                api = MagicMock()
                api.CODEX_ARGS = bridge_api.CODEX_ARGS
                api.arguments = bridge_api.arguments
                api.uid = bridge_api.uid
                api.select_record = bridge_api.select_record
                api.BridgeError = bridge_api.BridgeError
                api.identity.return_value = 'id-1'
                api.runtime_path.return_value = runtime_dir
                api.status_snapshot.return_value = {'running': False, 'pending': False}
                api.intake_model.side_effect = lambda actor, rid, prov, role: ('', '')
                api.config_load.return_value = config
                w.bridge_config.return_value = (api, config)
                w.cache.return_value = {'language': 'zh_CN'}

                priv_actor = {'id': priv_agent, 'instructions': priv_inst, 'custom_args': [], 'model': '', 'thinking_level': ''}
                shared_actor = {
                    'id': shared_agent, 'name': shared_name, 'instructions': shared_inst,
                    'runtime_id': shared_rt, 'custom_args': [], 'model': '', 'thinking_level': '',
                }
                shared_actor.update(actor_patch)

                class FakeCLI:
                    path = '/bin/multica'
                    def call(self, ws, args):
                        if ws == priv and args == ['agent', 'get', priv_agent]:
                            return priv_actor
                        if ws == priv and args == ['runtime', 'list']:
                            return [{'id': priv_rt, 'name': 'p-rt', 'provider': 'claude', 'workspace_id': priv}]
                        if ws == team and args == ['agent', 'get', shared_agent]:
                            return shared_actor
                        if ws == team and args == ['user', 'profile', 'get']:
                            return profile
                        if ws == team and args == ['runtime', 'list']:
                            return [{'id': shared_rt, 'name': 's-rt', 'provider': 'claude', 'workspace_id': team}]
                        raise AssertionError((ws, args))

                out = io.StringIO()
                with patch.object(sw, 'native_cli', return_value='/bin/multica'), \
                        patch.object(sw, 'executable', return_value=sys.executable), \
                        patch.object(sw, 'CLI', return_value=FakeCLI()), \
                        patch.object(mirror_intake_skill, 'matches', return_value=True), \
                        patch.object(sw, 'run_child') as run_child, \
                        contextlib.redirect_stdout(out):
                    rc = single_configure.run(w)
                self.assertEqual(rc, 0)
                self.assertNotIn('reused read-only', out.getvalue())
                ops = [call.kwargs.get('operation') for call in run_child.call_args_list]
                self.assertIn('single-task configuration apply', ops)


if __name__ == '__main__':
    unittest.main()
