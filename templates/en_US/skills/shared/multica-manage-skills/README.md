# multica-manage-skills guide

Read-only Multica API helper for user/workspace discovery and Agent activity statistics. Supply your instance and token through environment variables or explicit CLI arguments.

## 1. Environment

```bash
export MULTICA_API_URL="https://your-multica.example.com"   # Placeholder
export MULTICA_API_TOKEN="mul_xxxxxxxxxxxxxxxx"             # Personal access token
```

`scripts/multica_api.py` reads `--url` / `--token` or the environment. It does not load local connection files.

## 2. Dependencies

The client uses the Python standard library; no additional package installation is required.

## 3. Usage

```bash
python scripts/multica_api.py me
python scripts/multica_api.py workspaces
python scripts/multica_api.py agents --workspace <workspace-slug>
python scripts/multica_api.py run-counts --workspace <workspace-slug>
python scripts/multica_api.py activity --workspace <workspace-slug>
```

This client does not implement skill upload/update/delete. See `references/api_reference.md` for fields and responses and `SKILL.md` for the complete supported CLI.

## 4. Notes

- Keep `MULTICA_API_TOKEN` in the shell environment or a secrets manager; never commit it.
- Do not commit real production URLs.
