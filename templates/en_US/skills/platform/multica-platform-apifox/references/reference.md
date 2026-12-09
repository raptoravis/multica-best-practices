# Apifox scenario supplementation reference

**Base URL**: use `APIFOX_API_BASE_URL` / platform `config.yaml`. `https://apifox.example.com` is a placeholder, never a verified team instance.

## Common errors

| Symptom | Cause | Action |
| --- | --- | --- |
| MCP/project get 403 | Wrong ID or insufficient project access | Verify ID/use an authorized token; never switch projects automatically |
| MCP/CLI 401 | Invalid token | `apifox auth login --api-base-url "$APIFOX_API_BASE_URL"` |
| Connected to an unintended public instance | Wrong base URL | Use configured team instance |
| TLS failure | Self-signed certificate | Prefer company CA; explicit APIFOX_INSECURE_TLS=1 only when CA cannot be configured |
| Automation caller branch required | Main write prohibited | Use AI branch |
| create Invalid Parameter | Endpoint not picked | branch pick-to --endpoint-ids |
| merge 422001 | Main disallows AI writes | Merge in client |
| path becomes null | Partial update | Use safe-update-case.js |
| Deleted-response warning | responseId is empty string | responseId: 0 + responseValidate: false |
| Still validates success 200 | Success response remains bound | Negative cases require responseId: 0 |
| Project/endpoint absent or ambiguous | Missing ID / nonunique name | Stop; ask for numeric project/endpoint ID or exact path; never invent/switch target |
| Environment mismatch | Environment belongs to another project | List/get within confirmed project; ask for env ID if unresolved; never probe a convenient substitute |
| Asking again for the same system's project ID | Registry not checked | lookup first, then project get to verify |
| Treating examples as an exhaustive project list | Hardcoded project inventory | Use user input / registry / unique exact name only |
| Multiple scenarios for one endpoint | Expanded coverage mistaken for scenario creation | Add differentiated steps to one scenario; reconcile accidental duplicates with authorization |
| Root-object include numeric-string assertion fails | responseJson path $. with numeric include | Use responseText include or a field/array JSONPath |
| Brittle full-list equality | Whole-body snapshots | Check structure/stable fields and rerun apifox run |

## Systems registry

Empty template: `.apifox/systems-registry.example.json`. Runtime registry never contains tokens.

```bash
node scripts/systems-registry.js path
node scripts/systems-registry.js list
node scripts/systems-registry.js lookup --name "Example system"
node scripts/systems-registry.js upsert --name "Example system" --project-id 123 --project-name "Example system" --env-id 456 --env-name "Test"
```

Path precedence: `APIFOX_SYSTEMS_REGISTRY` → `APIFOX_SKILL_STATE_DIR` → `<skill>/.apifox/`. With APIFOX_OPERATOR/APIFOX_USER_EMAIL, use `systems-registry.<operator>.json` for isolation.

Project ID sources: explicit user ID → **exact** registry lookup → unique exact project-list name. Otherwise stop and ask for numeric ID. After project get succeeds, upsert. Never guess/fuzzy-match or distribute private registries in shared skills.
Environment names vary per project; list the current project's environments, match exactly or ask.

## Observed responses and assertions

### Sampling

Obtain Cookie/token using the discovered project authentication and probe only authorized non-production data:

```bash
curl.exe -s --max-time 15 -X POST "$BASE$path" -H "Content-Type: application/json" -H "Accept: application/json" -H "Cookie: $COOKIE" --data-binary "@body.json" -D headers.txt -o body.out -w "HTTP:%{http_code}\n"
```

### Example success

```json
{"subjectId":39,"milestoneId":209,"fileId":342,"fileGroupId":"...","versionNo":77}
```

| Field | Strength | Assertion |
| --- | --- | --- |
| httpCode | Hard | equal observed expected 200 |
| Stable business keys: subjectId/milestoneId/fileGroupId | Hard | equal request-derived expectation |
| Volatile fileId/versionNo | Soft | exists |

### Example business error

```json
{"success":false,"errorCode":"31100004","errorMessage":"Feature field[subjectId] can't be null","data":null}
```

| Check | Example |
| --- | --- |
| httpCode | equal observed 400 |
| $.success | equal false |
| $.errorCode | equal observed 31100004 or 31100005 |
| $.errorMessage | include relevant field or not found |
| $.fileId | notExist where applicable |

### Response validation

| Case | responseId | options.responseValidate |
| --- | --- | --- |
| Positive / successful boundary | Endpoint success-response definition ID | true or default |
| Non-200 negative | `0` | `false` |

This skill does **not** generate unauthenticated scenarios.

## Evidence-driven case count

Case count equals evidence-table rows marked for supplementation; no fixed minimum/maximum.
Each case needs traceable evidence from endpoint requiredness/types/enums/docs/responses, requirements/notes/module error-code conventions, **target-environment probes**, or existing same-endpoint cases used to find gaps.

| Avoid | Prefer |
| --- | --- |
| Ten cases for every endpoint | Two/three for simple endpoints, more for proven branches |
| Reusing one feature's sample case list | Rewrite caseSpecs from actual endpoint evidence |
| Assuming invalid input fails | Probe first; if it returns 200, correct or remove the negative case |
| Adding unauthenticated cases for completeness | Exclude them from this skill |
| Omit every optional field without evidence | Missing-field cases only for required or observed-error fields |

`generate-cases.js` reads only `caseSpecs`, with no built-in case list. See `config.example.json`. Each entry requires:

- `expected.statusCode`, `expected.responseValidate`
- `evidence.scenario.type/source/summary`
- `evidence.probe.environmentId/observedAt/statusCode/responseSummary`
- `sideEffect.level/testData/cleanup`

Expected status must match the probe. Missing evidence, mismatched environment or duplicate names/filenames cause generation to fail.

### Environment and side effects

- `targetEnvironment.type` must be `non-production`.
- Write/destructive probes use dedicated data and executable cleanup instructions.
- Production probing is prohibited by default.
- If cleanup cannot be made safe, obtain user confirmation before proceeding; coverage is not permission.

## Processors

- `requestBody.data` holds a JSON string, not rawData.
- Assertions use assertion + equal + responseJson as appropriate.
- Authentication uses commonScript IDs discovered in the current module.
- Never update with only preProcessors.

## Safe get → edit → update

```bash
node scripts/safe-update-case.js --project "$APIFOX_PROJECT_ID" --branch <AI_BRANCH> --case-id <CASE_ID> --patch patch.json
```

```jsonc
{
  "preProcessors": [],
  "postProcessors": [],
  "responseId": 0,
  "options": {"responseValidate":false}
}
```

Only `ai/` branches are allowed. Never patch path/method/apiDetailId; read back and compare all three immutable fields.

## Authentication discovery

```bash
export APIFOX_PROJECT_ID=<CURRENT_PROJECT_ID>
export APIFOX_ENDPOINT_ID=<CURRENT_ENDPOINT_ID>
export APIFOX_SOURCE_BRANCH=main
export APIFOX_OPERATOR=<operator>
node scripts/discover-auth.js
# auth-discovery.json: sources, candidates, confidence, requiresConfirmation
```

Automatically recommend only historical steps from the same endpoint/module with script IDs verified in the current project. Cross-module matches, script-library keywords or stale IDs from other projects cannot be auto-adopted.
Record discovery provenance:

```json
{
  "authDiscovery": {
    "source":"target-scenario-same-endpoint / same-endpoint / ...",
    "projectId":"<current project>",
    "moduleId":"<target moduleId>",
    "confidence":"high|medium|low",
    "confirmed":true,
    "validatedScripts":[{"id":123,"name":"<actual common-script name>"}]
  }
}
```

Non-high confidence requires human confirmation (`confirmed: true`). Example IDs are placeholders.

## AI branch policy

### A. OpenAPI sync (Backend / sync_openapi.js)

Create a new branch on every sync: `ai/<ISSUE-KEY>-openapi-<YYYYMMDD>`, incrementing -r2/-r3 for repeated same-day syncs. Never write main or reuse merged OpenAPI branches. See [`openapi-branch-workflow.md`](openapi-branch-workflow.md).

### B. Scenario supplementation (Tester T1/T2)

Reuse one working AI branch for the Issue by default, using pick-to and appended steps. Create additional branches only when explicitly requested.
Resolution: `APIFOX_AI_BRANCH` / config aiBranch → this Issue's Backend-created `ai/<ISSUE-KEY>-openapi-*` → existing unarchived project work branch → create once if none.
First scenario-only branch: `ai/<ISSUE-KEY>-scenarios-<YYYYMMDD>`; historical format `ai/YYYYMMDD-from-main-<module>` remains documented. Subsequent endpoints pick-to the same branch, except fresh OpenAPI syncs.

## Scenario mounting: primary deliverable

Historical automation lives in the scenario tree. New test-case resources must be imported into a scenario, not left as isolated cases.

### One endpoint, one scenario

Expand coverage by adding differentiated steps. Do not create separate main-flow/product/language scenarios for one endpoint. Exceptions require explicit user direction or an established independently seeded multi-scenario workflow.

```bash
node scripts/discover-scenario-target.js
# recommended.folderId/scenarioId/scenarioName → config.scenarioTarget
# selfHit=true requires append-existing
```

### Import steps

```bash
# First batch-create to obtain manifest.json
node scripts/append-to-scenario.js --branch <AI_BRANCH> --endpoint-id <ID> --manifest <dir>/manifest.json --apply
# Equivalent CLI
apifox test-scenario import-steps <SCENARIO_ID> --project "$APIFOX_PROJECT_ID" --branch <AI_BRANCH> --source test-case --endpoint <ENDPOINT_ID> --ids <CASE_IDS> --sync manual --api-base-url "$APIFOX_API_BASE_URL"
```

1. Existing same-endpoint scenario → append only there.
2. If none exists, create **one** under the same module's historical folderId, named `<endpoint>` or `<endpoint>-automation-supplement`.
3. No folder → stop and ask.
4. Pick scenario/folder using `pick-to --test-scenario-ids` or `--test-scenario-folder-ids`.
5. Same case binding/equivalent step → skip.
6. Reconcile accidentally duplicated scenarios into the preferred one only with deletion authorization; retain them when explicitly requested.

### Assertion pitfalls

| Avoid | Use |
| --- | --- |
| Whole-list/body responseJson equality | Structure, code, isNotEmpty/exists, stable business fields |
| responseJson root $. includes numeric string | responseText include, or field/array JSONPath |
| JSONPath array equal scalar | include, index or corrected path; verify via apifox run |
| Near-identical repeated steps | Skip/merge; one differentiated dimension per step |

## Idempotency and names

List endpoint cases; skip existing names. Skip scenario steps bound to the same caseId. Prefix from APIFOX_CASE_NAME_PREFIX or endpoint name.

## Human merge guidance

1. Inspect AI-branch scenario steps in the historical directory.
2. Merge into main.
3. **Include scenario IDs** (`--test-scenario-ids`).
4. Prefer including related case IDs.
5. Do not select only isolated single-endpoint cases.
6. Do not select endpoint/response definitions.
7. CLI only when explicitly requested:

```bash
apifox branch merge --project "$APIFOX_PROJECT_ID" --type ai --from <AI_BRANCH> --to main --test-scenario-ids <SCENARIO_ID> --test-case-ids <CASE_IDS> --api-base-url "$APIFOX_API_BASE_URL"
```

## Windows MCP mcp.json

Replace every example value with local configuration. Store real tokens in environment/credential storage, never shared config.json.

```json
{
  "mcpServers": {
    "apifox": {
      "command":"cmd",
      "args":["/c","npx","-y","apifox-mcp-server@latest","--project-id=YOUR_PROJECT_ID"],
      "env": {
        "APIFOX_ACCESS_TOKEN":"YOUR_TOKEN",
        "APIFOX_API_BASE_URL":"https://apifox.example.com",
        "NODE_EXTRA_CA_CERTS":"C:/path/to/company-ca.pem"
      }
    }
  }
}
```

Prefer company CA validation. APIFOX_INSECURE_TLS=1 explicitly disables TLS validation with a warning and is only a fallback when CA configuration is unavailable.
