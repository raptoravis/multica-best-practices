# Bug Fix Starter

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
Bug Issue
  ↓ Determine the impact area (frontend? backend?)
  ↓
FrontendDev / BackendDev (per impact area)
  Reproduce → root cause → fix + regression test
  ↓
Leader (multica-verification skill)
  Independent rerun verification
  ├─ FAIL → back to the responsible implementer
  └─ PASS ↓
  ↓
Reviewer (business review, when necessary)
  ↓
Human
  Acceptance → Done
```

## Stage responsibilities

| Stage | Owner | Deliverable | Checked by |
| --- | --- | --- | --- |
| Reproduce | Frontend / BackendDev | Reproducible steps + root cause | — |
| Fix | Frontend / BackendDev | Minimal-scope fix + regression test | — |
| Verify | Leader | Independent rerun verdict (PASS / FAIL) | Leader (multica-verification skill) |
| Review | Reviewer | Business-risk judgment (when necessary) | Reviewer |
| Accept | Human | Ship / Done decision | Human |

## Differences from software-development

| Stage | Software Development | Bug Fix |
| --- | --- | --- |
| Design | Architect designs first | Skipped; reproduce + locate the root cause first |
| Implementation | Frontend / BackendDev (per scope) | Frontend / BackendDev (per impact area) |
| Gatekeeping | Leader with the multica-verification skill (G1–G3) | Leader reruns the fix verification with the multica-verification skill |
| Testing | Tester full acceptance | Targeted regression tests |
| Acceptance | Human | Human |

## Why there's no Architect

A bug's goal is "restore correct behavior," not "introduce a new capability." An extra design role only slows the fix down and adds context overhead.

This is exactly the repo's core principle:

> **Best practices aren't a fixed five-agent flow; they're the smallest Agent combination for each task type.**

## Setup

1. Create the Agents per [`../../agents/`](../../agents/): Leader / FrontendDev / BackendDev / Tester / Reviewer.
2. Copy the shared gatekeeping Skill: [`../../skills/leader/multica-verification/SKILL.md`](../../skills/leader/multica-verification/SKILL.md), mounted to the **Leader** (this Starter depends on this one Skill only).
3. Copy [`squad.md`](./squad.md) from this directory into the Squad Instructions (overrides the default orchestration).
4. Create the Bug Issue with [`issue.md`](./issue.md).
5. Assign it to the Squad.

Alternatively, describe the failure, reproduction and expected behavior to experimental host skill `multica-create-issue` in the template repository. It creates a Bug-template task and assigns the fix Squad without starting a model by default, retaining G0/G4. See [requirement intake](../../../../GET-STARTED.en.md#4-describe-a-requirement-and-create-the-task).

## Important reminder

Fix tasks are especially prone to "skipping verification to ship fast." CI, regression tests, and human approval must stay in the engineering system — don't rely on agent self-discipline.

## When to use

- Urgent production incident fixes
- Feature behavior doesn't match expectations
- Regression issues

## When not to use

- New feature development (use software-development)
- Large architecture migrations
