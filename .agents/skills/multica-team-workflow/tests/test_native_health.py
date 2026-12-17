import copy
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import native_health as health
from native import native_state
import test_native


class NativeHealth(unittest.TestCase):
    def summary(self, statuses=("active", "active"), histories=None, metadata=None):
        plans={lane:{"data":{"autopilot":{"status":status}}} for lane,status in zip(("qa","dev"),statuses)}
        return health.health_summary({},plans,histories or {"qa":[],"dev":[]},metadata or {},datetime(2026,12,16,tzinfo=timezone.utc))

    def test_current_pause_and_failure_override_stale_active_flag(self):
        failed=dict(id="1",created_at="2026-12-15T23:00:00Z",status="failed",failure_reason="You have hit your usage limit")
        result=self.summary(("paused","paused"),{"qa":[],"dev":[failed]},dict(mtw_native_activation="active"))
        self.assertEqual(result["status"],"paused")
        self.assertIn("provider_quota:dev",result["blockers"])
        self.assertNotIn("missing_or_stale_heartbeat:dev",result["blockers"])

    def test_pending_does_not_hide_quota_but_later_success_clears_it(self):
        failed=dict(id="1",created_at="2026-12-15T20:00:00Z",status="failed",failure_reason="usage limit")
        running=dict(id="2",created_at="2026-12-15T21:00:00Z",status="running")
        rows={"qa":[],"dev":[running,failed]}
        self.assertIn("provider_quota:dev",self.summary(histories=rows)["blockers"])
        for status in ('skipped','cancelled','canceled'):
            rows['dev'].append(dict(id='skip-'+status,created_at='2026-12-15T21:30:00Z',status=status))
            self.assertIn('provider_quota:dev',self.summary(histories=rows)['blockers'])
        rows["dev"].append(dict(id="3",created_at="2026-12-15T22:00:00Z",status="completed"))
        self.assertNotIn("provider_quota:dev",self.summary(histories=rows)["blockers"])

    def test_backlog_and_invalid_or_stale_heartbeat_are_reported(self):
        rows={"qa":[],"dev":[dict(id=str(i),created_at="2026-12-15T23:00:00Z",status="running") for i in range(3)]}
        result=self.summary(histories=rows,metadata=dict(mtw_native_heartbeat="invalid"))
        self.assertEqual(result["status"],"degraded")
        self.assertIn("dispatch_backlog",result["blockers"])
        self.assertIn("missing_or_stale_heartbeat:dev",result["blockers"])

    def test_scan_has_a_separate_heartbeat_and_does_not_inflate_dispatch_backlog(self):
        now = datetime(2026, 12, 16, tzinfo=timezone.utc)
        plans = {lane:dict(data=dict(autopilot=dict(status="active"))) for lane in ("dev", "qa", "scan")}
        runs = {lane:[dict(id=lane, created_at=now.isoformat(), status="running"),
                      dict(id=lane+"-prior", created_at="2026-12-15T23:55:00Z", status="completed")]
                for lane in plans}
        meta = dict(mtw_native_heartbeat=now.isoformat(), mtw_native_qa_heartbeat=now.isoformat())
        result = health.health_summary({}, plans, runs, meta, now)
        self.assertEqual(result["blockers"], ["missing_or_stale_heartbeat:scan"])
        denied = {"scan_git_authorization": {"publish": "deny"}}
        self.assertEqual(health.health_summary(denied, plans, runs, meta, now)["blockers"], [])
        meta["mtw_native_scan_heartbeat"] = now.isoformat()
        self.assertEqual(health.health_summary({}, plans, runs, meta, now)["status"], "active")

    def test_ci_has_its_own_heartbeat_and_shares_dispatch_capacity(self):
        now = datetime(2026, 12, 16, tzinfo=timezone.utc)
        plans = {k:dict(data=dict(autopilot=dict(status="active"))) for k in ("dev","qa","ci")}
        runs = {k:[dict(id=k, created_at=now.isoformat(), status="running"),
                   dict(id=k+"-done", created_at="2026-12-15T23:58:00Z", status="completed")] for k in plans}
        meta = dict(mtw_native_heartbeat=now.isoformat(), mtw_native_qa_heartbeat=now.isoformat())
        self.assertEqual(health.health_summary({}, plans, runs, meta, now)["blockers"],
                         ["missing_or_stale_heartbeat:ci", "dispatch_backlog"])
        meta["mtw_native_ci_heartbeat"] = now.isoformat()
        runs["ci"].pop(0)
        self.assertEqual(health.health_summary({}, plans, runs, meta, now)["status"], "active")

    def test_new_rules_cannot_reuse_heartbeats_from_previous_admin(self):
        now = datetime(2026, 12, 16, tzinfo=timezone.utc)
        plans = {lane:dict(data=dict(autopilot=dict(id="new-"+lane, status="active")))
                 for lane in ("dev", "qa", "scan")}
        runs = {lane:[] for lane in plans}
        meta = dict.fromkeys(("mtw_native_heartbeat", "mtw_native_qa_heartbeat", "mtw_native_scan_heartbeat"),
                             "2026-12-15T23:58:00Z")
        self.assertEqual(health.health_summary({}, plans, runs, meta, now)["status"], "degraded")
        for lane in plans:
            runs[lane].append(dict(id=lane, created_at="2026-12-15T23:59:00Z", status="completed"))
        summary = health.health_summary({}, plans, runs, meta, now)
        self.assertEqual(set(summary["blockers"]), {"missing_or_stale_heartbeat:"+lane for lane in plans})
        meta.update(mtw_native_heartbeat=now.isoformat(), mtw_native_qa_heartbeat=now.isoformat())
        denied = {"scan_git_authorization": {"publish": "deny"}}
        self.assertEqual(health.health_summary(denied, plans, runs, meta, now)["status"], "active")
        runs["scan"].clear()
        self.assertEqual(health.health_summary(denied, plans, runs, meta, now)["status"], "degraded")
        meta["mtw_native_scan_heartbeat"] = now.isoformat()
        runs["scan"].append(dict(id="new", created_at=now.isoformat(), status="completed"))
        self.assertEqual(health.health_summary({}, plans, runs, meta, now)["status"], "active")

    def fixture(self):
        case=test_native.NativeInstallation()
        case.setUp()
        self.addCleanup(case.doCleanups)
        case.install()
        return case

    def test_hold_only_pauses_and_persists_with_no_fake_heartbeat(self):
        case=self.fixture()
        before=copy.deepcopy(case.issues['control']['metadata'])
        agents=copy.deepcopy(case.agents)
        def api(*a):
            if a[:2]==('autopilot','runs'): return {'runs':[],'total':0}
            return case.remote(*a)
        with patch.object(health,'check_scope'),patch.object(health,'cli',side_effect=api):
            preview=health.inspect(case.home,hold=True)
            self.assertTrue(preview['pause_requested'])
            self.assertNotIn('operator_hold',native_state(case.home))
            result=health.inspect(case.home,hold=True,apply=True)
        self.assertEqual(result['status'],'paused')
        self.assertEqual(native_state(case.home)['operator_hold'],'optimization')
        self.assertEqual(case.issues['control']['metadata']['mtw_native_operator_hold'],'optimization')
        self.assertEqual({x['status'] for x in case.autos.values()},{'paused'})
        self.assertEqual(case.agents,agents)
        self.assertEqual(case.issues['control']['metadata'],dict(before,mtw_native_operator_hold='optimization',mtw_native_activation='paused'))

    def test_original_three_rules_still_support_health_before_ci_upgrade(self):
        case = self.fixture()
        state = native_state(case.home)
        state.pop("ci_autopilot_id")
        case.autos.pop("ci-ap")
        case.triggers.pop("ci-ap")
        from resources import save
        from multica_api import load
        save(case.home / "native.json",state)
        data = load(case.home / "resources.json")
        data["created"] = [r for r in data["created"] if r["id"] != "ci-ap"]
        save(case.home / "resources.json",data)
        def api(*a):
            if a[:2] == ("autopilot","runs"):
                return dict(runs=[],total=0)
            return case.remote(*a)
        with patch.object(health, "check_scope"),patch.object(health, "cli", side_effect=api):
            self.assertEqual(set(health.inspect(case.home)["lanes"]), {"dev","qa","scan"})

    def test_protect_without_quota_or_backlog_does_not_pause_or_change_cache(self):
        case=self.fixture()
        before=(case.home/'native.json').read_bytes()
        def api(*a):
            if a[:2]==('autopilot','runs'): return {'runs':[],'total':0}
            return case.remote(*a)
        with patch.object(health,'check_scope'),patch.object(health,'cli',side_effect=api):
            result=health.inspect(case.home,protect=True,apply=True)
        self.assertFalse(result['pause_requested'])
        self.assertEqual((case.home/'native.json').read_bytes(),before)
        self.assertEqual({x['status'] for x in case.autos.values()},{'active'})

    def test_quota_protection_pauses_both_without_resuming_existing_manual_pause(self):
        case=self.fixture()
        case.autos['qa-ap']['status']='paused'
        def api(*a):
            if a[:2]==('autopilot','runs'):
                return {'runs':[dict(id='run-'+a[2],autopilot_id=a[2],created_at='2026-12-16T00:00:00Z',status='failed',failure_reason='usage limit')],'total':1}
            return case.remote(*a)
        with patch.object(health,'check_scope'),patch.object(health,'cli',side_effect=api):
            result=health.inspect(case.home,protect=True,apply=True)
        self.assertEqual(result['status'],'paused')
        self.assertEqual(native_state(case.home)['pause_protection']['paused_here'],['native-ap', 'scan-ap', 'ci-ap'])
        self.assertEqual(native_state(case.home)['activation']['paused_scan_autopilot_id'], 'scan-ap')
        self.assertEqual(native_state(case.home)['activation']['paused_ci_autopilot_id'], 'ci-ap')
        self.assertEqual({x['status'] for x in case.autos.values()},{'paused'})

    def test_hold_is_remote_before_first_pause_even_when_response_is_lost(self):
        case=self.fixture()
        def api(*a):
            if a[:2]==('autopilot','runs'): return {'runs':[],'total':0}
            result=case.remote(*a)
            if a[:2]==('autopilot','update') and '--status' in a:
                self.assertEqual(case.issues['control']['metadata']['mtw_native_operator_hold'],'optimization')
                raise RuntimeError('pause response lost')
            return result
        with patch.object(health,'check_scope'),patch.object(health,'cli',side_effect=api):
            with self.assertRaisesRegex(RuntimeError,'response lost'):
                health.inspect(case.home,hold=True,apply=True)
        self.assertEqual(native_state(case.home)['operator_hold'],'optimization')
        self.assertNotIn('mtw_native_heartbeat',case.issues['control']['metadata'])

    def test_protection_overrides_interrupted_update_resume_intent(self):
        case=self.fixture()
        state=native_state(case.home)
        state['paused_for_update_ids']=['native-ap','qa-ap']
        from resources import save
        save(case.home/'native.json',state)
        def api(*a):
            if a[:2]==('autopilot','runs'):
                return {'runs':[dict(id='run-'+a[2],autopilot_id=a[2],created_at='2026-12-16T00:00:00Z',status='failed',failure_reason='usage limit')],'total':1}
            return case.remote(*a)
        with patch.object(health,'check_scope'),patch.object(health,'cli',side_effect=api):
            health.inspect(case.home,protect=True,apply=True)
        self.assertEqual(native_state(case.home)['activation']['status'],'quota_blocked')
        self.assertEqual(native_state(case.home)['operator_hold'],'protection')
        self.assertNotIn('paused_for_update_ids',native_state(case.home))
        case.install()
        self.assertEqual({x['status'] for x in case.autos.values()},{'paused'})

    def test_incomplete_history_or_changed_identity_prevents_protection_write(self):
        case=self.fixture()
        def api(*a):
            if a[:2]==('autopilot','runs'): return {'runs':[],'total':1}
            return case.remote(*a)
        with patch.object(health,'check_scope'),patch.object(health,'cli',side_effect=api):
            with self.assertRaisesRegex(ValueError,'Incomplete'):
                health.inspect(case.home,hold=True,apply=True)
        self.assertEqual({x['status'] for x in case.autos.values()},{'active'})
        next(a for a in case.agents if a["id"] == "dispatch")['owner_id']='other'
        with patch.object(health,'check_scope'),patch.object(health,'cli',side_effect=api):
            with self.assertRaisesRegex(ValueError,'identity changed'):
                health.inspect(case.home,hold=True,apply=True)
