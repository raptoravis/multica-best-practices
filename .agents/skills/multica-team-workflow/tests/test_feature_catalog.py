"""Use a disposable bare origin and two independent clones. Never publish outside the fixture."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from cleanup import local_paths
from feature_catalog import catalog_path, catalog_summary
from native_contract import scope_digest
from setup_workflow import common, git, repository_id, worktree


class FeatureCatalog(unittest.TestCase):
    def setUp(self):
        import hashlib
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.origin = root / "origin.git"
        self.repo = root / "admin"
        git(root, "init", "--bare", "-b", "main", str(self.origin))
        git(root, "clone", str(self.origin), str(self.repo))
        git(self.repo, "config", "user.name", "Scanbot fixture")
        git(self.repo, "config", "user.email", "scan@example.invalid")
        git(self.repo, "config", "commit.gpgsign", "false")
        git(self.repo, "config", "core.hooksPath", str(root / "no-hooks"))
        (self.repo / "login.txt").write_text("Sign in", encoding="utf-8")
        git(self.repo, "add", "login.txt")
        git(self.repo, "commit", "-m", "feat: sign in")
        git(self.repo, "push", "origin", "HEAD:refs/heads/main")
        self.base = git(self.repo, "rev-parse", "HEAD")
        self.config = dict(repo_dir=str(self.repo), repository=repository_id(self.repo),
                           branch="main", project="p", workspace="w")
        key = hashlib.sha256(f"{common(self.repo)}|w|p".encode()).hexdigest()[:12]
        self.scan = root / f"wt-{key}-Scan-fixture"
        worktree(self.repo, self.scan, "refs/remotes/origin/main")
        self.path = catalog_path(self.config)
        self.feature = dict(id="login", name="登录", change="新增密码登录", commit=self.base, focus="错误密码应拒绝登录")
        self.data = dict(format="mtw-features-v1", scope=scope_digest(self.config), head=self.base,
                         repository=self.config["repository"], branch="main", categories={"账号":[self.feature]})

    def commit_catalog(self):
        target = self.scan / self.path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")
        git(self.scan, "add", "--", self.path)
        self.assertEqual(git(self.scan, "diff", "--cached", "--name-only"), self.path)
        git(self.scan, "commit", "-m", "docs(mtw): update feature catalog", "--", self.path)
        return git(self.scan, "rev-parse", "HEAD")

    def test_publication_reaches_other_qa_without_contaminating_history(self):
        (self.repo / "login.txt").write_text("unrelated local edits", encoding="utf-8")
        published = self.commit_catalog()
        self.assertEqual(catalog_summary(self.config)["status"], "missing")
        node = dict(agent_name="Scan-fixture", role="Scanbot", working_directory=str(self.scan))
        with self.assertRaisesRegex(ValueError, "Unpublished Scanbot"):
            local_paths(self.config, [node])
        git(self.scan, "-c", "push.followTags=false", "push", "origin", published + ":refs/heads/main")
        qa = self.repo.parent / "qa"
        git(self.repo.parent, "clone", str(self.origin), str(qa))
        self.assertEqual(json.loads(git(qa, "show", f"{published}:{self.path}")), self.data)
        self.assertEqual(git(qa, "log", "--format=%H", self.base + "..HEAD", "--", ".", ":(exclude).mtw/features/**"), "")
        self.assertEqual(catalog_summary(dict(self.config, repo_dir=str(qa)))["status"], "valid")
        self.assertEqual(local_paths(self.config, [node])[0], [self.scan])
        self.assertEqual((self.repo / "login.txt").read_text(encoding="utf-8"), "unrelated local edits")
        (self.scan / "login.txt").write_text("Sign out", encoding="utf-8")
        git(self.scan, "commit", "-m", "feat: sign out", "--", "login.txt")
        git(self.scan, "push", "origin", "HEAD:refs/heads/main")
        self.assertEqual(catalog_summary(self.config)["status"], "behind")

    def test_reject_duplicate_features_and_wrong_scope(self):
        self.data["categories"]["重复"] = [self.feature]
        self.commit_catalog()
        git(self.scan, "push", "origin", "HEAD:refs/heads/main")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            catalog_summary(self.config)
        self.data["scope"] = "other"
        self.commit_catalog()
        git(self.scan, "push", "origin", "HEAD:refs/heads/main")
        with self.assertRaisesRegex(ValueError, "identity"):
            catalog_summary(self.config)
