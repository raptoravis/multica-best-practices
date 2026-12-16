import copy
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cleanup
import setup_workflow as setup
from issue_workspace import MARKER, issue_path, validate_record, workspace_policy
import test_workflow

ISSUE = "11111111-1111-4111-8111-111111111111"
OTHER = "22222222-2222-4222-8222-222222222222"


class IssueWorkspace(unittest.TestCase):
    def setUp(self):
        self.fixture = test_workflow.Isolation()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.repo = self.fixture.repo
        with patch.object(setup, "load_checks", return_value=(None, [["python", "-V"]])):
            self.config = setup.install(self.fixture.args, preview=True)
        self.policy = workspace_policy(self.repo, self.config, setup.common(self.repo))

    def record(self, issue=ISSUE):
        return dict(version=1,scope=self.policy['scope'],issue=issue,path=str(issue_path(self.policy,issue)),
                    common_dir=self.policy['common_dir'],daemon_id='machine',dev_runtime_id='dev-runtime',
                    branch='mtw/issue-'+issue,base_sha=setup.git(self.repo,'rev-parse','HEAD'),state='prepared')

    def create(self, issue=ISSUE):
        record=self.record(issue)
        path=issue_path(self.policy,issue)
        path.parent.mkdir(parents=True,exist_ok=True)
        setup.git(self.repo,'worktree','add','-b',record['branch'],str(path),record['base_sha'])
        return record,path

    def test_renderer_gives_three_roles_the_same_policy_and_keeps_qa_separate(self):
        policies=[]
        for node in self.config['agents']:
            text=node['preview_instructions']
            if node['role']=='QAbot':
                self.assertNotIn(MARKER,text.splitlines())
                continue
            self.assertIn(MARKER,text.splitlines())
            self.assertEqual(node['workspace_mode'],'issue-shared')
            policy=json.loads(next(x.removeprefix('MTW_ISSUE_WORKSPACE ') for x in text.splitlines() if x.startswith('MTW_ISSUE_WORKSPACE ')))
            self.assertEqual(policy,node['issue_workspace_policy'])
            policies.append(policy)
            self.assertNotIn('__ISSUE_WORKSPACE_POLICY__',text)
            if node['role']=='Verifybot':
                self.assertIn('不新建 Verify worktree 或临时源码副本',text)
        self.assertTrue(all(p==self.policy for p in policies))

    def test_each_issue_has_a_stable_separate_path_and_branch(self):
        first,path=self.create()
        second,other=self.create(OTHER)
        self.assertNotEqual(path,other)
        self.assertNotEqual(first['branch'],second['branch'])
        self.assertEqual(validate_record(first,self.policy,ISSUE,'machine'),path)
        self.assertEqual(issue_path(self.policy,ISSUE),path)
        (path/'private-draft.txt').write_text('one issue only',encoding='utf-8')
        self.assertFalse((other/'private-draft.txt').exists())

    def test_review_and_verify_reuse_dev_worktree_and_dev_can_return_to_its_branch(self):
        record,path=self.create()
        (path/'issue-fix.txt').write_text('fixed',encoding='utf-8')
        setup.git(path,'add','issue-fix.txt')
        setup.git(path,'-c','user.name=Fixture','-c','user.email=fixture@example.test','commit','-m','fixture fix')
        head=setup.git(path,'rev-parse','HEAD')
        record['state']='ready'
        before=setup.git(self.repo,'worktree','list','--porcelain')
        review=validate_record(record,self.policy,ISSUE,'machine')
        setup.git(review,'checkout','--detach',head)
        verify=validate_record(record,self.policy,ISSUE,'machine')
        self.assertEqual(review,verify)
        self.assertEqual(setup.git(verify,'status','--porcelain'),'')
        self.assertEqual((verify/'issue-fix.txt').read_text(encoding='utf-8'),'fixed')
        setup.git(verify,'checkout','--detach',record['base_sha'])
        setup.git(path,'switch',record['branch'])
        self.assertEqual(setup.git(path,'rev-parse','HEAD'),head)
        self.assertEqual(setup.git(self.repo,'worktree','list','--porcelain'),before)

    def test_record_drift_wrong_machine_and_path_injection_are_rejected(self):
        record=self.record()
        for field,value in (('issue',OTHER),('scope','other'),('path',str(self.repo)),('common_dir','other'),
                            ('daemon_id','other-machine'),('branch','mtw/other'),('branch',None),
                            ('base_sha','0'*40),('state','unknown'),('dev_runtime_id',False)):
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):
                validate_record(dict(record,**{field:value}),self.policy,ISSUE,'machine')
        for issue in ('../escape',ISSUE.upper().replace('1','A',1),None):
            with self.subTest(issue=issue),self.assertRaises(ValueError):
                issue_path(self.policy,issue)

    def test_dirty_shared_files_are_preserved_when_checkout_would_overwrite_them(self):
        record,path=self.create()
        tracked=path/'issue-fix.txt'
        tracked.write_text('committed',encoding='utf-8')
        setup.git(path,'add','issue-fix.txt')
        setup.git(path,'-c','user.name=Fixture','-c','user.email=fixture@example.test','commit','-m','fixture fix')
        tracked.write_text('uncommitted work',encoding='utf-8')
        with self.assertRaises(RuntimeError):
            setup.git(path,'checkout','--detach',record['base_sha'])
        self.assertEqual(tracked.read_text(encoding='utf-8'),'uncommitted work')
        self.assertEqual(setup.git(path,'branch','--show-current'),record['branch'])

    def test_cleanup_blocks_instead_of_leaving_shared_issue_worktrees_untracked(self):
        record,path=self.create()
        with self.assertRaisesRegex(ValueError,'Shared per-Issue worktrees remain'):
            cleanup.local_paths(self.config,self.config['agents'])
        self.assertTrue(path.is_dir())
        self.assertEqual(setup.git(path,'branch','--show-current'),record['branch'])
