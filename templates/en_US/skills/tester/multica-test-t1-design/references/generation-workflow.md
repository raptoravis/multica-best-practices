# T1 generation workflow (mandatory)

Consolidated from `test-case-generator-squad` SKILL v3.5. Use with [`design-trace.md`](design-trace.md), [`test-case-template.md`](test-case-template.md) and [`coverage-checklist.md`](coverage-checklist.md).

## Three delivery phases: Confluence master → human review → XMind/JIRA

### Phase A: maintain Confluence (default stopping point for T1/T2)

1. Generate functional JSON as a working file, optionally `docs/test/<KEY>/test_cases.json`.
2. Keep API cases local in `test_cases_api.json`; no JIRA import.
3. Write **complete case bodies**, not a summary, into `t1-cases.md` and publish an Issue Hub child page.
4. Likewise publish T2 increments in `t2-coverage.md`.
5. In parallel, after API contracts are ready, supplement `multica-platform-apifox` scenarios on an AI branch.
6. **Do not generate XMind**. Return coverage report + awaiting-review statement and **stop**.

Required closing statement:

```text
Status: Awaiting human review (Confluence updated; no XMind generated / no JIRA import)
Confluence: <t1-cases or t2-coverage URL>
Example explicit import passphrase: “审核通过，导入 JIRA” (review approved, import to JIRA)
```

### Phase B: human review

- `multica-review-test` returns Block / Revise / Pass against Confluence full text, not mandatory XMind.
- If a human edits Confluence, Tester updates local Markdown and republishes.
- Review Pass **does not authorize import**.

### Phase C: XMind + JIRA, only after explicit human import authorization

Perform in order:

1. Synchronize latest Confluence/JSON → `generate_xmind.py` → `test_cases_{JIRA_KEY}.xmind`.
2. Team-provided `import_to_tracker.py`, functional cases only, with unique `--suite-name`.
3. Story ↔ suite Task uses **JIRA Relates**, never Include expansion.
4. Update Confluence status to Imported to JIRA and add suite link.

```text
Requirement Story --[JIRA Relates]--> Test suite Task
Test cases --[test-management case tree]--> Test suite
Test cases --[test-management requirements panel]--> Suite Task, not Story
```

| Prohibited | Reason |
| --- | --- |
| Phase A XMind generation | Confluence is the master; avoid dual sources |
| Import before review | Cases unconfirmed |
| Suite → case Include links | Expands every case as Issue links |
| Attach cases to Story in requirements panel | Expands the Story testing panel |
| API-case import | APIs use Apifox + manifest |

### Explicit import authorization

Examples accepted by the workflow include the exact Chinese phrase **“审核通过，导入 JIRA”**, or explicit requests to import to JIRA, continue/confirm import, or import under a specified suite name. The phrase is preserved as an operational protocol example, not translated prose.

Vague comments such as “looks okay” or “look again” do not authorize import; clarify. Even an initial “generate and import” task must finish Phase A Confluence publication and review first; never generate XMind or skip review in that same generation round.

### Phase C CLI

```bash
# Generate functional-only XMind first
python scripts/generate_xmind.py --input ./data/test_cases.json --output ./data/test_cases_{JIRA_KEY}.xmind
# Team-provided importer
python scripts/import_to_tracker.py --jira-url "https://your-domain.atlassian.net/browse/PROJ-123" --input ./data/test_cases.json --suite-name "Order status labels and filtering"
```

Filename must be `test_cases_{JIRA_KEY}.xmind`. Never delete other Keys' XMind files.
Optional importer flags: `--dry-run`, `--manual`, `--update-existing`.

### Never duplicate imports

Import one batch **once**, into **one** suite. Do not import into several suites, repeat actual writes after a preview, or manually import and then run a second linking script.

Before import:

1. Confirm current JIRA Key is the intended target.
2. Check the target platform/JIRA for an existing suite/import.
3. Verify `--suite-name` is unique.
4. Verify the name precisely matches this requirement without duplicating or resembling an unrelated suite.

Already imported → report the existing cases rather than importing again.

### Suite naming

Always explicitly pass `--suite-name`; never rely on automatic inference.

1. Read JIRA summary.
2. Remove meaningless Backend/Module/Optimization/Bug prefixes.
3. Extract concise business meaning (the Chinese source recommends 5–15 characters; use an equally concise English name).
4. Do not invent meaning absent from the requirement.
5. Pass the result explicitly.
6. Check it does not exist, unless verified as the same requirement's existing suite.

| Requirement title | Suite name |
| --- | --- |
| [Backend] Order export — quick receipt download | Order export receipt download |
| [Module B] Order detail — new data display | Order detail data display |
| Login UI refactor | Login UI refactor |
| [Optimization] User management — batch import | User management batch import |
| [Bug] Slow order-list query | Order query performance |

If title is insufficient, use `{SYSTEM_PREFIX}-functional-cases`.

### Post-import link validation

Using a verified target-platform example:

1. Story links only Relates to the suite Task, not every case.
2. Suite Task links only Relates to Story, without bulk Include links.
3. Cases exist in the platform case tree; their requirement panel points to **suite Task**, not Story.
4. Correct Include/Story-panel mistakes and ensure the importer did not revert to legacy linking.

## Step 0.5: historical context (Confluence + KB)

### 0.5a: Confluence history

Search requirement/design/API documents using current keywords. Treat results as **background**; current JIRA remains authoritative. Record titles/links in Historical context references.

### 0.5b: optional team KB, two categories of use

Use the platform Q&A script, never SSH/handwritten curl.

| Information | Use | Destination |
| --- | --- | --- |
| Menu paths, entry points, permission names, wording aliases | **Use when relevant** | `preconditions` / `steps` / `module` |
| Historical rules, other-system definitions, fields absent from current requirements | **Never new acceptance criteria** | Background only; `expected_results` uses current AC |

Ask all three operational questions, not only rule keywords:

1. Module entry point/menu path?
2. Page flow: tabs, buttons, waits?
3. Permission/role/capability names?

Use a system code from the JIRA prefix where appropriate. In the mounted `multica-platform-knowledge-base` package:

```bash
python scripts/kb_ask.py --health
python scripts/kb_ask.py "<module> entry points and operation paths" <SYSTEM_CODE>
python scripts/kb_ask.py "<module> permissions and roles" <SYSTEM_CODE>
```

### Execution

1. Extract 2–5 keywords: system/module/feature/entity/operation.
2. Search historical requirement/design/API/test documents.
3. Run KB health check, then ask using the same keywords and three questions.
4. Persist operational context separately from historical rules: operations enrich steps; rules remain background.
5. Record actual Confluence titles/links and script-returned KB summaries/citations. Never fabricate sources.

### Shared constraints

- Historical rules never become AC; relevant entry points/permissions/wording must appear in steps.
- Strictly preserve current requirement scope; do not invent test points.
- Neither source contains a rule → no test evidence for it. Never invent menus.
- Do not expand the entire historical module into this batch.
- Precedence: JIRA AC > current Confluence PRD > API > Figma > history/KB.

| Situation | Correct | Incorrect |
| --- | --- | --- |
| New batch import | Use historical template context for current-scope boundaries | Treat old fields A/B/C as current requirements |
| Approval-flow change | Use history to understand exceptions, follow current nodes | Copy old cases despite changed nodes |
| New query page | Use entity meanings for filter ideas | Invent current fields from old pages |
| One wording change with rich KB history | Test only changed wording; use KB for terminology | Expand the entire module |

Unavailable KB is disclosed without blocking generation; never invent rules. Follow the KB platform's timeout/stop rules.

## Steps and expectations: five principles

1. Combine an action and immediate verification when meaningful, e.g. click tab and confirm refresh.
2. Number multiple checks within one expected element using `1)` / `2)` with blank lines.
3. Any number of verification points is allowed, but `steps` / `expected_results` arrays remain **1:1**, as in [`output-format.md`](output-format.md).
4. Similar operations use consistent expectation structures.
5. No empty expectation; reconsider whether such a step is necessary.

Match each step's **immediate** feedback, not an unrelated final state. Never auto-fill missing expectations. Use concise definite language, not “should/might”. Remove unresolved wiki markers. No `{LQ}`, `{RQ}`, `[TBD]`, missing-Figma placeholders, literal XXX permissions or hardcoded credentials.

## Module hierarchy and priority

Use `/` paths consistently in JSON/XMind/JIRA.

| Level | Meaning | Rule |
| --- | --- | --- |
| 1 (root) | System | Issue Key prefix, e.g. PROJ; never another project's default |
| 2 | Requirement | Concise business requirement name |
| 3 | Business-domain root | Extract from current requirement; never omit/invent |
| 4 | Module | Prefix when multiple domains; simple module name for one domain |
| 5+ | Submodule | Follow business logic; cases attach at leaves |

```text
{System prefix} > {Requirement} > {Business domain} > {Module} > [Submodules…] > Case
PROJ > Order export phase 2 > Orders > Receipt download > Case
PROJ > Order export phase 2 > Receipt download > Format configuration > Case
```

Example `module`: `Order detail/New data display/Display configuration`; never flatten it into a single hyphenated label.

| Priority | Meaning |
| --- | --- |
| P1 | Core acceptance path |
| P2 | Normal/supporting/page checks |
| P3 | Exceptions, boundaries, permission denial |

No P0. Classify exception/boundary → P3, core main path → P1, otherwise P2.

## Executability and deduplication

See [`executability-and-permissions.md`](executability-and-permissions.md): executable real paths + AC traceability, actual permission names, waits/test-data aliases, operational context in steps and historical rules outside expectations.

During generation deduplicate module + scenario + action path; comparing against Jira cases is not required yet. The importer separately checks target-platform duplicates.

Merge equivalent negative samples with the same entry/verification method using numbered expected checks. Keep critical boundaries or separately named PRD risks independent when merging obscures diagnosis.

Self-check:

- [ ] No credentials/XXX placeholders
- [ ] Real entry/backend trigger
- [ ] Core AC traceable; uncovered items explained
- [ ] Correct P1/P2/P3, no P0
- [ ] Module matches product navigation

## Missing Figma/API documentation

Scan JIRA comments/descriptions/attachments for Figma before generation; use [`web-ui-checkpoints.md`](web-ui-checkpoints.md).

1. Attempt to retrieve linked designs.
2. If available, derive precise behavioral expectations from them.
3. If absent but behavior is unambiguous (Cancel closes dialog), write that expectation directly.
4. If expectations genuinely depend on missing design details, report blockers **before** generation.

Never insert missing-Figma placeholders. Likewise, unknown API request/response structures require blockers, not fabricated schemas.

## JSON and mandatory Phase A coverage report

Use [`output-format.md`](output-format.md) for JSON, six delivery rules and mandatory self-check.

```markdown
# Test-case coverage report — {JIRA_KEY}

## Status
Awaiting human review (no XMind generated / no JIRA import)

## Design traceability
(design-trace table summary)

## Module coverage
| Module | Full scenarios | Boundaries | Page checks | Cases |
| --- | --- | --- | --- | --- |

## AC coverage
| AC-/rule | Cases | Status |
| --- | --- | --- |

## KB/history
- KB available/unavailable; operational context applied to steps?
- Confluence history titles/links

## Artifacts
- Confluence: {full-text link}
- Working JSON: {path}
- XMind: not generated in Phase A; Phase C target test_cases_{KEY}.xmind
- API JSON, if any: test_cases_api.json (never imported)

## Blockers/uncovered
- …
```

## API cases: local only

Output `test_cases_api.json`; never import to JIRA/XMind/test management. Executable scenarios use `multica-platform-apifox` in parallel T1. See [`coverage-dimensions.md`](coverage-dimensions.md) and [`api-testing-guide.md`](api-testing-guide.md).
