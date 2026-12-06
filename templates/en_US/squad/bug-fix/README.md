# Bug Fix Starter

**Optional external implementation (experimental)**: add `external` (member intake retains `hand-off`; Agent intake adds `external` before assignment), copy requirements externally and wait blocked. Authorized human completion is G4 without required PR/commit hash or another acceptance reply; all other work stays external. Internal stages are `SKIPPED_EXTERNAL`; unselected tasks retain defaults below. See the [manual handoff protocol](../../skills/leader/multica-verification/references/external-implementation.md); live validation is pending.

> **Workflow isolation**: Squad tasks invoke only `multica-*` skills, declared in Squad and all member Instructions. Setup reads host evidence while preserving all enabled skills and daily configuration. Availability is not invocation; inventory and templates do not verify actual tasks. G0/G4 remain human decisions. See [isolation checks](../../../../docs/en_US/role-skills-architecture.md#workflow-isolation).

> The minimal squad combination: **bug fixes don't go through the Architect.**
> Reuses the Agents under [`../../agents/`](../../agents/) (Leader / FrontendDev / BackendDev / Tester / Reviewer); only the orchestration changes.

## Flow

For complete initial setup, use the [unified entry point](../../../../QUICK-START.en.md#recommended-unified-setup): `python multica-setup.py --mode run --language en_US`. It installs development/fix Squads and product context by default. For shared workspace sync, follow the terminal's next steps and add `--bridge` to configure the interface. To sync only this fix Squad, keep using the standalone command below.

For Agent-assisted initial setup, invoke the experimental `multica-setup` host skill in the template repository; it stays outside this Squad's bindings and unified setup still installs both Squads by default. See [getting started](../../../../GET-STARTED.en.md).

See [unified-entry validation](../../../../docs/en_US/onboarding-validation.md) for automated cold-setup and repeat acceptance scope.

Automatic setup: run `python scripts/multica-sync/launch.py --starter bug-fix` from the repository root to preview the 5-agent squad; add `--mode run` to synchronize. See [sync instructions](../../../../scripts/multica-sync/README.md).

Optional team → private interface-agent execution: bootstrap development and fix Squads, preview with `scripts/multica-bridge/bridge.py interface-setup`, and add `--setup-mode run` to create or reuse an owned interface agent and save v2 config. Select workspaces and routes interactively; optional selectors are `--development-squad` / `--fix-squad` / `--interface-name` / `--interface-agent` / `--runtime`, with no routine Agent UUID lookup. The interface agent keeps parent ownership and assigns one execution child to the development or fix Squad; this Starter roster stays unchanged. `scripts/multica-bridge/bridge.py` previews by default. Complete the source only after both selected child and parent are `done` and the interface agent provides a valid public summary; preserve G0/G4, independent review and `in_review`. Legacy `scripts/multica-bridge/bridge.py setup` retains v1 fixed-squad / explicit `--agent` modes without migration. See the [bridge guide](../../../../docs/en_US/workspace-bridge.md).

Default setup discovers project manifests and test configuration and fills reliable facts, asking only about unresolved required fields. Complete repos repeat without questions; explicitly deferred facts remain PENDING. See [unified setup](../../../../QUICK-START.en.md#recommended-unified-setup).

Default squad name: `BugfixSquad`.

```text
Bug Issue → human G0 → implementer (reproduce / root cause / fix / self-test)
          → Leader independent verification → in_review → human G4 acceptance → Done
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
| Accept | Human | Ship / Done decision | Human |

## Differences from software-development

| Stage | Software Development | Bug Fix |
| --- | --- | --- |
| Design | Brief plan by default; Architect only for major design | Reproduce + root cause; no default separate design phase |
| Implementation | Frontend / BackendDev (per scope) | Frontend / BackendDev (per impact area) |
| Gatekeeping | Leader independent verification (one default convergence) | Leader independent verification (one default convergence) |
| Testing | Implementer self-tests; Tester for gaps | Targeted regression; Tester for gaps |
| Acceptance | Human | Human |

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

Keep short notes and log references in the current Issue, full logs in attachments / agreed repo locations. Ordinary bugs need no new contracts or multi-phase reports. Humans confirm G0/G4; cite applicable prior G0 approval.

Fix tasks are especially prone to "skipping verification to ship fast." CI, regression tests, and human approval must stay in the engineering system — don't rely on agent self-discipline.

## When to use

- Urgent production incident fixes
- Feature behavior doesn't match expectations
- Regression issues

## When not to use

- New feature development (use software-development)
- Large architecture migrations
