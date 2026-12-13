# Software Development Starter

> **Self-contained supervision**: the Leader registers native events and a one-time timeout for an independent same-Squad supervisor (normally a non-producer Tester), with no external program. Copy updated Leader / Tester / Squad Instructions and the complete verification skill; actual tasks must read back registration. Diagnosis still consumes model resources and reviewed gates remain unchanged. See [native supervision](../../../../docs/en_US/native-supervision.md).

> **Host preflight and required skills**: Setup reads host evidence and required `multica-*` skill bindings while preserving all enabled skills and daily configuration, without restricting other skills. Missing required `multica-*` skills mean BLOCKED. Both G0 and G4 auto-pass when objectively confirmed, pausing for human confirmation only for real high risk or acceptance uncertainty. See [preflight checks](../../../../docs/en_US/role-skills-architecture.md#host-preflight-and-required-skills).

> An out-of-the-box Multica squad for regular software feature development.
> **Copy → Paste → Run**, up and running in 5 minutes.

## Team

For first setup, use the [unified entry point](../../../../QUICK-START.en.md#recommended-unified-setup): `python multica-setup.py --mode run --output-lang en --language en_US`. It discovers tools, reuses auth/selections, creates `<user>[<host>]-` prefixed development/fix Squads and Bots directly in the target workspace and initializes context, then follow the terminal's next steps. Standalone operations remain below.

For Agent-assisted initial setup, invoke the experimental `multica-setup` host skill in the template repository; it stays outside this Squad's bindings. See [getting started](../../../../GET-STARTED.en.md).

See [unified-entry validation](../../../../docs/en_US/onboarding-validation.md) for automated cold-setup and repeat acceptance scope.

Automatic setup: run `python scripts/multica-sync/launch.py --starter software-development` from the repository root to preview the 9-agent squad; add `--mode run` to synchronize. See [sync instructions](../../../../scripts/multica-sync/README.md).

Squads and Bots are created directly in the target workspace with a `<user>[<host>]-` prefix (e.g. `alice[pc-work]-DevSquad`, `alice[pc-work]-Leader`) to avoid name collisions across members without workspace bridging. See [naming conventions](../../../../docs/en_US/naming-conventions.md).

Default setup discovers project manifests and test configuration and fills reliable facts, asking only about unresolved required fields. Complete repos repeat without questions; explicitly deferred facts remain PENDING. See [unified setup](../../../../QUICK-START.en.md#recommended-unified-setup).

Default squad name: `DevSquad`.

```text
Leader (orchestration / independent verification) → necessary implementers
Add by risk: PM / Architect / Designer / Tester / Reviewer / DevOps
```

## Workflow

```text
Issue → G0 default-approved (human only for high risk / conflict / missing input) → minimum implementers (brief plan + implementation + self-test)
      → Leader independent verification → push branch & open PR → verify required remote CI green → auto-merge non-high-risk integration-branch PR (e.g. `dev`) → online deployed revision contains fix → synchronize pinned local dev for acceptance
      → G4 (auto-pass Done once all ACs close; merge first then continue post-merge re-checks if needed; `in_review` human confirmation only for high risk / production branches / blocked branch protection)
```

Dispatch only implementers needed for this change. A created role need not appear on every task. Complete plan, implementation and tests in one assignment without gating every intermediate note. G2 implementation and G3 acceptance evidence may converge in the same independent verification pass.

## Artifacts and gates

| Required item | Content | Owner |
| --- | --- | --- |
| G0 | Goal, scope, non-goals, ACs, Owner, verification and risk; cite applicable prior approval | Default-approved, Leader records; human confirms only for high risk / scope conflict / missing input |
| Implementation delivery | Code and relevant tests, changed files, brief plan, per-AC results, revision and log references | Responsible implementers |
| Independent verification | Inspect diff; check trustworthy same-revision / scope / environment CI or non-producer evidence; independently rerun gaps | Leader (`multica-verification`) |
| G4 | Do not interrupt humans unless necessary: once independent verification PASSes and required remote CI is all green with no conflicts, the Leader directly auto-merges non-high-risk non-production integration-branch PRs (e.g. `dev`) and verifies the merge commit SHA (never blocking on interactive PR guides or post-merge downstream deployment re-checks), auto-passing Done once all ACs close or continuing post-deployment verification if needed; enter `in_review` only on high risk, production main branches (e.g. `main`), hard branch-protection/permission blocks, or uncertainty about the change itself (never mark Done while CI is pending/failed or the PR is unmerged; never auto-merge into production branches or ship without authorization) | Auto-pass / Human on escalation |

Pre-merge verification may PASS only for an explicitly listed pre-merge scope: code, relevant regressions and required reviews need independent evidence. Only ACs requiring the post-merge integrated revision (by default the synchronized local dev snapshot) remain pending, each with its dependency reason, Owner, target environment / revision and resumption trigger; never label them PASS or N/A. Other evidence gaps remain FAIL / BLOCKED and cannot be deferred this way. A pre-merge scope PASS is not whole-Issue acceptance PASS; G4 / Done still requires every AC to close.

Acceptance confirmation rule: once the Tester confirms per-AC PASS within the assigned acceptance scope using actual execution evidence, automatically report to the Leader and advance required next steps without asking a human whether to approve or continue. The Leader checks reusable independent evidence; reviewed automatically continues Required professional review. Once every AC, required gate and delivery condition closes, auto-pass G4 / Done instead of waiting for a human because of the G4 label. Definite FAIL returns automatically to the original author for repair and re-verification; transient environment blocks follow bounded recovery. Pause for human confirmation only when missing evidence, contradictory results, subjective acceptance uncertainty or essential input that cannot be obtained automatically prevents confirming acceptance. List concrete doubts and decisions once; no explicit reply means no approval. This rule governs acceptance confirmation; independent merge / release permissions still apply. Reuse applicable existing authorization without adding another acceptance confirmation.

Default acceptance uses a local dev snapshot: local changes and self-tests → independent pre-merge verification → commit / push a non-protected branch and open a PR → required CI green → merge into `dev` → online dev deploys a revision containing the merge SHA → immediately fetch and synchronize local dev, pinning an acceptance SHA → non-producer executes ACs locally → G4 / Done. Online dev supplies revision readiness only, not the default acceptance environment; do not wait for continuous health or for merges to stop, and do not restart local acceptance whenever online dev advances. Synchronize a clean directory by fast-forward; preserve dirty / diverged work and use an isolated snapshot instead of reset / clean / force-push. Record the merge SHA, online deployed SHA and local acceptance SHA, verifying that the local snapshot contains the fix. After merging, the Leader registers and reads back a resumable wait: trusted deployment notifications first, otherwise revision checks every 5 minutes, at most 12 times within 1 hour, plus a deadline guard. Keep normal waiting in progress and silently check in without changes; on readiness close the wait and automatically synchronize for acceptance. Actually hand off repairable deployment failures and continue within existing authorization. Missing essential evidence / permissions, failures without automatic recovery or an expired wait mean BLOCKED. Perform online dev / test / sit or deployed T3 acceptance only when explicitly required by the user / product. Local results are not online deployed evidence; reviewed retains Required artifact two-layer gates. Follow `multica-verification` for synchronization, version pinning and recovery.

Keep short notes in the current Issue and full logs in attachments or agreed repo locations; handoffs carry key output and stable references. Recheck only affected work with reasons; scope / AC changes return to G0.

| Trigger | Added step |
| --- | --- |
| Multi-party requirement alignment / formal PRD | ProductManager clarifies and publishes necessary artifacts |
| Cross-system work, major constraints, hard-to-reverse decisions / new critical interactions | Necessary technical / UI design and G1 |
| New / changed API or cross-end dependency | Update the needed contract; only dependent work waits |
| Testing gaps, cross-module regression, specialized automation | Tester adds specific scenarios and execution; no default full T1/T2/T3 |
| Security / permissions, money, data migration / loss, breaking compatibility, production incidents / releases, major architecture | Escalate to humans first; add independent Reviewer and necessary design / regression |
| Acceptance requires real deployment | G2.5 URL / revision evidence before deployed T3; reuse valid environments, BLOCKED if missing |

New deployments, production-branch merges and releases require authorization (non-high-risk integration-branch PRs may auto-merge once independent verification PASSes and required remote CI is green with no conflicts). Record N/A once at G0 if deployment is unnecessary and run real local regression. Optional roles cannot bypass high-risk controls; missing capability means BLOCKED. Explicitly choose [`software-development-reviewed`](../software-development-reviewed) for professional review of each formal artifact; its two-layer gates remain.

## When to use

- New features / small-to-medium changes
- API, backend, frontend development (frontend/backend can be split; routed by the Issue scope)
- Refactoring with clear requirements

## When not to use

- Urgent production incidents → use the [`bug-fix`](../bug-fix/README.md) Starter
- Large architecture migrations
- Highly vague product exploration

## 5-minute setup

### Step 1 — Create the Agents

Create Agents in Multica (decide which ones per your scope; naming follows "role + project + member-id" in [`docs/naming-conventions.md`](../../../../docs/en_US/naming-conventions.md)). Default execution needs only Leader + the responsible implementer:

```text
Leader
FrontendDev or BackendDev (both only for cross-end work)
```

Add `DevOps` when scope includes CI/CD; `ProductManager` when the Issue doesn't already provide a ready scope. Copy the code block from the matching file under [`../../agents/`](../../agents/) into each Agent's Instructions.

> Create or reuse a Leader Agent and select it as the Squad `leader_id`. `leader.md` defines its role; `squad.md` provides orchestration injected into that Leader. The automatic 9-agent roster includes the Leader. Enable Designer when UI artifacts are in scope.

### Step 2 — Create the Skills

Create and bind skills required by the selected roles; see the [complete 29-skill inventory](../../skills/README.md). The table below lists common examples and does not replace required per-role bindings:

| Skill | Source | Mount to |
| --- | --- | --- |
| `multica-verification` (gatekeeping, required) | [`../../skills/leader/multica-verification/SKILL.md`](../../skills/leader/multica-verification/SKILL.md) | **Leader** |
| `multica-test-t1-design` | [`../../skills/tester/multica-test-t1-design/SKILL.md`](../../skills/tester/multica-test-t1-design/SKILL.md) | Tester |
| `multica-pm-requirement-spec` | [`../../skills/product-manager/multica-pm-requirement-spec/SKILL.md`](../../skills/product-manager/multica-pm-requirement-spec/SKILL.md) | ProductManager |
| `multica-technical-design` | [`../../skills/architect/multica-technical-design/SKILL.md`](../../skills/architect/multica-technical-design/SKILL.md) | Architect |
| `multica-backend-impl` | [`../../skills/backend/multica-backend-impl/SKILL.md`](../../skills/backend/multica-backend-impl/SKILL.md) | BackendDev |
| `multica-frontend-impl` | [`../../skills/frontend/multica-frontend-impl/SKILL.md`](../../skills/frontend/multica-frontend-impl/SKILL.md) | FrontendDev |
| `multica-pm-artifact-publish` | [`../../skills/product-manager/multica-pm-artifact-publish/SKILL.md`](../../skills/product-manager/multica-pm-artifact-publish/SKILL.md) | ProductManager |
| `multica-design-ui-impl` | [`../../skills/designer/multica-design-ui-impl/SKILL.md`](../../skills/designer/multica-design-ui-impl/SKILL.md) | Designer |
| `multica-artifact-architect` | [`../../skills/architect/multica-artifact-architect/SKILL.md`](../../skills/architect/multica-artifact-architect/SKILL.md) | Architect |
| `multica-artifact-backend` | [`../../skills/backend/multica-artifact-backend/SKILL.md`](../../skills/backend/multica-artifact-backend/SKILL.md) | BackendDev |
| `multica-test-orchestration` | [`../../skills/tester/multica-test-orchestration/SKILL.md`](../../skills/tester/multica-test-orchestration/SKILL.md) | Tester |
| `multica-artifact-cicd-sync` | [`../../skills/devops/multica-artifact-cicd-sync/SKILL.md`](../../skills/devops/multica-artifact-cicd-sync/SKILL.md) | DevOps |
| `multica-test-t3-ui-automation` | [`../../skills/tester/multica-test-t3-ui-automation/SKILL.md`](../../skills/tester/multica-test-t3-ui-automation/SKILL.md) | Tester (T3) |
| `multica-platform-jenkins` | [`../../skills/platform/multica-platform-jenkins/SKILL.md`](../../skills/platform/multica-platform-jenkins/SKILL.md) | platform shell (CI/CD) |
| `multica-platform-jira` | [`../../skills/platform/multica-platform-jira/SKILL.md`](../../skills/platform/multica-platform-jira/SKILL.md) | platform shell (Issue) |
| `multica-platform-confluence` | [`../../skills/platform/multica-platform-confluence/SKILL.md`](../../skills/platform/multica-platform-confluence/SKILL.md) | platform shell (Wiki) |

> Shared skills use the `multica-` namespace and four layers: content, orchestration, platform and review. See the [skill inventory](../../skills/README.md). Platform skills own connection details and credential variables; skills mount by name, independently of repository paths.

### Step 3 — Create the Squad

Create a Squad and copy the code block from [`squad.md`](./squad.md) into the Squad Instructions.

### Step 4 — Create the Issue

Copy the template from [`issue.md`](./issue.md) into a new Issue and fill in your requirement.

Alternatively, describe the requirement to experimental host skill `multica-create-issue` in the template repository to create a templated Issue and assign this Squad without starting a model by default, retaining G0/G4. See [requirement intake](../../../../GET-STARTED.en.md#4-describe-a-requirement-and-create-the-task).

### Step 5 — Assign

Assign the Issue to this Squad.

### Step 6 — Run

The squad automatically walks the workflow above:

```text
G0 → implementation + self-test → independent verification → G4
```

Default to one delivery and one independent verification pass; dispatch separate design, testing or review only when this task requires it.
That's it. Run one real requirement, then tune it to your team.

## Important reminder

This flow is a **coordination guide, not a hard constraint.** It doesn't replace:

- CI hard gates (see [`../../skills/devops/multica-artifact-cicd-sync/`](../../skills/devops/multica-artifact-cicd-sync/))
- Branch protection / PR review
- Human approval

The multica-verification skill is a **soft gate** in the agent world (executed by the Leader). "Must pass" hard constraints belong in the engineering system, enforced by machines — don't rely on "the agent was asked to do so."

## Directory

| File | Purpose |
| --- | --- |
| `squad.md` | Squad Instructions (conditional routing + artifact gates + evidence requirements) |
| `issue.md` | Standard Issue template (trimmed to a requirement contract: source pick-one + background/goal/scope-with-affected-ends/non-goals/acceptance criteria only) |
| `README.md` | This file (workflow + artifact gates + setup steps) |
| [`../../agents/`](../../agents/) | Shared Agent Instructions (architect / frontend-developer / backend-developer / tester / reviewer / devops / leader) |
| [`../../skills/`](../../skills/) | Shared Skills (unified multica- prefix: gatekeeping / CI integration / test design / requirement analysis / technical design / implementation / artifact-orchestration / platform-shell) |

## Why this works

The nine roles are a capability pool. Ordinary tasks use the Leader and necessary implementers; explicit risks add roles. The short flow reduces handoffs and repeated context reads while preserving independent verification, actual evidence, and G0/G4 gates (auto-pass when objectively confirmed; escalate to human only for high risk or uncertainty).

## Common failure

- Stuffing the full flow into every Agent → redundant and contradictory.
- Letting the producer judge their own "PASS" → authors instinctively make excuses for themselves; it's the same as not checking.
- Starting without acceptance criteria or an "affected ends" scope in the Issue → the squad gets stuck at G0, a wasted run.
