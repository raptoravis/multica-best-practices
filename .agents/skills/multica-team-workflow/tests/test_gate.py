import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import checks
import gate


class Gate(unittest.TestCase):
    def setUp(self):
        self.item = dict(
            id="key",
            metadata={"mtw_pr": "42", "mtw_reviewed": "review-ticket:42:base:head"},
            labels=[{"name": "verify:stage-1"}],
        )
        self.open = dict(state="OPEN", headRefOid="head", mergeCommit=None)
        self.merged = dict(state="MERGED", headRefOid="head", mergeCommit={"oid": "merged"})
        for name in ("sync", "git", "view", "github", "put", "cli", "labels", "test_revision"):
            mock = patch.object(gate, name)
            setattr(self, name, mock.start())
            self.addCleanup(mock.stop)
        self.sync.side_effect = ["base", "base", "merged", "merged"]
        self.git.side_effect = ["head", "base", "merged", "tree"]
        self.view.side_effect = [self.open, self.open, self.merged]
        self.github.return_value = '[{"bucket":"pass"}]'
        self.test_revision.return_value = "tree"
        self.labels.return_value = {"verify:stage-1": "l1", "verify:stage-2": "l2"}

    def check(self, merge=True):
        return gate.verify("repo", "main", self.item, "fix", [], lambda: None, merge)

    def test_exact_tree(self):
        self.assertEqual(self.check(), "passed")
        self.assertEqual(self.test_revision.call_count, 1)
        self.github.assert_called_with(
            "repo", "pr", "merge", "42", "--merge", "--match-head-commit", "head"
        )

    def test_head_changed(self):
        self.view.side_effect = [self.open, dict(self.open, headRefOid="new")]
        self.assertEqual(self.check(), "outdated")
        self.assertEqual(self.github.call_count, 1)

    def test_merged_head_must_match_review(self):
        self.view.side_effect = [self.open, self.open, dict(self.merged, headRefOid="different")]
        self.assertEqual(self.check(), "human")
        self.assertEqual(self.test_revision.call_count, 1)
        self.assertEqual([call.args[1] for call in self.put.call_args_list], ["tested"])

    def test_failed_checks_revalidate_before_rejection(self):
        for failure in ("test", "ci"):
            for drift in ("head", "base", "none"):
                with self.subTest(failure=failure, drift=drift):
                    self.git.side_effect = ["head", "base"]
                    self.sync.side_effect = ["base", "new" if drift == "base" else "base"]
                    self.view.side_effect = [
                        self.open,
                        dict(self.open, headRefOid="new") if drift == "head" else self.open,
                    ]
                    self.test_revision.return_value = None if failure == "test" else "tree"
                    self.github.return_value = '[{"bucket":"fail"}]'
                    self.assertEqual(self.check(), "reject" if drift == "none" else "outdated")
                    self.put.assert_not_called()

    def test_changed_tree_fails(self):
        self.git.side_effect = ["head", "base", "merged", "other"]
        self.test_revision.side_effect = ["tree", None]
        self.assertEqual(self.check(), "regression")
        self.assertEqual(self.test_revision.call_args.args[1], "merged")

    def test_post_merge_failure_with_moving_tip_is_not_regression(self):
        self.git.side_effect = ["head", "base", "merged", "other"]
        self.test_revision.side_effect = ["tree", None]
        self.sync.side_effect = ["base", "base", "merged", "changed"]
        with self.assertRaisesRegex(ValueError, "Base moved"):
            self.check()

    def test_no_permission(self):
        self.assertIsNone(self.check(False))
        self.assertEqual(self.github.call_count, 1)

    def test_recover_after_merge(self):
        self.view.side_effect = [self.merged]
        self.git.side_effect = ["merged", "tree"]
        self.sync.side_effect = ["tip", "tip", "tip"]
        self.assertEqual(self.check(), "passed")
        self.github.assert_not_called()
        self.assertEqual([c.args[1] for c in self.test_revision.call_args_list], ["merged", "tip"])

    def test_outdated(self):
        self.git.side_effect = ["head", "older"]
        self.assertEqual(self.check(), "outdated")
        self.github.assert_not_called()

    def test_missing_or_stale_approval(self):
        for approval in ("", "ticket:41:base:head", "ticket:42:base:old", "ticket:42:old:head"):
            with self.subTest(approval=approval):
                self.item["metadata"]["mtw_reviewed"] = approval
                self.view.side_effect = [self.open]
                self.sync.side_effect = ["base"]
                self.assertEqual(self.check(), "outdated")
        self.test_revision.assert_not_called()
        self.github.assert_not_called()

    def test_merged_without_approval_is_blocked(self):
        self.item["metadata"]["mtw_reviewed"] = ""
        self.view.side_effect = [self.merged]
        with self.assertRaises(ValueError):
            self.check()
        self.test_revision.assert_not_called()

    def test_no_required_checks(self):
        self.github.return_value = "[]"
        with self.assertRaises(ValueError):
            self.check()
        self.assertEqual(self.github.call_count, 1)

    def test_ci_failure(self):
        self.github.side_effect = subprocess.CalledProcessError(
            1, "gh", output='[{"bucket":"fail"}]'
        )
        self.assertEqual(self.check(), "reject")
        self.assertEqual(self.github.call_count, 1)

    def test_ci_cancelled(self):
        self.github.side_effect = subprocess.CalledProcessError(
            1, "gh", output='[{"bucket":"cancel"}]'
        )
        self.assertEqual(self.check(), "reject")
        self.assertEqual(self.github.call_count, 1)

    def test_ci_non_json_error(self):
        self.github.side_effect = subprocess.CalledProcessError(1, "gh", output="not logged in")
        with self.assertRaises(subprocess.CalledProcessError):
            self.check()

    def test_ci_pending(self):
        self.github.side_effect = subprocess.CalledProcessError(
            8, "gh", output='[{"bucket":"pending"}]'
        )
        with self.assertRaises(subprocess.CalledProcessError):
            self.check()
        self.assertEqual(self.github.call_count, 1)


class GateHelpers(unittest.TestCase):
    def test_parse_and_verify_github_origin(self):
        self.assertEqual(
            gate.parse_repo_url("git@github.com:Org/Repo.git"),
            ("github.com", "org/repo"),
        )
        self.assertEqual(
            gate.parse_repo_url("https://github.com/org/repo"),
            ("github.com", "org/repo"),
        )
        with (
            patch.object(gate, "git", return_value="git@github.com:Org/Repo.git"),
            patch.object(gate, "github", return_value='{"url":"https://github.com/org/repo"}'),
        ):
            gate.verify_github_origin("repo")
        with (
            patch.object(gate, "git", return_value="git@github.com:Org/Repo.git"),
            patch.object(gate, "github", return_value='{"url":"https://github.com/other/repo"}'),
            self.assertRaises(ValueError),
        ):
            gate.verify_github_origin("repo")

    def test_failed_test_cleans_detached_worktree(self):
        import tempfile

        from setup_workflow import ROOT, git

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve() / "repo"
            git(
                ROOT,
                "clone",
                "--no-local",
                "--depth",
                "1",
                str(Path(git(ROOT, "rev-parse", "--show-toplevel"))),
                str(repo),
            )
            sha = git(repo, "rev-parse", "HEAD")
            branch = git(repo, "branch", "--show-current")

            def fail(snapshot, revision, commands, owner):
                self.assertNotEqual(snapshot.parent, repo)
                git(snapshot.parent, "checkout", "--detach", revision)
                git(snapshot.parent, "switch", "-c", "temporary")
                (snapshot.parent / "dirty-test-artifact.txt").write_text("data")
                return False

            with patch.object(gate, "run_checks", side_effect=fail) as run:
                self.assertIsNone(
                    gate.test_revision(repo, sha, ("image", [["test"]]), lambda: None)
                )
                self.assertFalse(run.call_args.args[0].exists())
            self.assertEqual(git(repo, "branch", "--show-current"), branch)
            self.assertEqual(git(repo, "rev-parse", "HEAD"), sha)
            self.assertFalse(git(repo, "branch", "--list", "temporary"))
            gate.clean(repo)

    def test_container_only_sees_readonly_snapshot_and_no_token(self):
        import os

        with (
            patch.dict(os.environ, {"GH_TOKEN": "test-secret", "GITHUB_TOKEN": "test-secret"}),
            patch.object(checks.subprocess, "run") as run,
        ):
            run.return_value.returncode = 0
            self.assertTrue(
                checks.run_checks(Path("/snapshot"), "sha", ("image", [["pytest"]]), lambda: None)
            )
            start = run.call_args_list[0].args[0]
            self.assertIn("--network=none", start)
            self.assertIn(f"type=bind,src={Path('/snapshot')},dst=/snapshot,readonly", start)
            for call in run.call_args_list:
                self.assertNotIn("test-secret", str(call))
            self.assertIn("--force", run.call_args.args[0])

    def test_failed_check_and_missing_executable_are_distinct(self):
        for status in (1, 127):
            failure = subprocess.CompletedProcess([], status)
            with patch.object(checks, "docker", side_effect=[None, None, failure, None]) as run:

                def execute():
                    return checks.run_checks(
                        Path("/snapshot"), "sha", ("image", [["test"]]), lambda: None
                    )

                if status == 1:
                    self.assertFalse(execute())
                else:
                    with self.assertRaises(RuntimeError):
                        execute()
                self.assertEqual(run.call_args.args[:2], ("rm", "--force"))

    def test_container_cleanup_on_timeout(self):
        with patch.object(
            checks, "docker", side_effect=[None, None, subprocess.TimeoutExpired("test", 1), None]
        ) as run:
            with self.assertRaises(subprocess.TimeoutExpired):
                checks.run_checks(Path("/snapshot"), "sha", ("image", [["test"]]), lambda: None)
            self.assertEqual(run.call_args.args[:2], ("rm", "--force"))

    def test_legacy_commands_require_explicit_image(self):
        import os
        import tempfile

        with tempfile.TemporaryDirectory() as tmp, patch.object(checks, "docker") as run:
            manifest = Path(tmp) / "node.json"
            (Path(tmp) / "checks.json").write_text('[["pytest"]]')
            with patch.dict(os.environ, {"MTW_CHECK_IMAGE": ""}), self.assertRaises(ValueError):
                checks.load_checks(manifest)
            run.assert_not_called()
            image = "sha256:" + "b" * 64
            run.return_value = subprocess.CompletedProcess([], 0, "linux " + image, "")
            with patch.dict(os.environ, {"MTW_CHECK_IMAGE": "project-checks:local"}):
                self.assertEqual(checks.load_checks(manifest), (image, [["pytest"]]))

    def test_image_and_commands_required(self):
        import json
        import tempfile

        with tempfile.TemporaryDirectory() as tmp, patch.object(checks, "docker") as run:
            manifest = Path(tmp) / "node.json"
            file = Path(tmp) / "checks.json"
            for commands in ([], ["pytest"], [[]], [[""]], [["pytest", 1]], [["true"]]):
                file.write_text(json.dumps(dict(image="local", commands=commands)))
                with self.assertRaises(ValueError):
                    checks.load_checks(manifest)
            run.assert_not_called()
            file.write_text(json.dumps(dict(image="local", commands=[["pytest"]])))
            run.return_value = subprocess.CompletedProcess([], 1, "", "not available")
            with self.assertRaisesRegex(ValueError, "not available"):
                checks.load_checks(manifest)
            image = "sha256:" + "a" * 64
            run.return_value = subprocess.CompletedProcess([], 0, "linux " + image, "")
            self.assertEqual(checks.load_checks(manifest), (image, [["pytest"]]))
