# Bug Fix Starter

> **Self-contained supervision**: the Leader registers native events and a one-time timeout for an independent same-Squad supervisor (normally a non-producer Tester), with no external program. Copy updated Leader / Tester / Squad Instructions and the complete verification skill; actual tasks must read back registration. Diagnosis still consumes model resources and reviewed gates remain unchanged. See [native supervision](../../../../docs/en_US/native-supervision.md).

> **Host preflight and required skills**: Setup reads host evidence and required `multica-*` skill bindings while preserving all enabled skills and daily configuration, without restricting other skills. Missing required `multica-*` skills mean BLOCKED. Both G0 and G4 auto-pass when objectively confirmed, pausing for human confirmation only for real high risk or acceptance uncertainty. See [preflight checks](../../../../docs/en_US/role-skills-architecture.md#host-preflight-and-required-skills).

> The minimal squad combination: **bug fixes don't go through the Architect.**
> Reuses the Agents under [`../../agents/`](../../agents/) (Leader / FrontendDev / BackendDev / Tester / Reviewer); only the orchestration changes.

## Flow

For complete initial setup, use the [unified entry point](../../../../QUICK-START.en.md#recommended-unified-setup): `python multica-setup.py --mode run --output-lang en --language en_US`. It creates `<user>[<host>]-` prefixed development/fix Squads, Bots and product context directly in the target workspace. To sync only this fix Squad, keep using the standalone command below.

For Agent-assisted initial setup, invoke the experimental `multica-setup` host skill in the template repository; it stays outside this Squad's bindings and unified setup still installs both Squads by default. See [getting started](../../../../GET-STARTED.en.md).

See [unified-entry validation](../../../../docs/en_US/onboarding-validation.md) for automated cold-setup and repeat acceptance scope.

Automatic setup: run `python scripts/multica-sync/launch.py --starter bug-fix` from the repository root to preview the 5-agent squad; add `--mode run` to synchronize. See [sync instructions](../../../../scripts/multica-sync/README.md).

Squads and Bots are created directly in the target workspace with a `<user>[<host>]-` prefix (e.g. `alice[pc-work]-BugfixSquad`, `alice[pc-work]-Leader`) to avoid name collisions across members without workspace bridging. See [naming conventions](../../../../docs/en_US/naming-conventions.md).

Default setup discovers project manifests and test configuration and fills reliable facts, asking only about unresolved required fields. Complete repos repeat without questions; explicitly deferred facts remain PENDING. See [unified setup](../../../../QUICK-START.en.md#recommended-unified-setup).

Default squad name: `BugfixSquad`.

```text
Bug Issue → G0 default-approved (human only for high risk / conflict / missing input) → implementer (reproduce / root cause / fix / self-test)
          → Leader independent verification → push branch & open PR → verify required remote CI green → auto-merge non-high-risk integration-branch PR (e.g. `dev`) → online deployed revision contains fix → synchronize pinned local dev for acceptance
          → G4 (auto-pass Done once all ACs close; merge first then continue post-merge re-checks if needed; `in_review` human confirmation only for high risk / production branches / blocked branch protection)
```

Default to the Leader and necessary implementers. Tester fills verification gaps; Reviewer is enabled for required risks, never merely because roles exist. Reusable independent evidence must match this revision / scope / environment and be checked by the Leader. Author-only self-tests or evidence gaps require independent reruns.

Escalate security / permissions, money, data migration / loss, breaking compatibility, production incidents / releases or major architecture risks to humans first, then add independent review and necessary regression. Retain G2.5 / deployed T3 when acceptance needs deployment; missing environment means BLOCKED, never substitute local mocks. Recheck affected work only; scope / AC changes require G0 reconfirmation.

## Stage responsibilities

| Stage | Owner | Deliverable | Checked by |
| --- | --- | --- | --- |
| Reproduce | Frontend / BackendDev | Reproducible steps + root cause | — |
| Fix | Frontend / BackendDev | Minimal-scope fix + regression test | — |
| Verify | Leader | Check independent evidence or rerun gaps (PASS / FAIL / BLOCKED) | Leader (multica-verification skill) |
| Review | Reviewer | Business-risk judgment (when necessary) | Reviewer |
| Accept | Auto-pass / Human on escalation | Do not interrupt humans unless necessary: once independent verification PASSes and required CI is green with no conflicts, the Leader directly auto-merges non-high-risk integration-branch PRs (e.g. `dev`) and verifies the merge commit SHA (never blocking on interactive PR guides or post-merge deployment re-checks), marking Done once all ACs close; enter `in_review` only on high risk, production branches, hard branch-protection blocks, or fix uncertainty | Auto-pass / Human on escalation |

## Differences from software-development

| Stage | Software Development | Bug Fix |
| --- | --- | --- |
| Design | Brief plan by default; Architect only for major design | Reproduce + root cause; no default separate design phase |
| Implementation | Frontend / BackendDev (per scope) | Frontend / BackendDev (per impact area) |
| Gatekeeping | Leader independent verification (one default convergence) | Leader independent verification (one default convergence) |
| Testing | Implementer self-tests; Tester for gaps | Targeted regression; Tester for gaps |
| Acceptance | G4 (auto-pass; Human on high risk / uncertainty) | G4 (auto-pass; Human on high risk / uncertainty) |

Pre-merge verification may PASS only for an explicitly listed pre-merge scope: code, relevant regressions and required reviews need independent evidence. Only ACs requiring the post-merge integrated revision (by default the synchronized local dev snapshot) remain pending, each with its dependency reason, Owner, target environment / revision and resumption trigger; never label them PASS or N/A. Other evidence gaps remain FAIL / BLOCKED and cannot be deferred this way. A pre-merge scope PASS is not whole-Issue acceptance PASS; G4 / Done still requires every AC to close.

Acceptance confirmation rule: once the Tester confirms per-AC PASS within the assigned acceptance scope using actual execution evidence, automatically report to the Leader and advance required next steps without asking a human whether to approve or continue. The Leader checks reusable independent evidence; reviewed automatically continues Required professional review. Once every AC, required gate and delivery condition closes, auto-pass G4 / Done instead of waiting for a human because of the G4 label. Definite FAIL returns automatically to the original author for repair and re-verification; transient environment blocks follow bounded recovery. Pause for human confirmation only when missing evidence, contradictory results, subjective acceptance uncertainty or essential input that cannot be obtained automatically prevents confirming acceptance. List concrete doubts and decisions once; no explicit reply means no approval. This rule governs acceptance confirmation; independent merge / release permissions still apply. Reuse applicable existing authorization without adding another acceptance confirmation.

Default acceptance uses a local dev snapshot: local changes and self-tests → independent pre-merge verification → commit / push a non-protected branch and open a PR → required CI green → merge into `dev` → online dev deploys a revision containing the merge SHA → immediately fetch and synchronize local dev, pinning an acceptance SHA → non-producer executes ACs locally → G4 / Done. Online dev supplies revision readiness only, not the default acceptance environment; do not wait for continuous health or for merges to stop, and do not restart local acceptance whenever online dev advances. Synchronize a clean directory by fast-forward; preserve dirty / diverged work and use an isolated snapshot instead of reset / clean / force-push. Record the merge SHA, online deployed SHA and local acceptance SHA, verifying that the local snapshot contains the fix. After merging, the Leader registers and reads back a resumable wait: trusted deployment notifications first, otherwise revision checks every 5 minutes, at most 12 times within 1 hour, plus a deadline guard. Keep normal waiting in progress and silently check in without changes; on readiness close the wait and automatically synchronize for acceptance. Actually hand off repairable deployment failures and continue within existing authorization. Missing essential evidence / permissions, failures without automatic recovery or an expired wait mean BLOCKED. Perform online dev / test / sit or deployed T3 acceptance only when explicitly required by the user / product. Local results are not online deployed evidence; reviewed retains Required artifact two-layer gates. Follow `multica-verification` for synchronization, version pinning and recovery.

## Why there's no Architect

A bug's goal is "restore correct behavior," not "introduce a new capability." An extra design role only slows the fix down and adds context overhead.

This is exactly the repo's core principle:

> **Best practices aren't a fixed five-agent flow; they're the smallest Agent combination for each task type.**

## Setup

1. Create Leader + necessary FrontendDev / BackendDev per [`../../agents/`](../../agents/); enable Tester / Reviewer by task risk.
2. Copy the shared gatekeeping Skill: [`../../skills/leader/multica-verification/SKILL.md`](../../skills/leader/multica-verification/SKILL.md), mounted to the **Leader** (required for Leader; implementers and optional roles still need their own required bindings; see the [skill inventory](../../skills/README.md)).
3. Copy [`squad.md`](./squad.md) from this directory into the Squad Instructions (overrides the default orchestration).
4. Create the Bug Issue with [`issue.md`](./issue.md).
5. Assign it to the Squad.

Alternatively, describe the failure, reproduction and expected behavior to experimental host skill `multica-create-issue` in the template repository. It creates a Bug-template task and assigns the fix Squad without starting a model by default, retaining G0/G4. See [requirement intake](../../../../GET-STARTED.en.md#4-describe-a-requirement-and-create-the-task).

## Important reminder

Keep short notes and log references in the current Issue, full logs in attachments / agreed repo locations. Ordinary bugs need no new contracts or multi-phase reports. G0 is default-approved, human only for high risk / scope conflict / missing input; G4 auto-passes after independent verification when objectively confirmed with no high risk (human only for high risk or acceptance uncertainty); cite applicable prior G0 approval.

Fix tasks are especially prone to "skipping verification to ship fast." CI, regression tests, and human approval must stay in the engineering system — don't rely on agent self-discipline.

## When to use

- Urgent production incident fixes
- Feature behavior doesn't match expectations
- Regression issues

## When not to use

- New feature development (use software-development)
- Large architecture migrations
