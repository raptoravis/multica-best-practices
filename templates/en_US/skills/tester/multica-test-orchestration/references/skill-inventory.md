# Tester skill cross-reference

> Multica binds skills by name. Source packages are grouped under `templates/en_US/skills/`; retired Squad names below are historical mappings only.
> Never hardcode old `*-squad` names or local absolute paths in Agent instructions; reference `multica-*` skill names only.

## Mount order (@Tester)

1. **`multica-test-orchestration`** — Cross-stage orchestration (preferred)
2. Read phase-specific subskills (table below)
3. Subskills declare platform/reviewer dependencies in `metadata.orchestrates`

## Phase → skill (historical Squad mapping)

| Phase | Current skill | Historical Squad | Notes |
| --- | --- | --- | --- |
| Orchestration | `multica-test-orchestration` | acceptance-verifier-squad | Routing, gates, skill-inventory |
| T1 design | `multica-test-t1-design` | test-case-generator-squad + ac-design-trace-squad | Content and scripts together |
| T1 review | `multica-review-test` | test-case-review-squad | reviewer/; review only, no import |
| T1 KB | `multica-platform-knowledge-base` | Optional team knowledge-base platform | platform/ |
| T1/T2 Apifox writes | `multica-platform-apifox` | apifox-test-case-supplement-squad | Scenario supplementation, not T3 batch execution |
| T2 | `multica-test-t2-coverage` | ac-coverage-t2-squad | Gap assessment |
| T3 UI | `multica-test-t3-ui-automation` | functional-ui-auto-squad | pytest UI |
| T3 API | `multica-test-t3-api-automation` | software-development | Orchestration + validation |
| T3 batch CLI | `multica-platform-apifox` | Historical automation CLI | `run_apifox.py` |

## Historical Squad files → current references (T1 / Apifox / Review)

| Historical generator/review/Apifox path | Current path |
| --- | --- |
| `test-case-generator-squad/SKILL.md` Step 0.5 | `multica-test-t1-design/references/generation-workflow.md` |
| `…/SKILL.md` Output Format | `…/references/output-format.md` |
| `…/SKILL.md` Executability/permissions | `…/references/executability-and-permissions.md` |
| `…/SKILL.md` Dimensions/size | `…/references/coverage-dimensions.md` |
| `…/references/coverage-checklist.md` | `…/references/coverage-checklist.md`(same version) |
| `…/references/test-case-template.md` | `…/references/test-case-template.md`(same version) |
| `…/references/data-sources.md` | `…/references/data-sources.md` + platform skills |
| `…/MULTICA.md` | `…/references/agent-instructions.md` |
| `…/scripts/*` | `…/scripts/*`(fetch moved to platform) |
| `ac-design-trace-squad/SKILL.md` | `…/references/design-trace.md` |
| `test-case-review-squad/checklist.md` | `multica-review-test/checklist.md` |
| `test-case-review-squad/AGENT_INSTRUCTIONS.md` | `multica-review-test/references/agent-instructions.md` |
| `apifox-test-case-supplement-squad/SKILL.md` | `multica-platform-apifox/references/supplement-workflow.md` |
| `…/reference.md` | `…/references/reference.md` |
| `…/MULTICA.md` | `…/references/agent-instructions.md` |
| `…/CHANGELOG.md` | `…/references/CHANGELOG.md` |
| `Optional team knowledge-base platform/SKILL.md` | `multica-platform-knowledge-base/SKILL.md` |

## Key T1 references

| File | Purpose |
| --- | --- |
| `multica-test-t1-design/references/generation-workflow.md` | Two phases, passphrase, test-management platform, Step 0.5 |
| `multica-test-t1-design/references/output-format.md` | 1:1 JSON and coverage self-check |
| `multica-test-t1-design/references/executability-and-permissions.md` | Permission discovery order and executability checks |
| `multica-test-t1-design/references/coverage-dimensions.md` | Dimensions and size |
| `multica-test-t1-design/references/multimodal-content.md` | HTML/images |
| `multica-review-test/checklist.md` | Review checklist |

## Do not mix responsibilities

- T1 import: only Tester executes the team-supplied `import_to_tracker.py` after a human passphrase. The public `multica-test-t1-design` package provides the import contract, not a platform-specific adapter.
- T1 review: **only** `multica-review-test` (TestReviewer; never imports).
- T3 UI: never use xmind-ui-automation / playwright.git.
- Apifox base URL: use the configuration and environment variables of `multica-platform-apifox`; public templates do not bind a private instance or public service.
- Never mount old Squad names without a `multica-` prefix, such as `test-case-generator-squad`.

## Agent instruction entry points

| Skill | Copyable instructions |
| --- | --- |
| Orchestration | `multica-test-orchestration/references/agent-instructions.md` |
| T1 | `multica-test-t1-design/references/agent-instructions.md` |
| Review | `multica-review-test/references/agent-instructions.md` |
| Apifox supplementation | `multica-platform-apifox/references/agent-instructions.md` + `supplement-workflow.md` |
