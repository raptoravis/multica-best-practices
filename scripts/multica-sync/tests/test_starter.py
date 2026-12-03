import unittest
import io
from contextlib import redirect_stdout
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bootstrap_squad as bootstrap


class StarterTests(unittest.TestCase):
    def test_cli_preview_creates_only_selected_agents_without_writes(self):
        for starter, count in ((None, 15), ("software-development", 9),
                               ("software-development-reviewed", 15), ("bug-fix", 5)):
            argv = ["bootstrap_squad.py", "--config", str(bootstrap.EXAMPLE_CONFIG),
                    "--workspace", "test-workspace", "--dry-run"]
            if starter:
                argv += ["--starter", starter]
            with self.subTest(starter=starter), patch.object(sys, "argv", argv), patch.object(
                bootstrap.MulticaClient, "from_env"
            ) as factory, redirect_stdout(io.StringIO()) as output:
                client = factory.return_value
                client.list_skills.return_value = []
                client.list_agents.return_value = []
                client.list_squads.return_value = []
                client.list_runtimes.return_value = [{"id": "test-runtime"}]
                self.assertEqual(bootstrap.main(), 0)
                self.assertEqual(output.getvalue().count("[DRY-RUN] agent "), count)
                if starter:
                    self.assertIn(f"[{starter}]: create", output.getvalue())
                else:
                    self.assertNotIn("Starter:", output.getvalue())
                self.assertTrue(all(call[0].startswith("list_") for call in client.method_calls))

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
                self.assertTrue(selected["squad"]["name"].endswith(f"[{starter}]"))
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
