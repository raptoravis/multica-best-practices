#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared Multica API client for template sync scripts."""

from __future__ import annotations

import http.client
import json
import os
import socket
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
import local_state

# No host is baked in on purpose — keep this repo shareable. Supply the base URL
# through --url, MULTICA_API_URL, or a git-ignored config.local.json.
DEFAULT_BASE_URL = ""
CONFIG_FILE = local_state.ROOT / '.cache/config.local.json'
LEGACY_CONFIG_FILE = Path(__file__).resolve().parent / 'config.local.json'
TIMEOUT = 120


class MulticaError(Exception):
    """API call failed."""

    def __init__(self, message, status=None, category=None):
        super().__init__(message)
        self.status = status
        self.category = category


def runtime_skills_request_id(value: str) -> str:
    """Validate compact/canonical UUID request IDs without rewriting the URL key."""
    try:
        if not isinstance(value, str):
            raise ValueError()
        parsed = uuid.UUID(value)
        if not parsed.int or value.lower() not in (parsed.hex, str(parsed)):
            raise ValueError()
    except (ValueError, TypeError, AttributeError):
        raise MulticaError('Invalid runtime skill-inventory request ID.') from None
    return value


def load_local_config() -> dict:
    """Read the optional git-ignored config.local.json. Never commit real values."""
    try:
        path = local_state.read_path(CONFIG_FILE, LEGACY_CONFIG_FILE)
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            return data if isinstance(data, dict) else {}
    except local_state.LocalStateError as error:
        raise MulticaError(str(error)) from None
    except (OSError, ValueError):
        pass
    return {}


def resolve_base_url(base_url: str | None = None) -> str:
    """Resolve API base URL: --url > MULTICA_API_URL > config.local.json."""
    url = (base_url or os.environ.get("MULTICA_API_URL") or "").strip()
    if not url:
        url = str(load_local_config().get("base_url") or "").strip()
    if not url:
        url = DEFAULT_BASE_URL
    if not url:
        raise MulticaError(
            "Missing Multica base URL: pass --url, set MULTICA_API_URL, or create "
            '.cache/config.local.json with {"base_url": "https://multica.example.com"}'
        )
    return url.rstrip("/")


class MulticaClient:
    """Minimal Multica REST client for agent / skill / squad sync."""

    def __init__(self, base_url: str, token: str = "", cookie: str = "", csrf: str = "", timeout=TIMEOUT):
        self.base_url = base_url.rstrip("/")
        self.token = token.strip()
        self.cookie = cookie.strip()
        self.csrf = csrf.strip()
        self.timeout = timeout
        self._headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-Client-Platform": "cli",
            "X-Client-Version": "multica-sync",
        }

    @classmethod
    def from_env(cls, base_url: str | None = None, *, require_auth: bool = True, token: str | None = None) -> "MulticaClient":
        url = resolve_base_url(base_url)
        token = token if token is not None else os.environ.get("MULTICA_API_TOKEN", "")
        cookie = os.environ.get("MULTICA_COOKIE", "")
        csrf = os.environ.get("MULTICA_CSRF", "")
        if require_auth:
            if not token and not cookie:
                raise MulticaError(
                    "Missing auth: set MULTICA_API_TOKEN (recommended) or MULTICA_COOKIE + MULTICA_CSRF"
                )
            if cookie and not csrf and not token:
                raise MulticaError("Cookie auth requires MULTICA_CSRF (copy multica_csrf cookie value)")
        return cls(url, token=token, cookie=cookie, csrf=csrf)

    def _request(
        self, method, path, *, workspace=None, params=None, body=None,
    ):
        kinds = {'/api/agents': 'agent', '/api/squads': 'squad', '/api/skills': 'skill'}
        if method == 'POST' and path in kinds and os.environ.get('MULTICA_SETUP_TRACK_CREATES') == '1':
            from setup_cleanup import creation
            with creation(kinds[path], workspace, self.base_url, (body or {}).get('name')) as finish:
                result = self._send_request(method, path, workspace=workspace, params=params, body=body)
                finish(result[0])
                return result
        return self._send_request(method, path, workspace=workspace, params=params, body=body)

    def _send_request(
        self,
        method: str,
        path: str,
        *,
        workspace: str | None = None,
        params: dict | None = None,
        body: dict | list | None = None,
    ):
        url = self.base_url + path
        if params:
            url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)

        headers = dict(self._headers)
        if workspace:
            workspace = str(workspace)
            try:
                if str(uuid.UUID(workspace)) != workspace.lower():
                    raise ValueError()
            except ValueError:
                headers["X-Workspace-Slug"] = workspace
            else:
                headers["X-Workspace-ID"] = workspace
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        if self.cookie:
            headers["Cookie"] = self.cookie
        if self.csrf and method.upper() not in ("GET", "HEAD", "OPTIONS"):
            headers["X-CSRF-Token"] = self.csrf

        data = None
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")

        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
                if not raw:
                    return None, resp.status
                return json.loads(raw), resp.status
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = e.read().decode("utf-8", "replace")[:800]
            except Exception:
                pass
            finally:
                e.close()
            hint = ""
            if e.code in (401, 403):
                hint = " (check MULTICA_API_TOKEN or MULTICA_COOKIE/MULTICA_CSRF)"
            raise MulticaError(f"HTTP {e.code} {e.reason} — {method} {url}{hint}\n{detail}", status=e.code) from e
        except urllib.error.URLError as e:
            is_timeout = isinstance(e.reason, (TimeoutError, socket.timeout))
            raise MulticaError(f"Network error — {method} {url}: {e.reason}",
                               category='timeout' if is_timeout else 'network') from e
        except (http.client.HTTPException, TimeoutError, socket.timeout, OSError) as e:
            is_timeout = isinstance(e, (TimeoutError, socket.timeout))
            raise MulticaError(f"Network error — {method} {url}: {e}",
                               category='timeout' if is_timeout else 'network') from e
        except (UnicodeError, ValueError) as e:
            raise MulticaError(f"Invalid JSON response — {method} {url}: {e}",
                               category='invalid-data') from e

    # --- Current user ---
    def get_current_user(self):
        data, _ = self._request("GET", "/api/me")
        return data

    # --- Agents ---
    def list_agents(self, workspace: str):
        data, _ = self._request("GET", "/api/agents", workspace=workspace)
        return data or []

    def get_agent(self, workspace: str, agent_id: str):
        data, _ = self._request("GET", f"/api/agents/{agent_id}", workspace=workspace)
        return data

    def update_agent_instructions(
        self,
        workspace: str,
        agent_id: str,
        instructions: str,
        conversation_starters: list | None = None,
    ):
        body = {
            "instructions": instructions,
            "conversation_starters": conversation_starters or [],
        }
        return self._request("PUT", f"/api/agents/{agent_id}", workspace=workspace, body=body)

    def list_agent_skills(self, workspace: str, agent_id: str):
        data, _ = self._request("GET", f"/api/agents/{agent_id}/skills", workspace=workspace)
        return data or []

    def update_agent_runtime_settings(self, workspace: str, agent_id: str, custom_args: list | None,
                                      runtime_id=None, model=None):
        body = {}
        if custom_args is not None:
            body["custom_args"] = list(custom_args)
        if runtime_id is not None:
            body["runtime_id"] = runtime_id
        if model is not None:
            body["model"], body["thinking_level"] = model
        data, _ = self._request("PUT", f"/api/agents/{agent_id}", workspace=workspace, body=body)
        return data

    # --- Skills ---
    def list_skills(self, workspace: str):
        data, _ = self._request("GET", "/api/skills", workspace=workspace)
        return data or []

    def get_skill(self, workspace: str, skill_id: str):
        data, _ = self._request('GET', f'/api/skills/{skill_id}', workspace=workspace,
                                params={'include': 'content'})
        return data

    def create_skill(self, workspace: str, payload: dict):
        return self._request("POST", "/api/skills", workspace=workspace, body=payload)

    def update_skill(self, workspace: str, skill_id: str, payload: dict):
        return self._request("PUT", f"/api/skills/{skill_id}", workspace=workspace, body=payload)

    # --- Squads ---
    def get_squad(self, workspace: str, squad_id: str):
        data, _ = self._request("GET", f"/api/squads/{squad_id}", workspace=workspace)
        return data

    def list_squad_members(self, workspace: str, squad_id: str):
        data, _ = self._request("GET", f"/api/squads/{squad_id}/members", workspace=workspace)
        return data or []

    def list_squads(self, workspace: str):
        data, _ = self._request("GET", "/api/squads", workspace=workspace)
        return data or []

    def create_squad(self, workspace: str, payload: dict):
        data, _ = self._request("POST", "/api/squads", workspace=workspace, body=payload)
        return data

    def update_squad(self, workspace: str, squad_id: str, payload: dict):
        data, _ = self._request("PUT", f"/api/squads/{squad_id}", workspace=workspace, body=payload)
        return data

    def add_squad_member(
        self,
        workspace: str,
        squad_id: str,
        member_id: str,
        role: str = "",
        member_type: str = "agent",
    ):
        body = {"member_type": member_type, "member_id": member_id}
        if role:
            body["role"] = role
        data, _ = self._request("POST", f"/api/squads/{squad_id}/members", workspace=workspace, body=body)
        return data

    # --- Runtimes (an agent cannot be created without one) ---
    def list_runtimes(self, workspace: str, owner: str = "me"):
        params = {"owner": owner} if owner else None
        data, _ = self._request("GET", "/api/runtimes", workspace=workspace, params=params)
        return data or []

    def request_runtime_skills(self, workspace: str, runtime_id: str):
        """Request observation only; this endpoint never changes a skill switch."""
        runtime_id = str(uuid.UUID(runtime_id))
        data, _ = self._request("POST", f"/api/runtimes/{runtime_id}/local-skills", workspace=workspace)
        return data

    def get_runtime_skills_request(self, workspace: str, runtime_id: str, request_id: str):
        runtime_id = str(uuid.UUID(runtime_id))
        request_id = runtime_skills_request_id(request_id)
        data, _ = self._request("GET", f"/api/runtimes/{runtime_id}/local-skills/{request_id}", workspace=workspace)
        return data

    # --- Agents (create) ---
    def create_agent(self, workspace: str, payload: dict):
        data, _ = self._request("POST", "/api/agents", workspace=workspace, body=payload)
        return data

    # --- Agent <-> skill bindings ---
    def add_agent_skills(self, workspace: str, agent_id: str, skill_ids: list):
        body = {"skill_ids": list(skill_ids)}
        data, _ = self._request("POST", f"/api/agents/{agent_id}/skills/add", workspace=workspace, body=body)
        return data

    def set_agent_skills(self, workspace: str, agent_id: str, skill_ids: list):
        body = {"skill_ids": list(skill_ids)}
        data, _ = self._request("PUT", f"/api/agents/{agent_id}/skills", workspace=workspace, body=body)
        return data


def utf8_stdio():
    try:
        import sys

        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
