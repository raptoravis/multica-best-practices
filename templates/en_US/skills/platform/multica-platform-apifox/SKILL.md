---
name: multica-platform-apifox
description: "Apifox read/write integration: OpenAPI import sync, endpoint tagging, scenario case supplementation, and T3 automated batch runs. Shared platform skill for Tester/Frontend/Backend; invoked by name from orchestration skills."
metadata:
  credentials:
    priority:
      - APIFOX_ACCESS_TOKEN
  runtime:
    node: ">=18"
    external:
      - apifox-cli  # npm install -g apifox-cli
---

# Platform · Apifox

## Platform Collaboration

This skill is at the **platform layer**; invoked by name from `multica-artifact-backend`, `multica-test-t1-design`, and `multica-test-t3-api-automation`. Credential: `APIFOX_ACCESS_TOKEN`.

## Purpose

Unified Apifox **read + write** capability mounted by name for **@Tester / @BackendDev / @FrontendDev**:

| Capability | Script | Typical caller |
| --- | --- | --- |
| **OpenAPI sync** (create/update/delete + tagging) | `scripts/sync_openapi.js` | @BackendDev after contract publish |
| **API scenario supplementation** (T1 parallel) | `scripts/*.js` (see `references/supplement-workflow.md`) | @Tester |
| **T3 automated batch run** | `scripts/run_apifox.py` | @Tester (via `multica-test-t3-api-automation`) |

> **Cross-platform**: Node scripts + Python runner; requires `npm install -g apifox-cli`. Self-hosted base URL is configured in `config.yaml` -> `api_base_url` (default `https://apifox.example.com`).

## Files

```text
multica-platform-apifox/
├── SKILL.md
├── config.yaml
├── .env.example
├── references/
│   ├── openapi-branch-workflow.md
│   ├── supplement-workflow.md
│   ├── reference.md
│   ├── agent-instructions.md
│   └── CHANGELOG.md
├── tests/                        # node --test tests/*.test.js
├── .apifox/
│   └── systems-registry.example.json
└── scripts/
    ├── sync_openapi.js           # OpenAPI import + tagging + orphan cleanup
    ├── run_apifox.py             # T3 scenario/suite batch runner
    ├── lib/apifox.js             # CLI JSON wrapper
    ├── systems-registry.js       # System name <-> projectId registry
    ├── discover-auth.js
    ├── discover-scenario-target.js
    ├── generate-cases.js
    ├── append-to-scenario.js
    ├── safe-update-case.js
    └── validate-config.js
```

## Credentials

| Variable | Description |
| --- | --- |
| `APIFOX_ACCESS_TOKEN` | Apifox CLI token (**never** commit to SKILL or Git) |
| `APIFOX_PROJECT_ID` | Numeric Apifox project ID |
| `APIFOX_SOURCE_BRANCH` | **Source branch** when creating an AI branch (default `main`), not the sync target |
| `APIFOX_BRANCH` | **Target AI branch** for this write (required for OpenAPI sync / scenario scripts) |
| `APIFOX_API_BASE_URL` | Self-hosted base URL, overrides `config.yaml` |
| `APIFOX_OPERATOR` | Operator short handle (isolates multi-user registry entries) |

## Write · OpenAPI Sync (Backend / FE Contract)

After Backend publishes `openapi.json` (or exports from `api-contract.md`):

```bash
npm install -g apifox-cli
export APIFOX_ACCESS_TOKEN=<token>
export APIFOX_PROJECT_ID=<projectId>

node scripts/sync_openapi.js \
  --file docs/backend/<ISSUE-KEY>/openapi.json \
  --issue <ISSUE-KEY> \
  --tag <ISSUE-KEY> \
  --branch ai/<ISSUE-KEY>-openapi-<YYYYMMDD> \
  --json
```

**Branch (mandatory)**: always create a **new** AI branch per OpenAPI sync; never write directly to `main`. See [`references/openapi-branch-workflow.md`](references/openapi-branch-workflow.md) for full steps.

Behavior:

1. **Import** — `apifox import --format openapi` (create/update)
2. **Tag** — match every path+method from OpenAPI and append the Issue tag via `endpoint update --tags`
3. **Prune** — export endpoints with that tag, diff against the new OpenAPI, and run `endpoint delete` on orphans (only orphans bearing that tag)

Returns JSON: `imported` / `tagged` / `deleted` / `errors`.

## Write · API Scenario Supplementation (Tester T1 Parallel)

Full workflow in `references/supplement-workflow.md`; assertions/errors in `references/reference.md`; agent rules in `references/agent-instructions.md`.

Regression tests: `node --test tests/*.test.js` (see `tests/README.md`).

Key points:

- Align `projectId` / environment / endpoints / write intent on the task card
- Resolve projects via `systems-registry.js lookup`
- **Never** patch `path/method/apiDetailId`
- Scenario mounting: default to **append-existing** for the same endpoint instead of duplicating scenarios
- Run T3 batches via `run_apifox.py`; do not emit PASS/FAIL acceptance verdicts from this platform skill

## Run · T3 Automation

```bash
pip install -r scripts/requirements.txt
python scripts/run_apifox.py \
  --issue <ISSUE-KEY> \
  --base-url "https://sit.example.com" \
  --json
```

Invoked by thin orchestration skill `multica-test-t3-api-automation`; scenario and environment mappings live in `config.yaml`.

## Read

```bash
apifox endpoint list --project <id> --access-token <token>
apifox test-scenario list --project <id>
```

## Why It Works

Decouples Apifox operations from role prompts so Tester, Backend, and Frontend share one platform skill, while separating OpenAPI sync from scenario supplementation so test scripts never corrupt endpoint definitions.
