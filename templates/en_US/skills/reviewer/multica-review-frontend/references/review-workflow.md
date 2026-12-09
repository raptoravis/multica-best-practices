# Frontend review workflow

FrontendReviewer follows this order after assignment by the Leader. Detailed checks: [`checklist.md`](checklist.md).

## 1. Lock inputs

- Read the Multica Issue, latest comments, @FrontendDev's completion report and attachments
- Read Leader-supplied impl-spec (Confluence), UI link, API contracts and AC-
- Confirm the **product repository** and diff scope; the Multica task workdir is temporary context, not the review root

## 2. Validate scope

- Match changed-file list and actual diff to the Issue goal
- Load project README / `.cursor/rules` / internal frontend conventions when present

## 3. Inspect

- Apply the checklist to flows, states, contracts, types, patterns, impact and tests
- Run lint/unit/type checks when needed; record why any check cannot run

## 4. Severity and verdict

- Classify Must Fix / Suggest / Nit
- Any Must Fix → **FAIL**; complete review without Must Fix → **PASS**, with optional Suggest/Nit
- When blocked, return **BLOCKED** rather than forcing PASS/FAIL

## 5. Report to Leader

- Use the SKILL.md report template
- Do not directly mention @FrontendDev to request changes; the Leader dispatches work

## BLOCKED (stop before judging)

List missing inputs; these cases do not count toward three failed rounds:

| Condition | Explanation |
| --- | --- |
| Claimed changes cannot be found | Diff/file list does not match completion report |
| Diff clearly mismatches the Issue | Changes diverge from AC or impl-spec |
| Upstream conflict | JIRA / Confluence / Issue descriptions prevent judgment |
| Unclear AC or acceptance criteria | Correctness cannot be assessed objectively |
| Missing context or access | Repository, contract or UI cannot be read |
| Excessive scope | One review cannot reliably cover it; Leader must split scope |

FAIL means sufficient inputs with a Must Fix. BLOCKED means a reliable review cannot yet start or finish.

## Re-review

1. Read the previous Must Fix list
2. Check each item
3. Keep unresolved items as Must Fix; classify newly introduced findings
4. Increment the failed-review round; filling missing BLOCKED inputs does not count as a failed round
