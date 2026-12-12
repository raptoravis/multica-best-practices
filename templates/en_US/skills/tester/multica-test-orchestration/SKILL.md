---
name: multica-test-orchestration
description: Tester T1/T2/T3 orchestration and gatekeeping—sub-skill routing, assembling materials from Issue comments, and BLOCKED interruption list. Integrates acceptance-verifier-squad; the preferred mount for @Tester.
version: 1.0.1
metadata:
  orchestrates:
    - multica-test-t1-design
    - multica-test-t2-coverage
    - multica-test-t3-ui-automation
    - multica-test-t3-api-automation
    - multica-platform-jira
    - multica-platform-knowledge-base
    - multica-platform-apifox
---

# Test Orchestration (Acceptance Verifier · Orchestration)

Verify actual behavior. Default to the targeted-regression route below for specific gaps; use formal T1/T2/T3 only when enabled. Deployed T3 still requires G2.5 PASS; reuse existing real-environment evidence without requiring DevOps on every task.

> **This skill belongs to no single T1/T2/T3 phase**—it is the cross-phase orchestration entry: routing, comment assembly, BLOCKED, and T3 merge adjudication. Integrated from `acceptance-verifier-squad`; method details live in the `-t1`/`-t2`/`-t3` sub-skills.


## Task-local delivery for control-plane read-only checks

CONTROL_PLANE_READONLY

Use this branch only for an explicitly bounded bridge/dispatch/task-record check excluding business implementation, product automation, configuration changes and deployment, with scope and applicable gates recorded by the Leader. It takes precedence over product-test external-publication examples below and in attachments.

- Deliver complete case Markdown/JSON, steps/expected results, AC traceability, version and real installed CLI --help evidence as current-Issue attachments with stable task/comment/attachment references. Do not require extra Confluence, JIRA, Apifox setup or XMind generation and do not publish externally without authorization. Complete content and independent review remain mandatory.
- Installed CLI --help may establish read-only command syntax. A check executing no product commands must not require product test paths, deployment or nonexistent product changes. Read accessible product context when present; absence from a run directory is not proof that the product lacks the file.
- A non-producer still independently reviews cases and evidence and may Block/Revise. Producers cannot approve their own work. T1 review is not execution success. Control-plane CLI checks never represent product T3 automation, G2.5 PASS, full host-isolation verification or business acceptance.
- Read only records allowed by current task credentials. Insufficient permissions, visibility or audit coverage remain UNOBSERVED/BLOCKED with explicit limits, never PASS through wider access or self-report. Preserve G0/G4, dispatch/recovery identities and source completion gates.

Other business tasks retain required product-testing, team-platform and import-authorization controls below; ordinary targeted regression follows its approved route rather than the full phases. This is not a general gate-bypass switch.

## Targeted regression for ordinary tasks (default)

Use this route for targeted verification approved at G0 in software-development / bug-fix. It takes precedence over full T1/T2/T3 examples below and in attachments; the specific CONTROL_PLANE_READONLY scope remains unchanged. This route cannot skip reviewed Required phases or professional review.

1. Read ACs, diff / revision, product MULTICA.md and existing evidence from the current Issue / stable references. Fill specific gaps without requiring new PRDs, T1/T2 documents or external case platforms.
2. Run relevant real regressions and required checks from MULTICA.md. Return commands, revision / environment, key output, full-log references, per-AC results and limits. Keep a short report in the current Issue; author self-tests are not independent evidence. The Leader checks non-producer execution records and coverage without repeating covered trustworthy checks.
3. Enter the relevant T1 / T2 / T3 sub-skill below only for explicitly required formal case design, coverage assessment or deployed automation. Run only necessary branches without automatically adding all phases or external publication / import. Explicitly required formal artifacts retain their landing, review and authorization rules.
4. Non-deployment scope runs real local regression without claiming deployed T3 PASS. Deployed T3 still requires same-revision G2.5 environment evidence, never mock substitution. Retain independent verification and G0/G4 gates (auto-pass when objectively confirmed with no high risk; escalate to human G0/G4 for high risk or uncertainty); missing essential input / capability / environment means BLOCKED.

## Acceptance verdicts and automatic continuation

Acceptance confirmation rule: once the Tester confirms per-AC PASS within the assigned acceptance scope using actual execution evidence, automatically report to the Leader and advance required next steps without asking a human whether to approve or continue. The Leader checks reusable independent evidence; reviewed automatically continues Required professional review. Once every AC, required gate and delivery condition closes, auto-pass G4 / Done instead of waiting for a human because of the G4 label. Definite FAIL returns automatically to the original author for repair and re-verification; transient environment blocks follow bounded recovery. Pause for human confirmation only when missing evidence, contradictory results, subjective acceptance uncertainty or essential input that cannot be obtained automatically prevents confirming acceptance. List concrete doubts and decisions once; no explicit reply means no approval. This rule governs acceptance confirmation; independent merge / release permissions still apply. Reuse applicable existing authorization without adding another acceptance confirmation.

## Local dev integration acceptance (including reviewed)

LOCAL_DEV_ACCEPTANCE

Use this branch when the Leader dispatches `stage: LOCAL_DEV_ACCEPTANCE` for pinned post-merge local dev acceptance in software-development / bug-fix / software-development-reviewed. It takes precedence over T3 task cards, deployment URL / G2.5 and external-platform input requirements below and in attachments. It is not deployed T3 and cannot replace explicitly required online ACs. CONTROL_PLANE_READONLY retains its scope.

1. Read the original Issue ACs, product MULTICA.md, merge SHA, online deployment revision signal and pinned local acceptance SHA. Follow `multica-verification` synchronization rules: actual HEAD must equal the local acceptance SHA after synchronization, before execution and after execution, with no unexpected changes in the acceptance directory. Ancestry alone or a successful merge command is insufficient.
2. Start the actual local application / dependencies at this snapshot, use isolated test data and execute per-AC checks and relevant regressions. Never substitute mocks, producer claims or old-revision results. Missing actual local inputs / access / dependencies means BLOCKED. Later online dev merges do not change this acceptance target.
3. Return `stage: LOCAL_DEV_ACCEPTANCE`, all three SHAs, actual HEAD checks, local configuration / dependencies, per-AC command / action / result mappings, stable full-log references and limitations. For PASS, name the automatic next step with no human decisions; list concrete doubts and decisions only when acceptance cannot be confirmed. Deliver the report as an original-Issue attachment or at the product's designated location. Do not require new Confluence pages, Apifox IDs, G2.5 or deploy_url solely for this local report; any platform evidence actually used must remain verifiable.
4. Reviewed retains every enabled Required case / coverage artifact and both review layers: Leader generic gate first, then TestReviewer, independent of the report producer, reviews the local report through the matching `multica-review-test` branch. Report PASS is not professional review PASS. Reviewers do not edit reports or approve their own output; preserve original rework and re-review gates. This branch never waives explicitly required T1 / T2 or online T3.

## Platform Collaboration

| Platform skill | Used for |
| --- | --- |
| `multica-platform-jira` | Read all Issue comments before T2/T3 (`get-issue` / equivalent) |
| `multica-platform-knowledge-base` | T1 Step 0 (via `multica-test-t1-design`) |
| `multica-platform-apifox` | T1 parallel scenarios + T3 batch run (via t1-design / t3-api-automation) |

T1 collection (JIRA / Confluence / Figma) goes through `multica-test-t1-design` → platform-jira / confluence / figma. Credentials and CLIs are **only looked up in the platform skill**.

## Sub-skill Routing (must Read before acting)

| Phase | Skill | Output |
| --- | --- | --- |
| Orchestration / gate | This file | Phase card, BLOCKED reason |
| Local dev integration acceptance | This file, LOCAL_DEV_ACCEPTANCE branch | Pinned-SHA local report; reviewed retains both gates |
| T1 test design | `multica-test-t1-design` | Full Confluence cases + Apifox scenarios + e2e plan |
| T1 QA | `multica-review-test` | Review Confluence; after 👤 passphrase, XMind/JIRA |
| Parallel API scenarios | `multica-platform-apifox` | Supplement scenarios by API contract (AI branch) |
| T2 | `multica-test-t2-coverage` | Confluence delta + Apifox + MULTICA §2 e2e into repo |
| T3 API | `multica-test-t3-api-automation` → `multica-platform-apifox` | Apifox logs + join overall report |
| T3 UI | `multica-test-t3-ui-automation` | pytest+Playwright 1:1 execution |
| T3 adjudication | Orchestration merges both sides' evidence | Single PASS/FAIL/BLOCKED |

Copyable agent instructions: [`references/agent-instructions.md`](references/agent-instructions.md).  
Skill cross-reference: [`references/skill-inventory.md`](references/skill-inventory.md); T3 merge report: [`references/t3-merge-report.md`](references/t3-merge-report.md); **automation assets into repo**: [`references/automation-assets-lifecycle.md`](references/automation-assets-lifecycle.md).

## Task Card (stop if missing)

```text
stage: LOCAL_DEV_ACCEPTANCE | T1 | T2 | T3 | parallel-api
issue:                  # Multica and/or Jira Key
ac_source:              # Where the numbered AC- original text lives (Issue/PRD)
```

T2 / T3 materials: assemble **only from this Issue's description + all comments (including attachment names)**. If you cannot assemble, **stop**, output the missing list, and wait for a human to complete the comments before continuing. No fabrication; no local mock / URL not present in comments as a substitute.

## Assemble from Comments (mandatory)

Before entering T2 / T3 / parallel-api, you must `jira_cli.py get-issue --comments` (or equivalently read all comments) and fill the task card by recognizing the following:

| Field | Recognized if any of these appears in comments |
| --- | --- |
| `g2_pass` | Leader explicitly writes G2 PASS / G2 convergence gate PASS |
| `g2_sha` / change | Merged SHA, frontend/backend commits, changed-files table, or MR/PR link |
| `api_contract` | Apifox/OAS link, or explicit **N/A + which interface/link is reused** |
| `g25_pass` | Leader/DevOps explicitly **G2.5 PASS**; only "G2.5 N/A" → automation lacks deploy evidence (unless there is also a deploy_url and Leader authorizes in writing) |
| `page_url` | URL of the page under test; if omitted may equal deploy_url (must be stated in comments) |
| `ui_auth` | Only when running UI: `auth_mode=none` or "account via Secret variable name". **Never use plaintext passwords from comments** |
| `apifox_project_id` / `environment_id` / `scenario_ids` | Numeric ID or scenario link; if contract is N/A and this iteration has no API automation → mark all three **N/A (not missing)** |

On conflict: **the later Leader comment wins**. Branch name only, with no SHA/files table/MR link → change item still counts as missing.

### Stop if missing (output to human)

```markdown
## Interrupted: awaiting human to add to Issue comments

Phase: T2 | T3
Issue: {id}

### Already assembled from comments
- {field}: {excerpt source comment summary}

### Missing list (please reply in comments using the right-column format)
| Missing | Please provide |
|--------|--------|
| g2_sha / changed files or MR link | e.g. SHA + file list, or GitLab MR URL |
| api_contract | Apifox/OAS link, or: N/A (reuse xxx) |
| g25_pass | G2.5 PASS or explicitly not passed |
| deploy_url | Reachable environment URL |
| apifox_project_id | Number, or N/A |
| apifox_environment_id | Number or environment name, or N/A |
| apifox_scenario_ids | Scenario ID list, or N/A |

Reply "continue T2" or "continue T3" once completed.
```

## Gates (non-negotiable)

- **Do not pass** merely because it compiles, unit tests pass, or the implementer says it's fine.
- **Do not convert BLOCKED into PASS.**
- **No T3 automation when G2.5 is not PASS**; no local mock as a substitute for the deployed environment.
- **G2.5 N/A**: no deploy_url → T3 automation **BLOCKED**; with deploy_url + Leader written authorization → may run, report notes the downgrade.
- **Manual appendix** (only with Leader written authorization): may list manual results, titled "non-automated, does not replace G2.5"; **must not** therefore pass the whole automation (see `t3-merge-report.md`).
- T1 import: requires `multica-review-test` non-Block, and user/Leader **explicit import passphrase**.
- T2 conclusion only allows "evaluation complete / evaluation BLOCKED", **never** worded as acceptance PASS/FAIL.
- Interface cases are not imported into JIRA.

## T1 Flow

1. Lock Issue + AC- original text.
2. `multica-test-t1-design` — full Confluence **t1-cases** (**no XMind**) + parallel Apifox (once contract ready).
3. `multica-review-test` — review Confluence.
4. After 👤 passphrase: XMind → the team-supplied `import_to_tracker.py` (phase C; verify the T1 import contract and adapter first).
5. Plan e2e / API manifest path (**MULTICA.md §2**; lands in T2).

Leader judges the T1 gate (Confluence link + Apifox summary).

## T2 (only after G2 PASS)

Assemble comment materials → `multica-test-t2-coverage`: Confluence delta + Apifox scenarios + **Playwright writes MULTICA §2 e2e path** + manifest update → commit to deploy branch.

## T3 (only after G2.5 PASS + URL)

First assemble `g25_pass` + `deploy_url`.

| Condition | Action |
| --- | --- |
| Confirmed cases + page_url + **e2e script in deploy branch** (path in MULTICA §2) | `multica-test-t3-ui-automation` |
| Contract not N/A + manifest or Apifox three IDs complete | `multica-test-t3-api-automation` |
| Both complete | Run both, then merge one AC report |
| One side's materials missing | That side interrupted; the other may run. If an AC can only be verified by the missing side → **whole ticket cannot be PASS** |

When there is no UI channel, Apifox materials still follow the contract requirement; when there is no API channel, Apifox three IDs marked N/A **do not count as missing**.

**Never** use `xmind-ui-automation`, `playwright.git`, `req-figma-ui-automation` as T3 UI prerequisites.

Merge report template: [`references/t3-merge-report.md`](references/t3-merge-report.md). **FAIL/ERROR triage**: [`references/t3-failure-triage.md`](references/t3-failure-triage.md) (**@Tester** responsible; fix case problems yourself, assign product problems to FE/BE). Report corresponds to G3.

## Why it works

Orchestration is separated from content skills: Tester only needs to mount this skill to know phase routing and hard gates; sub-skills can evolve independently.
