# PRD review report template

ProductReviewer reports to the **Leader** using this template. Write concise, actionable English, retain PRD/AC/FR/BR identifiers and avoid lengthy quotations.

```markdown
## PRD review report

**Document**: [Title / Confluence or JIRA link]
**Issue**: [Multica Issue or Story Key]

**Verdict**: PASS / FAIL / BLOCKED
**Value**: Worth doing / Not worth doing / Undetermined
**Logic**: Complete / Gaps / Inconsistent

### 1. Value assessment
(3–5 points)

### 2. Logical closure

| Check | Verdict | Notes |
| --- | --- | --- |
| Goals–solution–acceptance chain | ✅ / ❌ / ⚠️ | |
| Roles and permissions | ✅ / ❌ / ⚠️ | |
| Main and exceptional flows | ✅ / ❌ / ⚠️ | |
| Business rule (BR-) consistency | ✅ / ❌ / ⚠️ | |
| Data definitions | ✅ / ❌ / ⚠️ | |
| Scope boundaries | ✅ / ❌ / ⚠️ | |

### 3. Findings

| ID | Severity | Category | Finding | PRD location | Recommendation |
| --- | --- | --- | --- | --- | --- |
| Q-001 | Must Fix / Suggest / Nit | Value/Logic/Clarity | | G-/FR-/AC- or section | |

(Must Fix blocks with FAIL; Suggest/Nit are non-blocking.)

### 4. OP- and open decisions
- Implementation-blocking OP-: …
- Non-blocking OP-: …

### 5. Knowledge-base/history references (if used)
- Operational/terminology checks: …
- Rule expansion: None / Present (explain and distinguish from PM defects)

### 6. Next steps
- FAIL: Leader assigns @ProductManager to revise the spec → publish Workflow B → re-review
- PASS: Report to Leader; unresolved OP- items still block implementation; await multica-verification
- BLOCKED: List inputs required from the Leader/human

### 7. Re-review
Previous Must Fix: X resolved / Y unresolved
Round: N / 3 (BLOCKED does not count as a failed round)
```

## Minimum content for PASS

Even PASS must include at least one inspected area in each category (value/logic/clarity), and remaining suggestions or OP- risks (write “None” when absent).

## Prohibited report content

- “Ready for implementation/scheduling”: specialist PASS does not equal G1
- Direct @ProductManager or member mentions; the Leader dispatches work
- Creating/updating JIRA or splitting subtasks
