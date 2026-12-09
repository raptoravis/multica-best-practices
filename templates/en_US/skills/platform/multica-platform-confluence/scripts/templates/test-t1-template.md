# T1 test cases — {ISSUE-KEY}

| Field | Value |
| --- | --- |
| Author | @Tester |
| Created at | {YYYY-MM-DD} |
| Version | v1.0 |
| Status | Draft / Reviewed / Imported to JIRA |
| JIRA | {ISSUE-KEY} |
| Upstream PRD | {Confluence PRD / Issue Hub link} |
| Upstream design | {Figma / design link, or N/A} |
| API contract | {Confluence contract link, or N/A} |

## Traceability matrix

| AC- | Design/page | CASE-ID | Priority | Automation |
| --- | --- | --- | --- | --- |
| AC-1 | | CASE-001 | P1 | UI e2e / Apifox / Manual |

## Functional cases (full text · Confluence master)

> T1/T2 **do not generate XMind**. After review and the human passphrase, export XMind for JIRA import.

### CASE-001 — {Title}

| Field | Value |
| --- | --- |
| Module | {module/path} |
| Priority | P1 / P2 / P3 |
| Preconditions | |
| Permissions | |

**Steps and expected results** (equal lengths): 

| # | Step | Expected result |
| --- | --- | --- |
| 1 | | |
| 2 | | |

**Related AC-**: AC-1

---

### CASE-002 — {Title}

(Repeat this structure, one section per case.)

## API scenarios (Apifox · no JIRA write)

| Item | Value |
| --- | --- |
| Contract source | {Confluence api-contract link} |
| Apifox project ID | |
| AI branch | ai/{ISSUE-KEY}-openapi-{date} |
| Supplemented endpoints/scenarios | {path + scenario summary, or N/A} |
| Git manifest | tests/api/{ISSUE-KEY}/manifest.json |

## UI automation plan (persist from T2)

| CASE-ID | tests/e2e file | Status |
| --- | --- | --- |
| CASE-001 | test_case_001.py | Write in T2 / Existing |

## Coverage self-check

- [ ] Positive main paths
- [ ] Boundaries and exceptions
- [ ] Authorized/unauthorized states
- [ ] Empty states (where relevant)
- [ ] One-to-one AC- mapping

**Gaps**: (write None when absent)

## Revision history

| Version | Date | Description |
| --- | --- | --- |
| v1.0 | | Initial draft |
