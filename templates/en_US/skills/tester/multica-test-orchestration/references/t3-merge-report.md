# T3 merged report template

Acceptance confirmation rule: once the Tester confirms per-AC PASS within the assigned acceptance scope using actual execution evidence, automatically report to the Leader and advance required next steps without asking a human whether to approve or continue. The Leader checks reusable independent evidence; reviewed automatically continues Required professional review. Once every AC, required gate and delivery condition closes, auto-pass G4 / Done instead of waiting for a human because of the G4 label. Definite FAIL returns automatically to the original author for repair and re-verification; transient environment blocks follow bounded recovery. Pause for human confirmation only when missing evidence, contradictory results, subjective acceptance uncertainty or essential input that cannot be obtained automatically prevents confirming acceptance. List concrete doubts and decisions once; no explicit reply means no approval. This rule governs acceptance confirmation; independent merge / release permissions still apply. Reuse applicable existing authorization without adding another acceptance confirmation.

Produced by `multica-test-orchestration` after UI/API evidence is available, or for the only applicable executable channel. Supplies **G3** evidence.

```markdown
# T3 acceptance test report — {JIRA_KEY}

## Overall verdict
**PASS | FAIL | BLOCKED**

> If one channel is BLOCKED and its AC cannot be verified by the other, the overall result cannot PASS.

## Environment
- G2.5: {PASS | N/A | Not passed}
- deploy_url: {url}
- page_url: {url or same as deployment}

## Channel summary
| Channel | Verdict | Evidence |
| --- | --- | --- |
| UI (pytest+Playwright) | PASS/FAIL/BLOCKED/N/A | case_map.md / Allure |
| API (Apifox CLI) | PASS/FAIL/BLOCKED/N/A | run_apifox JSON / logs |

## Per-AC verdict
| AC- | Result | Evidence source |
| --- | --- | --- |
| AC-1 | PASS/FAIL/BLOCKED | UI-xxx / Apifox-xxx / manual appendix* |

*Manual appendix requires written Leader authorization and the title “Non-automated; does not replace G2.5”. It cannot by itself turn the overall automation verdict into PASS.

## FAIL details (if any)
- AC-x: reproduction / expected / actual / severity / evidence path

## BLOCKED / out of scope (if any)
- …

## Continuation
- Automatic next step: {remaining required checks / reviewed professional review / G4 closure; no duplicate acceptance request on PASS}
- Human decisions: {none; list concrete doubts and decisions only when acceptance cannot be confirmed}

## Attachments
- UI: …
- Apifox: …
```

## Routing reminder

| Situation | Action |
| --- | --- |
| Only UI applies and inputs are complete | Run UI only; mark three Apifox IDs N/A rather than missing |
| Only API applies and inputs are complete | Run Apifox only |
| Both complete | Run both and merge |
| One channel lacks inputs | Block that channel; the other may run; no overall PASS |
| G2.5 N/A and no deploy_url | Both automation channels BLOCKED |
| G2.5 N/A but deploy_url exists and Leader authorizes execution in writing | May run; disclose downgraded G2.5 |

## Manual appendix (when Leader authorizes)

- List manual results under **“Non-automated; does not replace G2.5”**.
- Overall automation remains **BLOCKED** unless all AC have been adequately verified against deployment with written Leader confirmation.
