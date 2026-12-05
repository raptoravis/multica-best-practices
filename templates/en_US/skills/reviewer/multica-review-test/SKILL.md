---
name: multica-review-test
description: Test-artifact dedicated review framework. Called by TestReviewer to professionally analyze Tester's cases/report/coverage doc (coverage depth/acceptance mapping/coverage reasonableness/conclusion truth/contract consistency), output PASS/FAIL + fix list, report to Leader.
---

# Test Artifact Professional Review (TestReviewer)

> **Package status:** English supporting scripts/config/references are not yet fully mirrored from the Chinese source. Commands and structures below describe the adapter interface, not files guaranteed to be included in this English package. Import does not merge languages. Before execution, provide the complete source implementation or a validated team adapter. See the [inventory](../../README.md) and [ROADMAP](../../../../../ROADMAP.md).

Structured professional review framework for **test artifacts (functional/API cases, test report, coverage doc)**. Called by `TestReviewer`; reviews the links `Tester` returns via `multica-test-orchestration` (case set / report), plus acceptance + related implementation change links Leader passes.


## Task-local delivery for control-plane read-only checks

CONTROL_PLANE_READONLY_V1

Use this branch only for an explicitly bounded bridge/dispatch/task-record check excluding business implementation, product automation, configuration changes and deployment, with scope and applicable gates recorded by the Leader. It takes precedence over product-test external-publication examples below and in attachments.

- Deliver complete case Markdown/JSON, steps/expected results, AC traceability, version and real installed CLI --help evidence as current-Issue attachments with stable task/comment/attachment references. Do not require extra Confluence, JIRA, Apifox setup or XMind generation and do not publish externally without authorization. Complete content and independent review remain mandatory.
- Installed CLI --help may establish read-only command syntax. A check executing no product commands must not require product test paths, deployment or nonexistent product changes. Read accessible product context when present; absence from a run directory is not proof that the product lacks the file.
- A non-producer still independently reviews cases and evidence and may Block/Revise. Producers cannot approve their own work. T1 review is not execution success. Control-plane CLI checks never represent product T3 automation, G2.5 PASS, full host-isolation verification or business acceptance.
- Read only records allowed by current task credentials. Insufficient permissions, visibility or audit coverage remain UNOBSERVED/BLOCKED with explicit limits, never PASS through wider access or self-report. Preserve G0/G4, dispatch/recovery identities and source completion gates.

Other business tasks retain the product-testing, team-platform and import-authorization rules below; this is not a general gate-bypass switch.

## When to use
- TestReviewer receives a "review test artifact" dispatch from Leader (case review / report review both apply).
- Entering a re-review round after test-artifact changes (check previous round's fix list item by item).

## Review dimensions (conclusion per item)
1. **Coverage depth**: normal / boundary / exception / permission / compatibility paths covered.
2. **Acceptance mapping**: every AC- backed by an executable case.
3. **Coverage reasonableness**: metrics truly reflect risk points, no hiding critical uncovered paths.
4. **Conclusion truth**: pass/fail based on real execution evidence, defects reproducible.
5. **Contract consistency**: case params, assertions aligned with BackendDev contract.

## Output format
```
【Test Artifact Review】<test link>
Conclusion: PASS / FAIL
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
