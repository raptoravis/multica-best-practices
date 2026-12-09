# Test-case review — detailed checklist

Use with `SKILL.md`. Check relevant items without writing an essay for every entry.

## 0. Input sources

- [ ] Full Confluence `t1-cases.md`, or
- [ ] Functional JSON (`jira_key` + `functional`), or
- [ ] `test_cases_{JIRA_KEY}.xmind` (only after the Phase C passphrase, or an existing Issue attachment), or
- [ ] Imported JIRA/test-management cases with steps and expected results
- [ ] Requirement evidence: Jira Key/link or collected AC
- [ ] Both case source and requirement evidence absent → Block

## 1. Deliverables and gates

- [ ] Phase A has full Confluence `t1-cases.md` or functional JSON (`jira_key`, `functional`); XMind is not required
- [ ] Phase C (after human passphrase): reviewed XMind exists and its Key matches JSON
- [ ] Coverage report/equivalent exists; normally Minor if absent unless explicitly mandatory
- [ ] Deliverables are marked awaiting review; no Jira import during review
- [ ] API cases, if any, stay local and outside the functional XMind tree

## 2. JSON structure

- [ ] Every case has `case_id`, `module`, `title`, `preconditions`, `steps`, `expected_results`, `priority`, `coverage_dimension`
- [ ] `len(steps) == len(expected_results)`; both arrays are nonempty
- [ ] Multiple verification points use `1)` / `2)` within one expected-results element
- [ ] `module` uses `/` paths, e.g. `Overview/New orders/Stage transition`
- [ ] System prefix → requirement → business domain/module hierarchy is meaningful

## 3. Prohibited text

- [ ] No leftover Confluence wiki tokens: `{LQ}`, `{RQ}`, `{color}`, `{noformat}`
- [ ] No `[TBD]`, `[placeholder]`, `[missing Figma…]` or unresolved content
- [ ] No unresolved `XXX` or generic permission placeholders
- [ ] No personal accounts, passwords or private phone numbers (explicit requirement allowlists may contain account identifiers, never passwords)

## 4. Priority

- [ ] No `P0`
- [ ] Exceptional/boundary paths → P3
- [ ] Core acceptance paths → P1
- [ ] Other normal/page checks → P2
- [ ] No core paths labeled P3 or pure boundaries labeled P1

## 5. Requirement alignment

- [ ] Every AC/key rule-table row has a case or an explained uncovered item
- [ ] Historical KB/Confluence **rules** are not current expected-result criteria
- [ ] Relevant KB **entry points, permissions and wording aliases** appear in steps within current scope
- [ ] No fields/branches/states absent from the current requirement become invented test points
- [ ] Current AC prevails on conflict; record differences in the report

## 6. Executability

- [ ] Preconditions use permission semantics of the **current system**, not empty boilerplate
- [ ] Steps name real menus/entry points or explicit backend triggers; never invent menus
- [ ] State waits where loading occurs; test data has aliases and key field values
- [ ] Expected results are concrete and decidable, without “should”, “possibly” or “appropriate”
- [ ] Combine Action+Verify sensibly; do not split into steps with empty expectations

## 7. Coverage dimensions

Scale coverage to the requirement; all three dimensions are not mandatory for every task.

- [ ] Business paths cover the main flow and in-scope branches/exceptions
- [ ] Inputs/limits receive necessary boundaries; never lose critical numeric boundaries
- [ ] New pages/dialogs have qualitative page checks, not pixel/color measurements
- [ ] Coverage report matches actual cases; no fabricated coverage

## 8. Sampling

| Size | Strategy |
| --- | --- |
| ≤10 cases | Review **all** P1/P2/P3 |
| 11–30 | All P1 + at least **50%** of P2/P3 |
| >30 | All P1 + at least one P2 and one P3 per module + deduplication |

Samples span modules and coverage dimensions. Expand sampling when Major defects appear.

## 9. Re-review after authorized revisions

- [ ] Change only findings; do not expand scope casually
- [ ] Update Confluence `t1-cases.md`; no Phase A XMind generation. Regenerate `test_cases_{KEY}.xmind` only after the Phase C passphrase, preserving other requirements' XMind files
- [ ] Re-run review without importing

## 10. Verdict and import boundary

- [ ] Exactly one verdict: **Block** | **Revise** | **Pass**, matching the SKILL report template
- [ ] **Pass is not import authorization**; the footer asks the human to give the Tester the exact passphrase “审核通过，导入 JIRA”
- [ ] Block/Revise: prohibit import, revise JSON and update Confluence; no Phase A XMind generation
- [ ] Even a direct import request to this reviewer must be routed to the Tester
- [ ] For already imported cases, compare steps/expectations to current AC; a local JSON path is not mandatory
