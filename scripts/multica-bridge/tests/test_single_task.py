"""V3 creates one execution, recovers durable intents and enforces real delivery gates."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from test_bridge import bridge,TEAM,PRIVATE,MEMBER,SOURCE,AGENT,SQUAD,MIRROR,issue
from test_interface_bridge import InterfaceCLI,V2,DEV_LEADER,FIX_LEADER

PRODUCER=str(bridge.uuid.UUID(int=120))
V3={k:copy.deepcopy(v) for k,v in V2.items() if k not in ('agent_id','interface_runtime_id')}
V3.update(version=3,runtime_id=str(bridge.uuid.UUID(int=31)))


class SingleCLI(InterfaceCLI):
    def __init__(self):
        super().__init__();self.now='2026-12-06T10:00:00Z'
        self.records[TEAM][0].update(created_at='2026-12-06T09:00:00Z',creator_type='member',creator_id=MEMBER,
                                     description='G0_APPROVED: Human-approved no-code test scope')
        self.agents.append(dict(id=PRODUCER,name='Executor',workspace_id=PRIVATE))
        for actor in self.agents:actor['runtime_id']=V3['runtime_id']
        self.uncertain_create=False;self.create_count=0
    def issues(self,workspace,filters=()):
        rows=super().issues(workspace)
        if '--assignee-id' in filters:
            rows=[x for x in rows if x.get('assignee_id')==filters[filters.index('--assignee-id')+1]]
        if '--metadata' in filters:
            key,value=filters[filters.index('--metadata')+1].split('=',1)
            rows=[x for x in rows if (x.get('metadata') or {}).get(key)==value]
        return rows
    def call(self,workspace,args,body=None,raw=False):
        if args[:3]==['issue','metadata','set']:
            task=next(x for x in self.records[workspace] if x['id']==args[3])
            task.setdefault('metadata',{})[args[args.index('--key')+1]]=args[args.index('--value')+1]
            return copy.deepcopy(task)
        if args[:3]==['squad','member','list']:
            return [dict(member_id=PRODUCER,member_type='agent')]
        if args[:2]==['issue','assign']:
            value=super().call(workspace,args,body,raw)
            self.records[PRIVATE][0]['assignee_type']='squad'
            return value
        if args[:2]==['issue','create']:
            self.create_count+=1
            value=super().call(workspace,args,body,raw)
            self.records[PRIVATE][-1]['created_at']='2026-12-06T09:10:00Z'
            value['created_at']='2026-12-06T09:10:00Z'
            if self.uncertain_create:
                self.uncertain_create=False;raise bridge.BridgeError('Uncertain create response')
            return value
        if args[:3]==['issue','comment','add']:
            try:result=super().call(workspace,args,body,raw)
            except bridge.BridgeError:
                for row in self.issue_comments.get(args[3],[]):row.setdefault('issue_id',args[3])
                raise
            result['issue_id']=args[3]
            for row in self.issue_comments.get(args[3],[]):row.setdefault('issue_id',args[3])
            return result
        return super().call(workspace,args,body,raw)
    def add(self,content,author=DEV_LEADER,issue_id=MIRROR,stamp='2026-12-06T10:00:00Z',human=False):
        row=self.add_comment(issue_id,content,author_id=author,author_type='member' if human else 'agent',created_at=stamp)
        row['issue_id']=issue_id
        return row


class SingleTaskTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.runtime=Path(self.temp.name)/'bridge.runtime';self.cli=SingleCLI()
        self.config=bridge.config_validate(copy.deepcopy(V3))
    def make(self):return bridge.Bridge(self.config,self.runtime,self.cli)
    def cycle(self):
        with patch('task_preflight.collect',return_value=self.report()):self.make().cycle()
    def report(self):
        import single_task
        value=dict(version=1,source_id=SOURCE,workspace_id=PRIVATE,config_identity=bridge.identity(self.config),
                   execution_ready=False,host_configuration_modified=False,actual_task='UNOBSERVED')
        return dict(value,evidence_id=single_task.digest(value))
    def ready(self,private_g4=False):
        self.cycle();task=self.cli.records[PRIVATE][0]
        producer=self.cli.add('Actual execution evidence',PRODUCER,stamp='2026-12-06T10:01:00Z')
        verified=self.cli.add('BRIDGE_VERIFIED: PASS\nIndependently repeated actual checks.',stamp='2026-12-06T10:02:00Z')
        ready=self.cli.add('BRIDGE_UPDATE: {"kind":"question","message":"Verified delivery evidence; please accept."}',stamp='2026-12-06T10:03:00Z')
        self.cli.now='2026-12-06T10:04:00Z';self.cycle()
        g4=self.cli.add('验收通过',MEMBER,MIRROR if private_g4 else SOURCE,'2026-12-06T10:05:00Z',human=True)
        self.cli.now='2026-12-06T10:06:00Z';self.cycle()
        ref=g4['id'] if private_g4 else self.make().state['mappings'][SOURCE]['inbound'][g4['id']]['returned_id']
        receipt=dict(version=1,mode='internal',g0_ref=SOURCE,producer_ref=producer['id'],verified_ref=verified['id'],
                     ready_ref=ready['id'],g4_ref=ref)
        task['metadata']['bridge_delivery']=json.dumps(receipt)
        self.cli.add('BRIDGE_RESULT: Delivered with actual checks and human acceptance.',stamp='2026-12-06T10:07:00Z')
        task['status']='done';self.cli.now='2026-12-06T10:08:00Z'
        return task,receipt
    def test_one_issue_no_parent_or_child_and_dispatch_is_not_repeated(self):
        self.cycle();self.cycle()
        self.assertEqual(self.cli.create_count,1)
        task=self.cli.records[PRIVATE][0]
        self.assertEqual(task['title'],'[TASK-1] 中文任务')
        self.assertFalse(task.get('parent_issue_id'))
        self.assertEqual(task['assignee_id'],self.config['routes']['development']['squad_id'])
        assigns=[x for x in self.cli.calls if x[1][:2]==['issue','assign']]
        self.assertEqual(len(assigns),1)
    def test_lost_create_response_recovers_same_issue_without_duplicate(self):
        self.cli.uncertain_create=True
        with self.assertRaises(bridge.BridgeError):self.cycle()
        self.cycle();self.assertEqual(self.cli.create_count,1)
        self.assertEqual(self.make().state['mappings'][SOURCE]['mirror_id'],MIRROR)
    def test_uncertain_create_not_found_never_creates_again(self):
        self.cli.uncertain_create=True
        with self.assertRaises(bridge.BridgeError):self.cycle()
        self.cli.records[PRIVATE]=[]
        with self.assertRaisesRegex(bridge.BridgeError,'uncertain'):self.cycle()
        self.assertEqual(self.cli.create_count,1)
    def test_full_return_requires_verified_delivery_and_human_acceptance(self):
        self.ready();self.cycle();self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'],'done')
        self.assertEqual(self.make().state['mappings'][SOURCE]['phase'],'synced')
        finals=[x for x in self.cli.issue_comments[SOURCE] if x.get('content','').removeprefix('/note\n').startswith('Bridge completion summary')]
        self.assertEqual(len(finals),1)
    def test_missing_gates_done_alone_never_completes_source(self):
        self.cycle();self.cli.records[PRIVATE][0]['status']='done'
        self.cli.add('BRIDGE_RESULT: Producer says completed.')
        with self.assertRaisesRegex(bridge.BridgeError,'bridge_delivery'):self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'],'todo')
    def test_producer_cannot_approve_own_verification(self):
        task,receipt=self.ready();receipt['producer_ref']=receipt['verified_ref']
        task['metadata']['bridge_delivery']=json.dumps(receipt)
        with self.assertRaisesRegex(bridge.BridgeError,'independent'):self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'],'todo')
    def test_newer_member_reply_invalidates_earlier_acceptance(self):
        self.ready();self.cli.add('Please change the delivered scope',MEMBER,SOURCE,'2026-12-06T10:09:00Z',human=True)
        self.cli.now='2026-12-06T10:10:00Z'
        with self.assertRaisesRegex(bridge.BridgeError,'renewed acceptance'):self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'],'todo')
    def test_scope_ownership_and_preflight_tampering_block_writes(self):
        self.cycle();task=self.cli.records[PRIVATE][0]
        task['description']=task['description'].replace('UNOBSERVED','PASS')
        with self.assertRaisesRegex(bridge.BridgeError,'preflight'):self.cycle()
    def test_dry_run_has_no_local_or_remote_writes(self):
        self.make().cycle(dry_run=True)
        self.assertFalse(self.runtime.exists());self.assertEqual(self.cli.create_count,0)
    def test_explicit_bug_type_uses_fixed_fix_route(self):
        self.cli.records[TEAM][0]['type']='bug';self.cycle()
        self.assertEqual(self.cli.records[PRIVATE][0]['assignee_id'],self.config['routes']['bug_fix']['squad_id'])

    def test_explicit_external_completion_skips_only_internal_verification(self):
        self.cli.records[TEAM][0]['labels'].append({'name':'external'})
        self.cycle();task=self.cli.records[PRIVATE][0]
        ready=self.cli.add('BRIDGE_UPDATE: {"kind":"question","message":"Copy the scoped requirement externally, then confirm completion."}',stamp='2026-12-06T10:01:00Z')
        self.cli.now='2026-12-06T10:02:00Z';self.cycle()
        g4=self.cli.add('外部已完成，可以关闭任务',MEMBER,SOURCE,'2026-12-06T10:03:00Z',human=True)
        self.cli.now='2026-12-06T10:04:00Z';self.cycle()
        ref=self.make().state['mappings'][SOURCE]['inbound'][g4['id']]['returned_id']
        receipt=dict(version=1,mode='external',g0_ref=SOURCE,ready_ref=ready['id'],g4_ref=ref)
        task['metadata'].update(bridge_delivery=json.dumps(receipt),external_execution=json.dumps(dict(
            version=2,mode='external',phase='accepted',g0_ref=SOURCE,completion_ref=ref)))
        task['status']='done';self.cli.add('BRIDGE_RESULT: Human confirmed external completion.',stamp='2026-12-06T10:05:00Z')
        self.cycle();self.assertEqual(self.cli.records[TEAM][0]['status'],'done')

    def test_ownership_retarget_and_source_scope_edit_are_held(self):
        self.cycle();task=self.cli.records[PRIVATE][0]
        task['assignee_id']=self.config['routes']['bug_fix']['squad_id']
        with self.assertRaisesRegex(bridge.BridgeError,'ownership'):self.cycle()
        task['assignee_id']=self.config['routes']['development']['squad_id']
        self.cli.records[TEAM][0]['description']='Changed requirements'
        with self.assertRaisesRegex(bridge.BridgeError,'scope changed'):self.cycle()

    def test_missing_human_g0_cannot_be_invented_in_metadata(self):
        task,receipt=self.ready();receipt['g0_ref']='scope was probably approved'
        task['metadata']['bridge_delivery']=json.dumps(receipt)
        with self.assertRaisesRegex(bridge.BridgeError,'human G0'):self.cycle()

    def test_lost_final_comment_response_retries_without_duplicate(self):
        self.ready();self.cli.lose_next=True
        with self.assertRaises(bridge.BridgeError):self.cycle()
        self.cycle();self.cycle()
        self.assertEqual(sum(x.get('content','').removeprefix('/note\n').startswith('Bridge completion summary') for x in self.cli.issue_comments[SOURCE]),1)

    def test_same_private_task_accepts_actual_human_g4_without_relay(self):
        self.ready(private_g4=True);self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'],'done')

    def test_quotes_examples_and_vague_replies_do_not_sign_human_gates(self):
        from single_task import accepted,scope_approved
        for text in ('> 验收通过','```text\n验收通过\n```','请回复“验收通过”','好，继续','暂不验收，下面是验收通过示例',
                     '验收通过后再通知我','验收通过，前提是先修复错误','外部已完成，但还要修复', 'Acceptance approved provided that tests pass'):
            self.assertFalse(accepted(text),text)
        for text in ('> G0_APPROVED: example','```\nG0_APPROVED: example\n```','请说“确认范围”','不同意实施','确认范围后才可实施','G0_APPROVED: PENDING'):
            self.assertFalse(scope_approved(text),text)

    def test_duplicate_managed_source_index_stops_existing_execution(self):
        self.cycle();duplicate=copy.deepcopy(self.cli.records[PRIVATE][0]);duplicate['id']=str(bridge.uuid.UUID(int=999))
        self.cli.records[PRIVATE].append(duplicate)
        with self.assertRaisesRegex(bridge.BridgeError,'duplicated'):self.cycle()
        self.assertEqual(self.cli.create_count,1)

    def test_structured_route_hint_is_pinned_and_unknown_hint_is_not_guessed(self):
        self.cli.records[TEAM][0]['metadata']={'bridge_route_hint':'bug_fix'}
        self.cycle();self.assertEqual(self.make().state['mappings'][SOURCE]['route'],'bug_fix')
        self.cli.records[TEAM][0]['metadata']['bridge_route_hint']='development'
        with self.assertRaisesRegex(bridge.BridgeError,'scope changed'):self.cycle()

    def test_private_identifiers_and_mentions_never_become_public_updates(self):
        self.cycle();self.cli.add('BRIDGE_UPDATE: '+json.dumps({'kind':'progress','message':'See mention://issue/'+MIRROR}))
        with self.assertRaisesRegex(bridge.BridgeError,'Unsafe'):self.cycle()
        self.assertFalse(self.cli.issue_comments.get(SOURCE))

    def test_changed_login_blocks_dispatch_before_any_creation(self):
        self.cli.profile['id']=PRODUCER
        with self.assertRaisesRegex(bridge.BridgeError,'Authenticated member'):self.cycle()
        self.assertEqual(self.cli.create_count,0)

    def test_partial_verification_report_is_not_a_delivery_pass(self):
        task,receipt=self.ready()
        row=next(x for x in self.cli.issue_comments[MIRROR] if x['id']==receipt['verified_ref'])
        row['content']='BRIDGE_VERIFIED: partial checks passed; awaiting remaining evidence'
        with self.assertRaisesRegex(bridge.BridgeError,'independent verification'):self.cycle()
        self.assertEqual(self.cli.records[TEAM][0]['status'],'todo')

    def test_corrupt_or_untyped_gate_receipts_fail_closed(self):
        task,receipt=self.ready()
        for value in ([],dict(receipt,version=True),dict(receipt,g4_ref=[])):
            task['metadata']['bridge_delivery']=json.dumps(value)
            with self.subTest(value=value),self.assertRaises(bridge.BridgeError):self.cycle()
            self.assertEqual(self.cli.records[TEAM][0]['status'],'todo')


if __name__=='__main__':unittest.main()
