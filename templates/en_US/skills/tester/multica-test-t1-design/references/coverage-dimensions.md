# Coverage dimensions and requirement size

Consolidated from `test-case-generator-squad` Steps 1–2. Use with [`coverage-checklist.md`](coverage-checklist.md).

## Dimension selection per module

| Dimension | Required when | May skip when |
| --- | --- | --- |
| **Full scenarios** | Business functionality has executable paths | Never for those paths |
| **Boundaries** | Inputs/filters/numbers/uploads exist | Display-only with no input constraints |
| **Page checks** | New pages/dialogs/UI components exist | Backend-only with no UI changes |

## Scale to requirement size

| Size | Characteristics | Coverage |
| --- | --- | --- |
| **Small** | 1–2 features / one page | Core positive paths + critical exceptions; omit unnecessary boundary/UI expansion |
| **Medium** | 3–5 features / forms | Full scenarios + necessary boundaries; UI as needed |
| **Large** | 5+ features / modules / complex state | Full scenarios + boundaries + UI without core omissions |

There is **no fixed case-count cap**: fully cover the current requirement without expanding small tasks or omitting large-task core paths.

Deduplicate during generation: same module + scenario + action path appears once.
Equivalent negatives may share one case with numbered samples in expectations. Critical boundaries or separately identified PRD risks need distinct cases. See [`generation-workflow.md`](generation-workflow.md).

## Full-scenario checklist

Normal, branching, exceptional, state-transition, permission, data-linkage, combination and concurrency paths: each requirement feature needs at least one positive and negative path.

## Boundary checklist

Numbers, strings, lists, enums, time, format, requiredness, uniqueness, files and pagination: cover lower/upper/outside limits for each relevant input.

## Qualitative page checks

Element completeness, layout consistency, style, interaction states, responsiveness, copy and empty/loading/error states. Skip exact px/HEX/radius measurements; those belong to design inspection.

## Required pre-generation module matrix

```text
========================================
Module: {module name}
========================================
[Coverage matrix]
  Full scenarios: …
  Boundaries: … (or skipped for this module)
  Page checks: … (or skipped for this module)

--- Cases ---
(Then list case details)
```

Include this in the coverage report's Module coverage section.

## API cases (local)

- JSON has sibling `api` and `functional` arrays
- Save `test_cases_api.json` separately, containing only the API array
- Never import API cases into JIRA, XMind or the test-management platform
- Executable API scenarios use `multica-platform-apifox`

## XMind (Phase C only, after human passphrase)

```bash
python scripts/generate_xmind.py --input ./data/test_cases.json --output ./data/test_cases_{JIRA_KEY}.xmind --project {PREFIX}
```

Use exactly `test_cases_{JIRA_KEY}.xmind`; never delete other Keys' files. Include functional cases only, never `api`.
