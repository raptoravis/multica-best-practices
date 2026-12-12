"""Offline tests for per-setting version numbers, fast-path early exits and version ledger."""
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
from unittest.mock import Mock, patch
import uuid

ROOT = Path(__file__).resolve().parents[3]
SYNC_DIR = ROOT / 'scripts/multica-sync'
sys.path.insert(0, str(SYNC_DIR))

import agent_args
import bootstrap_squad as bootstrap
import intake_setup
import project_binding
import runtime_preflight
import setup_cleanup
import setup_versions
import setup_wizard

WS = str(uuid.UUID(int=101))
RT = str(uuid.UUID(int=102))
DEV_SQ = str(uuid.UUID(int=103))
FIX_SQ = str(uuid.UUID(int=104))
LEADER_ID = str(uuid.UUID(int=105))
INTAKE_ID = str(uuid.UUID(int=106))
SKILL_ID = str(uuid.UUID(int=107))
URL = 'https://fixture.example.invalid'


class VersionDigestTests(unittest.TestCase):
    def test_skill_version_is_deterministic_and_order_independent_on_files(self):
        p1 = dict(name='multica-demo', description='desc', content='body',
                  files=[dict(path='b.md', content='B'), dict(path='a.md', content='A')])
        p2 = dict(name='multica-demo', description='desc', content='body',
                  files=[dict(path='a.md', content='A'), dict(path='b.md', content='B')])
        p3 = dict(p1, content='body-changed')
        v1 = setup_versions.skill_version(p1)
        self.assertTrue(v1.startswith('v1-'))
        self.assertEqual(v1, setup_versions.skill_version(p2))
        self.assertNotEqual(v1, setup_versions.skill_version(p3))

    def test_agent_squad_project_and_bundle_versions_change_on_any_setting_diff(self):
        a1 = setup_versions.agent_settings_version('Leader', 'inst', RT, agent_args.CODEX_ARGS, ('gpt-6.2-sol', 'high'))
        a2 = setup_versions.agent_settings_version('Leader', 'inst', RT, agent_args.CODEX_ARGS, ('gpt-6.2-sol', 'medium'))
        self.assertNotEqual(a1, a2)

        b1 = setup_versions.agent_bindings_version(['s2', 's1'], 'ensure')
        b2 = setup_versions.agent_bindings_version(['s1', 's2'], 'ensure')
        b3 = setup_versions.agent_bindings_version(['s1', 's2'], 'replace')
        self.assertEqual(b1, b2)
        self.assertNotEqual(b1, b3)

        s1 = setup_versions.squad_version('DevSquad', 'Starter: software-development', 'inst', LEADER_ID)
        s2 = setup_versions.squad_version('DevSquad', 'Starter: software-development', 'inst2', LEADER_ID)
        self.assertNotEqual(s1, s2)

        m1 = setup_versions.squad_members_version([(LEADER_ID, 'Leader'), ('a2', 'Tester')])
        m2 = setup_versions.squad_members_version([('a2', 'Tester'), (LEADER_ID, 'Leader')])
        self.assertEqual(m1, m2)

        p1 = setup_versions.project_version(WS, DEV_SQ, 'demo', [
            dict(resource_type='github_repo', resource_ref=dict(url='https://github.com/Org/Repo')),
        ])
        p2 = setup_versions.project_version(WS, DEV_SQ, 'demo', [
            dict(resource_type='github_repo', resource_ref=dict(url='https://github.com/org/repo')),
        ])
        self.assertEqual(p1, p2)

        st = setup_versions.starter_version('bug-fix', {'multica-a': 'v1-1'}, {'Leader': a1}, {'Leader': b1}, s1, m1)
        bd1 = setup_versions.setup_bundle_version(WS, RT, 'codex', 'alice[pc]', 'zh_CN', {'bug-fix': st}, 'v1-i', p1, {'r': 'v1-c'})
        bd2 = setup_versions.setup_bundle_version(WS, RT, 'claude', 'alice[pc]', 'zh_CN', {'bug-fix': st}, 'v1-i', p1, {'r': 'v1-c'})
        self.assertNotEqual(bd1, bd2)


class SkillVersionFastPathTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='versions-skill-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True, capture_output=True, env=os.environ.copy())
        (self.root / '.gitignore').write_text('.cache/\n', encoding='utf-8')

    def _template(self, name='multica-demo', content='body'):
        return dict(name=name, description='desc', content=content,
                    files=[dict(path='references/doc.md', content='ref')])

    def test_matching_remote_config_version_early_exits_without_get_or_update(self):
        payload = self._template()
        ver = setup_versions.skill_version(payload)
        client = Mock()
        client.list_skills.return_value = [dict(
            id=SKILL_ID, workspace_id=WS, name='multica-demo', description='desc',
            config={setup_versions.SKILL_VERSION_KEY: ver}, updated_at='2026-12-12T10:00:00Z',
        )]
        ledger = setup_versions.VersionLedger(self.root)
        ledger.set_skill(URL, WS, 'multica-demo', SKILL_ID, ver, '2026-12-12T10:00:00Z')
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ids = bootstrap.ensure_skills(client, WS, ['multica-demo'], {'multica-demo': payload}, False,
                                          ledger=ledger, api_url=URL)
        self.assertEqual(ids, {'multica-demo': SKILL_ID})
        client.get_skill.assert_not_called()
        client.update_skill.assert_not_called()
        self.assertIn('early exit', out.getvalue())

    def test_updated_at_drift_triggers_full_get_verification(self):
        payload = self._template()
        ver = setup_versions.skill_version(payload)
        client = Mock()
        client.list_skills.side_effect = [
            [dict(
                id=SKILL_ID, workspace_id=WS, name='multica-demo', description='desc',
                config={setup_versions.SKILL_VERSION_KEY: ver}, updated_at='2026-12-12T11:00:00Z',
            )],
            [dict(
                id=SKILL_ID, workspace_id=WS, name='multica-demo', description='desc',
                config={setup_versions.SKILL_VERSION_KEY: ver}, updated_at='2026-12-12T11:05:00Z',
            )],
        ]
        client.get_skill.return_value = dict(
            id=SKILL_ID, workspace_id=WS, name='multica-demo', description='desc',
            content='edited-in-ui', files=payload['files'],
            config={setup_versions.SKILL_VERSION_KEY: ver, 'custom_team_flag': True},
            updated_at='2026-12-12T11:00:00Z',
        )
        client.update_skill.return_value = (dict(id=SKILL_ID, updated_at='2026-12-12T11:05:00Z'), 200)
        ledger = setup_versions.VersionLedger(self.root)
        ledger.set_skill(URL, WS, 'multica-demo', SKILL_ID, ver, '2026-12-12T10:00:00Z')
        with contextlib.redirect_stdout(io.StringIO()):
            bootstrap.ensure_skills(client, WS, ['multica-demo'], {'multica-demo': payload}, False,
                                    ledger=ledger, api_url=URL)
        self.assertEqual(client.get_skill.call_count, 2)
        client.update_skill.assert_called_once()
        sent = client.update_skill.call_args.args[2]
        self.assertEqual(sent['config'], {'custom_team_flag': True, setup_versions.SKILL_VERSION_KEY: ver})
        self.assertEqual(ledger.get_skill(URL, WS, 'multica-demo')['updated_at'], '2026-12-12T11:05:00Z')

    def test_legacy_unversioned_skill_stamps_config_version_and_preserves_custom_keys(self):
        payload = self._template()
        ver = setup_versions.skill_version(payload)
        client = Mock()
        client.list_skills.return_value = [dict(
            id=SKILL_ID, workspace_id=WS, name='multica-demo', description='desc',
            config={'team_key': 'keep-me'}, updated_at='2026-12-12T09:00:00Z',
        )]
        client.get_skill.return_value = dict(
            id=SKILL_ID, workspace_id=WS, name='multica-demo', description='desc',
            content='body', files=payload['files'],
            config={'team_key': 'keep-me'}, updated_at='2026-12-12T09:00:00Z',
        )
        client.update_skill.return_value = (dict(id=SKILL_ID, updated_at='2026-12-12T10:00:00Z'), 200)
        with contextlib.redirect_stdout(io.StringIO()):
            bootstrap.ensure_skills(client, WS, ['multica-demo'], {'multica-demo': payload}, False)
        client.update_skill.assert_called_once()
        self.assertEqual(
            client.update_skill.call_args.args[2]['config'],
            {'team_key': 'keep-me', setup_versions.SKILL_VERSION_KEY: ver},
        )


class AgentSquadBindingFastPathTests(unittest.TestCase):
    def test_ensure_agents_and_bindings_early_exit_from_complete_list_records(self):
        inst = bootstrap.read_instructions(bootstrap.AGENTS_DIR / 'leader.md')
        agent_rec = dict(
            id=LEADER_ID, workspace_id=WS, name='alice[pc]-Leader', runtime_id=RT,
            instructions=inst, custom_args=list(agent_args.CODEX_ARGS),
            model='gpt-6.2-sol', thinking_level='high',
            skills=[dict(id=SKILL_ID, name='multica-verification', enabled=True)],
        )
        client = Mock()
        client.list_agents.return_value = [copy.deepcopy(agent_rec)]
        client.list_runtimes.return_value = [dict(id=RT, workspace_id=WS, provider='codex')]
        config = {
            'agents': [dict(stem='leader', name='alice[pc]-Leader', role='Leader', skills=['multica-verification'])],
        }
        records_out = {}
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ids = bootstrap.ensure_agents(
                client, WS, config, {'multica-verification': SKILL_ID}, RT,
                dry_run=False, only=None, explicit_runtime=True, out_records=records_out,
            )
            bootstrap.ensure_bindings(
                client, WS, config, ids, {'multica-verification': SKILL_ID}, 'ensure', False,
                agent_records=records_out,
            )
        self.assertEqual(ids, {'leader': LEADER_ID})
        client.get_agent.assert_not_called()
        client.update_agent_instructions.assert_not_called()
        client.update_agent_runtime_settings.assert_not_called()
        client.list_agent_skills.assert_not_called()
        client.add_agent_skills.assert_not_called()
        self.assertIn('early exit', out.getvalue())

    def test_ensure_agents_updates_when_instructions_differ_on_list_record(self):
        agent_rec = dict(
            id=LEADER_ID, workspace_id=WS, name='alice[pc]-Leader', runtime_id=RT,
            instructions='stale instructions', custom_args=list(agent_args.CODEX_ARGS),
            model='gpt-6.2-sol', thinking_level='high',
            skills=[dict(id=SKILL_ID, name='multica-verification', enabled=True)],
        )
        client = Mock()
        client.list_agents.return_value = [copy.deepcopy(agent_rec)]
        client.get_agent.return_value = copy.deepcopy(agent_rec)
        client.list_runtimes.return_value = [dict(id=RT, workspace_id=WS, provider='codex')]
        config = {
            'agents': [dict(stem='leader', name='alice[pc]-Leader', role='Leader', skills=['multica-verification'])],
        }
        with contextlib.redirect_stdout(io.StringIO()):
            bootstrap.ensure_agents(
                client, WS, config, {'multica-verification': SKILL_ID}, RT,
                dry_run=False, only=None, explicit_runtime=True,
            )
        client.update_agent_instructions.assert_called_once()
        self.assertGreaterEqual(client.get_agent.call_count, 2)

    def test_ensure_squad_early_exits_when_list_record_matches_version(self):
        sq_path = bootstrap.resolve_template_file('squad/bug-fix/squad.md')
        sq_inst = bootstrap.read_instructions(sq_path)
        client = Mock()
        client.list_squads.return_value = [dict(
            id=FIX_SQ, workspace_id=WS, name='alice[pc]-BugfixSquad',
            description='Starter: bug-fix', instructions=sq_inst, leader_id=LEADER_ID,
        )]
        config = {'squad': dict(name='alice[pc]-BugfixSquad', description='Starter: bug-fix',
                                instructions_file='squad/bug-fix/squad.md', leader='leader')}
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            sq_id = bootstrap.ensure_squad(client, WS, config, {'leader': LEADER_ID}, False)
        self.assertEqual(sq_id, FIX_SQ)
        client.get_squad.assert_not_called()
        client.update_squad.assert_not_called()
        self.assertIn('early exit', out.getvalue())


class IntakeProjectPreflightAndCleanupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='versions-wizard-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True, capture_output=True, env=os.environ.copy())
        (self.root / '.gitignore').write_text('.cache/\n*.local.json\n*.local.env\nsquad-bootstrap.json\n', encoding='utf-8')
        for lang in ('zh_CN',):
            dst = self.root / 'templates' / lang / 'agents/intake.md'
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / 'templates' / lang / 'agents/intake.md', dst)
        self.wizard = setup_wizard.Wizard(setup_wizard.parser(output_lang='en').parse_args(['--mode', 'run']), self.root)
        self.wizard.env['MULTICA_API_URL'] = URL

    def test_intake_early_exits_with_zero_cli_calls_when_prefetched_matches(self):
        expected = intake_setup.render_instructions(
            self.root, 'zh_CN', 'alice[pc]-DevSquad', DEV_SQ, 'alice[pc]-BugfixSquad', FIX_SQ,
        )
        agents = [dict(
            id=INTAKE_ID, workspace_id=WS, name='alice[pc]-Intake', runtime_id=RT,
            instructions=expected, custom_args=list(agent_args.CODEX_ARGS),
            model='gpt-6.2-sol', thinking_level='medium',
            permission_mode='public_to',
            invocation_targets=[dict(target_type='workspace', target_id=WS)],
            updated_at='2026-12-12T10:00:00Z',
        )]
        squads = [
            dict(id=DEV_SQ, workspace_id=WS, name='alice[pc]-DevSquad'),
            dict(id=FIX_SQ, workspace_id=WS, name='alice[pc]-BugfixSquad'),
        ]
        runtimes = [dict(id=RT, workspace_id=WS, provider='codex')]
        cli = Mock()
        self.wizard.cli = cli
        meta = {}
        aid = intake_setup.ensure_intake(
            self.wizard, WS, RT, 'codex', 'alice[pc]', 'zh_CN',
            'alice[pc]-DevSquad', 'alice[pc]-BugfixSquad',
            agents=agents, squads=squads, runtimes=runtimes, out_meta=meta,
        )
        self.assertEqual(aid, INTAKE_ID)
        self.assertTrue(meta['early_exit'])
        self.assertTrue(meta['version'].startswith('v1-'))
        cli.call.assert_not_called()

    def test_project_provision_early_exits_when_plan_already_synced(self):
        import socket
        repo = self.root / 'product'
        repo.mkdir()
        runtime = dict(id=RT, daemon_id=RT, metadata=dict(launched_by='desktop'),
                       device_info=socket.gethostname() + ' runtime')
        proj_id = str(uuid.UUID(int=201))
        calls = []
        proj = dict(id=proj_id, workspace_id=WS, title='product', description='ok')
        res = [
            dict(id=str(uuid.UUID(int=202)), project_id=proj_id, workspace_id=WS,
                 resource_type='local_directory',
                 resource_ref=dict(local_path=str(repo.resolve()), daemon_id=RT, execution_mode='in_place')),
            dict(id=str(uuid.UUID(int=203)), project_id=proj_id, workspace_id=WS,
                 resource_type='github_repo', resource_ref=dict(url='https://github.com/org/product')),
        ]
        def fake_call(ws, args):
            calls.append(args)
            if args == ['project', 'list']:
                return [copy.deepcopy(proj)]
            if args == ['project', 'get', proj_id]:
                return copy.deepcopy(proj)
            if args == ['project', 'resource', 'list', proj_id]:
                return copy.deepcopy(res)
            raise AssertionError(args)
        self.wizard.cli = Mock()
        self.wizard.cli.call.side_effect = fake_call
        plan = project_binding.plan(self.wizard, WS, runtime, [str(repo)], repo_urls=['https://github.com/org/product'])
        self.assertTrue(plan['already_synced'])
        self.assertTrue(plan['version'].startswith('v1-'))
        calls.clear()
        returned_id = project_binding.provision(self.wizard, plan)
        self.assertEqual(returned_id, proj_id)
        self.assertTrue(plan['early_exit'])
        self.assertEqual(calls, [])

    def test_preflight_roles_reuses_live_snapshot_without_per_agent_fetches(self):
        client = Mock()
        squads = [dict(id=DEV_SQ, name='DevSquad', workspace_id=WS, leader_id=LEADER_ID)]
        agents = [dict(id=LEADER_ID, name='Leader', workspace_id=WS, runtime_id=RT,
                       skills=[dict(id=SKILL_ID, name='multica-verification', workspace_id=WS, enabled=True)])]
        members = {DEV_SQ: [dict(member_type='agent', member_id=LEADER_ID)]}
        specs = [dict(name='Leader', stem='leader', skills=['multica-verification'])]
        res = runtime_preflight.roles(
            client, WS, RT, {'DevSquad': ('leader',)}, specs,
            live_squads=squads, live_agents=agents, live_members=members,
        )
        self.assertEqual(res['status'], 'DECLARED')
        self.assertEqual(res['role_count'], 1)
        self.assertEqual(res['missing_skills'], 0)
        client.list_squads.assert_not_called()
        client.get_squad.assert_not_called()
        client.list_squad_members.assert_not_called()
        client.get_agent.assert_not_called()
        client.list_agent_skills.assert_not_called()

    def test_version_ledger_persists_reloads_and_is_cleared_by_cleancache(self):
        ledger = setup_versions.VersionLedger(self.root)
        ledger.set_skill(URL, WS, 'multica-verification', SKILL_ID, 'v1-0123456789abcdef', '2026-12-12T10:00:00Z')
        self.assertTrue(ledger.save())
        reloaded = setup_versions.VersionLedger(self.root)
        self.assertEqual(reloaded.get_skill(URL, WS, 'multica-verification'), dict(
            id=SKILL_ID, version='v1-0123456789abcdef', updated_at='2026-12-12T10:00:00Z',
        ))
        with contextlib.redirect_stdout(io.StringIO()):
            plan = setup_cleanup.cache_plan(self.wizard)
        self.assertIn(self.wizard.versions_path, [p for p, _ in plan])
        with contextlib.redirect_stdout(io.StringIO()):
            setup_cleanup.remove_caches(self.wizard, plan)
        self.assertFalse(self.wizard.versions_path.exists())

    def test_corrupted_version_ledger_is_ignored_without_blocking(self):
        self.wizard.versions_path.parent.mkdir(parents=True, exist_ok=True)
        self.wizard.versions_path.write_text('{not-json', encoding='utf-8')
        ledger = setup_versions.VersionLedger(self.root)
        self.assertIsNone(ledger.get_skill(URL, WS, 'multica-verification'))


class WizardStarterEvaluationTests(unittest.TestCase):
    def test_evaluate_starters_marks_up_to_date_only_when_all_settings_match(self):
        wiz = setup_wizard.Wizard(setup_wizard.parser(output_lang='en').parse_args(['--mode', 'run']), ROOT)
        wiz.env['MULTICA_API_TOKEN'] = 'dummy'
        bootstrap_cfg = json.loads((SYNC_DIR / 'squad-bootstrap.example.json').read_text(encoding='utf-8'))
        prefix = 'alice[pc]'
        stems = setup_wizard.STARTER_STEMS['bug-fix']
        specs = {spec['stem']: dict(spec, name=setup_wizard.agent_name(spec, prefix)) for spec in bootstrap_cfg['agents']}
        sq_name = setup_wizard.squad_name(bootstrap_cfg['squad'].get('name'), 'bug-fix', prefix=prefix)
        templates = wiz._template_skills('zh_CN')
        wanted_skills = sorted({s for stem in stems for s in specs[stem].get('skills', [])})
        skill_id_map = {name: str(uuid.UUID(int=300 + i)) for i, name in enumerate(wanted_skills)}
        remote_skills = [
            dict(
                id=skill_id_map[name], workspace_id=WS, name=name,
                description=templates[name]['description'],
                config={setup_versions.SKILL_VERSION_KEY: setup_versions.skill_version(templates[name])},
                updated_at='2026-12-12T10:00:00Z',
            )
            for name in wanted_skills
        ]
        agent_records = []
        member_records = []
        leader_id = ''
        for idx, stem in enumerate(stems):
            aid = str(uuid.UUID(int=400 + idx))
            if stem == 'leader':
                leader_id = aid
            inst = wiz._read_template_instructions(ROOT / 'templates/zh_CN/agents' / f'{stem}.md')
            model_pair = agent_args.default_model('codex', stem)
            agent_records.append(dict(
                id=aid, workspace_id=WS, name=specs[stem]['name'], runtime_id=RT,
                instructions=inst, custom_args=list(agent_args.CODEX_ARGS),
                model=model_pair[0], thinking_level=model_pair[1],
                skills=[dict(id=skill_id_map[s], name=s, enabled=True) for s in specs[stem].get('skills', [])],
            ))
            member_records.append(dict(member_type='agent', member_id=aid, role=specs[stem].get('role', '')))
        sq_inst = wiz._read_template_instructions(ROOT / 'templates/zh_CN/squad/bug-fix/squad.md')
        squad_records = [dict(
            id=FIX_SQ, workspace_id=WS, name=sq_name,
            description='Starter: bug-fix', instructions=sq_inst, leader_id=leader_id,
            updated_at='2026-12-12T10:00:00Z',
        )]
        runtimes = [dict(id=RT, workspace_id=WS, provider='codex')]

        mock_client = Mock()
        mock_client.list_skills.return_value = copy.deepcopy(remote_skills)
        mock_client.list_squad_members.return_value = copy.deepcopy(member_records)

        with patch.object(setup_wizard, 'MulticaClient', return_value=mock_client):
            res = wiz._evaluate_starters(
                URL, WS, RT, 'codex', 'zh_CN', prefix, ['bug-fix'],
                bootstrap_cfg, specs, {'bug-fix': sq_name}, agent_records, squad_records, runtimes, None,
            )
        self.assertTrue(res['up_to_date']['bug-fix'])
        self.assertTrue(res['starter_versions']['bug-fix'].startswith('v1-'))

        # Mutate 1 skill version -> must invalidate early exit.
        remote_skills[0]['config'][setup_versions.SKILL_VERSION_KEY] = 'v1-stale000000000000'
        mock_client.list_skills.return_value = copy.deepcopy(remote_skills)
        with patch.object(setup_wizard, 'MulticaClient', return_value=mock_client):
            res2 = wiz._evaluate_starters(
                URL, WS, RT, 'codex', 'zh_CN', prefix, ['bug-fix'],
                bootstrap_cfg, specs, {'bug-fix': sq_name}, agent_records, squad_records, runtimes, None,
            )
        self.assertFalse(res2['up_to_date']['bug-fix'])


if __name__ == '__main__':
    unittest.main()
