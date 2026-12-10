---
name: multica-verification
description: "Gatekeeping function: objectively check whether an artifact satisfies the acceptance criteria. Triggered by the Leader to rerun at gate points (G1/G2/G3); members can also use it for self-check. Used for design review / implementation acceptance / test-report review."
---

# Verification (gatekeeping)

## What this is

Verification is a **function**, not a role. It answers one question:

> For every acceptance criterion, is there objective evidence that it is satisfied?

The key: verification must be an **objectively decidable action** (run commands, read output, map item by item), not "I feel it's fine."
It doesn't rely on anyone's character — it relies on the evidence itself. Whoever runs it, the result is the same.

## Who executes it

- The non-producer Leader owns gating; author self-tests are not independent verification. The default short flow may check implementation and acceptance evidence together; reviewed retains Required packages and two-layer ordering.
- Implementers return existing self-test evidence without repeating checks just to invoke this skill.

## Process

Build a minimum AC → evidence matrix, separating independent coverage from gaps requiring reruns; an author's unrelated full-suite run does not require repeating it. Check browser evidence against revision, actions and outcomes, reuse screenshots by coverage and do not require replaying the whole player route. Add independent verification when required CI does not cover business ACs.

Allow at most two targeted corrections to a verification tool / script for the same gap, then report BLOCKED and a recovery point. End the run while awaiting CI / execution notifications; only when notifications are unavailable use one bounded wait command, reporting pending verification on timeout instead of repeatedly waking the model to check progress. Insufficient budget never means PASS.

1. Read actual Issue ACs and diff / revision; inspect scope. Product-code work must read product MULTICA.md. Pure control-plane read-only tasks follow their explicit scope without inventing product-code or deployment prerequisites.
2. Map every AC to actual tests, commands or other verifiable evidence.
3. Independently read trustworthy CI or non-producer Tester execution records. Verify revision, check scope, environment, result and log provenance; reuse only checks covering this change, never author-pasted self-report.
4. Without trustworthy independent evidence, with author-only self-tests, contradictions or coverage gaps, the Leader independently reruns relevant commands. Do not repeat already-covered checks.
5. Changes invalidate only affected evidence, which must be rechecked; retain unaffected evidence with revision associations and reasons. Scope changes return to G0 (default-approved; escalate to human G0 only for real high risk, scope conflicts or missing essential input).
6. Return per-AC PASS / FAIL / BLOCKED, diff scope, key output and full-log references, without repeating full logs or editing the author's work. After a code task opens a PR, wait for and verify all required remote CI checks on the current PR HEAD are green with no merge conflicts (never pass G4, merge, or mark Done while CI is pending/running or failed). Once independent verification PASSes and required remote CI is green with all ACs objectively confirmed and no real high risk, auto-pass G4 and auto-merge PRs targeting non-production integration branches before marking Done; escalate to `in_review` human G4 for real high risk, production main branches, blocked auto-merge, or acceptance uncertainty.

## Result

**PASS** — every criterion has sufficient evidence.

**FAIL** — at least one criterion unmet. Must provide: the problem, why it matters, where, and the fix direction.

**BLOCKED** — missing information / environment, cannot verify. Report honestly; never turn it into PASS.

## Relationship to CI hard gates

Reuse trustworthy CI or non-producer execution evidence and independently rerun gaps. A green badge alone is insufficient: verify this revision, scope and environment. For code tasks with a PR, all required remote CI checks green with no merge conflicts is a hard prerequisite for G4 release and merge — never pass while CI is pending/running or failed. Required checks, independent gating, and escalated human G0/G4 (for high risk, production main branches, or uncertainty) remain mandatory. The reviewed variant retains its additional `multica-review-*` professional review.

## Why this works

"Verification" is the easiest thing to turn into a formality. Writing verification as a rerunnable action checklist and requiring a non-producer to execute it blocks two kinds of cheating at once: producers pretending they verified (the self-check loophole) and producers stamping themselves PASS (the gatekeeping loophole).
