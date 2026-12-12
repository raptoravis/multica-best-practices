"""Deterministic per-setting version numbers and local version ledger for fast idempotent setup."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re

VERSION_SCHEMA = 1
SKILL_VERSION_KEY = 'multica_setup_version'
VERSIONS_FILE = 'setup-versions.local.json'

_FRONTMATTER_RE = re.compile(r'^---\s*\n(.*?)\n---\s*\n', re.DOTALL)
_NAME_RE = re.compile(r'^name:\s*(.+?)\s*$', re.MULTILINE)
_DESC_RE = re.compile(r'^description:\s*(.+?)\s*$', re.MULTILINE)
_TEXT_BLOCK_RE = re.compile(r'```text\s*\n(.*?)```', re.DOTALL)
_SKIP_DIR_NAMES = {'_lib', '__pycache__', '.git', 'node_modules', '.venv'}
_SKIP_FILE_NAMES = {'.env', '.env.example'}


def read_template_instructions(path: Path) -> str:
    """Extract the ```text block from an agent/squad template, falling back to stripped text."""
    text = path.read_text(encoding='utf-8')
    match = _TEXT_BLOCK_RE.search(text)
    if match:
        return match.group(1).strip('\n')
    return text.strip()


def _is_ignored_skill_rel(rel: str) -> bool:
    parts = rel.replace('\\', '/').split('/')
    for seg in parts:
        if not seg or seg.startswith('.') or seg in ('__MACOSX', '__pycache__'):
            return True
        lowered = seg.lower()
        if (lowered in _SKIP_DIR_NAMES or lowered.endswith('.runtime')
                or re.search(r'\.local(?:\.|$)', lowered) and not lowered.endswith('.example')):
            return True
    if parts[-1].endswith('.pyc'):
        return True
    base = parts[-1].lower()
    if base in _SKIP_FILE_NAMES or base.startswith('.env'):
        return True
    if base in ('license', 'license.md', 'license.txt'):
        return True
    return False


def collect_template_skills(skills_root: Path) -> dict[str, dict]:
    """Build skill name -> payload mapping under a specific templates/<lang>/skills directory."""
    if not skills_root.is_dir():
        return {}
    payloads: dict[str, dict] = {}
    for skill_md in sorted(skills_root.rglob('SKILL.md')):
        if (any(part in _SKIP_DIR_NAMES for part in skill_md.parts)
                or _is_ignored_skill_rel(skill_md.relative_to(skills_root).as_posix())
                or skill_md.is_symlink() or skill_md.parent.is_symlink()):
            continue
        skill_dir = skill_md.parent
        try:
            content = skill_md.read_text(encoding='utf-8')
        except OSError:
            continue
        name, description = '', ''
        fm = _FRONTMATTER_RE.match(content)
        if fm:
            block = fm.group(1)
            nm = _NAME_RE.search(block)
            dm = _DESC_RE.search(block)
            if nm:
                name = nm.group(1).strip().strip("'\"")
            if dm:
                description = dm.group(1).strip().strip("'\"")
        if not name:
            name = skill_dir.name
        files = []
        for path in sorted(skill_dir.rglob('*')):
            if path.is_symlink() or not path.is_file():
                continue
            parent = path.parent
            linked = False
            while parent != skill_dir and parent != parent.parent:
                if parent.is_symlink():
                    linked = True
                    break
                parent = parent.parent
            if linked:
                continue
            rel = path.relative_to(skill_dir).as_posix()
            if rel.lower() == 'skill.md' or _is_ignored_skill_rel(rel):
                continue
            try:
                fcontent = path.read_text(encoding='utf-8')
            except (OSError, UnicodeDecodeError):
                continue
            files.append({'path': rel, 'content': fcontent})
        payloads[name] = {
            'name': name,
            'description': description,
            'content': content,
            'config': {},
            'files': files,
        }
    return payloads


def digest(payload: dict) -> str:
    """Return a short deterministic schema-prefixed version string."""
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    return f'v{VERSION_SCHEMA}-' + hashlib.sha256(encoded).hexdigest()[:16]


def skill_version(payload: dict) -> str:
    """Compute the deterministic version of a skill package (SKILL.md + attachments)."""
    files = sorted(
        (str(item.get('path') or ''), str(item.get('content') or ''))
        for item in (payload.get('files') or [])
        if isinstance(item, dict)
    )
    return digest({
        'kind': 'skill',
        'name': str(payload.get('name') or ''),
        'description': str(payload.get('description') or ''),
        'content': str(payload.get('content') or ''),
        'files': files,
    })


def extract_skill_version(record: dict | None) -> str | None:
    """Read the managed version marker from a skill record's config object."""
    if not isinstance(record, dict):
        return None
    config = record.get('config')
    if not isinstance(config, dict):
        return None
    value = config.get(SKILL_VERSION_KEY)
    return value if isinstance(value, str) and value else None


def skill_config_with_version(existing_config, version: str) -> dict:
    """Merge our managed version key into a skill's config without dropping unrelated keys."""
    merged = dict(existing_config) if isinstance(existing_config, dict) else {}
    merged[SKILL_VERSION_KEY] = version
    return merged


def skill_fast_match(remote_record: dict | None, payload: dict, desired_version: str,
                     cached_entry: dict | None = None) -> bool:
    """Return True when a skill list record proves the remote skill matches desired_version.

    Requires either inline content+files matching desired_version, or a matching
    config version paired with a non-empty server updated_at timestamp that has not
    drifted from the locally recorded updated_at.
    """
    if not isinstance(remote_record, dict) or remote_record.get('archived_at'):
        return False
    if remote_record.get('name') != payload.get('name'):
        return False
    if remote_record.get('description') != payload.get('description', ''):
        return False
    if extract_skill_version(remote_record) != desired_version:
        return False
    # If a server/fixture returns content or files inline on list_skills, verify them directly.
    if 'content' in remote_record or 'files' in remote_record:
        if not isinstance(remote_record.get('content'), str) or not isinstance(remote_record.get('files'), list):
            return False
        return skill_version(remote_record) == desired_version
    updated_at = remote_record.get('updated_at')
    if not isinstance(updated_at, str) or not updated_at:
        return False
    if isinstance(cached_entry, dict) and cached_entry.get('id') == remote_record.get('id'):
        recorded_updated = cached_entry.get('updated_at')
        if recorded_updated and updated_at != recorded_updated:
            return False
    return True


def agent_settings_version(name: str, instructions: str, runtime_id: str,
                           custom_args: list[str] | None, model_pair: tuple[str, str]) -> str:
    """Compute the deterministic version of a managed Squad Agent's settings."""
    return digest({
        'kind': 'agent',
        'name': str(name or ''),
        'instructions': str(instructions or ''),
        'runtime_id': str(runtime_id or ''),
        'custom_args': list(custom_args or []),
        'model': str(model_pair[0] or ''),
        'thinking_level': str(model_pair[1] or ''),
    })


def agent_record_complete(record: dict | None) -> bool:
    """Return True when a list/get Agent record carries every managed field needed for comparison."""
    if not isinstance(record, dict) or record.get('archived_at'):
        return False
    return (
        isinstance(record.get('instructions'), str)
        and 'custom_args' in record
        and (record['custom_args'] is None or isinstance(record['custom_args'], list))
        and 'runtime_id' in record
        and 'model' in record
        and 'thinking_level' in record
    )


def live_agent_settings_version(record: dict) -> str | None:
    """Compute the managed settings version directly from a live Agent record."""
    if not agent_record_complete(record):
        return None
    raw_args = record.get('custom_args')
    if raw_args is not None and any(not isinstance(item, str) for item in raw_args):
        return None
    return agent_settings_version(
        record.get('name') or '',
        record.get('instructions') or '',
        record.get('runtime_id') or '',
        list(raw_args or []),
        (record.get('model') or '', record.get('thinking_level') or ''),
    )


def agent_bindings_version(skill_ids: list[str], mode: str = 'ensure') -> str:
    """Compute the deterministic version of an Agent's skill bindings."""
    return digest({
        'kind': 'agent_bindings',
        'mode': str(mode or 'ensure'),
        'skill_ids': sorted(set(str(sid) for sid in skill_ids if sid)),
    })


def agent_record_bindings_match(record: dict | None, desired_skill_ids: list[str], mode: str = 'ensure') -> bool | None:
    """Check Agent skill bindings directly from a live list record when embedded skills are present.

    Returns True/False when the record embeds skill bindings, or None when caller must query API.
    """
    if not isinstance(record, dict) or not isinstance(record.get('skills'), list):
        return None
    skills = record['skills']
    if any(not isinstance(item, dict) or not item.get('id') for item in skills):
        return None
    current_ids = {item['id'] for item in skills if item.get('enabled') is not False}
    desired_set = set(desired_skill_ids)
    if mode == 'replace':
        return current_ids == desired_set
    return desired_set <= current_ids


def squad_version(name: str, description: str, instructions: str, leader_id: str) -> str:
    """Compute the deterministic version of a Squad's core metadata and instructions."""
    return digest({
        'kind': 'squad',
        'name': str(name or ''),
        'description': str(description or ''),
        'instructions': str(instructions or ''),
        'leader_id': str(leader_id or ''),
    })


def squad_record_complete(record: dict | None) -> bool:
    """Return True when a Squad list/get record carries every managed field."""
    if not isinstance(record, dict) or record.get('archived_at'):
        return False
    return (
        isinstance(record.get('name'), str)
        and 'description' in record
        and 'instructions' in record
        and ('leader_id' in record or 'leader_agent_id' in record)
    )


def live_squad_version(record: dict) -> str | None:
    """Compute the managed version directly from a live Squad record."""
    if not squad_record_complete(record):
        return None
    leader_id = record.get('leader_id') or record.get('leader_agent_id') or ''
    return squad_version(
        record.get('name') or '',
        record.get('description') or '',
        record.get('instructions') or '',
        leader_id,
    )


def squad_members_version(members: list[tuple[str, str]]) -> str:
    """Compute the deterministic version of a Squad's member roster."""
    normalized = sorted((str(agent_id), str(role or '')) for agent_id, role in members if agent_id)
    return digest({'kind': 'squad_members', 'members': normalized})


def intake_version(name: str, instructions: str, runtime_id: str,
                   custom_args: list[str] | None, model_pair: tuple[str, str], workspace: str) -> str:
    """Compute the deterministic version of the workspace-visible personal Intake bot."""
    return digest({
        'kind': 'intake',
        'workspace': str(workspace or ''),
        'name': str(name or ''),
        'instructions': str(instructions or ''),
        'runtime_id': str(runtime_id or ''),
        'custom_args': list(custom_args or []),
        'model': str(model_pair[0] or ''),
        'thinking_level': str(model_pair[1] or ''),
        'workspace_public': True,
    })


def project_version(workspace_id: str, project_id: str | None, title: str, resources: list[dict]) -> str:
    """Compute the deterministic version of a Product Project and its repository bindings."""
    normalized = []
    for item in resources or []:
        if not isinstance(item, dict):
            continue
        rtype = item.get('resource_type')
        ref = item.get('resource_ref') or {}
        if rtype == 'github_repo':
            normalized.append((rtype, str(ref.get('url') or '').casefold()))
        elif rtype == 'local_directory':
            path = os.path.normcase(os.path.normpath(str(ref.get('local_path') or '')))
            normalized.append((rtype, str(ref.get('daemon_id') or ''), path))
        else:
            normalized.append((str(rtype or ''), json.dumps(ref, sort_keys=True, ensure_ascii=False)))
    normalized.sort()
    return digest({
        'kind': 'project',
        'workspace_id': str(workspace_id or ''),
        'project_id': str(project_id or ''),
        'title': str(title or ''),
        'resources': normalized,
    })


def context_version(repo_path: str, content_bytes: bytes | None, language: str) -> str:
    """Compute the deterministic version of a product repository's MULTICA.md context."""
    body_hash = hashlib.sha256(content_bytes).hexdigest() if content_bytes is not None else 'missing'
    return digest({
        'kind': 'context',
        'repo': os.path.normcase(os.path.normpath(str(repo_path or ''))),
        'language': str(language or ''),
        'sha256': body_hash,
    })


def starter_version(starter: str, skill_versions: dict[str, str], agent_versions: dict[str, str],
                    binding_versions: dict[str, str], squad_ver: str, members_ver: str) -> str:
    """Compute a composite version covering every setting in one Starter."""
    return digest({
        'kind': 'starter',
        'starter': str(starter or ''),
        'skills': dict(sorted(skill_versions.items())),
        'agents': dict(sorted(agent_versions.items())),
        'bindings': dict(sorted(binding_versions.items())),
        'squad': str(squad_ver or ''),
        'members': str(members_ver or ''),
    })


def setup_bundle_version(workspace_id: str, runtime_id: str, provider: str | None, name_prefix: str,
                         language: str, starter_versions: dict[str, str], intake_ver: str | None,
                         project_ver: str | None, context_versions: dict[str, str]) -> str:
    """Compute the top-level composite version of an entire unified setup target."""
    return digest({
        'kind': 'setup_bundle',
        'workspace_id': str(workspace_id or ''),
        'runtime_id': str(runtime_id or ''),
        'provider': str(provider or ''),
        'name_prefix': str(name_prefix or ''),
        'language': str(language or ''),
        'starters': dict(sorted(starter_versions.items())),
        'intake': str(intake_ver or ''),
        'project': str(project_ver or ''),
        'contexts': dict(sorted(context_versions.items())),
    })


def scope_key(api_url: str, workspace_id: str) -> str:
    """Return a credential-free scope key for the local version ledger."""
    return f"{str(api_url or '').rstrip('/')}::{workspace_id}"


def default_ledger_path(root: Path | None = None) -> Path:
    base = Path(root) if root is not None else Path(__file__).resolve().parents[2]
    return base / '.cache' / VERSIONS_FILE


class VersionLedger:
    """Git-ignored local ledger of last-verified resource versions and server timestamps.

    Never trusted alone as proof of remote state; pairs with live remote version checks
    to detect out-of-band edits (via updated_at) and record verified setup versions.
    """

    def __init__(self, root: Path | None = None):
        self.root = Path(root) if root is not None else Path(__file__).resolve().parents[2]
        self.path = default_ledger_path(self.root)
        self.original: bytes | None = None
        self.data: dict = {'version': VERSION_SCHEMA, 'scopes': {}}
        self.dirty = False
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            raw = self.path.read_bytes()
            parsed = json.loads(raw.decode('utf-8-sig'))
        except (OSError, ValueError, UnicodeError):
            # Treat unreadable/corrupted version ledger as empty; never block setup.
            return
        if (isinstance(parsed, dict) and parsed.get('version') == VERSION_SCHEMA
                and isinstance(parsed.get('scopes'), dict)):
            self.original = raw
            self.data = parsed

    def scope(self, api_url: str, workspace_id: str) -> dict:
        key = scope_key(api_url, workspace_id)
        entry = self.data['scopes'].get(key)
        if not isinstance(entry, dict):
            entry = {}
            self.data['scopes'][key] = entry
        return entry

    def get_skill(self, api_url: str, workspace_id: str, name: str) -> dict | None:
        skills = self.data['scopes'].get(scope_key(api_url, workspace_id), {}).get('skills')
        if isinstance(skills, dict) and isinstance(skills.get(name), dict):
            return skills[name]
        return None

    def set_skill(self, api_url: str, workspace_id: str, name: str,
                  skill_id: str, version: str, updated_at: str | None = None) -> None:
        entry = self.scope(api_url, workspace_id)
        skills = entry.setdefault('skills', {})
        record = {'id': skill_id, 'version': version}
        if isinstance(updated_at, str) and updated_at:
            record['updated_at'] = updated_at
        if skills.get(name) != record:
            skills[name] = record
            self.dirty = True

    def set_section(self, api_url: str, workspace_id: str, section: str, value) -> None:
        entry = self.scope(api_url, workspace_id)
        if entry.get(section) != value:
            entry[section] = value
            self.dirty = True

    def save(self) -> bool:
        """Persist ledger atomically when dirty and the target is safely Git-ignored."""
        if not self.dirty:
            return False
        import setup_wizard
        try:
            setup_wizard.save_object(self.path, self.data, self.root, self.original)
            self.original = self.path.read_bytes()
            self.dirty = False
            return True
        except setup_wizard.SetupError:
            # Never fail a completed remote sync over an advisory local version ledger.
            return False
