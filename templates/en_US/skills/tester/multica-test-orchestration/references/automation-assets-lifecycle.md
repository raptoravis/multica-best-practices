# Automation asset lifecycle (Apifox + Playwright + Git)

Companion to the repository's test-automation-in-repo guide. @Tester accumulates assets in T1/T2 and executes them in T3.

## Overview

```text
T1  Full Confluence cases + Apifox scenarios (parallel with contracts)
    ↓ human review + passphrase
    XMind → test-management platform (optional)
T2  Confluence increments + Apifox additions + E2E skeletons at MULTICA §2 paths
T3  Run Apifox CLI + pytest against deployment (e2e_dir from MULTICA)
    → authorized fixes committed on deploy branch
```

## Apifox (API)

| Stage | Action |
| --- | --- |
| Parallel T1 | After API publication, read `openapi.json` / Confluence contract, then use `multica-platform-apifox` on an **AI branch**; see its openapi-branch-workflow.md |
| T2 | Add endpoint scenarios from the supplement list; update `tests/api/<ISSUE-KEY>/manifest.json` |
| T3 | `multica-test-t3-api-automation` → `run_apifox.py`; scenarioIds come from manifest or Issue comments |

Never import API cases into JIRA. Primary executable steps belong in Apifox.

## Playwright (UI)

| Stage | Action |
| --- | --- |
| T1 | Document CASE-ID, steps and expectations in Confluence; **no scripts** |
| T2 | For mandatory automation cases, create `{e2e_dir}/test_{case_id}.py` skeletons; locators may be TODO, but unresolved TODOs block T3 |
| T3 | Run `pytest {e2e_dir}/` against deploy_url; on FAIL use t3-failure-triage, then commit authorized script fixes |

Follow `multica-test-t3-ui-automation/references/framework-template.md`. The target directory is the **MULTICA.md §2 UI E2E path**; do not create a new temporary directory for every task.

## Git integration

- Paths: each repository's root **MULTICA.md §2**; read each when repositories are split
- Branch: same Issue deploy branch; commit before G2 when authorized
- Commit E2E scripts and manifests; never `.env`

## Confluence and XMind

| Phase | XMind |
| --- | --- |
| T1/T2 Phase A | **Do not generate** |
| Phase C after human passphrase | `generate_xmind.py` → team-provided `import_to_tracker.py` |

Confluence is the **review/collaboration master**. JSON may be a generation/import working file and need not be presented as an external deliverable.
