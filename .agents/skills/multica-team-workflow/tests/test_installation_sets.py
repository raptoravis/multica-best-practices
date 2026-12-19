import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from installation_sets import select_set
import wizard


class InstallationSets(unittest.TestCase):
    def args(self,base,**kw):
        data=dict(state_dir=str(base),mode="member",set_id=None,new_set=False,reuse=False,apply=False,machine=None,
                  workspace=None,project=None,branch=None,profile=None,tech_lead=None)
        data.update(kw)
        return argparse.Namespace(**data)

    def test_a_relocated_cache_family_creates_a_new_local_set_without_following_old_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            base = root / ".multica/cache/project"
            base.mkdir(parents=True)
            descriptor=dict(set_id="default",base_dir=r"Z:\old-computer\.multica\cache\project",hostname="old-computer")
            (base/"set.json").write_text(json.dumps(descriptor),encoding="utf-8")
            old=dict(member="alice",machine="home",workspace="ws",project="p",repository="origin",branch="dev",owner="owner")
            (base/"local-node-alice.json").write_text(json.dumps(old),encoding="utf-8")
            args=self.args(base,new_set=True,set_id="office")
            selected=select_set(args,root,wizard.choose)
            self.assertEqual(selected,root/".multica/cache/project--office")
            self.assertFalse(selected.exists())
            self.assertEqual((args.workspace,args.project,args.branch),("ws","p","dev"))
            self.assertEqual(json.loads((base/"set.json").read_text()),descriptor)

    def test_an_independent_project_with_a_similar_directory_prefix_is_not_a_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            base = root / ".multica/cache/project"
            base.mkdir(parents=True)
            (base/"set.json").write_text(json.dumps(dict(set_id="default",base_dir=str(base),base_name="project")),encoding="utf-8")
            other = base.parent / "project--different"
            other.mkdir()
            (other/"set.json").write_text(json.dumps(dict(set_id="default",base_dir=str(other),base_name=other.name)),encoding="utf-8")
            args=self.args(base,reuse=True)
            self.assertEqual(select_set(args,root,wizard.choose),base)

    def test_multiple_sets_require_an_explicit_choice_and_do_not_guess(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            base = root / ".multica/cache/project"
            base.mkdir(parents=True)
            for id_,folder in (("default",base),("office",base.parent/"project--office")):
                folder.mkdir(exist_ok=True)
                (folder/"set.json").write_text(json.dumps(dict(set_id=id_,base_dir=str(base),base_name=base.name)),encoding="utf-8")
            with self.assertRaises(wizard.ChoiceRequired):
                select_set(self.args(base,reuse=True),root,wizard.choose)
            self.assertEqual(select_set(self.args(base,set_id="office"),root,wizard.choose),base.parent/"project--office")
