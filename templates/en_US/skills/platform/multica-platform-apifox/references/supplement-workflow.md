# Apifox API scenario supplementation workflow

Consolidated from `apifox-test-case-supplement-squad`. Use [`reference.md`](reference.md) and [`agent-instructions.md`](agent-instructions.md).

## Phases

- **Parallel T1**, alongside API contracts and functional-case generation
- **T2**, supplement against contract diffs
- Not T3 batch execution: use `scripts/run_apifox.py` / `multica-test-t3-api-automation`

## Task card: stop on essential gaps

```text
System name:
projectId:          # Numeric; registry lookup or ask if absent
environmentId/name:
Endpoint:           # ID or METHOD + full path
Write intent:       # Direct supplementation | Review first
Operator:           # APIFOX_OPERATOR
```

## Registry

```bash
node scripts/systems-registry.js path
node scripts/systems-registry.js lookup --name "<system>"
node scripts/systems-registry.js upsert --name "<system>" --project-id <ID> ...
```

Use empty `.apifox/systems-registry.example.json` for operator-isolated runtime state; never include tokens.
Path precedence:

1. APIFOX_SYSTEMS_REGISTRY, full filename
2. APIFOX_SKILL_STATE_DIR/systems-registry[.operator].json
3. <skill>/.apifox/systems-registry[.operator].json

Operator comes from APIFOX_OPERATOR or APIFOX_USER_EMAIL.

## Inputs

| Input | Variable/config | Required | Notes |
| --- | --- | --- | --- |
| Token | APIFOX_ACCESS_TOKEN | Yes | Environment/Secret only |
| Operator | APIFOX_OPERATOR / APIFOX_USER_EMAIL | Recommended for teams | Isolate registry/branch suffix |
| Registry | APIFOX_SYSTEMS_REGISTRY / APIFOX_SKILL_STATE_DIR | No | Workspace state |
| Project | APIFOX_PROJECT_ID | Yes | Numeric and matches user intent |
| Endpoint | APIFOX_ENDPOINT_ID / name / path | Yes | Unique in current project |
| Environment | APIFOX_ENVIRONMENT_ID | Probes | Current project, non-production; never assume SIT |
| Source branch | APIFOX_SOURCE_BRANCH | No | Default main |
| AI branch | APIFOX_AI_BRANCH / aiBranch | Recommended | Reuse per operator; ask on cross-user conflicts |
| Case prefix | APIFOX_CASE_NAME_PREFIX | No | Endpoint name by default |
| Base request | baseRequest | Generation | path/query/header/body; non-production data |
| Cases | caseSpecs | Generation | Derived from evidence, not a fixed template |
| Environment type | targetEnvironment | Probes | non-production; production prohibited by default |
| Scenario destination | scenarioTarget | Delivery | Historical same-module folder/scenario |

Authentication prerequisites are **discovered**, not arbitrary custom inputs. Prefer company CA; use APIFOX_INSECURE_TLS=1 only when a self-signed certificate cannot be verified through CA configuration.
Never globally hardcode task-specific project/environment/endpoint/branch IDs.

## Required project/endpoint/environment validation

0. Resolve project ID: user → exact registry → unique exact name → ask. Never switch project on 403.
1. project get verifies name against user/registry.
2. Resolve endpoint by current-project ID, exact path or exact name. Zero/multiple matches → ask user.
3. environment list/get verifies ownership; never assume a common SIT name.
4. Any failure → output only a concise question and candidates. No branch creation, caseSpecs generation or Apply.

### Example clarification

```text
The target system does not resolve to one project. Registry/name search returned zero or multiple matches.
Please provide the numeric project ID from Apifox project settings. I will verify it with project get and save the mapping for reuse.
```

```text
Endpoint <name> was not found in confirmed project <projectName> (<projectId>).
Provide a numeric endpoint ID, METHOD + full path, or its module/folder.
If the project is incorrect, provide the correct name or numeric ID.
```

## Deliverables

| Resource | Purpose | Merge selection |
| --- | --- | --- |
| test-scenario | **Primary deliverable**, in historical directory tree | **Required** --test-scenario-ids |
| test-case | Source steps imported through import-steps | Recommended --test-case-ids |
| Endpoint definition | Pick only, do not edit | Do not select |

No scenario mounting means **incomplete**.

## One endpoint ↔ one scenario

Default identity is projectId + apiDetailId. Expand coverage through differentiated steps in one scenario.
“Supplement/expand scenarios” means add steps, not create several scenarios. Deduplicating means remove obsolete/equivalent steps, not distribute them across more scenarios. Isolated test-case resources alone are insufficient.

1. Existing endpoint scenario → scenarioTarget.mode must be append-existing; no separate product/language/main-flow scenarios.
2. Only when no scenario exists may one be created under the historical folderId; reuse it thereafter.
3. Multiple scenarios require an explicit request or established independent-data workflow.
4. If duplicates already exist, append to the preferred scenario and reconcile accidental duplicates with authorization.
5. Steps must differ in proven input/assertion dimension; no near-identical assertions or whole-body snapshots.
6. One test-case per source step is allowed; unrelated/obsolete duplicates are not.

Assertions use non-production observations; rerun `apifox run -t <scenarioId>` before delivery. Never compare entire bodies/lists. Never responseJson-root include a numeric string. JSONPath arrays require include/index/corrected paths, not scalar equality.

## Scope/count

No fixed N. Simple APIs need fewer cases, complex proven branches need more. Every case cites definition/requirement/error code/module history/probe evidence. Probe uncertain behavior and correct assumptions. Exclude unauthenticated scenarios. Skip covered names/equivalent steps rather than opening new scenarios to bypass deduplication.

## Main flow

```text
Inputs → task card → registry path/lookup/upsert
→ validate project/endpoint/environment (stop on failure)
→ connectivity → evidence-table review → auth discovery → destination discovery
→ probes → caseSpecs → generated JSON
→ resolve/reuse AI branch (ask on cross-user conflict) → pick endpoint/scenario
→ idempotent case creation → fresh scenario concurrency check
→ import-steps → self-check → report
```

Scripts:

1. `node scripts/discover-auth.js` → auth-discovery.json
2. `node scripts/discover-scenario-target.js` → prefer append-existing
3. `node scripts/generate-cases.js`; config example at scripts/config.example.json
4. `node scripts/append-to-scenario.js` or batch-create.ps1
5. `node scripts/safe-update-case.js`; immutable path/method/apiDetailId

## Required evidence table

No evidence, no write. All rows for one endpoint refer to the same scenarioId unless a split was explicitly requested.

| Scenario | Dimension | Evidence type | Source location | Probe environment/time | Existing? | Supplement? |
| --- | --- | --- | --- | --- | --- | --- |
| … | Positive/negative/boundary | Definition/requirement/probe/module history | … | … | Yes/No | Yes/No/skip |

## Sixteen mandatory constraints

1. Add test resources only; do not create/change endpoint path/method/parameters/responses/schema.
2. Do not change existing cases/steps without explicit instruction.
3. Write on AI branches only; no automatic main merge.
4. Reuse one AI branch by default; create another only on explicit request.
5. Discover authentication from current-project target-module historical steps; no cross-project/module reuse.
6. Base assertions on observed responses, never OpenAPI speculation alone.
7. Run cli-schema validate before create/update. Use safe-update-case for cases; get complete scenario before updating it.
8. Non-200 negative: responseId: 0 + options.responseValidate: false. Positive cases bind success-response ID.
9. Equivalent step/name already present → skip.
10. Never apply one endpoint's fixed case list to another.
11. Only ai/ writes; batch creation/import require successful dry-run before Apply.
12. Direct-write user intent + successful review/probes/dry-run → Apply and import-steps in the same round. Stop for explicit review-first/preview-only/no-write instructions, not for unnecessary reconfirmation.
13. Probe only non-production; disclose side effects, test data and cleanup. Unsafe cleanup requires human confirmation.
14. caseSpecs evidence, expected status and assertion basis are required.
15. For a new system with supplied project ID, project get then upsert. Never invent IDs.
16. Completion requires scenario import, correct project/endpoint/environment, and merge guidance containing scenario IDs.

## Branches and concurrency

Reuse per operator + project session. First-create historical naming: `ai/YYYYMMDD-from-<source>-<module>[-<operator>]`. Ask before entering another operator's active branch. Pick subsequent endpoints into the same branch.
Before import-steps/scenario update, run test-scenario get again. Changed step counts/key steps since review → stop, report diff and ask before proceeding. If another user created a duplicate scenario, use the preferred one and flag reconciliation; do not create a third.

## Quick boundaries

- Base URL from platform configuration/environment, not an assumed public instance
- Never patch endpoint path/method/apiDetailId
- One endpoint/one scenario; expansion means steps
- Token only in environment/Secret
- No unauthenticated scenarios

## Before merge/report

- [ ] Complete task card and verified project-ID source
- [ ] No project switching after access failure
- [ ] Evidence table produced; unsupported rows omitted
- [ ] Dry-run passed; direct-write intent completed Apply + import-steps
- [ ] One endpoint/one scenario
- [ ] Fresh scenario concurrency check
- [ ] Same-module authentication; non-high confidence explicitly confirmed
- [ ] Correct response IDs and successful assertion rerun
- [ ] No automatic main merge or definition change
- [ ] No unauthenticated cases
- [ ] Scenario ID and merge guidance in report

## Required report

System/project/environment and their sources; operator and AI branch; unique scenarioId/folder/name; imported case/step IDs; authentication project/module/source-step provenance; evidence/probe summary; merge selection including **scenario IDs**, preferably related test-case IDs; registry upsert disclosure.
Never claim completion after wrong-project writes, invented IDs, missing mounting, hardcoded authentication or unprobed assertions.

## History and OpenAPI

History: [`CHANGELOG.md`](CHANGELOG.md). Backend endpoint definition changes/deletion + Issue tagging use `scripts/sync_openapi.js`, separately from scenario supplementation.
