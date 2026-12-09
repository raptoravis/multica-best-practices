# Multica API reference

Source: Multica server routes and handlers in the Multica source repository.
Endpoint: `<MULTICA_API_URL>`; override with `MULTICA_API_URL` for your deployment.

## Conventions

- Authentication: `Authorization: Bearer <token>`. Create a Personal Access Token (`mul_` prefix) in Settings → Access Tokens. Scripts do not read local configuration; credentials/endpoints come only from `--token`/`--url` or `MULTICA_API_TOKEN`/`MULTICA_API_URL`.
- Workspace scope: `X-Workspace-Slug: <slug or UUID>`; the server resolves either form (`resolveWorkspaceID` in `middleware/auth.go`).
- CSRF: cookie-session state-changing requests require `X-CSRF-Token`; Bearer-authenticated GET requests do not.
- Optional client headers used by the frontend: `X-Client-OS: windows`、`X-Client-Platform: web`、`X-Client-Version: dev`、`X-Request-ID: <uuid>`。

## Endpoints

### User scope (no workspace header)

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/me` | Current user (id, email, name, etc.) |

### Workspace resources and discovery

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/workspaces` | All visible workspaces; global discovery does not require a slug header |
| GET | `/api/agents` | Agents in the selected workspace |
| GET | `/api/agent-run-counts` | 30-day Agent run counts (Agents list RUNS column) |
| GET | `/api/agent-activity-30d` | 30-day daily Agent activity (ACTIVITY sparkline source) |

## Response schemas (source-derived)

### `GET /api/workspaces` → `WorkspaceResponse[]`

```json
[{
  "id": "uuid",
  "name": "My Workspace",
  "slug": "1",
  "description": null,
  "context": null,
  "settings": {},
  "repos": {},
  "issue_prefix": "MYT",
  "avatar_url": null,
  "created_at": "2026-01-01T00:00:00Z",
  "updated_at": "2026-01-01T00:00:00Z"
}]
```

### `GET /api/agents` → `AgentResponse[]`

```json
[{
  "id": "uuid",
  "workspace_id": "uuid",
  "runtime_id": "uuid",
  "name": "support-agent",
  "description": "...",
  "instructions": "...",
  "runtime_mode": "issue | autopilot | chat",
  "custom_args": [],
  "archived_at": null,
  "created_at": "...",
  "updated_at": "..."
}]
```

### `GET /api/agent-run-counts` → `AgentRunCount[]`

```json
[{"agent_id": "uuid", "run_count": 20}]
```

### `GET /api/agent-activity-30d` → `AgentActivityBucket[]`

```json
[{"agent_id": "uuid", "bucket_at": "2026-08-23T00:00:00Z", "task_count": 5, "failed_count": 1}]
```

`bucket_at` is UTC midnight for each daily aggregate.

## Common errors

| Status | Meaning | Action |
| --- | --- | --- |
| 401 | Unauthenticated/invalid token | Replace token via `--token` or `MULTICA_API_TOKEN` |
| 403 | Insufficient permissions / not a workspace member | Verify token owner belongs to the workspace |
| 404 | Workspace not found | Confirm slug with `workspaces` |
| 502/504 | Service unavailable | Check service and reverse-proxy/backend health |
