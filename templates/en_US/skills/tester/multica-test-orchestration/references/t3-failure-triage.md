# T3 automation failure triage

**Owner: @Tester**, the acceptance verifier. FrontendDev / BackendDev must not change tests merely to make them green unless Tester classifies a test defect and assigns the repair in writing.

## Flow for FAIL or ERROR

```mermaid
flowchart TD
  A[T3 batch FAIL/ERROR] --> B[Tester triage]
  B --> C{Category?}
  C -->|Case/script/data| D[Tester fixes cases or automation]
  C -->|Product defect| E[Assign FrontendDev or BackendDev with evidence]
  C -->|Environment/deployment| F[BLOCKED: Leader/DevOps]
  C -->|Undetermined| G[BLOCKED plus minimal reproduction]
  D --> H[Tester reruns T3]
  E --> I[Producer fixes and integrates into deploy branch]
  I --> J[Leader revalidates G2 then Tester reruns T3]
```

## Categories

| Category | Signals | Owner | Next step |
| --- | --- | --- | --- |
| **T-case** | Steps contradict PRD/AC; stale locator with correct UI; brittle Apifox assertions; dirty data | **Tester** | Revise T1/automation and rerun; major revisions require `multica-review-test` |
| **T-product** | AC-compliant reproduction differs from expected behavior; 5xx/error codes contradict contract | **FrontendDev / BackendDev**, assigned by Tester | Defect description + AC + logs; fix product code without deleting tests or lowering criteria |
| **T-environment** | Unreachable deploy_url; G2.5 not PASS; incorrect Apifox environment | **Leader / DevOps** | BLOCKED; rerun after comments supply corrected evidence |
| **T-blocked** | Unstable reproduction; missing permissions/accounts | **Leader + human** | BLOCKED; list minimum reproduction inputs |

## Required Tester report

```markdown
## T3 triage — {JIRA_KEY}

| Field | Value |
| --- | --- |
| Failed case/CASE-ID | |
| Category | T-case / T-product / T-environment / T-blocked |
| Evidence | Log excerpt + AC- comparison |
| Next Owner | @Tester / @FrontendDev / @BackendDev / @Leader |
| T3 rerun | After repair / Immediately |
```

- For **T-product**, identify the role and attach **AC-, expected/actual behavior and screenshots/logs**.
- Backend must not edit pytest/Apifox assertions before triage. Tester must not declare a product FAIL and close the Issue without triage.

## G3

- Until triage finishes, the overall result stays **FAIL** or **BLOCKED**, never PASS.
- Only Tester changes the affected AC to PASS after a successful rerun.
- Leader's G3 uses the merged Tester report.
