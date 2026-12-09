# PRD review workflow

After the Leader assigns work, ProductReviewer follows this order. Use [`checklist.md`](checklist.md) and [`report-template.md`](report-template.md).

## 1. Lock inputs

- Read the Leader's PRD link returned by `multica-pm-artifact-publish` and the original Issue
- Optionally read prototypes, metric definitions and dependency notes
- Retrieve full text through read-only `multica-platform-confluence` / `multica-platform-jira` calls when needed
- Optionally check terminology with `multica-platform-knowledge-base`; **never expand requirement rules**

## 2. Check readability

- The full PRD is accessible and matches the Issue goal
- If a BLOCKED condition applies, stop, list missing inputs and report to the Leader

## 3. Three mandatory stages

1. **Value**: problem validity, ROI, phasing, alternatives, KPI-/G-
2. **Logic**: goals → solution → acceptance, permissions, normal/error flows, BR-, data definitions, scope and cross-system boundaries
3. **Clarity**: vague wording, missing definitions, diagram/text conflicts and OP-; number questions Q-001…

## 4. Severity and verdict

- Classify findings as Must Fix / Suggest / Nit
- Any Must Fix → **FAIL**
- Complete review with no Must Fix → **PASS**, possibly with suggestions, nits and remaining OP- risks
- Insufficient inputs → **BLOCKED**

## 5. Report to the Leader

- Produce the full report using report-template
- Report **only to the Leader**; do not mention @ProductManager, send private messages or advance implementation scheduling

## 6. Re-review

- Check every previous Must Fix
- Increment the round only for failed re-reviews; supplying missing BLOCKED inputs does not count as a failed round

## BLOCKED

List missing inputs and do not count these cases toward the three failed rounds:

| Condition | Explanation |
| --- | --- |
| No PRD link or inaccessible full text | Cannot read Confluence/JIRA/body |
| Issue and PRD goals clearly differ | Wrong document under review |
| Conflicting upstream descriptions | JIRA / Confluence / Issue definitions prevent a reliable judgment |
| Missing Story Key or business context | Value/scope cannot be assessed and the Leader has not supplied context |

FAIL means sufficient inputs with a Must Fix. BLOCKED means reliable review is not yet possible.
