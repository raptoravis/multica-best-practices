import unittest
import io
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
import sys
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bootstrap_squad as bootstrap
from starter_names import agent_name, apply_name_prefix, prefixed_name, squad_name, user_host_prefix


class StarterTests(unittest.TestCase):
    def test_implementation_roles_bind_required_self_verification(self):
        source = bootstrap.load_config(bootstrap.EXAMPLE_CONFIG)
        for starter in bootstrap.STARTER_STEMS:
            selected = bootstrap.select_starter(source, starter)
            specs = {x["stem"]: x for x in selected["agents"]}
            for role in ("frontend-developer", "backend-developer"):
                with self.subTest(starter=starter, role=role):
                    self.assertIn("multica-verification", specs[role]["skills"])

    def test_shared_names_preserve_all_plain_starter_and_custom_results(self):
        source = bootstrap.load_config(bootstrap.EXAMPLE_CONFIG)
        expected = {"software-development": "DevSquad",
                    "software-development-reviewed": "DevReviewSquad",
                    "bug-fix": "BugfixSquad"}
        self.assertEqual(squad_name(), "DevSquad")
        self.assertEqual(squad_name("My Project"), "My Project")
        for starter, name in expected.items():
            with self.subTest(starter=starter):
                self.assertEqual(squad_name(starter=starter), name)
                self.assertEqual(bootstrap.select_starter(source, starter)["squad"]["name"], name)
                custom = dict(source, squad=dict(source["squad"], name="My Project"))
                self.assertEqual(squad_name("My Project", starter), "My Project")
                self.assertEqual(bootstrap.select_starter(custom, starter)["squad"]["name"],
                                 squad_name("My Project", starter))

    def test_starter_squad_names_are_reused_without_duplicates(self):
        source = bootstrap.load_config(bootstrap.EXAMPLE_CONFIG)
        for starter in bootstrap.STARTER_STEMS:
            with self.subTest(starter=starter), redirect_stdout(io.StringIO()):
                config = bootstrap.select_starter(source, starter)
                client = Mock()
                client.list_squads.return_value = [{"id": "existing-squad", "name": config["squad"]["name"]}]
                client.get_squad.return_value = dict(id='existing-squad', workspace_id='test', name=config['squad']['name'])
                for _ in range(2):
                    self.assertEqual(bootstrap.ensure_squad(client, "test", config, {"leader": "leader-id"}, False), "existing-squad")
                client.create_squad.assert_not_called()

    def test_old_names_are_not_reused_or_renamed(self):
        config = bootstrap.select_starter(bootstrap.load_config(bootstrap.EXAMPLE_CONFIG), "bug-fix")
        client = Mock()
        client.list_squads.return_value = [{"id": "old-id", "name": "BugfixSquad [bug-fix]"}]
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(bootstrap.ensure_squad(client, "test", config, {}, True), "dry-run")
        self.assertIn("BugfixSquad: create", output.getvalue())
        client.update_squad.assert_not_called()
        client.create_squad.assert_not_called()
        client.create_squad.return_value = {"id": "new-id"}
        with redirect_stdout(io.StringIO()):
            self.assertEqual(bootstrap.ensure_squad(client, "test", config, {"leader": "leader-id"}, False), "new-id")
        self.assertEqual(client.create_squad.call_args.args[1]["name"], "BugfixSquad")
        self.assertTrue(all(call.args[1] != "old-id" for call in client.update_squad.call_args_list))

    def test_custom_squad_names_remain_unchanged(self):
        config = bootstrap.load_config(bootstrap.EXAMPLE_CONFIG)
        config["squad"]["name"] = "My Project"
        selected = bootstrap.select_starter(config, "bug-fix")
        self.assertEqual(selected["squad"]["name"], "My Project")

    def test_user_host_prefix_and_prefixed_names(self):
        self.assertEqual(user_host_prefix({'username': 'alice', 'name': 'Alice Smith'}, 'pc-work'), 'alice[pc-work]')
        self.assertEqual(user_host_prefix({'name': 'Alice Smith'}, 'pc-work'), 'Alice Smith[pc-work]')
        with self.assertRaises(ValueError):
            user_host_prefix({'email': 'alice@example.invalid'}, 'pc-work')
        self.assertEqual(prefixed_name('Leader', 'alice[pc-work]'), 'alice[pc-work]-Leader')
        self.assertEqual(prefixed_name('alice[pc-work]-Leader', 'alice[pc-work]'), 'alice[pc-work]-Leader')
        self.assertEqual(agent_name({'name': 'BackendDev', 'stem': 'backend-developer'}, 'alice[pc-work]'),
                         'alice[pc-work]-BackendDev')
        self.assertEqual(squad_name(starter='software-development', prefix='alice[pc-work]'), 'alice[pc-work]-DevSquad')
        self.assertEqual(squad_name(starter='bug-fix', prefix='alice[pc-work]'), 'alice[pc-work]-BugfixSquad')
        source = bootstrap.select_starter(bootstrap.load_config(bootstrap.EXAMPLE_CONFIG), 'bug-fix')
        prefixed = apply_name_prefix(source, 'alice[pc-work]')
        self.assertEqual(prefixed['squad']['name'], 'alice[pc-work]-BugfixSquad')
        self.assertEqual({a['name'] for a in prefixed['agents']},
                         {'alice[pc-work]-Leader', 'alice[pc-work]-FrontendDev',
                          'alice[pc-work]-BackendDev', 'alice[pc-work]-Tester', 'alice[pc-work]-Reviewer'})
        # Source dict must remain untouched.
        self.assertEqual(source['squad']['name'], 'BugfixSquad')

    def test_partial_sync_failures_return_nonzero(self):
        methods = ("create_skill", "update_skill", "create_agent", "update_agent_instructions",
                   "update_squad", "add_squad_member", "list_agent_skills", "add_agent_skills", "set_agent_skills")
        config = {"agents": [{"stem": "leader", "name": "Leader", "skills": ["test-skill"]}],
                  "squad": {"name": "test-squad", "instructions_file": "squad/software-development/squad.md"}}
        template = {"test-skill": {"name": "test-skill", "description": "", "content": "test", "files": []}}
        for method in methods:
            argv = ["bootstrap_squad.py", "--config", str(bootstrap.EXAMPLE_CONFIG),
                    "--workspace", "test-workspace", "--no-name-prefix",
                    "--bind-mode", "replace" if method == "set_agent_skills" else "ensure"]
            with self.subTest(method=method), patch.object(sys, "argv", argv), patch.object(
                bootstrap, "load_config", return_value=config
            ), patch.object(bootstrap, "load_template_skills", return_value=template), patch.object(
                bootstrap.MulticaClient, "from_env"
            ) as factory, redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO()) as errors:
                client = factory.return_value
                client.list_skills.return_value = [{"name": "test-skill", "id": "skill"}] if method == "update_skill" else []
                client.create_skill.return_value = {"id": "skill"}
                client.get_skill.return_value = dict(id='skill', workspace_id='test-workspace', name='test-skill',
                                                     description='', content='previous content', files=[])
                client.list_agents.return_value = [] if method == "create_agent" else [{"name": "Leader", "id": "agent"}]
                client.create_agent.return_value = {"id": "agent"}
                client.get_agent.return_value = dict(id="agent", name="Leader", workspace_id="test-workspace",
                                                     runtime_id="runtime", custom_args=[],
                                                     model="opus", thinking_level="high")
                client.list_runtimes.return_value = [{"id": "runtime", "provider": "claude"}]
                client.list_squads.return_value = [{"name": "test-squad", "id": "squad"}]
                client.get_squad.return_value = dict(id='squad', workspace_id='test-workspace', name='test-squad',
                                                     description='previous description', instructions='previous instructions')
                client.list_squad_members.return_value = []
                client.list_agent_skills.return_value = []
                getattr(client, method).side_effect = bootstrap.MulticaError("simulated failure")
                self.assertEqual(bootstrap.main(), 1)
                getattr(client, method).assert_called_once()
                self.assertIn("simulated failure", errors.getvalue())
                self.assertNotIn("Done:", output.getvalue())

    def test_cli_preview_creates_only_selected_agents_without_writes(self):
        for starter, count in ((None, 15), ("software-development", 9),
                               ("software-development-reviewed", 15), ("bug-fix", 5)):
            argv = ["bootstrap_squad.py", "--config", str(bootstrap.EXAMPLE_CONFIG),
                    "--workspace", "test-workspace", "--dry-run"]
            if starter:
                argv += ["--starter", starter]
            with self.subTest(starter=starter), patch.object(sys, "argv", argv), patch.object(
                bootstrap.MulticaClient, "from_env"
            ) as factory, patch(
                "starter_names.socket.gethostname", return_value="pc-work"
            ), redirect_stdout(io.StringIO()) as output:
                client = factory.return_value
                client.get_current_user.return_value = {"username": "alice"}
                client.list_skills.return_value = []
                client.list_agents.return_value = []
                client.list_squads.return_value = []
                client.list_runtimes.return_value = [{"id": "test-runtime", "provider": "claude"}]
                self.assertEqual(bootstrap.main(), 0)
                self.assertEqual(output.getvalue().count("[DRY-RUN] agent "), count)
                self.assertIn("[DRY-RUN] agent alice[pc-work]-Leader: create", output.getvalue())
                if starter:
                    self.assertIn(f"squad {squad_name(starter=starter, prefix='alice[pc-work]')}: create", output.getvalue())
                else:
                    self.assertNotIn("Starter:", output.getvalue())
                self.assertTrue(all(call[0].startswith(("list_", "get_current_user")) for call in client.method_calls))

    def test_profiles_match_workflow_members_and_keep_source(self):
        source = bootstrap.load_config(bootstrap.EXAMPLE_CONFIG)
        expected = {
            "software-development": {"Leader", "ProductManager", "Architect", "Designer", "FrontendDev", "BackendDev", "Tester", "DevOps", "Reviewer"},
            "software-development-reviewed": {a["name"] for a in source["agents"]},
            "bug-fix": {"Leader", "FrontendDev", "BackendDev", "Tester", "Reviewer"},
        }
        for starter, names in expected.items():
            with self.subTest(starter=starter):
                selected = bootstrap.select_starter(source, starter)
                self.assertEqual({a["name"] for a in selected["agents"]}, names)
                self.assertEqual(selected["squad"]["instructions_file"], f"squad/{starter}/squad.md")
                labels = {"software-development": "DevSquad", "software-development-reviewed": "DevReviewSquad", "bug-fix": "BugfixSquad"}
                self.assertEqual(selected["squad"]["name"], labels[starter])
                self.assertEqual(selected["agents"][0]["skills"], source["agents"][0]["skills"])
        self.assertEqual(len(source["agents"]), 15)
        self.assertEqual(source["squad"]["instructions_file"], "squad/software-development-reviewed/squad.md")

    def test_missing_members_or_workflow_fail_before_client_creation(self):
        for failure in ("member", "workflow", "agent"):
            config = bootstrap.load_config(bootstrap.EXAMPLE_CONFIG)
            if failure == "member":
                config["agents"] = config["agents"][1:]
            workflow = bootstrap.resolve_template_file("squad/bug-fix/squad.md")
            if failure == "workflow":
                workflow = Path("__missing_starter_template__")
            agents_dir = Path("__missing_agent_templates__") if failure == "agent" else bootstrap.AGENTS_DIR
            with patch.object(bootstrap, "load_config", return_value=config), patch.object(
                bootstrap, "resolve_template_file", return_value=workflow
            ), patch.object(bootstrap, "AGENTS_DIR", agents_dir), patch.object(
                bootstrap.MulticaClient, "from_env"
            ) as client, patch.object(
                sys, "argv", ["bootstrap_squad.py", "--starter", "bug-fix"]
            ):
                self.assertEqual(bootstrap.main(), 1)
                client.assert_not_called()
