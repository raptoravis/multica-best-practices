"""Unit tests for clone_squad, squad_mapping, bootstrap_squad, sync_skills, and sync_agents."""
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


if __name__ == '__main__':
    unittest.main()
