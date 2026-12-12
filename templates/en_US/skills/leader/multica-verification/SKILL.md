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

Acceptance confirmation rule: once the Tester confirms per-AC PASS within the assigned acceptance scope using actual execution evidence, automatically report to the Leader and advance required next steps without asking a human whether to approve or continue. The Leader checks reusable independent evidence; reviewed automatically continues Required professional review. Once every AC, required gate and delivery condition closes, auto-pass G4 / Done instead of waiting for a human because of the G4 label. Definite FAIL returns automatically to the original author for repair and re-verification; transient environment blocks follow bounded recovery. Pause for human confirmation only when missing evidence, contradictory results, subjective acceptance uncertainty or essential input that cannot be obtained automatically prevents confirming acceptance. List concrete doubts and decisions once; no explicit reply means no approval. This rule governs acceptance confirmation; independent merge / release permissions still apply. Reuse applicable existing authorization without adding another acceptance confirmation.

Pre-merge verification may PASS only for an explicitly listed pre-merge scope: code, relevant regressions and required reviews need independent evidence. Only ACs requiring the post-merge integrated revision (by default the synchronized local dev snapshot) remain pending, each with its dependency reason, Owner, target environment / revision and resumption trigger; never label them PASS or N/A. Other evidence gaps remain FAIL / BLOCKED and cannot be deferred this way. A pre-merge scope PASS is not whole-Issue acceptance PASS; G4 / Done still requires every AC to close.

Default acceptance uses a local dev snapshot: local changes and self-tests → independent pre-merge verification → commit / push a non-protected branch and open a PR → required CI green → merge into `dev` → online dev deploys a revision containing the merge SHA → immediately fetch and synchronize local dev, pinning an acceptance SHA → non-producer executes ACs locally → G4 / Done. Online dev supplies revision readiness only, not the default acceptance environment; do not wait for continuous health or for merges to stop, and do not restart local acceptance whenever online dev advances. Synchronize a clean directory by fast-forward; preserve dirty / diverged work and use an isolated snapshot instead of reset / clean / force-push. Record the merge SHA, online deployed SHA and local acceptance SHA, verifying that the local snapshot contains the fix. After merging, the Leader registers and reads back a resumable wait: trusted deployment notifications first, otherwise revision checks every 5 minutes, at most 12 times within 1 hour, plus a deadline guard. Keep normal waiting in progress and silently check in without changes; on readiness close the wait and automatically synchronize for acceptance. Missing essential evidence / permissions, failed deployment or expiry means BLOCKED. Perform online dev / test / sit or deployed T3 acceptance only when explicitly required by the user / product. Local results are not online deployed evidence; reviewed retains Required artifact two-layer gates. Follow `multica-verification` for synchronization, version pinning and recovery.

Build a minimum AC → evidence matrix, separating independent coverage from gaps requiring reruns; an author's unrelated full-suite run does not require repeating it. Check browser evidence against revision, actions and outcomes, reuse screenshots by coverage and do not require replaying the whole player route. Add independent verification when required CI does not cover business ACs.

Allow at most two targeted corrections to a verification tool / script for the same gap, then report BLOCKED and a recovery point. When waiting for PR CI, prefer one short bounded wait command (e.g. `gh pr checks --required --watch` with an executor-enforced hard timeout of at most 60 seconds that terminates the process; a wait parameter that only returns a session ID is not a timeout, so without hard-timeout support query `gh pr checks --required` once and resume asynchronously) to cover fast CI; when asynchronous waiting is needed, register a PR event wakeup only after confirming the platform has synced/linked the PR, and if the PR is not synced, use a short timed wakeup querying the remote PR directly instead of a long-timeout PR event wakeup. On timeout, record the PR, HEAD, unfinished checks and recovery point, end the run and register one event / timed wakeup as above. On resumption, check HEAD and CI state first; if still unfinished, retain pending verification and hand it off instead of repeatedly registering wakeups in the same waiting cycle. Without a usable recovery mechanism, report BLOCKED with concrete unblock actions. Do not repeatedly wake the model to check progress; insufficient budget never means PASS.

1. Read actual Issue ACs and diff / revision; inspect scope. Product-code work must read product MULTICA.md. Pure control-plane read-only tasks follow their explicit scope without inventing product-code or deployment prerequisites.
2. Map every AC to actual tests, commands or other verifiable evidence.
3. Independently read trustworthy CI or non-producer Tester execution records. Verify revision, check scope, environment, result and log provenance; reuse only checks covering this change, never author-pasted self-report.
4. Without trustworthy independent evidence, with author-only self-tests, contradictions or coverage gaps, the Leader independently reruns relevant commands. Do not repeat already-covered checks.
5. Changes invalidate only affected evidence, which must be rechecked; retain unaffected evidence with revision associations and reasons. Scope changes return to G0 (default-approved; escalate to human G0 only for real high risk, scope conflicts or missing essential input).
6. Return per-AC PASS / FAIL / BLOCKED within the current verification scope, separately list pending post-merge ACs and recovery details, and provide diff scope, key output and full-log references, without repeating full logs or editing the author's work. After a code task opens a PR, verify all required remote CI checks on the current PR HEAD are green with no merge conflicts (never merge, pass G4, or mark Done while CI is pending/running or failed). For non-high-risk PRs targeting a non-production integration branch (e.g. `dev`), once independent verification PASSes and required remote CI is green with no conflicts, the Leader directly auto-merges the PR and verifies the remote merge commit SHA (never treat interactive human PR guides or post-merge downstream deployment re-checks as a reason to block auto-merging into `dev`): auto-pass G4 to Done once all ACs close, or merge first and continue post-deployment verification if needed. Escalate to `in_review` human G4 only for real high risk, production main branches, hard remote branch-protection/permission blocks, or acceptance uncertainty about the fix itself.

## Synchronize local acceptance after dev deployment

Follow [automatic post-deployment acceptance](references/deployment-acceptance.md): record merge / online deployed / local acceptance SHAs, read back the wait, verify inclusion, synchronize a pinned local dev snapshot, require exact actual HEAD equality after sync and before / after execution, and independently verify it. Merely asking a human to post a deployed commit is not a complete handoff.

## Result

**PASS** — every criterion in the explicitly declared verification scope has sufficient evidence; a pre-merge scope PASS must also list pending post-merge ACs and does not pass the whole Issue.

**FAIL** — at least one criterion in the current verification scope is unmet. Must provide: the problem, why it matters, where, and the fix direction.

**BLOCKED** — missing information / environment prevents checking the current verification scope. Report honestly; never turn it into PASS.

## Relationship to CI hard gates

Reuse trustworthy CI or non-producer execution evidence and independently rerun gaps. A green badge alone is insufficient: verify this revision, scope and environment. For code tasks with a PR, all required remote CI checks green with no merge conflicts is a hard prerequisite for G4 release and merge — never pass while CI is pending/running or failed. Required checks, independent gating, and escalated human G0/G4 (for high risk, production main branches, or uncertainty) remain mandatory. The reviewed variant retains its additional `multica-review-*` professional review.

## Why this works

"Verification" is the easiest thing to turn into a formality. Writing verification as a rerunnable action checklist and requiring a non-producer to execute it blocks two kinds of cheating at once: producers pretending they verified (the self-check loophole) and producers stamping themselves PASS (the gatekeeping loophole).
