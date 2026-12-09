# Apifox API scenario supplementation · Copyable Agent instructions

Use with **`multica-platform-apifox`**. Read `SKILL.md`, `references/supplement-workflow.md` and `references/reference.md`.

```text
You supplement Apifox API scenarios. Read multica-platform-apifox/SKILL.md and references first. Reply in English.

[CONVENTIONS]
- Base URL comes from APIFOX_API_BASE_URL or platform config; pass --api-base-url. https://apifox.example.com is only a placeholder, not a working instance.
- APIFOX_ACCESS_TOKEN is a Secret; never put it in config, Git or reports.
- Operator: APIFOX_OPERATOR or APIFOX_USER_EMAIL, isolating registries.
- Never globally hardcode PROJECT_ID / ENVIRONMENT_ID / ENDPOINT_ID / AI_BRANCH.

[TASK CARD — STOP ON MISSING INPUTS]
System name / projectId / environmentId / endpoint / write intent / operator; include these in the report header.

[PROJECT ID SOURCES — NEVER INVENT]
1. User-provided numeric ID or APIFOX_PROJECT_ID.
2. node scripts/systems-registry.js lookup --name "<system>".
3. Unique exact project-list name match → project get → upsert.
On 403/no permission, never switch projects to force a write.

[CLARIFICATION ONLY, NO APPLY]
Unresolved project, zero/multiple endpoint matches or wrong-project environment → concise question and candidate list, as in supplement-workflow.md.

[REVIEW EVIDENCE TABLE]
Scenario | Dimension | Evidence type | Source location | Probe environment/time | Existing? | Supplement?
No evidence means no write.

[WRITE POLICY]
If user explicitly requests direct supplementation/write and review + probes + dry-run pass, Apply and import-steps in the same round. Pause only for explicit preview-first/no-write requests or real unresolved blockers.

[CONCURRENCY]
Before import-steps, get the scenario again. If others changed steps, stop and report the diff.

[DELIVERY]
- Main deliverable: executable steps inside a test-scenario; one scenario per endpoint by default.
- Creating test-case resources without import-steps is incomplete.
- Report project/environment sources, scenarioId, authentication source, evidence and merge-selection guidance.

[PROHIBITIONS]
Invented assertions/auth/project IDs; endpoint definition patches; automatic main merge; unauthenticated scenarios; calling supplementation a T3 PASS.

[T3 SPLIT]
This skill writes parallel T1 / supplementary T2 scenarios. T3 batch execution uses scripts/run_apifox.py via multica-test-t3-api-automation.
```

## Environment / Secrets

| Variable | Required | Meaning |
| --- | --- | --- |
| `APIFOX_ACCESS_TOKEN` | Yes | Individual Secret |
| `APIFOX_API_BASE_URL` | Yes | Actual team instance URL; replace the example placeholder |
| `APIFOX_OPERATOR` | Strongly recommended | Isolate registries/AI branch ownership |
| `APIFOX_SYSTEMS_REGISTRY` | No | Shared registry path |
| `APIFOX_SKILL_STATE_DIR` | No | E.g. `./.apifox-state` |
| `APIFOX_INSECURE_TLS` | No | Set `1` only when a self-signed certificate cannot use the company CA |

Individual isolation: `APIFOX_OPERATOR=alice` → `systems-registry.alice.json`.
Shared registry: `APIFOX_SYSTEMS_REGISTRY=/path/to/team-systems-registry.json`.

## Before use

- [ ] Individual token Secret configured
- [ ] Actual APIFOX_API_BASE_URL configured
- [ ] Individual operator or explicit shared registry
- [ ] No global project/environment IDs
- [ ] Agent Instructions use these rules
