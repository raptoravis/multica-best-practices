---
name: multica-review-test
description: Test-artifact dedicated review framework. Called by TestReviewer to professionally analyze Tester's cases/report/coverage doc (coverage depth/acceptance mapping/coverage reasonableness/conclusion truth/contract consistency), output PASS/FAIL/BLOCKED + fix list, report to Leader.
---

# Test Artifact Professional Review (TestReviewer)


Structured professional review framework for **test artifacts (functional/API cases, test report, coverage doc)**. Called by `TestReviewer`; reviews the links `Tester` returns via `multica-test-orchestration` (case set / report), plus acceptance + related implementation change links Leader passes.


## Task-local delivery for control-plane read-only checks

CONTROL_PLANE_READONLY

Use this branch only for an explicitly bounded bridge/dispatch/task-record check excluding business implementation, product automation, configuration changes and deployment, with scope and applicable gates recorded by the Leader. It takes precedence over product-test external-publication examples below and in attachments.

- Deliver complete case Markdown/JSON, steps/expected results, AC traceability, version and real installed CLI --help evidence as current-Issue attachments with stable task/comment/attachment references. Do not require extra Confluence, JIRA, Apifox setup or XMind generation and do not publish externally without authorization. Complete content and independent review remain mandatory.
- Installed CLI --help may establish read-only command syntax. A check executing no product commands must not require product test paths, deployment or nonexistent product changes. Read accessible product context when present; absence from a run directory is not proof that the product lacks the file.
- A non-producer still independently reviews cases and evidence and may Block/Revise. Producers cannot approve their own work. T1 review is not execution success. Control-plane CLI checks never represent product T3 automation, G2.5 PASS, full host-isolation verification or business acceptance.
- Read only records allowed by current task credentials. Insufficient permissions, visibility or audit coverage remain UNOBSERVED/BLOCKED with explicit limits, never PASS through wider access or self-report. Preserve G0/G4, dispatch/recovery identities and source completion gates.

Other business tasks retain the product-testing, team-platform and import-authorization rules below; this is not a general gate-bypass switch.

## Acceptance verdicts and automatic continuation

Acceptance confirmation rule: once the Tester confirms per-AC PASS within the assigned acceptance scope using actual execution evidence, automatically report to the Leader and advance required next steps without asking a human whether to approve or continue. The Leader checks reusable independent evidence; reviewed automatically continues Required professional review. Once every AC, required gate and delivery condition closes, auto-pass G4 / Done instead of waiting for a human because of the G4 label. Definite FAIL returns automatically to the original author for repair and re-verification; transient environment blocks follow bounded recovery. Pause for human confirmation only when missing evidence, contradictory results, subjective acceptance uncertainty or essential input that cannot be obtained automatically prevents confirming acceptance. List concrete doubts and decisions once; no explicit reply means no approval. This rule governs acceptance confirmation; independent merge / release permissions still apply. Reuse applicable existing authorization without adding another acceptance confirmation.

## Local dev integration report review (including reviewed)

LOCAL_DEV_ACCEPTANCE

For `stage: LOCAL_DEV_ACCEPTANCE`, review the synchronized pinned local dev report through this branch. It takes precedence over T1 case-input rules and T3 G2.5 / deploy_url / UI mapping / Apifox report requirements below and in attachments. Never misroute a local report to T1 or online T3.

- Required inputs: the Leader's passed generic gate, original Issue ACs, stable report and actual execution-log references, merge / online deployed / local acceptance SHAs, actual HEAD after synchronization and before / after execution, local application / dependency / isolated-data configuration and per-AC coverage. Missing materials means BLOCKED, not a request for unrelated online releases.
- Verify conclusions come from actual local execution at the pinned SHA, HEAD matches throughout, every AC has sufficient evidence, and boundary / exception / regression coverage fits the risk. Mere target-commit inclusion or producer claims are insufficient; never approve local evidence as online T3 PASS.
- Retain reviewed ordering: after Leader generic gate PASS, TestReviewer independently reviews the report and is not its producer. Never replace the generic gate, waive enabled Required T1 / T2 or explicit online ACs, edit reports or repair the author's work.
- Return `stage: LOCAL_DEV_ACCEPTANCE`, PASS / FAIL / BLOCKED, per-AC coverage and evidence, each blocking item's rationale / location / fix direction, previous fix-list verification and round count to the Leader. PASS requires no evidence gaps; return rework to the original author, at most 3 rounds per artifact. This report requires no XMind, JIRA import or T1 human import passphrase.

## When to use
- TestReviewer receives a "review test artifact" dispatch from Leader (case review / report review both apply).
- Entering a re-review round after test-artifact changes (check previous round's fix list item by item).

| Phase | Reviewed object | Verdict model |
| --- | --- | --- |
| **LOCAL_DEV_ACCEPTANCE** | Pinned-SHA actual local report, per-AC results / logs, actual HEAD checks | **PASS / FAIL / BLOCKED** (independent review after Leader generic gate) |
| **T1 Phase A** | Full Confluence `t1-cases.md` + `test_cases.json` + design trace (no XMind in Phase A) | **Block / Revise / Pass** |
| **T2** | `multica-test-t2-coverage` output | Assessment complete / Assessment BLOCKED |
| **T3** | Merged report + UI mapping + Apifox JSON | **PASS / FAIL / BLOCKED** (Leader gate style) |

## Review dimensions (conclusion per item)
1. **Coverage depth**: normal / boundary / exception / permission / compatibility paths covered.
2. **Acceptance mapping**: every AC- backed by an executable case.
3. **Coverage reasonableness**: metrics truly reflect risk points, no hiding critical uncovered paths.
4. **Conclusion truth**: pass/fail based on real execution evidence, defects reproducible.
5. **Contract consistency**: case params, assertions aligned with BackendDev contract.

## Output format
```
【Test Artifact Review】<test link>
Conclusion: PASS / FAIL / BLOCKED
Blocking items (required on FAIL, each: rationale / involved point / fix direction):
- ...
Suggestions (non-blocking):
- ...
Previous fix-list check (re-review): resolved X / unresolved Y
Round: N / 3
```
Conclusion + fix list **reported to Leader**; don't modify cases or notify Tester yourself.

## Boundaries
- Review only test artifacts, not architecture, requirements, UI, frontend/backend implementation, or code unit tests.
- Don't replace Leader's generic gate (multica-verification skill).
- Implementation-layer quality goes to the matching dedicated Reviewer; you own test-artifact professionalism.
- Still FAIL at round 3 → mark "escalate to human", hand to Leader, stop looping.
