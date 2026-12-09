---
name: multica-manage-skills
description: Query a deployed Multica platform API for workspace and agent statistics (agent run counts, 30-day daily activity, and per-workspace summaries). Use when checking Multica data such as agent run counts per workspace, workspace statistics, or API data from <MULTICA_API_URL>. Pure Python stdlib script with no external dependencies.
---

# multica-manage-skills

## Overview

Multica is a self-hosted agent orchestration platform (`<MULTICA_API_URL>`). This skill provides a ready-to-run Python API client for fetching workspace lists, per-workspace agent lists, 30-day agent run counts, daily activity breakdowns, and summary reports.

## Authentication & Configuration

The script authenticates via `Authorization: Bearer <token>` and scopes workspace calls with the `X-Workspace-Slug` header (slug or UUID).

**This script does not read any local config files** (neither `~/.multica/config.json` nor any JSON file in the skill directory). It only accepts CLI flags and environment variables to avoid unintended local file interference.

Token resolution order (highest to lowest):
1. `--token` argument
2. `MULTICA_API_TOKEN` environment variable

API base URL resolution order (highest to lowest):
1. `--url` argument
2. `MULTICA_API_URL` environment variable
3. Default `<MULTICA_API_URL>`

> Persist your token and URL in environment variables so you do not have to pass them on every run (PowerShell example):
> ```powershell
> [Environment]::SetEnvironmentVariable("MULTICA_API_TOKEN", "mul_xxx", "User")
> [Environment]::SetEnvironmentVariable("MULTICA_API_URL", "<MULTICA_API_URL>", "User")
> ```
> Open a new terminal for the variables to take effect. Create tokens in Web UI under Settings -> Access Tokens (format `mul_xxx`). On HTTP 401/403, check `MULTICA_API_TOKEN` first.

## Quick Start

Script path: `{skill_base_dir}/scripts/multica_api.py` (stdlib-only Python, usable from any project).

```powershell
# List all accessible workspaces
python scripts/multica_api.py workspaces

# List agents in a workspace
python scripts/multica_api.py agents --workspace <workspace-slug>

# 30-day run counts per agent (JSON output)
python scripts/multica_api.py run-counts --workspace <workspace-slug> --json

# 30-day daily activity per agent
python scripts/multica_api.py activity --workspace <workspace-slug>

# Summary report across all workspaces
python scripts/multica_api.py report

# Per-agent detail report for one workspace (run counts + activity + names)
python scripts/multica_api.py report --workspace <workspace-slug>

# Explicit token, URL, and CSV output
python scripts/multica_api.py --token YOUR_API_TOKEN --url <MULTICA_API_URL> report --csv
```

## Commands

| Subcommand | Description | Required args |
| --- | --- | --- |
| `me` | Current authenticated user | None |
| `workspaces` | All visible workspaces (`id/name/slug/created_at`) | None |
| `agents` | Agents in a workspace (`id/name/runtime_mode`) | `--workspace` |
| `run-counts` | 30-day run counts per agent `[{agent_id, run_count}]` | `--workspace` |
| `activity` | 30-day daily activity per agent `[{agent_id, bucket_at, task_count, failed_count}]` | `--workspace` |
| `report` | Summary: omit `--workspace` for all-workspace rollup; pass `--workspace` for per-agent details (incl. `fail_rate`) | Optional `--workspace` |

Common flags: `--url`, `--token`, `--workspace`, `--json`, `--csv`.

## Common Scenarios

1. **"Summarize agent runs per workspace"** -> run `report` (without `--workspace`) for one row per workspace with agent count, 30-day total runs, tasks, and failures.
2. **"Inspect recent activity for an agent"** -> run `run-counts --workspace <ws>` and `activity --workspace <ws>` (add `--json` for programmatic parsing).
3. **Import as a Python module** -> `from multica_api import MulticaClient`, construct `MulticaClient(base_url, token)`, and call `list_workspaces()` / `agent_run_counts(ws)` / `workspace_report(ws)`; errors raise `MulticaError`.
4. **Network or auth failure** -> the script prints the HTTP status code and response excerpt; on 401/403 check `MULTICA_API_TOKEN`.

## Endpoints (see `references/api_reference.md`)

- `GET /api/me`, `GET /api/workspaces` require no workspace header
- `GET /api/agents`, `GET /api/agent-run-counts`, `GET /api/agent-activity-30d` require `X-Workspace-Slug`

## Resources

- `scripts/multica_api.py` — API client and CLI (Python stdlib only; runnable or importable)
- `references/api_reference.md` — endpoints, request headers, and response schemas
