"""Choose explicit per-node model settings from the installed engine catalog."""

import json
import shlex
import shutil
import subprocess
from runtime_auth import auth_context_message, codex_auth_context


def assignments(raw):
    result = {}
    for token in shlex.split(raw or ""):
        key, separator, value = token.partition("=")
        if not separator or not key or not value:
            raise ValueError("Use role.engine=value, role=value, or engine=value")
        result[key.lower()] = value
    return result


def codex_catalog():
    executable = shutil.which("codex")
    if not executable:
        raise ValueError("Codex executable not found")
    result = subprocess.run([executable, "debug", "models"], capture_output=True,
                            encoding="utf-8", errors="replace", timeout=60, check=True)
    return json.loads(result.stdout)["models"]


def select_settings(nodes, previous, models=None, efforts=None):
    model_overrides, effort_overrides = assignments(models), assignments(efforts)
    keys = {key for n in nodes for key in
            (n["engine"], n["role"][:-3].lower(), n["role"][:-3].lower() + "." + n["engine"])}
    unknown = (model_overrides.keys() | effort_overrides.keys()) - keys
    if unknown:
        raise ValueError("Unknown model/effort target: " + ", ".join(sorted(unknown)))
    old = {(n["role"], n["engine"]): n for n in previous.get("agents", [])}
    catalog = None
    settings = {}
    for node in nodes:
        role, engine = node["role"][:-3].lower(), node["engine"]
        saved = old.get((node["role"], engine), {})
        def pick(overrides, field):
            return next((overrides[k] for k in (role + "." + engine, role, engine)
                         if k in overrides), saved.get(field))
        model = pick(model_overrides, "model")
        effort = pick(effort_overrides, "thinking_level")
        clear_effort = effort in ("none", "default", "")
        if engine == "codex":
            if catalog is None:
                print(auth_context_message(codex_auth_context()))
                catalog = codex_catalog()
            available = [m for m in catalog if m.get("visibility") != "hide"]
            if not available:
                raise ValueError("Codex returned no visible models")
            selected = (next((m for m in catalog if m["slug"] == model), None) if model else
                        min(available, key=lambda m: m.get("priority", 999)))
            if not selected:
                raise ValueError(f"Codex model not in installed catalog: {model}")
            model = selected["slug"]
            supported = {v["effort"] for v in selected.get("supported_reasoning_levels", [])}
            if not effort or clear_effort:
                preferred = "xhigh" if role in ("dev", "review") else "high"
                effort = preferred if preferred in supported else selected.get("default_reasoning_level")
            if effort not in supported:
                raise ValueError(f"{model} does not support effort {effort}")
        elif not model:
            raise ValueError(f"Discover {engine}'s model catalog and pass --models '{engine}=MODEL' "
                             "and --efforts where supported")
        values = {"model": model}
        if effort or clear_effort:
            values["thinking_level"] = "" if clear_effort and engine != "codex" else effort
        node.update(values)
        settings[node["agent_name"]] = values
        print(f"模型 {node['agent_name']}: {model} · effort {values.get('thinking_level') or 'Runtime 默认（不传推理级别）'}")
    return settings
