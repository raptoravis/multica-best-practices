#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bootstrap a complete Multica squad from this repo's templates.

Pipeline — each step feeds the next:

  1. skills    templates/zh_CN/skills/**/SKILL.md  -> POST /api/skills | PUT /api/skills/{id}
  2. agents    templates/zh_CN/agents/<stem>.md    -> POST /api/agents | PUT /api/agents/{id}
  3. squad     templates/zh_CN/squad/**/squad.md   -> POST /api/squads (+ PUT instructions)

Template paths are resolved by repo_paths.py (default zh_CN; override with
MULTICA_TEMPLATES_DIR or MULTICA_TEMPLATE_LANG).
  4. members   POST /api/squads/{id}/members   (member_type=agent, role=<role>)
  5. bindings  POST /api/agents/{id}/skills/add  (ensure, additive)
              PUT  /api/agents/{id}/skills       (replace, exact set)

Idempotent by design: re-running updates what already exists and only creates
what is missing. The join key is always the *name* (agent name, skill name,
squad name), so no UUID or internal host ever needs to be committed.

Auth (env):
  MULTICA_API_TOKEN                  Bearer token (recommended)
  MULTICA_COOKIE + MULTICA_CSRF      Browser session fallback
Base URL:
  --url | MULTICA_API_URL | config.local.json  (see multica_client.resolve_base_url)

Examples:
  python bootstrap_squad.py --workspace <workspace-slug>                 # uses squad-bootstrap.json, else the shipped example
  python bootstrap_squad.py --workspace <workspace-slug> --dry-run
  python bootstrap_squad.py --workspace <workspace-slug> --config squad-bootstrap.json
  python bootstrap_squad.py --workspace <workspace-slug> --config squad-bootstrap.json --bind-mode replace
  python bootstrap_squad.py --workspace <workspace-slug> --config squad-bootstrap.json --write-mapping agent-mapping.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from multica_client import MulticaClient, MulticaError, load_local_config, utf8_stdio
from repo_paths import agents_dir, resolve_template_file
from sync_agents import extract_instructions
from sync_skills import build_payload, collect_skill_dirs, index_skills_by_name
from starter_names import STARTER_STEMS, apply_name_prefix, normalize_name_prefix, squad_name, user_host_prefix
from agent_args import (
    arguments,
    default_args_for_provider,
    MODEL_FIELDS,
    model_settings,
    managed_args_for_transition,
    read_agent,
    runtime_index,
    runtime_provider,
    same_workspace,
    switch_runtime_and_args,
    target_model,
    verify_or_fill,
)
import local_state
import setup_versions

REPO_ROOT = Path(__file__).resolve().parents[2]
AGENTS_DIR = agents_dir()
SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_CONFIG = REPO_ROOT / '.cache/squad-bootstrap.json'
EXAMPLE_CONFIG = SCRIPT_DIR / "squad-bootstrap.example.json"

# A list endpoint may answer with a bare array or an envelope; accept both.
LIST_KEYS = ("squads", "agents", "skills", "runtimes", "members", "items", "data", "results")

def as_list(data) -> list:
    """Normalise a list endpoint response into a list of dicts."""
    if data is None:
        return []
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    if isinstance(data, dict):
        for key in LIST_KEYS:
            value = data.get(key)
            if isinstance(value, list):
                return [x for x in value if isinstance(x, dict)]
    return []


def roles_match(existing: str, desired: str) -> bool:
    """Treat role labels case-insensitively (server may use leader vs Leader)."""
    if existing == desired:
        return True
    return existing.lower() == desired.lower()


def load_config(path: Path) -> dict:
    if not path.is_file():
        raise MulticaError(
            f"Config not found: {path}\n"
            f"Copy {EXAMPLE_CONFIG.name} -> {path.name} and adjust names/skills, or pass --config."
        )
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise MulticaError(f"Config must be a JSON object: {path}")
    if not isinstance(data.get("agents"), list) or not data["agents"]:
        raise MulticaError(f"Config needs a non-empty 'agents' list: {path}")
    for spec in data["agents"]:
        if not isinstance(spec, dict) or not spec.get("stem"):
            raise MulticaError(f"Each agent needs a 'stem' (template file name): {path}")
    return data


def resolve_config_path(requested: str | None) -> Path:
    """Pick the config: explicit > squad-bootstrap.json > the shipped example.

    Falling back to the example keeps the happy path to a single command —
    you only create squad-bootstrap.json when you want to customise it.
    """
    if requested:
        path = Path(requested)
        if not path.is_file():
            raise MulticaError(f"Config not found: {path}")
        return path
    path = local_state.read_path(DEFAULT_CONFIG, SCRIPT_DIR / 'squad-bootstrap.json', REPO_ROOT)
    if path.is_file():
        return path
    if EXAMPLE_CONFIG.is_file():
        print(f"[INFO] {DEFAULT_CONFIG.name} not found; using {EXAMPLE_CONFIG.name}")
        return EXAMPLE_CONFIG
    raise MulticaError(f"Neither {DEFAULT_CONFIG.name} nor {EXAMPLE_CONFIG.name} found")


def select_starter(config: dict, starter: str) -> dict:
    """Select matching workflow and members without changing the source config."""
    stems = STARTER_STEMS[starter]
    agents = {spec["stem"]: spec for spec in config["agents"]}
    missing = set(stems) - agents.keys()
    if missing:
        raise MulticaError(f"Starter {starter}: missing agent stems in config: {', '.join(sorted(missing))}")
    missing_templates = [stem for stem in stems if not (AGENTS_DIR / f"{stem}.md").is_file()]
    if missing_templates:
        raise MulticaError(f"Starter {starter}: missing agent templates: {', '.join(missing_templates)}")
    instructions_file = f"squad/{starter}/squad.md"
    if not resolve_template_file(instructions_file).is_file():
        raise MulticaError(f"Starter instructions not found: {instructions_file}")
    squad = dict(config.get("squad") or {})
    squad.update(
        name=squad_name(squad.get("name"), starter),
        description=f"Starter: {starter}",
        instructions_file=instructions_file,
        leader="leader",
    )
    return {**config, "squad": squad, "agents": [agents[stem] for stem in stems]}


def read_instructions(path: Path) -> str:
    """Prefer the ```text block (Agent Instructions); fall back to raw content."""
    text = path.read_text(encoding="utf-8")
    try:
        return extract_instructions(text)
    except ValueError:
        return text.strip()


def resolve_workspace(cli_value: str) -> str:
    ws = (cli_value or os.environ.get("MULTICA_WORKSPACE") or "").strip()
    if not ws:
        ws = str(load_local_config().get("workspace") or "").strip()
    if not ws:
        raise MulticaError("Missing workspace: pass --workspace or set MULTICA_WORKSPACE")
    return ws


def resolve_runtime(client: MulticaClient, workspace: str, cli_runtime: str) -> str:
    """Agent creation requires runtime_id; pick one when not given explicitly."""
    if cli_runtime:
        return cli_runtime
    runtimes = as_list(client.list_runtimes(workspace))
    if not runtimes:
        raise MulticaError(
            "No agent runtime visible in this workspace. "
            "Pass --runtime <runtime-id> (see: GET /api/runtimes)."
        )
    usable = [r for r in runtimes if r.get("id")]
    if not usable:
        raise MulticaError("Runtimes returned without ids; pass --runtime <runtime-id>")
    for r in usable:
        status = str(r.get("status") or "").lower()
        if status in ("", "online", "connected", "ready"):
            return r["id"]
    return usable[0]["id"]


def load_template_skills() -> dict[str, dict]:
    """skill name -> payload, built from every templates/skills/**/SKILL.md."""
    payloads: dict[str, dict] = {}
    for skill_dir in collect_skill_dirs():
        try:
            payload = build_payload(skill_dir)
        except OSError as e:
            print(f"  [WARN] skip {skill_dir.name}: {e}")
            continue
        payloads[payload["name"]] = payload
    return payloads


def skill_files(files):
    """Compare attachment bodies, ignoring server IDs/order without losing duplicate paths."""
    if not isinstance(files, list):
        raise MulticaError('Skill attachment content is unavailable; later writes stopped.')
    result = {}
    for item in files:
        if (not isinstance(item, dict) or not isinstance(item.get('path'), str)
                or not isinstance(item.get('content'), str) or item['path'] in result):
            raise MulticaError('Skill attachment content is incomplete or ambiguous; later writes stopped.')
        result[item['path']] = item['content']
    return result


def ensure_skills(
    client: MulticaClient,
    workspace: str,
    names: list[str],
    templates: dict[str, dict],
    dry_run: bool,
    *,
    ledger: setup_versions.VersionLedger | None = None,
    api_url: str | None = None,
) -> dict[str, str]:
    """Create/update the requested skills. Returns name -> skill id."""
    remote = index_skills_by_name(as_list(client.list_skills(workspace)))
    resolved: dict[str, str] = {}
    missing = set(names) - templates.keys() - remote.keys()
    if missing:
        raise MulticaError('BLOCKED: required skill templates/remote skills are missing: ' + ', '.join(sorted(missing)))

    desired_versions = {
        name: setup_versions.skill_version(templates[name])
        for name in set(names)
        if name in templates
    }

    def read_existing(name):
        skill_id = remote[name]['id']
        current = client.get_skill(workspace, skill_id)
        if (not isinstance(current, dict) or current.get('id') != skill_id
                or not same_workspace(current, workspace) or current.get('name') != name
                or current.get('archived_at') or not isinstance(current.get('content'), str)):
            raise MulticaError('Skill identity or content read-back failed; later writes stopped.')
        skill_files(current.get('files'))
        return current

    # Fast-path: skip GET /api/skills/{id} when the list record's managed version
    # and description already match and updated_at has not drifted since last sync.
    existing_names = sorted(name for name in set(names) if name in remote and name in templates)
    fast_reused: set[str] = set()
    if not dry_run:
        for name in existing_names:
            remote_item = remote[name]
            cached_entry = ledger.get_skill(api_url, workspace, name) if ledger and api_url else None
            if (remote_item.get('id') and same_workspace(remote_item, workspace)
                    and setup_versions.skill_fast_match(remote_item, templates[name], desired_versions[name], cached_entry)):
                fast_reused.add(name)

    # Only independent GETs overlap. Finish/validate the entire batch before writes;
    # snapshots live for this call only, never as a persistent freshness claim.
    to_inspect = [name for name in existing_names if name not in fast_reused]
    snapshots = {}
    if not dry_run and to_inspect:
        with ThreadPoolExecutor(max_workers=4) as pool:
            snapshots = dict(zip(to_inspect, pool.map(read_existing, to_inspect)))
    written_skills: dict[str, str] = {}
    for name in sorted(set(names)):
        payload = templates.get(name)
        if payload is None:
            if not remote[name].get('id') or remote[name].get('archived_at'):
                raise MulticaError(f'BLOCKED: required remote skill {name} is unavailable.')
            resolved[name] = remote[name]['id']
            print(f"[REUSE] skill {name}: remote package (no local template)")
            continue
        file_count = len(payload["files"])
        desired_ver = desired_versions[name]
        if dry_run:
            action = "update" if name in remote else "create"
            if name in remote and same_workspace(remote[name], workspace):
                cached_entry = ledger.get_skill(api_url, workspace, name) if ledger and api_url else None
                if setup_versions.skill_fast_match(remote[name], payload, desired_ver, cached_entry):
                    action = f"unchanged ({desired_ver})"
            print(f"[DRY-RUN] skill {name}: {action} ({file_count} files)")
            resolved[name] = "dry-run"
            continue
        try:
            if name in fast_reused:
                skill_id = remote[name]["id"]
                resolved[name] = skill_id
                if ledger and api_url:
                    ledger.set_skill(api_url, workspace, name, skill_id, desired_ver, remote[name].get('updated_at'))
                print(f'[REUSE] skill {name}: version {desired_ver} unchanged (early exit)')
                continue
            if name in remote:
                skill_id = remote[name]["id"]
                current = snapshots[name]
                current_files = skill_files(current.get('files'))
                content_same = (
                    current.get('description') == payload['description']
                    and current['content'] == payload['content']
                    and current_files == skill_files(payload['files'])
                )
                has_config_dict = isinstance(current.get('config'), dict)
                version_stamped = setup_versions.extract_skill_version(current) == desired_ver
                if content_same and (version_stamped or not has_config_dict):
                    resolved[name] = skill_id
                    if ledger and api_url and version_stamped:
                        ledger.set_skill(api_url, workspace, name, skill_id, desired_ver, current.get('updated_at'))
                    print(f'[REUSE] skill {name}: content and attachments unchanged ({desired_ver})')
                    continue
                fresh = read_existing(name)
                if any(fresh.get(key) != current.get(key) for key in ('description', 'content', 'config')) or (
                        skill_files(fresh.get('files')) != current_files):
                    raise MulticaError('Concurrent skill content change; preserved current package and stopped.')
                update_body = {
                    "description": payload["description"],
                    "content": payload["content"],
                    "files": payload["files"],
                }
                if has_config_dict:
                    update_body["config"] = setup_versions.skill_config_with_version(current.get('config'), desired_ver)
                updated = client.update_skill(workspace, skill_id, update_body)
                updated_dict = updated[0] if isinstance(updated, tuple) and updated else updated
                updated_at = updated_dict.get('updated_at') if isinstance(updated_dict, dict) else None
                if ledger and api_url and has_config_dict:
                    ledger.set_skill(api_url, workspace, name, skill_id, desired_ver, updated_at)
                    written_skills[name] = desired_ver
                print(f"[UPDATE] skill {name} ({skill_id}, {file_count} files, {desired_ver})")
            else:
                create_body = dict(payload)
                create_body["config"] = setup_versions.skill_config_with_version(payload.get("config"), desired_ver)
                created = client.create_skill(workspace, create_body) or {}
                created_dict = created if isinstance(created, dict) else created[0]
                skill_id = created_dict.get("id") or ""
                if ledger and api_url and skill_id:
                    ledger.set_skill(api_url, workspace, name, skill_id, desired_ver, created_dict.get('updated_at'))
                    written_skills[name] = desired_ver
                print(f"[CREATE] skill {name} ({skill_id or '?'} , {file_count} files, {desired_ver})")
            if skill_id:
                resolved[name] = skill_id
            else:
                raise MulticaError(f'BLOCKED: skill {name} creation returned no id.')
        except MulticaError as e:
            raise MulticaError(f"skill {name}: {e}") from e
    if written_skills and ledger and api_url and not dry_run:
        try:
            refreshed = index_skills_by_name(as_list(client.list_skills(workspace)))
            for sname, sver in written_skills.items():
                item = refreshed.get(sname)
                if isinstance(item, dict) and item.get('id') and item.get('updated_at'):
                    ledger.set_skill(api_url, workspace, sname, item['id'], sver, item['updated_at'])
        except MulticaError:
            pass
    return resolved


def ensure_agents(
    client: MulticaClient,
    workspace: str,
    config: dict,
    skill_ids: dict[str, str],
    runtime_id: str,
    dry_run: bool,
    only: set[str] | None,
    explicit_runtime: bool = False,
    *,
    out_records: dict[str, dict] | None = None,
) -> dict[str, str]:
    """Create/update agents. Returns stem -> agent id."""
    defaults = config.get("defaults") or {}
    specs = [a for a in config["agents"] if not only or a["stem"] in only]
    records = as_list(client.list_agents(workspace))
    target_names = [spec.get('name') or spec['stem'] for spec in specs]
    if len(set(target_names)) != len(target_names) or any(
            sum(item.get('name') == name for item in records) > 1 for name in target_names):
        raise MulticaError('BLOCKED: ambiguous target Agent names; no Agent arguments changed.')
    existing = {a.get("name", ""): a for a in records}
    resolved: dict[str, str] = {}
    for spec in specs:
        missing = set(spec.get('skills', [])) - skill_ids.keys()
        if missing:
            raise MulticaError('BLOCKED: unresolved required skills: ' + ', '.join(sorted(missing)))
    runtimes = runtime_index(client, workspace)
    snapshots: dict[str, dict] = {}
    instructions_by_name: dict[str, str] = {}
    fast_reused_agents: dict[str, str] = {}
    runtime_plans = {}
    for spec in specs:
        stem = spec["stem"]
        name = spec.get("name") or stem
        template_path = AGENTS_DIR / f"{stem}.md"
        if not template_path.is_file():
            raise MulticaError(f'BLOCKED: required Agent template missing: {stem}')
        try:
            instructions = read_instructions(template_path)
        except OSError as e:
            raise MulticaError(f"agent {stem}: {e}") from e
        instructions_by_name[name] = instructions
        configured_args = arguments(spec.get('custom_args', defaults.get('custom_args')))
        current_runtime = None
        snapshot = {}
        list_rec = existing.get(name)
        list_complete = (
            list_rec is not None
            and bool(list_rec.get('id'))
            and same_workspace(list_rec, workspace)
            and setup_versions.agent_record_complete(list_rec)
        )
        if name in existing:
            if list_complete:
                arguments(list_rec['custom_args'])
                snapshot = list_rec
            else:
                snapshot = read_agent(client, workspace, existing[name]["id"], name)
            snapshots[name] = snapshot
            current_runtime = snapshot.get('runtime_id')
        target_runtime = spec.get('runtime_id') or (
            current_runtime if snapshot and not (explicit_runtime and runtime_id) else runtime_id)
        provider = runtime_provider(runtimes, target_runtime, workspace)
        old_provider = runtime_provider(runtimes, current_runtime, workspace) if current_runtime in runtimes else None
        desired_args = default_args_for_provider(provider)
        if not snapshot:
            desired_args = configured_args or desired_args
        elif current_runtime != target_runtime:
            desired_args = managed_args_for_transition(
                snapshot['custom_args'], old_provider, provider, configured_args or desired_args)
        else:
            desired_args = arguments(snapshot['custom_args']) or desired_args
        settings = target_model(
            snapshot, provider, stem, old_provider=old_provider, custom_args=desired_args,
            switching_provider=bool(snapshot) and current_runtime != target_runtime and old_provider != provider,
        )
        desired_ver = setup_versions.agent_settings_version(
            name, instructions, target_runtime, desired_args, settings,
        )
        if (list_complete and target_runtime == current_runtime
                and setup_versions.live_agent_settings_version(list_rec) == desired_ver):
            fast_reused_agents[name] = desired_ver
        elif name in existing and list_complete and not dry_run:
            # Something differs; fetch authoritative single-agent snapshot before any mutation.
            snapshot = read_agent(client, workspace, existing[name]["id"], name)
            snapshots[name] = snapshot
        runtime_plans[name] = target_runtime, provider, old_provider, desired_args, settings, desired_ver

    for spec in specs:
        stem = spec["stem"]
        name = spec.get("name") or stem
        instructions = instructions_by_name[name]
        desired = [skill_ids[s] for s in spec.get("skills", []) if s in skill_ids]
        target_runtime, provider, old_provider, desired_args, settings, desired_ver = runtime_plans[name]
        if dry_run and settings != model_settings(snapshots.get(name, {})):
            model, effort = settings
            print(f"[DRY-RUN] model {name}: {model or '(runtime default)'}"
                  + (f" (effort={effort})" if effort else ""))

        if name in existing:
            agent_id = existing[name]["id"]
            if out_records is not None:
                out_records[agent_id] = existing[name]
            if name in fast_reused_agents:
                if dry_run:
                    print(f"[DRY-RUN] agent {name}: version {desired_ver} unchanged (early exit)")
                else:
                    print(f"[REUSE] agent {name} ({agent_id}): version {desired_ver} unchanged (early exit)")
                resolved[stem] = agent_id
                continue
            snapshot = snapshots[name]
            current_runtime = snapshot.get('runtime_id')
            if target_runtime != current_runtime:
                if dry_run:
                    print(f"[DRY-RUN] agent {name}: update instructions ({len(instructions)} chars)")
                    print(f"[DRY-RUN] runtime {name}: switch -> {target_runtime} ({provider})")
                else:
                    try:
                        changed = snapshot.get('instructions') != instructions
                        if changed:
                            client.update_agent_instructions(workspace, agent_id, instructions)
                        switch_runtime_and_args(
                            client, workspace, snapshot, target_runtime, old_provider, provider, desired_args,
                            model=settings,
                        )
                        print(f"[VERIFIED] runtime, custom_args and model {name}: switched to {provider}")
                        print(f"[UPDATE] agent {name} ({agent_id}, {desired_ver})")
                    except MulticaError as e:
                        raise MulticaError(f"agent {name}: {e}") from e
            else:
                if dry_run:
                    print(f"[DRY-RUN] agent {name}: update instructions ({len(instructions)} chars)")
                    print(f"[DRY-RUN] custom_args {name}: " + ('preserve existing' if arguments(snapshot['custom_args'])
                          else 'fill Codex defaults' if provider == 'codex' else f'preserve {provider} arguments'))
                else:
                    try:
                        changed = snapshot.get('instructions') != instructions
                        if changed:
                            client.update_agent_instructions(workspace, agent_id, instructions)
                        verify_or_fill(client, workspace, snapshot, desired_args, model=settings)
                        print(f"[VERIFIED] custom_args and model {name}: read-back verified")
                        print(f"[{'UPDATE' if changed else 'REUSE'}] agent {name} ({agent_id}, {desired_ver})")
                    except MulticaError as e:
                        raise MulticaError(f"agent {name}: {e}") from e
        else:
            visibility = spec.get("visibility", defaults.get("visibility", "private"))
            permission_mode = spec.get("permission_mode", defaults.get("permission_mode"))
            if permission_mode is None and visibility == "private":
                permission_mode = "private"
            body = {
                "name": name,
                "description": spec.get("description", defaults.get("description", "")),
                "instructions": instructions,
                "conversation_starters": spec.get("conversation_starters", []),
                "runtime_id": target_runtime,
                "visibility": visibility,
                "skill_ids": desired,
            }
            if permission_mode:
                body["permission_mode"] = permission_mode
            body.update({key: value for key, value in zip(MODEL_FIELDS, settings) if value})
            if desired_args or provider == 'codex':
                body['custom_args'] = desired_args
            if dry_run:
                print(
                    f"[DRY-RUN] agent {name}: create "
                    f"(runtime={body['runtime_id'] or 'MISSING'}, {len(desired)} skills)"
                )
                agent_id = "dry-run"
            else:
                if not body["runtime_id"]:
                    raise MulticaError(f"agent {name}: runtime_id required to create (pass --runtime)")
                try:
                    created = client.create_agent(workspace, body) or {}
                    agent_id = created.get("id") or ""
                    if not agent_id:
                        raise MulticaError('Agent creation returned no id; rediscover before retrying.')
                    snapshot = read_agent(client, workspace, agent_id, name, body['runtime_id'])
                    if body.get('permission_mode') == 'private':
                        returned_mode = snapshot.get('permission_mode')
                        returned_vis = snapshot.get('visibility')
                        if (returned_mode is not None and returned_mode != 'private') or (
                                returned_mode is None and returned_vis is not None and returned_vis != 'private'):
                            raise MulticaError('Created Agent private permission_mode read-back verification failed.')
                    if (arguments(snapshot['custom_args']) not in ([], desired_args)
                            or model_settings(snapshot) != settings):
                        raise MulticaError('Created Agent custom_args or model read-back verification failed.')
                    verify_or_fill(client, workspace, snapshot, desired_args, model=settings)
                    print(f"[VERIFIED] custom_args and model {name}: create/fill read-back verified")
                    print(f"[CREATE] agent {name} ({agent_id or '?'}, {desired_ver})")
                except MulticaError as e:
                    raise MulticaError(f"agent {name}: {e}") from e
        if agent_id:
            resolved[stem] = agent_id
    return resolved


def ensure_squad(
    client: MulticaClient,
    workspace: str,
    config: dict,
    agent_ids: dict[str, str],
    dry_run: bool,
) -> str:
    """Create/update the squad and set its instructions. Returns squad id."""
    squad_cfg = config.get("squad") or {}
    name = squad_name(squad_cfg.get("name"))
    description = squad_cfg.get("description", "")

    instructions = ""
    if squad_cfg.get("instructions_file"):
        path = resolve_template_file(squad_cfg["instructions_file"])
        if path.is_file():
            instructions = read_instructions(path)
        else:
            print(f"[WARN] squad instructions file missing: {path}")

    leader_stem = squad_cfg.get("leader") or "leader"
    leader_id = agent_ids.get(leader_stem, "")

    existing = {s.get("name", ""): s for s in as_list(client.list_squads(workspace))}

    if name in existing:
        squad_id = existing[name]["id"]
        desired_ver = setup_versions.squad_version(name, description, instructions, leader_id)
        if dry_run:
            if (same_workspace(existing[name], workspace)
                    and setup_versions.live_squad_version(existing[name]) == desired_ver):
                print(f"[DRY-RUN] squad {name}: version {desired_ver} unchanged (early exit)")
            else:
                print(f"[DRY-RUN] squad {name}: update ({squad_id})")
            return squad_id
        if (same_workspace(existing[name], workspace) and not existing[name].get('archived_at')
                and setup_versions.live_squad_version(existing[name]) == desired_ver):
            print(f'[REUSE] squad {name}: version {desired_ver} unchanged (early exit)')
            return squad_id
        body = {"description": description}
        if instructions:
            body["instructions"] = instructions
        if leader_id:
            body["leader_id"] = leader_id
        try:
            current = client.get_squad(workspace, squad_id)
            if (not isinstance(current, dict) or current.get('id') != squad_id
                    or not same_workspace(current, workspace) or current.get('name') != name
                    or current.get('archived_at')):
                raise MulticaError('Squad identity read-back failed; later writes stopped.')
            if all(current.get(key) == value for key, value in body.items()):
                print(f'[REUSE] squad {name}: instructions, description and leader unchanged ({desired_ver})')
            else:
                client.update_squad(workspace, squad_id, body)
                print(f"[UPDATE] squad {name} ({squad_id}, {desired_ver})")
        except MulticaError as e:
            raise MulticaError(f"squad {name}: {e}") from e
        return squad_id

    if dry_run:
        print(f"[DRY-RUN] squad {name}: create (leader={leader_stem}/{leader_id or 'MISSING'})")
        return "dry-run"

    if not leader_id:
        raise MulticaError(
            f"Cannot create squad: leader agent {leader_stem!r} is unresolved. "
            "Check that its template exists and it was created."
        )
    created = client.create_squad(
        workspace,
        {"name": name, "description": description, "leader_id": leader_id},
    ) or {}
    squad_id = created.get("id") or ""
    if not squad_id:
        raise MulticaError(f"Squad creation returned no id: {created}")
    print(f"[CREATE] squad {name} ({squad_id})")

    if instructions:
        try:
            client.update_squad(workspace, squad_id, {"instructions": instructions})
            print(f"[UPDATE] squad instructions ({len(instructions)} chars)")
        except MulticaError as e:
            raise MulticaError(f"squad instructions not applied: {e}") from e
    return squad_id


def ensure_members(
    client: MulticaClient,
    workspace: str,
    squad_id: str,
    config: dict,
    agent_ids: dict[str, str],
    dry_run: bool,
) -> None:
    """Add every agent to the squad with its declared role."""
    current = {m.get("member_id"): m for m in as_list(client.list_squad_members(workspace, squad_id))}
    for spec in config["agents"]:
        stem = spec["stem"]
        agent_id = agent_ids.get(stem)
        if not agent_id:
            continue
        role = spec.get("role", "")
        if agent_id in current:
            existing_role = current[agent_id].get("role") or ""
            if existing_role == role:
                continue
            if dry_run:
                print(f"[DRY-RUN] member {stem}: role {existing_role!r} -> {role!r}")
            else:
                print(f"[INFO] member {stem} already present with role {existing_role!r}; "
                      f"re-add skipped (change role in the UI or delete the member first)")
            continue
        if dry_run:
            print(f"[DRY-RUN] member {stem}: add as {role or '(no role)'}")
            continue
        try:
            client.add_squad_member(workspace, squad_id, agent_id, role=role)
            print(f"[ADD] member {stem} -> {agent_id} ({role or 'no role'})")
        except MulticaError as e:
            raise MulticaError(f"member {stem}: {e}") from e


def ensure_bindings(
    client: MulticaClient,
    workspace: str,
    config: dict,
    agent_ids: dict[str, str],
    skill_ids: dict[str, str],
    mode: str,
    dry_run: bool,
    *,
    agent_records: dict[str, dict] | None = None,
) -> None:
    """Bind the declared skills to each agent. `ensure` adds, `replace` sets exact."""
    for spec in config["agents"]:
        stem = spec["stem"]
        agent_id = agent_ids.get(stem)
        if not agent_id:
            continue
        desired = [skill_ids[s] for s in spec.get("skills", []) if s in skill_ids]
        if not desired:
            continue

        if dry_run:
            print(f"[DRY-RUN] bind {stem}: {len(desired)} skills ({mode})")
            continue

        if agent_records and agent_id in agent_records:
            fast_ok = setup_versions.agent_record_bindings_match(agent_records[agent_id], desired, mode)
            if fast_ok is True:
                ver = setup_versions.agent_bindings_version(desired, mode)
                print(f"[OK] bind {stem}: {len(desired)} skills unchanged ({ver}, early exit)")
                continue

        try:
            current = as_list(client.list_agent_skills(workspace, agent_id))
        except MulticaError as e:
            raise MulticaError(f"bind {stem}: cannot read current skills: {e}") from e
        current_ids = {s.get("id") for s in current if s.get("id")}

        if mode == "replace":
            if current_ids == set(desired):
                print(f"[OK] bind {stem}: already {len(desired)} skills")
                continue
            try:
                client.set_agent_skills(workspace, agent_id, desired)
                print(f"[SET] bind {stem}: {len(desired)} skills (replace)")
            except MulticaError as e:
                raise MulticaError(f"bind {stem}: {e}") from e
            continue

        missing = [sid for sid in desired if sid not in current_ids]
        if not missing:
            print(f"[OK] bind {stem}: already {len(desired)} skills")
            continue
        try:
            client.add_agent_skills(workspace, agent_id, missing)
            print(f"[BIND] {stem}: +{len(missing)} skills")
        except MulticaError as e:
            raise MulticaError(f"bind {stem}: {e}") from e


def _bootstrap() -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(
        description="Bootstrap a full Multica squad (skills + agents + squad + members + bindings)"
    )
    parser.add_argument("--workspace", help="Workspace slug or UUID (or MULTICA_WORKSPACE)")
    parser.add_argument(
        "--config",
        help=f"Bootstrap config JSON (default: {DEFAULT_CONFIG.name}; falls back to {EXAMPLE_CONFIG.name})",
    )
    parser.add_argument("--url", help="Multica base URL (or MULTICA_API_URL)")
    parser.add_argument(
        "--starter", choices=tuple(STARTER_STEMS),
        help="Select workflow, members and default squad name; preserve custom names (default: use config unchanged)",
    )
    parser.add_argument("--token", help="API token (or MULTICA_API_TOKEN)")
    parser.add_argument("--runtime", help="Agent runtime_id for created agents (auto-detected)")
    parser.add_argument(
        "--sync-skills",
        choices=("needed", "all", "none"),
        default="needed",
        help="needed = skills referenced by config (default); all = every template skill; none = skip",
    )
    parser.add_argument(
        "--bind-mode",
        choices=("ensure", "replace"),
        default="ensure",
        help="ensure = add missing bindings (default); replace = set the exact list",
    )
    parser.add_argument("--dry-run", action="store_true", help="Print actions without writing")
    parser.add_argument("--only", action="append", help="Only these agent stems (repeatable)")
    parser.add_argument("--write-mapping", help="Write stem -> agent_id JSON for sync_agents.py --mapping")
    prefix_group = parser.add_mutually_exclusive_group()
    prefix_group.add_argument(
        "--name-prefix",
        help="Prefix for created Squad and Agent names (default: auto <username|name>[<hostname>])",
    )
    prefix_group.add_argument(
        "--no-name-prefix",
        action="store_true",
        help="Use unprefixed Squad and Agent names from the config file as-is",
    )
    args = parser.parse_args()

    try:
        config = load_config(resolve_config_path(args.config))
        if args.starter:
            config = select_starter(config, args.starter)
        workspace = resolve_workspace(args.workspace)
        client = MulticaClient.from_env(args.url, token=args.token)
        if args.no_name_prefix:
            prefix = None
        elif args.name_prefix is not None:
            prefix = normalize_name_prefix(args.name_prefix)
        else:
            prefix = user_host_prefix(client.get_current_user())
        config = apply_name_prefix(config, prefix)
    except (MulticaError, OSError, ValueError) as e:
        print(str(e), file=sys.stderr)
        return 1

    only = set(args.only or [])
    if only:
        unknown = only - {a["stem"] for a in config["agents"]}
        if unknown:
            print(f"Unknown --only stems (not in config): {', '.join(sorted(unknown))}", file=sys.stderr)
            return 1

    print(f"Workspace: {workspace}  (dry-run: {args.dry_run})")
    if prefix:
        print(f"Prefix: {prefix}")
    if args.starter:
        print(f"Starter: {args.starter}  ({len(config['agents'])} agents)")

    templates = load_template_skills()
    print(f"Found {len(templates)} skills in templates/skills")

    ledger = setup_versions.VersionLedger(REPO_ROOT)

    # 1. Skills
    if args.sync_skills == "none":
        skill_ids: dict[str, str] = {}
    else:
        wanted: list[str] = []
        for spec in config["agents"]:
            if only and spec["stem"] not in only:
                continue
            wanted.extend(spec.get("skills", []))
        if args.sync_skills == "all":
            wanted = list(templates)
        skill_ids = ensure_skills(
            client, workspace, wanted, templates, args.dry_run,
            ledger=ledger, api_url=client.base_url,
        )

    # Re-index by name so bindings resolve even when skills were skipped:
    # fall back to whatever already exists remotely.
    if args.sync_skills == "none" or args.dry_run:
        try:
            remote = index_skills_by_name(as_list(client.list_skills(workspace)))
        except MulticaError as e:
            print(f"[WARN] cannot list remote skills: {e}")
            remote = {}
        for name, skill in remote.items():
            if skill.get('id') and not skill.get('archived_at'):
                skill_ids.setdefault(name, skill["id"])

    # 2. Runtime (only needed when creating agents)
    runtime_id = ""
    try:
        runtime_id = resolve_runtime(client, workspace, args.runtime)
    except MulticaError as e:
        # Not fatal: existing agents can still be updated without a runtime.
        print(f"[WARN] {e}")

    # 3. Agents
    agent_records: dict[str, dict] = {}
    agent_ids = ensure_agents(
        client, workspace, config, skill_ids, runtime_id, args.dry_run, only,
        explicit_runtime=bool(args.runtime), out_records=agent_records,
    )

    # 4. Squad
    try:
        squad_id = ensure_squad(client, workspace, config, agent_ids, args.dry_run)
    except MulticaError as e:
        print(str(e), file=sys.stderr)
        return 1

    # 5. Members + bindings
    if squad_id and squad_id != "dry-run":
        ensure_members(client, workspace, squad_id, config, agent_ids, args.dry_run)
    ensure_bindings(
        client, workspace, config, agent_ids, skill_ids, args.bind_mode, args.dry_run,
        agent_records=agent_records,
    )
    if not args.dry_run and os.environ.get('MULTICA_SETUP_WRITE_VERSIONS') == '1':
        ledger.save()

    if args.write_mapping and not args.dry_run:
        try:
            Path(args.write_mapping).write_text(
                json.dumps(dict(sorted(agent_ids.items())), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            print(f"\nMapping written: {args.write_mapping}")
        except OSError as e:
            print(f"[WARN] cannot write mapping: {e}")

    print(f"\nDone: {len(skill_ids)} skills, {len(agent_ids)} agents, squad={squad_id}")
    return 0


def main() -> int:
    try:
        return _bootstrap()
    except (MulticaError, OSError, ValueError) as e:
        print(f"[FAIL] {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
