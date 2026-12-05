# Software Development Starter

> **Workflow isolation**: Squad tasks invoke only `multica-*` skills, declared in Squad and all member Instructions. Setup reads host evidence while preserving all enabled skills and daily configuration. Availability is not invocation; inventory and templates do not verify actual tasks. G0/G4 remain human decisions. See [isolation checks](../../../../docs/en_US/role-skills-architecture.md#workflow-isolation).

> An out-of-the-box Multica squad for regular software feature development.
> **Copy → Paste → Run**, up and running in 5 minutes.

## Team

For first setup, use the [unified entry point](../../../../quick-start.en.md#recommended-unified-setup): `python multica-setup.py --mode run --output-lang en --language en_US`. It discovers tools, reuses auth/selections, installs development/fix Squads by default and initializes context; add `--bridge` for the shared workspace sync interface, then follow the terminal's next steps. Standalone operations remain below.

For Agent-assisted initial setup, invoke the experimental `multica-setup` host skill in the template repository; it stays outside this Squad's bindings. See [getting started](../../../../GET-STARTED.md#english).

See [unified-entry validation](../../../../docs/en_US/onboarding-validation.md) for automated cold-setup and repeat acceptance scope.

Automatic setup: run `python scripts/multica-sync/launch.py --starter software-development` from the repository root to preview the 9-agent squad; add `--mode run` to synchronize. See [sync instructions](../../../../scripts/multica-sync/README.md).

Optional team → private interface-agent execution: bootstrap development and fix Squads, preview with `scripts/multica-bridge/bridge.py interface-setup`, and add `--setup-mode run` to create or reuse an owned interface agent and save v2 config. Select workspaces and routes interactively; optional selectors are `--development-squad` / `--fix-squad` / `--interface-name` / `--interface-agent` / `--runtime`, with no routine Agent UUID lookup. The interface agent keeps parent ownership and assigns one execution child to the development or fix Squad; this Starter roster stays unchanged. `scripts/multica-bridge/bridge.py` previews by default. Complete the source only after both selected child and parent are `done` and the interface agent provides a valid public summary; preserve G0/G4, independent review and `in_review`. Legacy `scripts/multica-bridge/bridge.py setup` retains v1 fixed-squad / explicit `--agent` modes without migration. See the [bridge guide](../../../../docs/en_US/workspace-bridge.md).

Default setup discovers project manifests and test configuration and fills reliable facts, asking only about unresolved required fields. Complete repos repeat without questions; explicitly deferred facts remain PENDING. See [unified setup](../../../../quick-start.en.md#recommended-unified-setup).

Default squad name: `DevSquad [software-development]`.

```text
                Leader
                  │
    ┌─────────────┼─────────────┐
    ↓             ↓             ↓
Architect  FrontendDev  BackendDev
    │             │             │
    └──────┬──────┴──────┬──────┘
           ↓             ↓
        Tester（cases shift left）  ↓
        Reviewer（business review）
```

## Workflow

Trim by the Issue's scope; any role can be missing:

```text
Issue
  ↓ G0 Determine scope (design? frontend? backend?) ── vague scope → write back to Issue / ask Human
  ↓
[Design] Architect ── G1: Leader (multica-verification skill) aligns acceptance criteria + Reviewer business review ── FAIL → back to Architect
  ↓ PASS
[In parallel]
  ├─ [Backend] BackendDev: API contract → Leader gate
  └─ [Testing] Tester: feature cases → Leader gate
  ↓
[Implementation] (in parallel, don't wait for each other)
  ├─ [Frontend] FrontendDev (works with the UI design) → G2: Leader reruns the verification commands
  └─ [Backend] BackendDev → G2: Leader reruns the verification commands
  ↓
[Testing] Tester: API test cases → execute → test report
  ↓ G3: Leader reviews item-by-item coverage of the acceptance criteria ── FAIL → back to the responsible implementer
  ↓ PASS
Human (G4 human acceptance)
  ↓
Done
```

> `[xxx]` = run only if the scope includes that role; missing roles skip their lines and the gate chain stays intact.

## Artifacts and gates

| Artifact | Producer (per scope) | Gate |
| --- | --- | --- |
| Requirements ready | Issue / Human | G0 (scope + goal + acceptance criteria) |
| Design | Architect | G1 (Leader with the multica-verification skill + Reviewer business review) |
| API contract | BackendDev | Leader gate (parallel input for frontend / testing) |
| Feature cases | Tester | Leader gate |
| Frontend implementation | FrontendDev | G2 (Leader reruns the verification commands) |
| Backend implementation | BackendDev | G2 (Leader reruns the verification commands) |
| API test cases | Tester | Leader gate |
| Test report | Tester | G3 (Leader reviews item by item) |
| Acceptance | Human | G4 (delivery decision) |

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

Create Agents in Multica (decide which ones per your scope; naming follows "role + project + member-id" in [`docs/naming-conventions.md`](../../../../docs/en_US/naming-conventions.md)). Minimum usable set:

```text
Architect
FrontendDev
BackendDev
Tester
Reviewer
```

Add `DevOps` when scope includes CI/CD; `ProductManager` when the Issue doesn't already provide a ready scope. Copy the code block from the matching file under [`../../agents/`](../../agents/) into each Agent's Instructions.

> The Leader doesn't need a separate Agent: `squad.md` is the Leader's behavior config (Multica's Squad Instructions are only injected into the Leader).

### Step 2 — Create the Skills

Create 16 Skills in Multica:

| Skill | Source | Mount to |
| --- | --- | --- |
| `multica-verification` (gatekeeping, required) | [`../../skills/leader/multica-verification/SKILL.md`](../../skills/leader/multica-verification/SKILL.md) | **Leader** |
| `multica-test-t1-design` | [`../../skills/tester/multica-test-t1-design/SKILL.md`](../../skills/tester/multica-test-t1-design/SKILL.md) | Tester |
| `multica-pm-requirement-spec` | [`../../skills/product-manager/multica-pm-requirement-spec/SKILL.md`](../../skills/product-manager/multica-pm-requirement-spec/SKILL.md) | Leader / Architect |
| `multica-technical-design` | [`../../skills/architect/multica-technical-design/SKILL.md`](../../skills/architect/multica-technical-design/SKILL.md) | Architect |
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

> All 16 Skills are shared under [`../../skills/`](../../skills/) with the unified `multica-` prefix namespace, in three classes: gatekeeping/design, artifact-orchestration (`multica-artifact-*` series: architect / backend / frontend / cicd-sync + `multica-pm-artifact-publish` + `multica-design-ui-impl` + `multica-test-orchestration`), and platform-layer shells (only place holding internal URLs/credentials; public repo ships placeholder shells). Skills mount **by name** — whoever needs one writes "use the xxx skill" in their Instructions, independent of repo paths.

### Step 3 — Create the Squad

Create a Squad and copy the code block from [`squad.md`](./squad.md) into the Squad Instructions.

### Step 4 — Create the Issue

Copy the template from [`issue.md`](./issue.md) into a new Issue and fill in your requirement.

### Step 5 — Assign

Assign the Issue to this Squad.

### Step 6 — Run

The squad automatically walks the workflow above:

```text
Issue → [Design] → [parallel artifacts] → [Implementation] → [Testing] → Human
```

Every artifact is gated by the Leader with the multica-verification skill; PASS moves it forward. Roles outside the scope are skipped.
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
| [`../../agents/`](../../agents/) | Shared Agent Instructions (architect / frontend-developer / backend-developer / tester / reviewer / leader) |
| [`../../skills/`](../../skills/) | Shared Skills (16, unified multica- prefix: gatekeeping / CI integration / test design / requirement analysis / technical design / implementation / artifact-orchestration / platform-shell) |

## Why this works

This Starter has 9 roles: the Leader owns orchestration and gatekeeping; ProductManager (product requirement / PRD) turns ideas into reviewable deliverables; Architect (technical) / Designer (UI, platform via `multica-design-ui-impl`) / FrontendDev / BackendDev / Tester (T1/T2/T3 three-phase) / DevOps (G2.5 triggers CI/CD) each own a piece of the artifacts, and the **Reviewer does the business review**.
Gatekeeping is standardized as [`../../skills/leader/multica-verification/SKILL.md`](../../skills/leader/multica-verification/SKILL.md), executed by the non-producing Leader (executor and gatekeeper are different parties); objective verification that can be machine-run is upgraded to CI hard gates (see [`../../skills/devops/multica-artifact-cicd-sync/`](../../skills/devops/multica-artifact-cicd-sync/)).
**Gates anchor to artifacts, not roles**: the Issue's "affected ends" decides routing; artifacts for missing roles are skipped and the gate chain stays intact — no design / no frontend / no backend / full-stack are all permutations of the same instructions.
Routing logic is written once (Squad), not copied into every Agent; each Agent has a narrow responsibility and can be copied as-is.

## Common failure

- Stuffing the full flow into every Agent → redundant and contradictory.
- Letting the producer judge their own "PASS" → authors instinctively make excuses for themselves; it's the same as not checking.
- Starting without acceptance criteria or an "affected ends" scope in the Issue → the squad gets stuck at G0, a wasted run.
