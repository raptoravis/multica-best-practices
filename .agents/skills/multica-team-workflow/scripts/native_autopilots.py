"""Install two native dispatch entry points; never execute a scheduling pass here."""

from pathlib import Path

from multica_api import load
from native_contract import scope_digest
from resources import SCOPE, save


def rule_specs(config):
    project, scope = config["project"], scope_digest(config)
    return {
        "dev": dict(title="派发Devbot自动化", legacy="Native dispatch " + project, aliases=["Dev dispatch " + project],
                    prompt="MTW_NATIVE_DISPATCH " + scope + " Execute one bounded native pass using your installed instructions.",
                    cron="*/5 * * * *", legacy_cron="* * * * *", state_key="autopilot_id"),
        "qa": dict(title="派发QAbot自动化", legacy="QA intake " + project, aliases=["QA dispatch " + project],
                   prompt="MTW_NATIVE_QA_DISPATCH " + scope + " Select an available QA bot, dispatch one play session, and follow its reports using your installed instructions.",
                   cron="*/30 * * * *", legacy_cron="0 */2 * * *", state_key="qa_autopilot_id"),
    }


def plan_rules(home, config, old, api):
    """Resolve exact IDs, rejecting unknown names and repurposed recorded resources."""
    path = Path(home) / "resources.json"
    if path.is_symlink() or path.resolve() != path:
        raise ValueError("Redirected resource ledger")
    ledger = load(path) if path.exists() else {}
    if ledger and any(ledger.get(k) != config[k] for k in SCOPE):
        raise ValueError("Resource ledger belongs to another installation")
    listed = api("autopilot", "list")["autopilots"]
    dispatcher = next((a.get("agent_id") for a in old.get("agents", [])), None)
    plans = {}
    for lane, spec in rule_specs(config).items():
        names = {spec["title"], spec["legacy"], *spec["aliases"]}
        records = [e for e in ledger.get("created", [])
                   if e["kind"] == "autopilot" and e["name"] in names]
        ids = {e["id"] for e in records}
        if old.get(spec["state_key"]):
            ids.add(old[spec["state_key"]])
        if len(ids) > 1:
            raise ValueError("Multiple recorded native rules; review exact IDs")
        pinned = next(iter(ids), None)
        if any(a.get("project_id") == config["project"] and a.get("title") in names and a["id"] != pinned for a in listed):
            raise ValueError("A native dispatcher already owns this project; reuse its recorded identity")
        record = next((e for e in records if e["id"] == pinned), None)
        data = api("autopilot", "get", pinned) if pinned else None
        if data:
            ap = data["autopilot"]
            if (ap.get("id") != pinned or ap.get("project_id") != config["project"]
                    or ap.get("execution_mode") != "run_only" or ap.get("status") not in {"active", "paused"}):
                raise ValueError("Native Autopilot identity changed")
            desired = (ap.get("title") == spec["title"] and ap.get("description") == spec["prompt"]
                       and dispatcher and ap.get("assignee_id") == dispatcher)
            recorded = (record and ap.get("title") == record["name"]
                        and all(ap.get(k) == v for k, v in record["details"].items()))
            # Exact referenced IDs can retain known older display names; they
            # must still match this lane's scope prompt and Dispatcher identity.
            pinned_identity = (old.get(spec["state_key"]) == pinned and ap.get("title") in names
                               and ap.get("description") == spec["prompt"]
                               and dispatcher and ap.get("assignee_id") == dispatcher)
            if not (desired or recorded or pinned_identity):
                raise ValueError("Native Autopilot identity changed; do not adopt a repurposed rule")
        plans[lane] = dict(spec=spec, id=pinned, record=record, data=data)
    return plans


def revise_record(ledger, prior, name, details):
    """Checkpoint an owned rule only after its exact new identity was read back."""
    if prior is None:
        return  # Referenced resources are not retroactively claimed as created.
    data = load(ledger.path)
    if any(data.get(k) != v for k, v in ledger.scope.items()):
        raise ValueError("Resource ledger identity changed")
    current = next((e for e in data["created"] if e["kind"] == "autopilot" and e["id"] == prior["id"]), None)
    if current != prior:
        raise ValueError("Recorded Autopilot identity changed")
    current.update(name=name, details=details)
    save(ledger.path, data)


def install_rules(home, state, old, plans, dispatcher, ledger, api, *, quota_blocked=False, resume=False):
    """Migrate in place, preserve each pause, and enable only after both rules validate."""
    if resume:
        allowed = {p["id"] for p in plans.values() if p["id"]}
        if set(old.get("activation", {}).get("paused_qa_autopilot_ids", [])) - allowed:
            raise ValueError("Quota-paused QA rule identity changed; do not resume it")
    activation = old.get("activation", {})
    resume_ids = set(activation.get("paused_qa_autopilot_ids", [])) if activation.get("status") == "quota_blocked" else set()
    if activation.get("status") == "quota_blocked":
        resume_ids.add(activation.get("paused_dispatch_autopilot_id") or old.get("autopilot_id"))
    prepared = []
    for lane, plan in plans.items():
        spec, data = plan["spec"], plan["data"]
        if data:
            fresh = api("autopilot", "get", plan["id"])
            if any(fresh["autopilot"].get(k) != data["autopilot"].get(k)
                   for k in ("id", "project_id", "title", "description", "assignee_id", "execution_mode")):
                raise ValueError("Native Autopilot identity changed after preview")
            data = fresh
        initial = data["autopilot"]["status"] if data else None
        desired = dict(assignee_id=dispatcher, description=spec["prompt"], execution_mode="run_only")
        if data is None:
            ledger.begin("autopilot", spec["title"], **desired)
            result = api("autopilot", "create", "--title", spec["title"], "--description", spec["prompt"],
                         "--project", state["project"], "--mode", "run_only", "--agent", dispatcher)
            ap_id = result.get("autopilot", result)["id"]
            ledger.record("autopilot", ap_id, spec["title"], **desired)
            data = api("autopilot", "get", ap_id)
        else:
            ap_id = plan["id"]
        ap = data["autopilot"]
        changed = ap.get("title") != spec["title"] or any(ap.get(k) != v for k, v in desired.items())
        triggers = data["triggers"]
        # Persist the ID and pause intent before a request can succeed remotely
        # while its response is lost. Retry must retain the original active state.
        state[spec["state_key"]] = ap_id
        if initial in (None, "active") and not quota_blocked:
            state["paused_for_update_ids"] = sorted(set(state.get("paused_for_update_ids", [])) | {ap_id})
        save(Path(home) / "native.json", state)
        if initial is None or changed:
            if ap["status"] == "active":
                api("autopilot", "update", ap_id, "--status", "paused")
            if changed:
                api("autopilot", "update", ap_id, "--title", spec["title"], "--description", spec["prompt"],
                    "--agent", dispatcher, "--mode", "run_only")
            data = api("autopilot", "get", ap_id)
            ap, triggers = data["autopilot"], data["triggers"]
        if (ap.get("id") != ap_id or ap.get("project_id") != state["project"]
                or ap.get("title") != spec["title"] or any(ap.get(k) != v for k, v in desired.items())):
            raise ValueError("Native Autopilot update was not confirmed")
        if plan["record"] and (plan["record"]["name"] != spec["title"] or plan["record"]["details"] != desired):
            revise_record(ledger, plan["record"], spec["title"], desired)
        save(Path(home) / "native.json", state)
        if not triggers:
            api("autopilot", "trigger-add", ap_id, "--kind", "schedule", "--cron", spec["cron"], "--timezone", "Asia/Shanghai")
            triggers = api("autopilot", "get", ap_id)["triggers"]
        elif (len(triggers) == 1 and triggers[0]["enabled"]
              and triggers[0]["timezone"] == "Asia/Shanghai"
              and triggers[0]["cron_expression"] == spec.get("legacy_cron")):
            api("autopilot", "trigger-update", ap_id, triggers[0]["id"], "--cron", spec["cron"])
            triggers = api("autopilot", "get", ap_id)["triggers"]
        if (len(triggers) != 1 or not triggers[0]["enabled"]
                or triggers[0]["cron_expression"] != spec["cron"] or triggers[0]["timezone"] != "Asia/Shanghai"):
            raise ValueError("Native dispatch trigger changed; preserve it for review")
        update_pauses = set(old.get("paused_for_update_ids", []))
        if old.get("paused_for_update"):
            update_pauses.add(old.get("autopilot_id"))
        enable = not quota_blocked and not old.get("operator_hold") and ((resume and ap_id in resume_ids)
                                       or initial in (None, "active") or ap_id in update_pauses)
        prepared.append((ap_id, enable, dict(desired, title=spec["title"], project_id=state["project"])))
    def matches(ap_id, current, expected):
        return current.get("id") == ap_id and all(current.get(k) == v for k, v in expected.items())
    try:
        # Validate the whole pair before activating either entry, then check
        # again immediately before each status write.
        for ap_id, _, expected in prepared:
            current = api("autopilot", "get", ap_id)["autopilot"]
            if not matches(ap_id, current, expected):
                raise ValueError("Native Autopilot identity changed before activation")
        for ap_id, enable, expected in prepared:
            current = api("autopilot", "get", ap_id)["autopilot"]
            if not matches(ap_id, current, expected):
                raise ValueError("Native Autopilot identity changed before activation")
            status = "active" if enable else "paused"
            if current["status"] != status:
                api("autopilot", "update", ap_id, "--status", status)
    except Exception as error:
        pending = []
        for ap_id, _, expected in prepared:
            try:
                current = api("autopilot", "get", ap_id)["autopilot"]
                if current["status"] == "active":
                    if not matches(ap_id, current, expected):
                        pending.append(ap_id)  # Never modify a repurposed rule.
                        continue
                    api("autopilot", "update", ap_id, "--status", "paused")
                    if api("autopilot", "get", ap_id)["autopilot"]["status"] != "paused":
                        pending.append(ap_id)
            except Exception:
                pending.append(ap_id)
        state["activation_rollback_pending"] = pending
        save(Path(home) / "native.json", state)
        if pending:
            raise RuntimeError("Native activation failed; could not confirm pause for: " + ", ".join(pending)) from error
        raise
    state.pop("activation_rollback_pending", None)
    state.pop("paused_for_update_ids", None)
    state.pop("paused_for_update", None)
    return "quota_blocked" if quota_blocked else "awaiting_run" if any(on for _, on, _ in prepared) else "paused"
