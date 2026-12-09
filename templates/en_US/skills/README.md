# Skills inventory (en_US)

There are **29 shared skills** grouped by role. A skill is a subdirectory containing `SKILL.md`; its `name` is the binding key. Role directories are storage groups, independent of the four capability layers.

**Translation status:** all 29 skill packages include every Chinese-source supporting file, with translated English Markdown. Non-Markdown scripts/configuration are byte-identical across languages; the approval passphrase and serialized coverage enums retain their exact protocol values. Import packages only the selected tree, without merging languages. `scripts/check_docs.py` checks asset parity and English prose. Complete packages do not establish live platform validation; see [ROADMAP](../../../ROADMAP.md).

The experimental host skills `multica-setup` and `multica-create-issue` are outside this inventory and default Squad bindings. `multica-create-issue` also has a portable mirror-intake branch bound only to the private mirror-intake Agent (`PrivateIntake`) during explicit bridge setup. See [getting started](../../../GET-STARTED.en.md).

## Platform (6)

Only this layer implements external platform connections and credential handling. Real settings remain local; the repository ships placeholders.

| Skill | Purpose |
| --- | --- |
| `multica-platform-confluence` | Read pages and publish requirement/design documents |
| `multica-platform-jira` | Read Issues/upstream links and write artifact references/workflow updates |
| `multica-platform-jenkins` | Discover build parameters, trigger jobs and read results/logs |
| `multica-platform-apifox` | Synchronize OpenAPI, supplement scenarios and execute batches |
| `multica-platform-figma` | Read file metadata and design context |
| `multica-platform-knowledge-base` | Query the team's knowledge-base bridge |

## Orchestration (7)

Call platform skills by name, land artifacts and return stable references.

| Skill | Purpose |
| --- | --- |
| `multica-pm-artifact-publish` | Publish PRD/requirements |
| `multica-artifact-architect` | Publish technical design |
| `multica-artifact-backend` | Publish API contracts |
| `multica-design-ui-impl` | Land UI specifications/design references |
| `multica-artifact-frontend` | Publish frontend implementation notes |
| `multica-artifact-cicd-sync` | Coordinate CI/CD after G2 and return deployment evidence |
| `multica-test-orchestration` | Route T1/T2/T3 testing and assemble reports |

## Content (8)

| Skill | Purpose |
| --- | --- |
| `multica-pm-requirement-spec` | Structure requirements into a numbered PRD |
| `multica-technical-design` | Define the technical design and verification plan |
| `multica-backend-impl` | Contract-first backend implementation and TDD |
| `multica-frontend-impl` | Complete frontend behavior and states |
| `multica-test-t1-design` | Traceable functional test cases |
| `multica-test-t2-coverage` | Evaluate coverage against cases and implementation changes |
| `multica-test-t3-ui-automation` | UI automation with one test per case |
| `multica-test-t3-api-automation` | Execute API automation batches |

## Review and independent verification (7)

| Skill | Purpose |
| --- | --- |
| `multica-review-product` | Product value, logic and clarity |
| `multica-review-architect` | Architecture coverage and blockers |
| `multica-review-designer` | UI/interaction alignment |
| `multica-review-frontend` | Frontend boundaries, types, impact and tests |
| `multica-review-backend` | API contracts, errors and compatibility |
| `multica-review-test` | Executable cases and evidenced coverage |
| `multica-verification` | Independent generic gates run by Leader/CI |

## Tooling (1)

| Skill | Purpose |
| --- | --- |
| `multica-manage-skills` | Query Multica workspace/Agent activity and statistics |

## Binding and use

Copy the complete skill directory or import through the [sync helpers](../../../scripts/multica-sync/README.md). Install each skill's declared dependencies separately; the sync helpers' Python 3.9+ / stdlib-only requirement does not apply to every skill implementation. Configure only platforms needed by the selected workflow. Environment variable names and loading behavior follow the actual platform entry point; never place credential values in Instructions.

Bindings follow the [role matrix](../../../docs/en_US/role-skills-architecture.md). Preserve G0/G4 gates (auto-pass when objectively confirmed with no real high risk; escalate to human for high risk, conflicts, or acceptance uncertainty), independent review, and the `multica-*` workflow boundary. A producer's self-check never replaces an independent gate.
