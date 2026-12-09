# JSON output and delivery format (mandatory)

Consolidated from `test-case-generator-squad` output/delivery rules. Use with [`generation-workflow.md`](generation-workflow.md) and [`test-case-template.md`](test-case-template.md).

## JSON (`test_cases.json`)

`steps` and `expected_results` arrays must have **exactly equal lengths (1:1)**. Never automatically fill missing expectations or placeholders. Validate after generation; stop with an error on mismatch.

One expected-results element may contain multiple numbered verification points (`1)` / `2)`), but each step still maps to one array element.

API cases use the sibling `api` key and a local `test_cases_api.json` backup. They never participate in JIRA/XMind/test-management import.

```json
{
  "jira_key": "PROJ-123",
  "functional": [
    {
      "case_id": "TC-F-LOGIN-001",
      "module": "User login",
      "coverage_dimension": "全量场景",
      "title": "Valid credentials log in successfully",
      "preconditions": ["A registered account with login permission", "Login page open"],
      "test_data": "Credentials from secure test configuration",
      "steps": ["Enter username", "Enter password", "Click Log in"],
      "expected_results": ["Username is populated", "Password is masked", "Home page opens after successful login"],
      "priority": "P1",
      "case_type": "Functional flow"
    }
  ],
  "api": [
    {
      "case_id": "TC-I-LOGIN-001",
      "module": "User login",
      "coverage_dimension": "全量场景",
      "title": "POST /api/v1/login succeeds with valid parameters"
    }
  ],
  "generated_summary": {"total": 2, "functional": 1, "api": 1}
}
```

| Field | Meaning |
| --- | --- |
| `jira_key` | Matches XMind filename and target Story |
| `coverage_dimension` | Serialized values are **`全量场景`** (full scenarios), **`边界场景`** (boundaries), **`页面检查`** (page checks). Keep these exact values: the shared scripts validate them; they are protocol tokens, not untranslated prose. |
| `priority` | P1 / P2 / P3; **no P0** |
| `generated_summary` | Phase A report includes total / functional / api |

## Human-readable output

Separate functional and API cases, group by module, and order dimensions: full scenarios → boundaries → page checks. Show only covered dimensions. Begin each module with:

```text
========================================
Module: {name}
========================================
[Coverage matrix]
  Full scenarios: {coverage list}
  Boundaries: {coverage list; omit if absent}
  Page checks: {coverage list; omit if absent}

--- Cases ---
(Case details)
```

## Six delivery rules

1. Separate functional/API output.
2. Group by module, then actual covered dimensions.
3. Include a coverage matrix; omit uncovered dimensions from the module display.
4. If Figma/API documentation cannot be obtained, report blockers **before** generation rather than generating placeholders. Generate unaffected cases when expectations are independently clear.
5. End generation with an awaiting-review declaration: Confluence updated, **no XMind/no JIRA import**, and the human import passphrase. Never claim import occurred.
6. Only after the import phase report suite/case Issue Keys and relationship verification.

## Mandatory Phase A self-check

```text
=== Coverage report ===

=== Historical context references (Step 0.5) ===
  Confluence history: {titles/links, or no hits}
  Knowledge base: {answer summary + returned citations, or unavailable/no hits}
  Usage: Background only; scope remains within the current requirement without extra historical test points.

Module: User login
  [✓] Full scenarios — 6/6 paths
  [ ] Boundaries — 8/10 (missing: concurrent login, token expiry)
  [✓] Page checks — 5/5 elements

Module: Product list
  [✓] Full scenarios — 4/4 paths
  [ ] Boundaries — 3/6 (missing: pagination/sort boundaries, filter combinations)

=== Overall ===
  [✓] Every module's full scenarios covered
  [ ] Every applicable boundary covered (explain exceptions)
  [✓] Every applicable page check covered (explain skipped modules)
  [ ] Uncovered dimensions and reasons listed
```

Combine with the Markdown report in [`generation-workflow.md`](generation-workflow.md), but never omit the coverage self-check or claim incomplete coverage is complete.
