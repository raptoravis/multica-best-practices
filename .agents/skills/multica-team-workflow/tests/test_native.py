import argparse
import copy
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cleanup
import model_settings
import native
import provision
import setup_workflow as setup
import wizard
from resources import Ledger,save
from native_contract import POLICY, scope_digest, transition


class NativeInstallation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.repo = self.root / "repo"
        setup.git(setup.ROOT, "clone", "--no-local", "--depth", "1",
                  setup.git(setup.ROOT, "rev-parse", "--show-toplevel"), str(self.repo))
        self.home = self.root / "controller" / ".multica" / "cache" / "native"
        setup.initialize_home(self.home)
        self.user = {"id":"owner"}
        self.team = dict(workspace="ws",project="project",repository=setup.repository_id(self.repo),repo_dir=str(self.repo),
                         branch=setup.git(self.repo,"branch","--show-current"),tech_lead="lead",workflow_version=setup.WORKFLOW_VERSION,
                         installation_mode="admin",excluded_labels=["ai-fix"],**{r:[r] for r in setup.ROLES})
        self.workers = [dict(id=r,name=setup.bot_name(r,"alice","home","codex"),owner_id="owner",runtime_id="runtime",
                             max_concurrent_tasks=1,status="idle",permission_mode="private",
                             instructions="MTW_NATIVE_WORKER 1\n"+setup.scope_marker(self.team,setup.bot_name(r,"alice","home","codex"),r))
                        for r in setup.ROLES]
        self.agents = copy.deepcopy(self.workers)
        self.rows = [dict(id="runtime",provider="codex",owner_id="owner",status="online")]
        self.issues, self.autos, self.triggers = {}, {}, {}
        self.calls=[]
        self.args=argparse.Namespace(machine="home",dispatch_engine=None,dispatch_model=None,dispatch_effort=None)
        for mod in (native,provision):
            mock=patch.object(mod,"cli",side_effect=self.remote)
            mock.start(); self.addCleanup(mock.stop)
        for target,name,value in ((provision,"issues",lambda *a:[]),
                                  (model_settings,"codex_catalog",lambda:[dict(slug="native-model",priority=1,visibility="list",supported_reasoning_levels=[{"effort":"high"}])])):
            mock=patch.object(target,name,side_effect=value)
            mock.start(); self.addCleanup(mock.stop)

    def remote(self,*a,**kw):
        self.calls.append(a)
        if a[:2]==("agent","list"):
            return copy.deepcopy(self.agents)
        if a[:2]==("runtime","list"):
            return self.rows
        if a[:2]==("agent","get"):
            return copy.deepcopy(next(x for x in self.agents if x["id"]==a[2]))
        if a[:2]==("agent","create"):
            agent=dict(id="dispatch",name=a[a.index("--name")+1],owner_id="owner",runtime_id="runtime",status="idle",permission_mode="private",max_concurrent_tasks=1,
                       instructions=a[a.index("--instructions")+1],model=a[a.index("--model")+1],thinking_level=a[a.index("--thinking-level")+1])
            self.agents.append(agent)
            return copy.deepcopy(agent)
        if a[:2]==("agent","update"):
            agent=next(x for x in self.agents if x["id"]==a[2])
            for flag,key in (("--runtime-id","runtime_id"),("--instructions","instructions"),("--name","name"),("--model","model"),("--thinking-level","thinking_level"),("--permission-mode","permission_mode")):
                if flag in a: agent[key]=a[a.index(flag)+1]
            return copy.deepcopy(agent)
        if a[:2]==("agent","archive"):
            next(x for x in self.agents if x["id"]==a[2]).update(archived_at="now",status="archived")
            return {}
        if a[:2]==("label","list"):
            return [dict(id="control-label",name="type:dispatch-control",usage_count=0)]
        if a[:2]==("issue","create"):
            issue=dict(id="control",project_id="project",title=a[a.index("--title")+1],description=kw["stdin"].replace("\n","\r\n"),status="blocked",metadata={},labels=[],assignee_id=None)
            self.issues["control"]=issue
            return copy.deepcopy(issue)
        if a[:2]==("issue","get"):
            if a[2] not in self.issues: raise RuntimeError("issue not found")
            return copy.deepcopy(self.issues[a[2]])
        if a[:2]==("issue","list"):
            return {"issues": copy.deepcopy(list(self.issues.values())), "has_more": False}
        if a[:3]==("issue","label","add"):
            self.issues[a[3]]["labels"]=[dict(id="control-label",name="type:dispatch-control")]
            return {}
        if a[:3]==("issue","metadata","set"):
            self.issues[a[3]]["metadata"][a[a.index("--key")+1]]=a[a.index("--value")+1]
            return {}
        if a[:2]==("issue","runs"):
            return []
        if a[:2]==("issue","delete"):
            self.issues.pop(a[2]); return {}
        if a[:3]==("user","profile","get"):
            return self.user
        if a[:2]==("autopilot","list"):
            return {"autopilots":copy.deepcopy(list(self.autos.values()))}
        if a[:2]==("autopilot","create"):
            ap=dict(id="native-ap",title=a[a.index("--title")+1],project_id=a[a.index("--project")+1],assignee_id=a[a.index("--agent")+1],description=a[a.index("--description")+1],execution_mode="run_only",status="active")
            self.autos[ap["id"]]=ap; self.triggers[ap["id"]]=[]
            return {"autopilot":copy.deepcopy(ap)}
        if a[:2]==("autopilot","get"):
            return {"autopilot":copy.deepcopy(self.autos[a[2]]),"triggers":copy.deepcopy(self.triggers[a[2]])}
        if a[:2]==("autopilot","trigger-add"):
            self.triggers[a[2]].append(dict(id="trigger",enabled=True,cron_expression=a[a.index("--cron")+1],timezone=a[a.index("--timezone")+1])); return {}
        if a[:2]==("autopilot","update"):
            self.autos[a[2]]["status"]=a[a.index("--status")+1]; return {}
        if a[:2]==("autopilot","delete"):
            self.autos.pop(a[2]); self.triggers.pop(a[2]); return {}
        raise AssertionError(a)

    def install(self,apply=True):
        return native.provision_native(self.team,self.home,self.user,member="alice",rows=self.rows,args=self.args,apply=apply)

    def test_preview_does_not_register_or_write_local_state(self):
        before=list(self.home.iterdir())
        planned=self.install(False)
        self.assertEqual(planned["dispatch_backend"],"multica-native")
        self.assertEqual(before,list(self.home.iterdir()))
        self.assertFalse(any(a[1] in {"create","update","trigger-add"} for a in self.calls))

    def test_new_dispatch_requires_naming_choice_via_wizard(self):
        self.args.postfix = None
        self.args.node_postfix = None
        self.args.set_id = "default"
        self.args.postfix_selector = lambda old, member, machine, nodes: wizard.select_postfix(
            self.args, old, member, machine, nodes)
        with self.assertRaises(wizard.ChoiceRequired):
            self.install(False)
        self.assertEqual(len(self.agents), 4)
        self.assertFalse(self.issues)
        self.assertFalse(self.autos)
        self.args.postfix = ""
        self.install(False)

    def test_full_native_installation_is_idempotent_and_runtime_instructions_are_native(self):
        team=self.install()
        self.assertEqual(team["dispatch"],"dispatch")
        self.assertEqual(len(self.agents),5)
        self.assertEqual(self.triggers["native-ap"][0]["cron_expression"],"* * * * *")
        state=json.loads((self.home/"native.json").read_text(encoding="utf-8"))
        self.assertEqual(state["embedded"]["dispatcher_agent"],"dispatch")
        self.assertEqual(state["embedded"]["control_issue"],"control")
        self.assertEqual(state["agents"][0]["thinking_level"],"high")
        instructions=self.agents[-1]["instructions"]
        self.assertIn("MTW_NATIVE_DISPATCHER 1",instructions)
        self.assertNotIn("__CONFIG__",instructions)
        blocks=re.findall(r"```(?:text|json)?\n(.*?)```",instructions,re.S)
        self.assertFalse(any(re.search(r"\b(?:python|node)\s+.*\.py",b) for b in blocks))
        self.assertNotIn(str(self.home),instructions)
        count=len(self.calls)
        self.install()
        self.assertFalse(any(a[1] in {"create","update","trigger-add"} for a in self.calls[count:]))
        self.assertEqual(self.issues["control"]["metadata"]["mtw_native_scope"],scope_digest(self.team))

    def test_existing_native_rule_is_not_taken_over_by_name(self):
        self.autos["other"]={"id":"other","title":"Native dispatch project"}
        with self.assertRaisesRegex(ValueError,"already owns"):
            self.install()
        self.assertEqual(len(self.agents),4)
        self.assertFalse(self.issues)

    def test_non_native_worker_and_wrong_runtime_are_blocked(self):
        self.agents[0]["instructions"]="old worker"
        with self.assertRaisesRegex(ValueError,"Upgrade/authorize"):
            self.install()
        self.agents=copy.deepcopy(self.workers)
        self.rows[0]["owner_id"]="other"
        with self.assertRaisesRegex(ValueError,"one local online runtime"):
            self.install()

    def test_native_control_identity_and_active_update_are_guarded(self):
        self.install()
        self.issues["control"]["metadata"]["mtw_dispatcher_id"]="other"
        with self.assertRaisesRegex(ValueError,"ownership metadata"):
            self.install()
        self.issues["control"]["metadata"]["mtw_dispatcher_id"]="dispatch"
        self.agents[-1]["status"]="running"
        with self.assertRaisesRegex(ValueError,"still active"):
            native.pause_native(self.home,dict(self.team,owner="owner"))
        self.assertEqual(self.autos["native-ap"]["status"],"paused")

    def test_cleanup_removes_native_autopilot_control_and_coordinator(self):
        team=self.install()
        (self.home/"team.json").write_text(json.dumps(team),encoding="utf-8")
        args=argparse.Namespace(state_dir=str(self.home),repo_dir=str(self.repo),profile=None,apply=True)
        with patch.object(cleanup,"cli",side_effect=self.remote),patch.object(cleanup,"check_scope"),patch.object(cleanup,"ensure_released",return_value=None):
            cleanup.cleanup(args)
        self.assertFalse(self.home.exists())
        self.assertFalse(self.autos)
        self.assertFalse(self.issues)
        self.assertEqual(self.agents[-1]["archived_at"],"now")
        self.assertEqual(sum(bool(a.get("archived_at")) for a in self.agents),1)

    def test_saved_quota_block_is_not_resumed_by_an_update(self):
        self.install()
        state=native.native_state(self.home)
        state["activation"]={"status":"quota_blocked"}
        save(self.home/"native.json",state)
        self.autos["native-ap"]["status"]="paused"
        team=self.install()
        self.assertEqual(team["runtime_status"],"quota_blocked")
        self.assertEqual(self.autos["native-ap"]["status"],"paused")
        self.assertEqual(native.native_state(self.home)["activation"]["status"],"quota_blocked")

    def test_dispatch_provider_switch_keeps_identity_and_quota_pause(self):
        self.install()
        before = native.native_state(self.home)
        before["activation"] = {"status": "quota_blocked"}
        save(self.home / "native.json", before)
        self.autos["native-ap"]["status"] = "paused"
        self.rows.append(dict(self.rows[0], id="agy", provider="antigravity"))
        self.args.engine_switches = {"codex": "antigravity"}
        self.args.dispatch_model = "gemini-test"
        self.args.dispatch_effort = "none"
        result = self.install()
        after = native.native_state(self.home)
        for key in ("agent_id", "agent_name", "local_name", "working_directory"):
            self.assertEqual(after["agents"][0][key], before["agents"][0][key])
        self.assertEqual(after["bindings"], {before["agents"][0]["agent_name"]: "agy"})
        self.assertEqual(result["runtime_status"], "quota_blocked")
        self.assertEqual(self.autos["native-ap"]["status"], "paused")
        self.assertEqual(self.agents[-1]["thinking_level"], "")
        # The API may return null after an empty CLI value clears a field.
        self.agents[-1]["thinking_level"] = None
        update_count = sum(a[:2] == ("agent", "update") for a in self.calls)
        self.install()
        self.assertEqual(sum(a[:2] == ("agent", "update") for a in self.calls), update_count)
        self.assertEqual(len(self.agents), 5)
        self.assertEqual(len(self.autos), 1)

    def test_explicit_resume_only_restarts_recorded_quota_paused_rules(self):
        self.install()
        self.autos["qa-ap"]=dict(id="qa-ap",title="QA intake project",project_id="project",assignee_id="qa",description="owned QA intake",status="paused")
        self.triggers["qa-ap"]=[]
        state=native.native_state(self.home)
        ledger=Ledger(self.home,state)
        ledger.record("autopilot","qa-ap","QA intake project",assignee_id="qa",description="owned QA intake",execution_mode="run_only")
        state["activation"]={"status":"quota_blocked","paused_qa_autopilot_ids":["qa-ap"]}
        save(self.home/"native.json",state)
        self.autos["native-ap"]["status"]="paused"
        self.args.resume_native=True
        self.install()
        self.assertEqual(self.autos["native-ap"]["status"],"active")
        self.assertEqual(self.autos["qa-ap"]["status"],"active")

    def test_lost_agent_create_response_preserves_pending_identity(self):
        base=self.remote
        def lost(*a,**kw):
            result=base(*a,**kw)
            if a[:2]==("agent","create"):
                raise RuntimeError("create response lost")
            return result
        with patch.object(native,"cli",side_effect=lost),patch.object(provision,"cli",side_effect=lost):
            with self.assertRaisesRegex(RuntimeError,"response lost"):
                self.install()
        self.assertTrue(native.native_state(self.home)["pending_registration"])
        with self.assertRaisesRegex(ValueError,"Node ID missing"):
            cleanup.inventory(self.home)

    def test_rule_identity_is_recovered_after_interrupted_trigger_creation(self):
        base=self.remote
        def interrupted(*a,**kw):
            if a[:2]==("autopilot","trigger-add"):
                raise RuntimeError("trigger setup interrupted")
            return base(*a,**kw)
        with patch.object(native,"cli",side_effect=interrupted):
            with self.assertRaisesRegex(RuntimeError,"interrupted"):
                self.install()
        self.assertEqual(len(self.autos),1)
        self.install()
        self.assertEqual(sum(a[:2]==("autopilot","create") for a in self.calls),1)
        self.assertEqual(native.native_state(self.home)["autopilot_id"],"native-ap")


class NativePolicy(unittest.TestCase):
    def test_three_strike_budget_and_stage_order(self):
        self.assertEqual(transition("dev","review")["stage"],"review:pending")
        self.assertEqual(transition("review","approved")["stage"],"verify:stage-1")
        for role,result in (("dev","fail"),("review","reject"),("verify","regression")):
            self.assertEqual(transition(role,result,2),{"action":"human","attempts":3})
        self.assertEqual(transition("verify","awaiting_merge",2)["action"],"wait")
        self.assertEqual(transition("verify","outdated",2)["attempts"],2)
        self.assertEqual(transition("verify","reverify",2)["stage"],"verify:stage-2")
        self.assertEqual(transition("dev","passed")["action"],"human")

    def test_safety_policy_and_no_external_worker_commands(self):
        self.assertEqual(POLICY["claim_grace_seconds"],120)
        self.assertEqual(POLICY["claim_absence_reads"],3)
        self.assertEqual(POLICY["infrastructure_retry_budget"],3)
        text=(setup.ROOT/"templates/skills/multica-dispatchbot-coordinator/SKILL.md").read_text(encoding="utf-8")
        for key in ("mtw_native_claim","mtw_native_handoff","mtw_consumed","completion_unknown","awaiting_merge","RESOURCE_EXHAUSTED"):
            self.assertIn(key,text)
        for path in (setup.ROOT/"templates/skills").glob("*/SKILL.md"):
            body=path.read_text(encoding="utf-8")
            self.assertNotRegex(body,r"python\s+.*(?:node|gate|dispatcher)\.py")
            self.assertNotIn("NODE ",body)

    def test_manual_pause_is_preserved_and_update_pause_can_resume(self):
        self.assertEqual(native.activation_decision({"autopilot_id":"a"},"paused"),("paused",False))
        self.assertEqual(native.activation_decision({"autopilot_id":"a","paused_for_update":True},"paused"),("awaiting_run",True))
