# OpenAPI synchronization · AI branch workflow

For `sync_openapi.js`, invoked by @BackendDev through `multica-artifact-backend`. Definition synchronization always creates a fresh branch. Scenario supplementation may reuse the Issue's existing working AI branch; see `reference.md`.

## Mandatory rules

| Rule | Meaning |
| --- | --- |
| **Never write directly to main** | OpenAPI import, tagging and orphan deletion use an AI branch |
| **New branch for every sync** | Every published/changed openapi.json requires branch create; never reuse a previously merged branch |
| **Name** | `ai/<ISSUE-KEY>-openapi-<YYYYMMDD>`; repeat same-day syncs use `-r2`, `-r3` |
| **Merge** | Human reviews in the Apifox client by default; Agent cannot merge main without written Leader authorization |

## Backend contract sync steps

### 1. Resolve project

```bash
node scripts/systems-registry.js lookup --name "<system>"
# Or use user-supplied APIFOX_PROJECT_ID
```

### 2. Create AI branch

Use the actual configured team API base URL, not the example placeholder.

```bash
export APIFOX_PROJECT_ID=<id>
export APIFOX_ACCESS_TOKEN=<token>
BRANCH="ai/<ISSUE-KEY>-openapi-$(date +%Y%m%d)"
apifox branch create --project "$APIFOX_PROJECT_ID" --name "$BRANCH" --from main --type ai --api-base-url "$APIFOX_API_BASE_URL"
```

If the name exists, increment the `-r2` suffix.

### 3. Synchronize on the branch

```bash
node scripts/sync_openapi.js --file docs/backend/<ISSUE-KEY>/openapi.json --issue <ISSUE-KEY> --tag <ISSUE-KEY> --branch "$BRANCH" --json
```

### 4. Return evidence

Add branch name, imported/tagged/deleted JSON summary and “Awaiting human review/merge” to contract revision history / Leader comment.

### 5. Optional authorized merge

```bash
apifox branch merge --project "$APIFOX_PROJECT_ID" --type ai --from "$BRANCH" --to main --api-base-url "$APIFOX_API_BASE_URL"
```

Merge 422001 means main disallows AI writes; merge in the Apifox client as in `reference.md`.

## Parallel Tester scenarios

1. Prefer pick-to of endpoints synchronized on this Issue's `ai/<ISSUE-KEY>-openapi-*` branch.
2. Before Backend sync, Tester may create `ai/<ISSUE-KEY>-scenarios-<YYYYMMDD>`; never create on main.
3. After a changed OpenAPI creates a new branch, pick-to and supplement scenarios there.

## Environment

| Variable/flag | Meaning |
| --- | --- |
| `APIFOX_SOURCE_BRANCH` | create --from source, default main; **not** sync target |
| `--branch` / `APIFOX_BRANCH` | Required destination AI branch; never omit and fall through to main |

## Common failures

| Symptom | Action |
| --- | --- |
| Omitted --branch writes main | Stop; create a fresh AI branch and rerun |
| Reusing merged branch for another OpenAPI change | Create a new branch |
| Endpoint absent after creation | Verify sync and create use the same --branch |
