# Progress contract: make waits resumable state

This is an unvalidated 10x optimization experiment within the existing delivery flow. It changes no AC, required skill, independent verification, reviewed two-layer gate or operation authorization. It targets repeated history reads, invocations without new input and abandoned continuation; it does not promise 10x faster business execution or external deployment.

## Three decisions on every resumption

1. **Is there new input?** Read trigger provenance, actual Issue state and the existing checkpoint first. Exit for terminal receipts, consumed events and repeated approval of an already executed action. If the authorized action remains undone, process it rather than treating earlier refusal / recording as execution. Still handle new defects, explicit reopening, failures and new evidence. Read comments, diffs and logs by gap rather than fetching all history first.
2. **Is an Owner already handling it?** Check active runs and result notifications for the same gap. Reuse queued or running handoffs instead of mentioning the same person again. For a completed member, read and consume the actual delivery, then immediately determine who owns the next action; completed history is not work in flight and does not justify exiting. Even an authorized supervisor must verify progress and checkpoint the work under the deployment-continuation rules; elapsed time alone does not justify killing a long command.
3. **Can the next action happen now?** If so, advance in the same run. Otherwise record a testable readiness condition, continuation ownership and an absolute deadline; finish independent available work and exit the model run. A human saying "continue" must not become a normal workflow dependency.

## One checkpoint instead of rewriting the task each run

Maintain the following compact record at the original Issue's agreed durable evidence location. Update the existing record, read it back under the platform contract and protect concurrent changes. Do not add progress comments or commit merely to checkpoint. Without reliable updates, retain a stable attachment / local checkpoint reference and explicitly identify any remote synchronization gap.

```text
Goal / AC reference; current stage; Owner / original thread; tested revision / patch fingerprint
Passed evidence references; remaining gap ID → next action / executor
Readiness condition and probe source; last meaningful progress / timestamp
Original absolute deadline; existing run / wait IDs; last consumed event / comment cursor
Handoff: member run → delivery comment / revision → successor run / acknowledgment; guard ID / independent supervisor
Applicable authorization source (repository / branch / operation); uncertain write / paid-request identity
Latest human decision: source / scope / disclosed risks / acceptance or closure; operation authorization and actual delivery recorded separately
Frozen matrix / repair family; budget origin / original deadline; used / remaining rework rounds and run allowance; stop state / one-notification marker
```

Stages describe facts: actionable, executing, waiting for an external condition, needing human judgment, or complete. Every open gap needs a next action and Owner. A wait also needs a registered, verified continuation mechanism or an explicit human unblock action. A completed run does not change gap state. Never claim registration without platform support or substitute a continuously running model for that support.

Actual terminal status and the latest explicit human decision outrank BLOCKED in an old checkpoint. Separate technical findings, human acceptance, per-operation authorization and PR / merge / Done; consume new decisions under the acceptance-continuation reference instead of extending a stopped repair budget into a ban on newly authorized delivery. Keep current stage, open gaps and stable evidence pointers only; archive historical reports / budgets and verify references first. Check platform size limits with headroom before writing. Use a stable comment / attachment when full, without overwriting unarchived evidence or repeatedly retrying an oversized value. Use `--no-start` for small status updates rather than dispatching another model to relay them.

Accepted dispatch does not prove successor acknowledgment. Before exiting, register and read back a handoff guard under [native supervision](native-supervision.md), covering completed members whose delivered result has no continuation. Establish resumable responsibility for the next stage before closing the preceding guard. An Owner name or old completed run alone does not establish progress. Reconcile unknown comments; consume confirmed delivery without repeating implementation. Keep one effective recovery route per scope and preserve the original deadline and failure counters.

## Remove predictable blockers before the critical path starts

Before automatic continuation, check the convergence budget in the acceptance-continuation reference and use the earlier business / recovery deadline. Add new causes to the fixed matrix and original repair family before checking remaining rounds; renaming, progress and new runs create no fresh allowance. A stopped budget permits result preservation and cleanup only, without supervisory business restart.

- Include implementation, self-tests, delivery preparation and failure recovery in the first assignment. With existing authorization, have the implementer also prepare the non-protected branch / PR rather than changing roles for Git operations alone. The Leader retains independent gatekeeping.
- Minimal preflight checks the real entry point, correct isolated data type, full paid-work budget, target-repository authorization and downstream deployment / acceptance commands. Execute one minimal operation before a long route can expose the wrong data type or missing access. Do not automatically extend rules across repositories; preserve explicit prohibitions.
- During external CI / deployment waits, prepare isolated directories, dependencies, test scripts and evidence indexes. Formal acceptance on a pinned post-merge revision still requires deployment readiness and version checks. Preparation cannot establish acceptance PASS.
- A definite failure transitions immediately to diagnosis / actual repair rather than consuming remaining timer checks waiting for failure to become success. Inspect the latest branch and existing fixes before repairing an obsolete deployment. Preserve the original gap, counters and deadline across redispatch.

## Prefer deterministic waiting mechanisms

Prefer verified native Multica result notifications, platform events and condition waits. When a native condition supports the required fact, let the platform check it and wake one Owner only when satisfied, on definite failure or at expiry. Verify identity, access, filtering, deduplication, registration read-back and deadline cleanup first. Unsupported revision-ancestry or credited-resource conditions retain existing bounded native wakeups without a separate host probe or monitor. Invent no API and never describe model diagnosis as model-free detection.

Otherwise retain existing bounded wakeup / checkin mechanisms. Deployment and control-plane recovery keep their respective limits without another overlapping monitor. Make one minimal status query per run and end silently when unchanged. Do not have another model ask every minute whether work is complete, or run duplicate notification, polling and human-reminder routes. Preserve necessary deadline guards.

Resumption summaries carry only the current event, checkpoint reference, revision and remaining gaps. A fresh session may control context growth when the platform supports it and can access the checkpoint. Preserve task identity, access lineage, idempotency keys, passed evidence and failure counters. Do not alter everyday host configuration or required skills merely to shorten context.

## Measurable 10x targets

The host collects run records once and deduplicates by run ID. Separately track human reminders, runs without new input, repeated context reads, noncached input / output / cache reads, external waiting and gaps with no continuation owner. Missing usage is unknown, cumulative semantics require verification, and these values do not establish billing.

Pilot with comparable tasks under the same scope, gates, model and environment. The primary experimental targets are to reduce **runs without new input and repeated context reads each to at most 10% of baseline**. A zero baseline is not applicable, not infinite speedup. Report end-to-end duration, human intervention and independent PASS of every AC separately. Do not combine cached tokens, summed parallel durations or shorter external waiting into model-cost savings. Claim 10x only for a measured metric that meets its target; otherwise record the failure reason without weakening acceptance.

## Why it works and common failures

Keeping the next action, responsibility and readiness conditions in readable state avoids reconstructing the entire delivery chain every run. Moving unchanged checks outside the model can eliminate invocations themselves. Longer prompts, rereading this reference each run, treating a successful probe as business acceptance, ownerless checkpoints or additional supervisory models instead of event integration can erase the benefit. Read this reference when establishing / changing continuation; other resumptions read the record and current delta only.
