# T2 coverage assessment — {ISSUE-KEY}

| Field | Value |
| --- | --- |
| Author | @Tester |
| Created at | {YYYY-MM-DD} |
| Version | v1.0 |
| JIRA | {ISSUE-KEY} |
| **T1 Confluence** | {t1-cases link — required} |
| G2 evidence | {SHA / MR link} |
| API contract | {link, or N/A} |

## Verdict

**Assessment complete | Assessment BLOCKED** — {one sentence}

> T2 assesses static coverage gaps only; **no XMind generation**.

## AC coverage

| AC- | T1 CASE | Implementation evidence | Status |
| --- | --- | --- | --- |
| AC-1 | CASE-001 | {file/MR} | Covered / False coverage / Gap |

## Additional cases (increment from T1 · full text)

### SUP-001 — create — {Title}

(Use T1 CASE structure: steps/expected results/AC-.)

## Apifox supplementation

| endpoint | Action | AI branch | Scenario ID |
| --- | --- | --- | --- |
| POST /api/... | New scenario | ai/... | |

## Git automation updates

| Type | Path | Description |
| --- | --- | --- |
| UI e2e | tests/e2e/test_{case_id}.py | Added/modified |
| API manifest | tests/api/{ISSUE-KEY}/manifest.json | scenarioIds update |

## Regression risks

- …

## Revision history

| Version | Date | Description |
| --- | --- | --- |
| v1.0 | | Initial draft |
