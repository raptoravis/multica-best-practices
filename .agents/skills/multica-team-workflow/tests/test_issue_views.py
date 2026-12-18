import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import issue_views as views
from resources import save


class IssueViews(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name).resolve()
        self.config = dict(workspace="w", project="p", owner="o", repository="r", repo_dir="repo")

    def test_preview_does_not_write_or_create(self):
        with patch.object(views, "cli", return_value=[]) as api:
            views.ensure_issue_views(self.home, self.config)
        self.assertFalse(list(self.home.iterdir()))
        self.assertTrue(all(call.args[:2] in [("view", "list"), ("label", "list")] for call in api.call_args_list))

    def test_untracked_same_name_is_not_adopted(self):
        def api(*args):
            return [dict(name="mtw:业务看板", scope_id="p")] if args[0] == "view" else []
        with patch.object(views, "cli", side_effect=api), self.assertRaisesRegex(ValueError, "exact ID"):
            views.ensure_issue_views(self.home, self.config)

    def test_create_filters_and_repeat_without_duplicates(self):
        remote = []
        labels = [{"name": n, "id": str(i)} for i, n in enumerate(["mtw:type:qa-session", "mtw:type:dispatch-control"])]
        def api(*args):
            if args[:2] == ("label", "list"):
                return labels
            if args[:2] == ("view", "list"):
                return remote
            if args[:2] == ("view", "get"):
                return next(v for v in remote if v["id"] == args[2])
            self.assertEqual(args[:2], ("view", "create"))
            ids = [args[i+1] for i, x in enumerate(args) if x == "--label"]
            query = dict(labelFilters=ids)
            if "--negate" in args:
                query["negatedFilters"] = ["label"]
            view = dict(id=str(len(remote)), name=args[args.index("--name")+1], workspace_id="w", owner_id="o", scope_type="project", scope_id="p", visibility="workspace", query=query)
            remote.append(view)
            return view
        with patch.object(views, "cli", side_effect=api):
            views.ensure_issue_views(self.home, self.config, True)
            views.ensure_issue_views(self.home, self.config, True)
        self.assertEqual(len(remote), 2)
        self.assertEqual(remote[0]["query"], {"labelFilters": ["0", "1"], "negatedFilters": ["label"]})
        self.assertEqual(remote[1]["query"], {"labelFilters": ["0", "1"]})
        remote[0]["owner_id"] = "someone_else"
        with patch.object(views, "cli", side_effect=api), self.assertRaisesRegex(ValueError, "identity"):
            views.ensure_issue_views(self.home, self.config)

    def test_all_internal_types_are_filtered_without_hiding_business_work(self):
        from native_contract import WORKFLOW_LABELS, CI_REPAIR_LABEL
        internal = set(views.VIEW_LABELS["mtw:业务看板"])
        self.assertEqual(internal, set(views.VIEW_LABELS["mtw:内部调度记录"]))
        self.assertTrue(internal <= WORKFLOW_LABELS)
        self.assertFalse(internal & {"mtw:type:bug", CI_REPAIR_LABEL, "mtw:need-human", "mtw:review:pending"})

    def test_exact_id_rename_resumes_after_lost_response(self):
        entry = dict(kind="issue_view", id="v", name="业务看板", details=dict(query={"labelFilters": ["qa"], "negatedFilters": ["label"]}))
        save(self.home / "resources.json", dict(created=[entry]))
        remote = dict(id="v", name=entry["name"], workspace_id="w", owner_id="o", scope_type="project", scope_id="p", visibility="workspace", query=entry["details"]["query"], display={"viewMode": "table"})
        def api(*args):
            if args[:2] == ("view", "update"):
                remote["name"] = args[-1]
                raise RuntimeError("response lost")
            return remote.copy()
        with patch.object(views, "cli", side_effect=api), self.assertRaisesRegex(RuntimeError, "lost"):
            views.rename_view(self.home, self.config, entry, "mtw:业务看板", True, [])
        with patch.object(views, "cli", side_effect=api) as client:
            views.rename_view(self.home, self.config, entry, "mtw:业务看板", True, [])
        self.assertFalse(any(c.args[:2] == ("view", "update") for c in client.call_args_list))
        self.assertEqual(views.load(self.home / "resources.json")["created"][0]["name"], "mtw:业务看板")
        self.assertEqual(remote["display"], {"viewMode": "table"})
        self.assertFalse((self.home / "issue-view-rename.json").exists())

    def test_retire_only_tracked_qa_view_without_touching_issues(self):
        entry = dict(kind="issue_view", id="qa-view", name="mtw:QA 探索", details=dict(query={"labelFilters": ["qa"]}))
        save(self.home / "resources.json", dict(self.config, created=[entry]))
        remote = [dict(id="qa-view", name=entry["name"], workspace_id="w", owner_id="o", scope_type="project", scope_id="p", visibility="workspace", query=entry["details"]["query"])]
        def api(*args):
            if args[:2] == ("label", "list"):
                return []
            self.assertEqual(args[0], "view")
            if args[1] == "list":
                return remote[:]
            if args[1] == "get":
                return remote[0]
            self.assertEqual(args, ("view", "delete", "qa-view"))
            remote.clear()
        with patch.object(views, "VIEW_LABELS", {}), patch.object(views, "cli", side_effect=api):
            views.ensure_issue_views(self.home, self.config, False)
            self.assertEqual(len(remote), 1)
            views.ensure_issue_views(self.home, self.config, True)
            views.ensure_issue_views(self.home, self.config, True)
        self.assertEqual(views.load(self.home / "resources.json")["created"], [])

    def test_ignores_non_issue_labels_and_rejects_duplicate_issue_labels(self):
        remote = []
        dup_labels = [
            dict(name="mtw:type:qa-session", id="0", resource_type="issue"),
            dict(name="mtw:type:qa-session", id="dup", resource_type="issue"),
            dict(name="mtw:type:dispatch-control", id="1", resource_type="issue"),
        ]
        def api_dup(*args):
            return dup_labels if args[:2] == ("label", "list") else remote
        with patch.object(views, "cli", side_effect=api_dup), self.assertRaisesRegex(ValueError, "Ambiguous"):
            views.ensure_issue_views(self.home, self.config, True)
        non_issue = [
            dict(name="mtw:type:qa-session", id="wrong", resource_type="project"),
            dict(name="mtw:type:qa-session", id="0", resource_type="issue"),
            dict(name="mtw:type:dispatch-control", id="1", resource_type="issue"),
        ]
        def api_filtered(*args):
            if args[:2] == ("label", "list"):
                return non_issue
            if args[:2] == ("view", "list"):
                return remote
            if args[:2] == ("view", "get"):
                return next(v for v in remote if v["id"] == args[2])
            ids = [args[i + 1] for i, x in enumerate(args) if x == "--label"]
            query = dict(labelFilters=ids)
            if "--negate" in args:
                query["negatedFilters"] = ["label"]
            view = dict(id=str(len(remote)), name=args[args.index("--name") + 1], workspace_id="w", owner_id="o",
                        scope_type="project", scope_id="p", visibility="workspace", query=query)
            remote.append(view)
            return view
        with patch.object(views, "cli", side_effect=api_filtered):
            views.ensure_issue_views(self.home, self.config, True)
        self.assertEqual(remote[0]["query"]["labelFilters"], ["0", "1"])


if __name__ == "__main__":
    unittest.main()
