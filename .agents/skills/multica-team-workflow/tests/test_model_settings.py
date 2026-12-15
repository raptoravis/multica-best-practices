import sys
import json
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import model_settings as models


class ModelSettings(unittest.TestCase):
    def setUp(self):
        self.nodes = [dict(agent_name=role, role=role + "bot", engine="codex")
                      for role in ("QA", "Dev", "Review", "Verify")]
        self.catalog = [dict(slug="current", priority=1, visibility="list",
                             supported_reasoning_levels=[dict(effort=e) for e in ("high", "xhigh")]),
                        dict(slug="older", priority=2, visibility="list",
                             supported_reasoning_levels=[dict(effort="high")])]

    def test_role_defaults_and_saved_settings(self):
        with patch.object(models, "codex_catalog", return_value=self.catalog):
            settings = models.select_settings(self.nodes, {})
            self.assertEqual(settings["Dev"], dict(model="current", thinking_level="xhigh"))
            self.assertEqual(settings["Review"]["thinking_level"], "xhigh")
            self.assertEqual(settings["QA"]["thinking_level"], "high")
            previous = {"agents": [dict(self.nodes[1], model="older", thinking_level="high")]}
            settings = models.select_settings(self.nodes, previous)
            self.assertEqual(settings["Dev"]["model"], "older")

    def test_overrides_and_invalid_pairs(self):
        with patch.object(models, "codex_catalog", return_value=self.catalog):
            result = models.select_settings(self.nodes, {}, "dev=older", "dev=high")
            self.assertEqual(result["Dev"]["model"], "older")
            for model, effort in (("codex=absent", None), (None, "dev=max"), ("typo=older", None)):
                with self.assertRaises(ValueError):
                    models.select_settings(self.nodes, {}, model, effort)

    def test_catalog_uses_resolved_windows_shim(self):
        with patch.object(models.shutil, "which", return_value="C:/tools/codex.cmd"), \
             patch.object(models.subprocess, "run", return_value=subprocess.CompletedProcess(
                 [], 0, json.dumps({"models": self.catalog}))) as run:
            self.assertEqual(models.codex_catalog(), self.catalog)
            self.assertEqual(run.call_args.args[0][0], "C:/tools/codex.cmd")

    def test_clear_effort_for_provider_without_reasoning_control(self):
        nodes = [dict(agent_name="Dev", role="Devbot", engine="antigravity")]
        settings = models.select_settings(nodes, {}, "antigravity=gemini-test", "dev=none")
        self.assertEqual(settings["Dev"], dict(model="gemini-test", thinking_level=""))
        settings = models.select_settings(nodes, {"agents": nodes})
        self.assertEqual(settings["Dev"]["thinking_level"], "")
