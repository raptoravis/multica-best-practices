# PRD publication workflow (create / update)

## Workflow selection

| Situation | Workflow | Prohibited |
| --- | --- | --- |
| Confirmed first PRD publication | **A: Create** | — |
| Revision after Review FAIL | **B: Update** | Duplicate create-story |
| OP- status change or small patch | **B: Update** Confluence + append JIRA description | Replacing the old page/link unless requested by Leader |
| Confluence unavailable | **E: Fallback**, full text in JIRA description | Silently omitting Confluence |

## Workflow A checklist

- [ ] PRD includes G-/FR-/BR-/AC-/OP-/RISK- and revision v1
- [ ] Confluence parent page ID / space configured
- [ ] Correct JIRA project Key
- [ ] Story description contains Confluence link
- [ ] Return Confluence URL + JIRA Key to Leader

## Workflow B checklist (after review)

- [ ] Read ProductReviewer findings; resolve each or record OP-
- [ ] Increment revision and summarize “Review round N revisions”
- [ ] **Update** the same Confluence pageId
- [ ] Update/append description of the **same** JIRA Issue Key
- [ ] No second Story created
- [ ] Request ProductReviewer re-review against the previous findings through the Leader

## Loop with multica-review-product

```text
PM publish(A) → Review → FAIL → PM spec revision → publish(B) → Re-review → PASS → Leader verification
```

Review **PASS does not equal G1 PASS**; the Leader must still run `multica-verification`.
