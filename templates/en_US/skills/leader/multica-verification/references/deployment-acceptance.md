# Synchronize automatic local acceptance after dev deployment

The following is the ordinary automatic delivery path. Explicit human acceptance of disclosed gaps, authorization to deliver the current revision or a closure instruction takes precedence under [acceptance continuation](acceptance-continuation.md). Record the human decision, original technical finding and per-operation authority separately rather than refusing authorized Git delivery / Done for the same gap or an old repair budget. Read back actual PR, required CI, merge and deployment facts honestly. Human acceptance does not invent online readiness; a missing platform PR association does not negate a remotely verified merge. Record stable links and SHAs while synchronization is pending.

The default path is local implementation and self-tests → independent pre-merge verification → push a non-protected branch, open a PR and verify required CI on its current HEAD → merge into `dev` → wait for dev to run a revision containing the change → immediately synchronize local dev and pin its acceptance SHA → independent local acceptance → G4 / Done. Add `test` / `sit` / production acceptance only when the user or product `MULTICA.md` explicitly requires it; a bug first observed on test does not by itself require waiting for a test release.

## Establish the acceptance target

Acceptance confirmation rule: once the Tester confirms per-AC PASS within the assigned acceptance scope using actual execution evidence, automatically report to the Leader and advance required next steps without asking a human whether to approve or continue. The Leader checks reusable independent evidence; reviewed automatically continues Required professional review. Once every AC, required gate and delivery condition closes, auto-pass G4 / Done instead of waiting for a human because of the G4 label. Definite FAIL returns automatically to the original author for repair and re-verification; transient environment blocks follow bounded recovery. Pause for human confirmation only when missing evidence, contradictory results, subjective acceptance uncertainty or essential input that cannot be obtained automatically prevents confirming acceptance. List concrete doubts and decisions once; no explicit reply means no approval. This rule governs acceptance confirmation; independent merge / release permissions still apply. Reuse applicable existing authorization without adding another acceptance confirmation.

At G0 record the integration / deploy branch, acceptance environment, configuration references for its URL and revision probe, deployment trigger, Owner and pending ACs. The integration / deploy branch defaults to `dev`, while acceptance runs on local dev; online dev deployment supplies only the synchronization trigger. Read the online revision probe, local startup / isolated data / verification commands and credential variable names from product `MULTICA.md` and platform configuration. Never guess URLs or require continuous shared online dev health. Treat existing ACs explicitly requiring another environment as a scope change rather than silently rewriting them.

After merging, retain the PR, full merge commit SHA, environment, pending ACs and recovery point. Deployment waiting is an unfinished in-progress phase; ordinary deployment delay does not itself require human escalation or BLOCKED. A confirmed failed deployment first enters the failed-gate / concurrent-update branch to diagnose and continue repairable work. Missing URL / probe / permissions, no automatic recovery or an exhausted wait deadline means BLOCKED with concrete unblock actions.

## Resumption mechanism

1. Inspect the original Issue's existing wakeups and active runs first. Identify this wait by Issue + environment + merge SHA, retain one Owner and the original thread, keep one active waiting group (one notification or timer plus any required deadline guard), and avoid overlapping acceptance work.
2. Prefer a verified deployment completion notification that writes back to the original Issue. Inspect supported events with `multica issue wakeup events`, then bind a known deployment task or only the original-Issue comment events from a trusted deployment Agent. Set an absolute deadline and `--on-timeout wake`; immediately read back the target, filters, enabled state and deadline. If notification arrives but the revision is still old, transition to bounded timed checks below without resetting the original deadline. PR merged / checks finished establishes merge / CI, not deployment completion.
3. The platform cannot watch an arbitrary URL and has no generic `deployment.completed` or `--until-deployed` condition. Without reliable notifications, use the bounded timer below: each Leader run performs one short deployment probe. This is an explicit exception to the no-polling-without-new-input rule; never sleep to keep a model run alive, loop inside it, or repeatedly register waits without a deadline.
4. Timer exhaustion / expiry disables the rule without guaranteeing a final report. Therefore pair the timer with one deadline `at` wakeup for the same Owner and thread, using the same recovery instructions. Read the timer's `expires_at` as the deadline and retain both rule IDs; on readiness, failure or cancellation disable the whole group. Never renew automatically after expiry.
5. Probe once more immediately after registration to close the notification-before-registration race; if already ready, disable this waiting rule before continuing acceptance. Failed registration, failed read-back or a disabled rule cannot establish working automatic resumption; disable any partially registered rules before reporting BLOCKED and the recovery point.

### Notification arrives before the revision: fall back to bounded timed checks

The original Issue recovery point must retain Issue / environment / merge SHA, Owner, original thread, the absolute deadline established at first registration, current wait kind, notification-rule ID, timer-rule ID and deadline-guard ID (leave uncreated entries empty). Notification mode does not require an existing timer's fire_count. Read only rules that actually exist; a missing timer is not a reason to stop.

Use a `once` notification rule with explicit `--on-timeout wake`. For example, when a trusted deployment Agent is verified to post notifications on the original Issue, use the following. First set `<WAIT-DEADLINE-UTC>` to an absolute time 1 hour after this wait begins, read it back and retain it; subsequent transitions must not restart that hour:

```text
multica issue wakeup create "<ISSUE-KEY>" --kind event --mode once --event comment.created --filter-actor-type agent --filter-actor-id "<DEPLOY-AGENT-ID>" --expires-at "<WAIT-DEADLINE-UTC>" --on-timeout wake --agent-id "<LEADER-ID>" --parent "<THREAD-ID>" --instruction-file "<UTF8-INSTRUCTION-FILE>" --output json
multica issue wakeup list "<ISSUE-KEY>" --output json
```

If a notification-triggered revision check still sees the old revision or is inconclusive because of transient network failure, and the original deadline has not passed, do not simply end the handoff or call checkin on an event rule. Disable the consumed notification rule, then reuse or register one timer plus one deadline guard for the same Owner / thread / merge SHA / original absolute deadline. Read back the rules, update the original recovery point and end this run. Do not duplicate matching rules; on partial failure disable registered rules before reporting BLOCKED. If the notification callback is already at the deadline, deployment explicitly failed, or essential permissions / configuration are missing, take the failure path without creating new rules.

```text
multica issue wakeup create "<ISSUE-KEY>" --kind every --every 5m --max-fires 12 --expires-at "<WAIT-DEADLINE-UTC>" --agent-id "<LEADER-ID>" --parent "<THREAD-ID>" --instruction-file "<UTF8-INSTRUCTION-FILE>" --output json
multica issue wakeup create "<ISSUE-KEY>" --kind at --at "<WAIT-DEADLINE-UTC>" --agent-id "<LEADER-ID>" --parent "<THREAD-ID>" --instruction-file "<UTF8-INSTRUCTION-FILE>" --output json
multica issue wakeup list "<ISSUE-KEY>" --output json
```

This transition only restores a continuation after consuming a one-shot notification. It never renews the deadline, consumes the same notification twice or depends on a human posting another resume message.

### CLI template without deployment notifications

Save the following instruction as a UTF-8 file, replace every placeholder, and verify the current workspace and permission to invoke the Leader before running. Reuse an existing matching rule instead of creating another. Defaults are one check every 5 minutes, at most 12 checks, and expiry after 1 hour. Adjust these bounds to the product's deployment duration; they are not a deployment SLA. Every command targets the original Issue; this template creates no deployment sub-issue.

```text
multica issue wakeup create "<ISSUE-KEY>" --kind every --every 5m --max-fires 12 --expires-in 1h --agent-id "<LEADER-ID>" --parent "<THREAD-ID>" --instruction-file "<UTF8-INSTRUCTION-FILE>" --output json
multica issue wakeup list "<ISSUE-KEY>" --output json
multica issue wakeup create "<ISSUE-KEY>" --kind at --at "<READ-BACK-EXPIRES-AT>" --agent-id "<LEADER-ID>" --parent "<THREAD-ID>" --instruction-file "<UTF8-INSTRUCTION-FILE>" --output json
multica issue wakeup list "<ISSUE-KEY>" --output json
```

Instruction file contents:

```text
Resume local dev integration acceptance for original Issue <ISSUE-KEY>. Owner=<LEADER-ID>, acceptance environment=local dev, revision-readiness signal=online dev deployment, target merge SHA=<FULL-MERGE-SHA>, PR=<PR-URL>. Read the online revision probe and local startup / verification / isolation configuration from <MULTICA-CONTEXT-REFERENCE>; pending ACs and pre-merge evidence are in <EVIDENCE-REFERENCE>. Do not require out-of-scope test / sit releases or trigger unauthorized deployments or production releases.
Read the current wait kind, original absolute deadline and existing notification / timer / guard IDs from the Issue recovery point. Read fire_count, max_fires and expires_at only when a timer exists; notification mode does not require timer fields, then check the Issue state, target SHA and active runs. If the Issue has ended, this target was superseded, or this waiting group was already disabled / already reported BLOCKED for the same merge SHA, disable any remaining rule and exit without repeating acceptance or posting duplicate BLOCKED comments. If another run is already performing acceptance, disable this waiting group and hand off to avoid overlap.
Perform one time-limited online dev deployment revision probe per run. The revision must equal the target merge SHA or demonstrably contain it by Git ancestry, and every affected service must match. A missing probe or unverifiable SHA never means ready. Online business-endpoint instability alone is not a reason to await online health: trusted deployed revision evidence suffices to synchronize locally, without default online business acceptance.
After notification, if the revision is still old or temporarily inconclusive before the deadline, follow the notification-before-revision fallback and read back timed rules; never checkin on an event. Only for every / cron runs with an old or temporarily inconclusive revision and checks / original time remaining, call multica issue wakeup checkin <ISSUE-KEY> <WAKEUP-ID> --note "dev does not yet contain the target commit; awaiting next check" and end without a new comment or another rule. This command is only for runs started by every / cron wakeups.
Once the online deployed revision contains the fix, disable every waiting rule and retain the deployed SHA / probe source / time. Immediately fetch origin dev and synchronize clean local dev or an isolated snapshot to the observed origin/dev SHA. Verify it contains the target merge SHA and pin it as the local acceptance SHA; after synchronization, before execution and after execution actual HEAD must exactly equal that SHA, with recorded results and any unexpected directory changes. Follow the local synchronization section to start the actual local application / dependencies and have a non-producer execute pending ACs; reviewed retains both local test-report gates. Only explicit online deployed T3 additionally requires G2.5; local results are not online T3 PASS. Do not automatically pull during acceptance or restart this pinned snapshot when online merges advance; only actual local revision / configuration / dependency changes invalidate affected evidence. Complete G4 / Done only after every AC closes.
On a confirmed deployment failure, disable the old waiting group, preserve original failure evidence and follow the failed-gate / concurrent-update branch to check the parent baseline, latest branch and existing deployments. Actually hand off authorized actionable repairs and retain continuation; do not merely report BLOCKED and stop. Missing essential access / revision evidence, no authorized actionable recovery, or a final check / original deadline without readiness closes the wait with one BLOCKED report and concrete unblock actions, never blind renewal. For a merged repair, retain the new revision / run relationship and continue for that target; unrelated updates cannot extend the original deadline. Return business acceptance FAIL to the original author.
```

Report readiness / failure / final-check results normally to the original thread; do not use silent `checkin` on those paths. On readiness / failure / cancellation, disable each rule ID in the group:

```text
multica issue wakeup disable "<ISSUE-KEY>" "<WAKEUP-ID>"
```

## Readiness evidence and acceptance record

- For every affected service, compare the deployment record's branch / environment with the actual running revision probe. With complete Git objects, verify inclusion using `git merge-base --is-ancestor <MERGE-SHA> <DEPLOYED-SHA>`. A higher version number, later timestamp, HTTP 200, merged PR or green CI alone is insufficient. Obtain missing commit objects from a read-only source first; a failed lookup never proves inclusion.
- The Leader independently verifies or dispatches a non-producer for local real-application browser / API ACs, separately recording merge SHA, online deployed SHA, local acceptance SHA, local configuration / dependencies, time, actions, results and log references. Do not invent deployment waits for documentation / local-only tasks that do not require deployment.
- A newer dev deployment can include several merges: proving inclusion of this fix is sufficient; deployed SHA need not exactly equal this merge SHA. Close the corresponding waiting rule on completion, failure, cancellation or target supersession while preserving original evidence.

## Synchronize local dev and pin its revision

Immediately fetch when the online revision contains the fix, capture the observed `origin/dev` SHA as the local acceptance SHA, and verify it also contains the target merge SHA. It may be newer than the online deployed SHA; record both separately rather than claiming local results establish online behavior. Once acceptance starts, do not follow later `origin/dev` or online merges unless this fix / AC scope changes.

```text
git fetch origin dev
git rev-parse origin/dev
git merge-base --is-ancestor <MERGE-SHA> <OBSERVED-DEPLOYED-SHA>
git merge-base --is-ancestor <MERGE-SHA> <LOCAL-ACCEPTANCE-SHA>
```

Resolve every SHA placeholder to a full commit object first. Only exit code 0 from `merge-base` proves inclusion; distinguish non-inclusion from lookup failure. Only switch to local dev when the working directory is clean, unused by other runs, and an existing local dev branch already equals or precedes the pinned target via `git show-ref --verify --quiet refs/heads/dev` and `git merge-base --is-ancestor refs/heads/dev <LOCAL-ACCEPTANCE-SHA>` (check before switching so a missing or diverged local dev never mutates the currently checked-out branch), then run `git merge --ff-only <LOCAL-ACCEPTANCE-SHA>`. When local dev is absent, ahead, diverged, dirty or occupied, preserve existing work through an isolated snapshot outside the repository root (or under a Git-ignored path) instead of forcing a rollback. Merge success (including Already up to date) does not establish actual HEAD equality. Do not pull an unpinned target during acceptance. Use the ordinary worktree example below only if materializing the target commit cannot write protected env files. Otherwise complete the no-checkout / sparse exclusions in the isolated-snapshot section first, never checkout and delete afterward. Use the supported equivalent for host-managed workspaces. Create the isolated snapshot as follows:

```text
git worktree add --detach "<LOCAL-ACCEPTANCE-DIR>" "<LOCAL-ACCEPTANCE-SHA>"
```

After synchronization, run these checks in the actual acceptance directory, both for existing dev and a new worktree; target-commit ancestry alone is insufficient:

```text
git rev-parse HEAD
git status --porcelain
```

`git rev-parse HEAD` must exactly equal the recorded full `<LOCAL-ACCEPTANCE-SHA>`. Check HEAD again before AC execution / application startup and after completion; include all three checks and directory changes in the report. A mismatch or unexpected source change invalidates affected PASS evidence; never label a different actual revision as the target SHA. Preserve the existing work and reverify affected checks in an unused isolated snapshot. Record expected generated logs / caches under product conventions; they never justify discarding source changes.

Never automatically reset / clean / stash / force-push to tidy the existing work. Install / start actual local dependencies, use isolated test data and execute ACs following product MULTICA.md. Missing local credentials / data / dependencies means BLOCKED, not a reason to await online stability or replace real ACs with mocks. For unrelated failures introduced by other merges, preserve snapshot evidence and independently establish attribution; do not automatically blame this fix or ignore failing required checks. After acceptance concludes and evidence is saved, stop local application processes started for this run and remove any temporary isolated worktree created for this run with `git worktree remove` while preserving the main working copy.

## Failed deployment gates and concurrent updates

1. Distinguish failed observation from failed deployment. API EOFs, timeouts or unavailable logs do not establish failure. Verify workflow / job / HEAD / branch, the failing step and original logs; retain test IDs, stack traces and sanitized evidence. PR CI success is not deployment success.
2. For code or fixture failures, reproduce the affected case on the original parent baseline, then inspect the latest target branch, existing PRs and deployment runs. If another change already fixes it, check the diff, original test intent and actual gate result on that SHA. Reuse applicable independent CI instead of rerunning everything or creating a duplicate repair PR on an old baseline. A new deployment must contain this fix; timestamps and version numbers alone are insufficient.
3. For an unresolved blocker within existing scope and authorization, verify handoff to the original author or minimum appropriate implementer while retaining one acceptance Owner. Never remove tests, weaken assertions, bypass safety gates or change pricing / environments to pass. Retry transient infrastructure failures within existing bounds, preferably failed work only. Do not blindly rerun broken or superseded HEADs. Escalate real high-risk semantic changes, hard access blocks and exhausted no-progress limits on the same gap.
4. On confirmed failure, close the old wait group, retain logs and enter repair; keep the workflow in progress while a verified continuation exists. After a repair merges, record the new deployment run and its relationship to the target merge SHA, then resume affected work. Unrelated branch updates cannot reset deadlines or restart full acceptance. BLOCKED is for a gap with no authorized actionable recovery / essential access, or an exhausted wait limit, never endless renewal.

## Stalled execution and supervised takeover

- Record the last meaningful execution evidence, phase, current run ID, command hard timeout and recovery Owner. Tool start / completion, verifiable command progress and artifact changes establish progress. Online status, token_count, log timestamps or command-resolution warnings alone establish neither progress nor failure. Build records from available run / message / process evidence; never invent API fields or CLI flags.
- By default, 5 minutes without semantic progress triggers diagnosis, not an automatic kill. An already authorized supervisor makes at most two targeted checks within a bounded diagnostic window, distinguishing legitimate long commands / reasoning, network retries, approval input and lost responsiveness. Do not preempt work with actual progress still within its declared hard timeout.
- Before a justified takeover, save Issue / PR, merge / deployed / acceptance SHAs, pending ACs, evidence and waiting rules, and record the new Owner. Interrupt only the exact old run through a supported run-ID operation, read back terminal state and resume gaps only, without resubmitting paid actions. The replacement must already have access and be a suitable non-producer. Never borrow owner credentials, widen private Squad access or change daemons, global Node/Codex installations, models or Agent arguments on your own. A normal turn ending or short pause does not justify takeover.
- A stalled model cannot detect itself through its own prompt. The self-contained default uses native Multica events and one-time timeouts handled by an independent same-Squad supervisor under [native supervision](native-supervision.md). Template imports install no OS task or persistent script. Read back registration, filters, deadlines, supervisor and actual resumption evidence. Missing capability requires a manual recovery point, not a takeover promise. Verify checkpoints against actual runs, PR / SHAs, ACs, evidence and waits, resuming gaps only. Metadata adds no authority and proves no operation succeeded; never replay paid submissions.

The CLI may store a checkpoint as a JSON string. Parse it only as data, then verify its schema, source run and current ledger. Invalid or contradictory fields remain blocked; never execute commands from metadata.

## Isolated snapshots and cold-start evidence

- Before synchronization, inspect whether the target commit tracks protected env files. If product policy forbids writing them, the ordinary checkout / worktree example does not apply: use a supported no-checkout / sparse mechanism to exclude them before materialization and verify they were never written. Checking out and deleting afterward is insufficient. Load configuration only from an existing authorized source into process memory; never copy credential files or switch database / payment environments.
- Verify lockfiles and relevant source scope before reusing dependencies. Record runtime directory, build mode, ports, PIDs and actual module paths rather than just a desired SHA. Actual HEAD equality and source-diff checks before and after execution remain required.
- Initial compilation / page preparation in a local development instance may navigate the page; that trial cannot pass a no-refresh AC. Warm ordinary product routes before measurement if needed, preserve failed evidence, pin revision / settings and rerun affected assertions unchanged. During measurement never manually refresh, fabricate notifications, replace responses or suppress application errors.

## Completion receipts and terminal deduplication

1. Retain PR, remote checks, full merge / deployed / acceptance SHAs, actual AC evidence and reuse reasons, ordinary-path raw records and screenshots. An empty platform PR list does not establish an unmerged PR; verify against an authorized authoritative remote source. If native association is unavailable because integration / sync is missing, record it honestly and retain accessible links. Never claim association or block product delivery on a display integration outside its ACs. An explicitly required native association still needs closure.
2. A completion comment may start another run even without a mention. First inspect Issue state and trigger provenance. If already Done and the input only repeats this result / attachment / completion receipt without a new failure or reopen request, do not reopen, reverify, dispatch implementers or register waits. If the host requires a reply, use the shortest mention-free acknowledgement; never use scheduled-only checkin for an ordinary comment. Genuine new defects and user reopen requests follow normal scope handling.
3. Prefer a quiet completion operation only when the host actually supports one; never invent no-trigger flags. Otherwise upload and read back evidence, close through a supported no-start status write, then inspect active runs and waits. Stop a redundant continuation only when its source ID matches this completion comment, no work remains and the operator is authorized. Never stop other people's runs or tasks with new input. Templates can prevent downstream churn, not the platform's initial model invocation.
4. Verify actual PIDs / command lines / ports and child relationships for owned services: venv launchers and Next CLI parents may not own the listener. Save evidence first, stop only this run's verified process tree and confirm listeners are gone. Protect existing user services and directories. Verify ownership, paths and changes before removing a temporary worktree, without force-cleaning. Finally confirm Done and no unnecessary active continuations or waits; local acceptance PASS alone is not delivery completion.

## Why it works and common failures

Separating the online revision signal from pinned local acceptance permits merge-triggered deployment while preventing continuous shared dev merges from changing the acceptance revision. Notification preference, a bounded timer fallback and silent checkin avoid dependence on human updates and repetitive comments. Common failures include treating PR CI as deployment, waiting for an unrelated test branch, comparing only version strings, creating duplicate timers or extending expired waits forever.

This is a template contract requiring host wakeup / checkin support and environment revision evidence. Missing integration or live validation cannot establish deployed automatic acceptance. See ROADMAP for live validation status.
