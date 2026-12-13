# Multica Best Practices

[中文](./README.md) | English

> A highly reusable super-individual orchestration flow — from PRD to CICD.
> Practical Agent · Squad · Skill · Issue templates for [Multica](https://github.com/multica-ai/multica).
> **Copy. Paste. Run.** — copy and it works; or build the whole squad with one command.

This repo turns everything a requirement needs to travel from Issue to production — **roles, workflow, gates, platform integration** — into copy-ready config. You don't write prompts from scratch: copy a Starter → fill the platform shells' `.env` → run a real task, then tailor to your team.

**Short flow by default**: both development and fix Squads use G0 (auto-pass when objectively confirmed; human confirmation on real high risk / scope conflict / missing essential input) → necessary implementers completing plan / implementation / self-test in one assignment → Leader independent verification → G4 (auto-pass after independent verification PASS when all ACs are objectively met with no real high risk; human confirmation on real high risk or acceptance uncertainty). Add design, API contracts, Tester and Reviewer for actual dependencies and risk; escalate high risk to humans before adding necessary steps. Reuse trustworthy same-revision independent evidence and rerun gaps; reference full logs. Nine / five roles are capability pools, not mandatory per-task participants; reviewed retains its explicitly optional two-layer gates.

**Self-contained supervision**: register native Multica events and one-time timeouts at startup, with evidence-based takeover by an independent Squad member. Install no OS task or persistent program; diagnosis still uses a model. See [native supervision and validation limits](docs/en_US/native-supervision.md).

**Single-workspace setup with user prefix**: no shared-vs-private workspace split or bridging is needed. Squads, Bots, Skills and the product Project are created directly in the target workspace. Automatic setup prefixes every Bot and Squad with `<user>[<host>]-` (e.g. `alice[pc-work]-Leader`, `alice[pc-work]-DevSquad`), so multiple members and machines coexist in the same workspace without collisions. See [naming conventions](docs/en_US/naming-conventions.md).

**Host preflight and required skills**: Initialization performs read-only host preflight to check required `multica-*` skill bindings while preserving daily configuration and all enabled skills, without restricting other skills. Missing required `multica-*` skills remain BLOCKED; inventory or online status does not prove actual execution verification. See [host preflight and required skills](docs/en_US/role-skills-architecture.md#host-preflight-and-required-skills).

> **Background**: many teams keep rebuilding the "requirement → design → implementation → test → deploy" loop on Multica, and hard-code Confluence / Jira / Jenkins / Figma URLs and credentials into prompts — so switching company or platform means rewriting everything.
> The core idea here: **platforms live only inside `multica-platform-*` shells; role prompts only say "which skill to use"**. Skills mount by name, so a team just fills the shells to reuse. Validated templates are published as "Copy. Paste. Run.".

![Multica Best Practices intro](./display.png)

**Project and repository binding**: setup creates/reuses the product Project in the target workspace and attaches both repository URLs and local directories (`--repo-url` / `--repo`). Select a manual Project with `--project`; see the [quick start](./QUICK-START.en.md#product-project-and-repository-binding).

## What this is

In one sentence: **a set of Multica squad configurations continuously refined through real tasks** — each agent owns one thing, the Leader owns orchestration and gatekeeping, and every step must produce evidence.

```text
Issue → G0 → local implementation / self-test → independent verification → PR / required CI → dev merge → online revision contains fix → synchronized pinned local dev acceptance → G4
                                               Add design, testing, review or deployment by dependency / risk
```

## Roles & responsibilities (Agent Matrix)

| Agent | Should do | Should NOT do |
| --- | --- | --- |
| ProductManager | Requirements and PRD when scope is not ready | Approve human scope decisions |
| Designer | UI and interaction design | Implement business code / approve acceptance |
| Architect | Design the solution | Write lots of code |
| FrontendDev | Frontend implementation (works with the UI design) | Change requirements / self-approve / invent APIs |
| BackendDev | Backend implementation + API contract | Change requirements / self-approve / touch UI |
| Tester | Fill verification gaps by default; formal T1/T2/T3 when needed | Change requirements / run deployed T3 before G2.5 |
| DevOps | Trigger CI/CD after G2, return deploy URL | Write business code / self-claim deploy success |
| Reviewer | Business review (design / critical changes) | Replace objective verification / replace human acceptance |
| Leader | Orchestration and gatekeeping (multica-verification skill) | Implement personally / rubber-stamp itself |

> Note: the `software-development-reviewed` Starter adds dedicated Reviewers (ArchReviewer / DesignReviewer / ProductReviewer / FrontendReviewer / BackendReviewer / TestReviewer) for every regular producing role except Leader and DevOps; see Starters and [gates-and-evidence](docs/en_US/gates-and-evidence.md#two-layer-gate-generic-gate--professional-artifact-review).

## Starters

| Starter | Use | Status |
| --- | --- | --- |
| [Software Development (Reviewed)](./templates/en_US/squad/software-development-reviewed/README.md) | Optional reviewed flow: dedicated Reviewer per regular role and a two-layer gate (generic gate + professional artifact review) | Optional |
| [Software Development](./templates/en_US/squad/software-development/README.md) | Default and recommended: short flow, one delivery by necessary implementers, independent verification and risk-triggered additions | Recommended |
| [Bug Fix](./templates/en_US/squad/bug-fix/README.md) | Root cause / fix / regression (routed by impact, skips Architect) | Experimental |

More starters (Technical Research, etc.) will be added after being validated on real tasks. **Don't pretend best practices are finished.**

## Repository structure

```text
AGENTS.md     ⭐ Agent entry: project conventions & change rules
GET-STARTED.md / GET-STARTED.en.md  Chinese / English guides to host setup and requirement-intake skills
QUICK-START.md / QUICK-START.en.md  Script setup: login, direct bootstrap and daily use
multica-setup.py  Unified setup / cached selections / cleanup & daemon start
.cache/  Local config, caches, ownership and Issue recovery (Git-ignored)
.agents/skills/  Host setup and Issue intake (experimental; outside shared Squad skills)
templates/  ⭐ Start here: all copy-ready config
├── zh_CN/              Chinese templates (default; copy the whole subdir)
│   ├── agents/           Shared Agent Instructions (15 squad roles)
│   ├── skills/           Shared Skills (29, grouped by role: architect / backend / designer / devops / frontend / leader / platform / product-manager / reviewer / shared / tester; see skills/README.md for the four-layer model)
│   └── squad/            Squad starters
│       ├── software-development/  Default and recommended: regular development (squad / issue / README incl. workflow)
│       ├── software-development-reviewed/  Optional reviewed flow: dedicated Reviewer per role + two-layer gate
│       └── bug-fix/              Minimal fix combination (only the orchestration changes)
└── en_US/              English templates (matching roles/Starters, complete skill assets and translated docs)
docs/          ⭐ Read this first: where instructions go / gates & evidence / common mistakes / adapt & scale
├── zh_CN/              Chinese methodology
└── en_US/              English methodology
scripts/       ⚙️ Optional automation: push templates to Multica in one shot (squad / agents / skills / bindings)
├── multica-login.py   Standalone CLI login helper
├── multica-sync/       Python bootstrap / project helpers; see scripts/multica-sync/README.md
└── tests/              Isolated native-CLI / real-terminal cold setup and repeat acceptance
```

## Full flow at a glance

Default development / fix Squads start with the short flow and add work packages only for actual dependencies and risk. See [FLOW](docs/en_US/FLOW.md) and the [reviewed Starter](templates/en_US/squad/software-development-reviewed/README.md) for the full professional-review route.

```mermaid
flowchart TD
    ISSUE[Issue and necessary upstream] --> G0[G0: auto-pass; human on high risk / conflict / missing input]
    G0 --> RISK{Extra controls required?}
    RISK -->|ordinary task| IMPL[Necessary implementers: brief plan / implementation / self-test]
    RISK -->|dependency or high risk| EXTRA[Confirm risk handling, add needed design / contract / independent review]
    EXTRA --> IMPL
    IMPL --> VERIFY[Leader independent verification: inspect trustworthy evidence / rerun gaps]
    VERIFY -->|FAIL| IMPL
    VERIFY -->|missing required evidence| BLOCKED[BLOCKED: obtain input / access / environment]
    VERIFY -->|PASS| PRCI[Push non-protected branch, open PR & verify required CI green]
    PRCI -->|CI failed| IMPL
    PRCI -->|CI green & mergeable| G4{Non-high-risk integration branch & unblocked?}
    G4 -->|Yes · Leader auto-merges PR directly| MERGED[Verify merge SHA: for integrated acceptance await online revision, synchronize pinned local dev, then Done after AC closure]
    G4 -->|High risk / production branch / branch protection / fix uncertain| REVIEW[in_review: human G4 acceptance & merge auth]
    REVIEW -->|merged| MERGED
```

> Do not interrupt humans unless truly necessary: ordinary non-high-risk tasks run straight through fix, independent verification, PR creation, required remote CI green, and auto-merge into non-production integration branches (e.g. `dev`). Deployed acceptance still requires real G2.5 URL and revision evidence. Escalate high risk to humans and add necessary independent review. Recheck affected work only; trustworthy evidence must match this revision / scope / environment. After opening a PR, prefer one short bounded wait to verify required remote CI is green with no conflicts (do not register long-timeout PR event wakeups when the platform has not synced the PR); for non-high-risk PRs targeting non-production integration branches (e.g. `dev`), the Leader directly auto-merges and verifies the remote merge commit SHA (never blocking on interactive PR guides or post-merge downstream deployment re-checks), marking Done once all ACs close or continuing post-deployment re-checks if needed (never mark Done while CI is pending/failed or the PR is unmerged). Enter `in_review` for human confirmation only for production main branches (e.g. `main`), real high risk, hard branch-protection/permission blocks, or uncertainty about the change itself; escalated human G0/G4 can never be signed by an Agent. Missing required capability means BLOCKED.

Pre-merge verification may PASS only for an explicitly listed pre-merge scope: code, relevant regressions and required reviews need independent evidence. Only ACs requiring the post-merge integrated revision (by default the synchronized local dev snapshot) remain pending, each with its dependency reason, Owner, target environment / revision and resumption trigger; never label them PASS or N/A. Other evidence gaps remain FAIL / BLOCKED and cannot be deferred this way. A pre-merge scope PASS is not whole-Issue acceptance PASS; G4 / Done still requires every AC to close.

Acceptance confirmation rule: once the Tester confirms per-AC PASS within the assigned acceptance scope using actual execution evidence, automatically report to the Leader and advance required next steps without asking a human whether to approve or continue. The Leader checks reusable independent evidence; reviewed automatically continues Required professional review. Once every AC, required gate and delivery condition closes, auto-pass G4 / Done instead of waiting for a human because of the G4 label. Definite FAIL returns automatically to the original author for repair and re-verification; transient environment blocks follow bounded recovery. Pause for human confirmation only when missing evidence, contradictory results, subjective acceptance uncertainty or essential input that cannot be obtained automatically prevents confirming acceptance. List concrete doubts and decisions once; no explicit reply means no approval. This rule governs acceptance confirmation; independent merge / release permissions still apply. Reuse applicable existing authorization without adding another acceptance confirmation.

Default acceptance uses a local dev snapshot: local changes and self-tests → independent pre-merge verification → commit / push a non-protected branch and open a PR → required CI green → merge into `dev` → online dev deploys a revision containing the merge SHA → immediately fetch and synchronize local dev, pinning an acceptance SHA → non-producer executes ACs locally → G4 / Done. Online dev supplies revision readiness only, not the default acceptance environment; do not wait for continuous health or for merges to stop, and do not restart local acceptance whenever online dev advances. Synchronize a clean directory by fast-forward; preserve dirty / diverged work and use an isolated snapshot instead of reset / clean / force-push. Record the merge SHA, online deployed SHA and local acceptance SHA, verifying that the local snapshot contains the fix. After merging, the Leader registers and reads back a resumable wait: trusted deployment notifications first, otherwise revision checks every 5 minutes, at most 12 times within 1 hour, plus a deadline guard. Keep normal waiting in progress and silently check in without changes; on readiness close the wait and automatically synchronize for acceptance. Missing essential evidence / permissions, failed deployment or expiry means BLOCKED. Perform online dev / test / sit or deployed T3 acceptance only when explicitly required by the user / product. Local results are not online deployed evidence; reviewed retains Required artifact two-layer gates. Follow `multica-verification` for synchronization, version pinning and recovery.

## 5-minute quick start

For minimal manual setup, follow the [script quick start](./QUICK-START.en.md): environment checks, login, one-time API settings and automatic bootstrap, with copyable commands, success checks, and troubleshooting.

Alternatively, invoke the experimental `multica-setup` skill in this template repository with your product path. The Agent investigates configuration, fills evidenced context and runs unified setup, asking only for required decisions. See [GET-STARTED](./GET-STARTED.en.md) for instructions and copyable prompts.

Skill guidance uses terminal `--mode auth` only for masked API Token input. Workspace/runtime choices stay in Agent chat; the Agent discovers candidates and executes configuration with `--non-interactive`.

After setup, follow [daily use](./QUICK-START.en.md#after-setup-daily-use): daily use normally needs no terminal commands — just create Issues in the target workspace and assign your prefixed Squads without daily initialization.

Use `multica-setup cleanup` to clean workspace resources created by this entry (including older installations without receipts through corroborated candidate previews, scoped to your prefix or legacy unprefixed resources), or `multica-setup cleancache` to reset saved connection credentials and caches for fresh setup next time. See [scope, previews and confirmation commands](./QUICK-START.en.md#clean-setup-resources-and-caches).

`cleanup` covers bots (Agents), groups (Squads), Skills and automations (Autopilots) with creation receipts or corroborated bot-creation evidence. Delete automations before archiving Squads/bots; unrelated references or shared access block deletion. Preserve existing Issues, Projects, repositories and schedules belonging to other hosts.

### Prerequisites

A **Multica environment** where you can create Agents / Squads / Skills / Issues.
Don't have one yet? Read the [Multica docs](https://www.multica.ai/docs) or [How Multica works](https://www.multica.ai/docs/how-multica-works) (3 minutes).

Two paths — **pick one**:

| Mode | What you do | Time | Good for |
| --- | --- | --- | --- |
| **Mode A · automatic** | Run one command; the whole squad is built | ~1 min | Getting it running in your own workspace |
| **Mode B · manual** | Copy-paste through Step 1–3 | ~5 min | Just browsing the templates, or taking one or two files |

Steps 4–6 (create Issue → assign → run) are **shared** by both modes.

---

### Mode A — Automatic (scripts, recommended)

Start with `python multica-setup.py --mode run --output-lang en --language en_US`: discover tools, supply one Token, select your target workspace and product paths, then directly install `<user>[<host>]-` prefixed DevSquad and BugfixSquad (and all their Bots) and initialize context — no shared-vs-private split or bridging needed. Repeated runs reuse selections without JSON editing or UUID lookup. Without run mode, preview is read-only and exits 2 when prerequisites are missing. Actual execution hosts, model authentication and acceptance still need verification. See [unified setup guide](./QUICK-START.en.md#recommended-unified-setup). Optional standalone operations remain below; environment examples use PowerShell, with `export NAME=VALUE` available in POSIX shells.

Only `multica-setup.py` remains at the repository root. The entry and helper chain use Python on Windows, macOS and Linux without PowerShell; use `python3` if that is your interpreter name. Standalone helpers live under `scripts/`. Terminal output defaults to Chinese; use `--output-lang en` for English. `--language` controls template content only.

Default unified setup discovers root and nested projects by manifests/configuration, fills reliable facts and asks only unresolved required fields. Preserve valid declarations/notes; complete context repeats without questions or an extra completion switch. Integrated host preflight preserves all enabled host skills and daily configuration across supported providers (`codex`, `antigravity`, `claude`, `grok`, `omp`) and distinguishes checked facts from evidence gaps; setup never signs off G0/G4, while execution follows the auto-pass + high-risk/uncertainty human-escalation policy. The standalone [project helper](./scripts/multica-sync/project_setup.py) keeps read-only inspection/create-only defaults. See [unified setup](./QUICK-START.en.md#recommended-unified-setup).

From the repository root, [`scripts/multica-sync/launch.py`](./scripts/multica-sync/launch.py) defaults to the recommended regular development preview (`software-development`, 9 agents). Use `--starter software-development-reviewed` for dedicated review (15 agents), or `--starter bug-fix` for fixes (5 agents); add `--mode run` to synchronize. Squads and bots automatically receive the `<user>[<host>]-` prefix (overridable via `--name-prefix`). See [launcher options](./scripts/multica-sync/README.md#一键建队推荐入口-one-shot-bootstrap).

Bootstrap accepts `codex`, `antigravity`, `claude`, `grok`, and `omp` for `--provider`. It assigns role-specific models and reasoning effort with read-back verification. See [role models and effort](./scripts/multica-sync/README.md#各角色的模型与推理强度--role-models-and-effort).

The launcher reuses the CLI workspace selected by the login script and passes its UUID to both bootstrap and Agent argument setup; no duplicate workspace setting is needed in `config.local.json`.

The base Starter names are `DevSquad`, `DevReviewSquad`, and `BugfixSquad`, prefixed automatically with `<user>[<host>]-` (e.g. `alice[pc-work]-DevSquad`). Bootstrap creates/reuses current full names only; explicit cleanup can corroborate resources with historical name suffixes.

[`scripts/multica-sync`](./scripts/multica-sync) pushes this repo's templates to your workspace in one shot:
**import skills → create/update agents → create squad → add members → bind skills**.
It is idempotent (re-runnable), joins everything **by name** (no UUIDs to fill in), and needs only the Python 3.9+ standard library.

```powershell
cd scripts/multica-sync

$env:MULTICA_API_TOKEN = "mul_xxx"                           # your API token
$env:MULTICA_API_URL   = "https://your-multica.example.com"  # your Multica URL

python bootstrap_squad.py --workspace <workspace-slug> --dry-run   # preview first (optional)
python bootstrap_squad.py --workspace <workspace-slug>             # one command builds everything
```

Without a local `squad-bootstrap.json`, these commands use the bundled `squad-bootstrap.example.json`: `software-development-reviewed` instructions paired with 15 roles and their skills. The `scripts/multica-sync/launch.py` launcher instead defaults to `--starter software-development`, selecting matching regular development instructions and 9 agents.
To customise roles or mounts, copy it first:

```sh
mkdir -p ../../.cache
cp squad-bootstrap.example.json ../../.cache/squad-bootstrap.json
python bootstrap_squad.py --workspace <workspace-slug> --config ../../.cache/squad-bootstrap.json
```

> Reading English templates? Add `$env:MULTICA_TEMPLATE_LANG = "en_US"` (default is `zh_CN`; both language trees now contain complete skill packages).
> Mode A already covers Steps 1–3; jump straight to **Step 4 — Create the Issue**.
> For partial syncs, exact binding replacement or a specific runtime, see [`scripts/multica-sync/README.md`](./scripts/multica-sync/README.md).

---

### Mode B — Manual (copy-paste)

👉 **[`templates/en_US/squad/software-development/README.md`](./templates/en_US/squad/software-development/README.md)** (default and recommended; select [`software-development-reviewed`](./templates/en_US/squad/software-development-reviewed/README.md) for dedicated review)

You get:

- 1 Squad Leader (orchestration + gatekeeping)
- A nine-role capability pool: default execution needs only Leader and necessary implementers; optional `software-development-reviewed` has 15 roles with two-layer gates for formal artifacts
- 29 Skills (copy as needed; `multica-verification` is the mandatory gatekeeping Skill, minimum set in the table below)
- 1 Issue template (with the "affected ends" scope declaration; source supports "linked / fully self-contained" — pick one)
- 1 squad workflow (`software-development`, with conditional routing where any role can be missing, including G2.5 CI/CD)

#### Step 1 — Create Agents

Create Leader + the FrontendDev / BackendDev needed for this task; add other roles by risk. Automatic bootstrap still installs the full capability pool, not mandatory per-task participants. Follow [`naming conventions`](./docs/en_US/naming-conventions.md); the table maps optional roles to their instruction files:

| Agent | Copy |
| --- | --- |
| Leader | `leader.md` (create/reuse an Agent and select it as Squad Leader) |
| ProductManager | `product-manager.md` |
| Architect | `architect.md` |
| Designer | `designer.md` |
| FrontendDev | `frontend-developer.md` |
| BackendDev | `backend-developer.md` |
| Tester | `tester.md` |
| Reviewer | `reviewer.md` |
| DevOps | `devops.md` |

> Create or reuse a Leader Agent and set it as the Squad `leader_id`. `leader.md` defines its role; `squad.md` defines orchestration injected into that Leader. The 9-agent roster includes the Leader. Enable ProductManager according to scope.

#### Step 2 — Create Skills

Bind required skills for selected roles; see the [complete inventory](./templates/en_US/skills/README.md). The table is a capability index, not mandatory per-task invocations. Binding is not invocation; run artifact orchestration only for required formal artifacts:

| Skill | Source | Mount to |
| --- | --- | --- |
| `multica-verification` (gatekeeping, required) | [`templates/en_US/skills/leader/multica-verification/SKILL.md`](./templates/en_US/skills/leader/multica-verification/SKILL.md) | **Leader** |
| `multica-pm-requirement-spec` | [`templates/en_US/skills/product-manager/multica-pm-requirement-spec/SKILL.md`](./templates/en_US/skills/product-manager/multica-pm-requirement-spec/SKILL.md) | ProductManager |
| `multica-technical-design` | [`templates/en_US/skills/architect/multica-technical-design/SKILL.md`](./templates/en_US/skills/architect/multica-technical-design/SKILL.md) | Architect |
| `multica-backend-impl` | [`templates/en_US/skills/backend/multica-backend-impl/SKILL.md`](./templates/en_US/skills/backend/multica-backend-impl/SKILL.md) | BackendDev |
| `multica-frontend-impl` | [`templates/en_US/skills/frontend/multica-frontend-impl/SKILL.md`](./templates/en_US/skills/frontend/multica-frontend-impl/SKILL.md) | FrontendDev |
| `multica-test-orchestration` | [`templates/en_US/skills/tester/multica-test-orchestration/SKILL.md`](./templates/en_US/skills/tester/multica-test-orchestration/SKILL.md) | Tester |
| `multica-test-t1-design` | [`templates/en_US/skills/tester/multica-test-t1-design/SKILL.md`](./templates/en_US/skills/tester/multica-test-t1-design/SKILL.md) | Tester |
| `multica-pm-artifact-publish` | [`templates/en_US/skills/product-manager/multica-pm-artifact-publish/SKILL.md`](./templates/en_US/skills/product-manager/multica-pm-artifact-publish/SKILL.md) | ProductManager |
| `multica-artifact-architect` | [`templates/en_US/skills/architect/multica-artifact-architect/SKILL.md`](./templates/en_US/skills/architect/multica-artifact-architect/SKILL.md) | Architect |
| `multica-artifact-backend` | [`templates/en_US/skills/backend/multica-artifact-backend/SKILL.md`](./templates/en_US/skills/backend/multica-artifact-backend/SKILL.md) | BackendDev |
| `multica-design-ui-impl` | [`templates/en_US/skills/designer/multica-design-ui-impl/SKILL.md`](./templates/en_US/skills/designer/multica-design-ui-impl/SKILL.md) | Designer |
| `multica-artifact-frontend` | [`templates/en_US/skills/frontend/multica-artifact-frontend/SKILL.md`](./templates/en_US/skills/frontend/multica-artifact-frontend/SKILL.md) | FrontendDev |
| `multica-artifact-cicd-sync` | [`templates/en_US/skills/devops/multica-artifact-cicd-sync/SKILL.md`](./templates/en_US/skills/devops/multica-artifact-cicd-sync/SKILL.md) | DevOps |
| `multica-platform-jenkins` | [`templates/en_US/skills/platform/multica-platform-jenkins/SKILL.md`](./templates/en_US/skills/platform/multica-platform-jenkins/SKILL.md) | Platform shell (CI/CD) |
| `multica-platform-jira` | [`templates/en_US/skills/platform/multica-platform-jira/SKILL.md`](./templates/en_US/skills/platform/multica-platform-jira/SKILL.md) | Platform shell (Issue) |
| `multica-platform-confluence` | [`templates/en_US/skills/platform/multica-platform-confluence/SKILL.md`](./templates/en_US/skills/platform/multica-platform-confluence/SKILL.md) | Platform shell (Wiki) |
| `multica-platform-apifox` | [`templates/en_US/skills/platform/multica-platform-apifox/SKILL.md`](./templates/en_US/skills/platform/multica-platform-apifox/SKILL.md) | Platform shell (API platform) |
| `multica-platform-figma` | [`templates/en_US/skills/platform/multica-platform-figma/SKILL.md`](./templates/en_US/skills/platform/multica-platform-figma/SKILL.md) | Platform shell (design platform) |
| `multica-review-*` (×6) | [`templates/en_US/skills/reviewer/multica-review-product/SKILL.md`](./templates/en_US/skills/reviewer/multica-review-product/SKILL.md) and others | Matching Reviewer |

> Both language trees contain 29 shared skill names in four layers: content, orchestration, platform and review, plus `multica-manage-skills` tooling. See the [English inventory](./templates/en_US/skills/README.md) and [architecture](./docs/en_US/role-skills-architecture.md). There are six platform skills; only that layer implements platform connections and credential handling. English packages include all supporting assets and translated Markdown, with shared scripts/config kept identical to the Chinese source. Import uses only the selected language tree. Package parity does not establish live platform validation; see [ROADMAP](./ROADMAP.md). Skills mount by name.

#### Step 3 — Create the Squad

Create a Squad and copy `templates/en_US/squad/software-development/squad.md` into the Squad Instructions (use `software-development-reviewed/squad.md` for optional dedicated review).

### Step 4 — Create the Issue

Copy `templates/en_US/squad/software-development/issue.md` into a new Issue: if requirements already live in Jira/Tapd, pick "External link" and fill only the link + affected ends; otherwise pick "Fully self-contained" and fill everything.

Alternatively, describe the requirement to experimental host skill `multica-create-issue`: the Agent selects a feature/Bug template, fills evidenced details, creates the Issue and assigns the Squad, asking only essential unresolved questions. Default assignment does not start a model; G0/G4 remain. See [GET-STARTED](./GET-STARTED.en.md#4-describe-a-requirement-and-create-the-task).

### Step 5 — Assign

Assign the Issue to this Squad.

### Step 6 — Run

Dispatch additional design, testing or review only for actual dependencies / risks; ordinary work stays in one implementation assignment.

```text
G0 (auto-pass / human on high risk) → plan / implementation / self-test → Leader independent verification → G4 (auto-pass / human on high risk or uncertainty)
```

Default to one delivery and one independent verification pass. Add necessary design, Tester, Reviewer and deployment by risk / dependency. Reuse valid independent evidence and rerun gaps; G0/G4 auto-pass when objectively confirmed with no real high risk, pausing for human confirmation on high risk, scope conflicts, missing essential input, or acceptance uncertainty.
That's it. Run one real requirement, then tune it to your team.

## Where does an instruction go?

| I want to tell the agent… | Put it in |
| --- | --- |
| "What we're doing this time" | Issue |
| "What background does this project have" | Project Instructions |
| "What role are you" | Agent Instructions |
| "Who is responsible for what" | Squad Instructions |
| "How to do a certain kind of check" | Skill |
| "Tests must pass" | CI (engineering system) |
| "Who decides what ships" | Human |

```text
Issue   = What are we doing?
Project = What should we know?
Agent   = What is my job?
Squad   = Who does what?
Skill   = How do I do it?
CI / PR = What must actually pass?
```

## Principles

1. Keep agent responsibilities narrow.
2. Don't copy routing logic into every Agent.
3. Let the Squad Leader do the coordination.
4. Never let the completer approve their own work (the gatekeeping action is standardized as the multica-verification skill, executed by the non-producing Leader or CI).
5. Require evidence instead of a verbal "it's done".
6. Don't use natural-language instructions as hard constraints.
7. Try a simple flow before a complex multi-agent one.
8. Retry on transient failures.
9. Restart a new session on wrong direction; don't push through.
10. Keep human approval at important irreversible boundaries.

> **Instructions are guidance, not a safety boundary.** Rules that must be obeyed live outside the LLM: tests, lint, build, CI, branch protection, PR approval. Don't rely on "the agent was asked not to do this."

## Two gate modes

Every Squad workflow in this repo uses the "stage gate + evidence" framework, but gate depth comes in two modes, chosen by how much assurance you need:

| Mode | Gate layers | Review trigger | Use |
| --- | --- | --- | --- |
| Regular development (software-development, default and recommended) / fixes (bug-fix) | 1: Leader generic gate (multica-verification skill) | By business / security / data / compatibility risk | general collaboration, early phase, no strong assurance need |
| Optional reviewed flow (software-development-reviewed) | 2: generic gate + per-role dedicated Reviewer professional review | Leader dispatches dedicated Reviewer after generic-gate PASS | high professional bar, artifacts must be defensible |

**How the two layers run** (strengthened mode): producing role finishes → Leader reruns multica-verification on acceptance/process ("correct?") → after PASS, dispatch the dedicated Reviewer with multica-review-* for professional analysis ("professional?") → release only on review PASS; on FAIL the dedicated Reviewer reports to Leader, who dispatches the author to fix, then re-reviews — max 3 rounds, still FAIL → escalate to human. Either layer FAIL returns; rounds counted independently but share the "3-strike cap".

Dedicated Reviewers map one-to-one to producing roles (architecture / UI / requirements / frontend / backend / testing), don't modify on the author's behalf, and report to the Leader; Leader and DevOps get no dedicated Reviewer. See [gates-and-evidence](docs/en_US/gates-and-evidence.md#two-layer-gate-generic-gate--professional-artifact-review).

Details:

| Doc | Content |
| --- | --- |
| [where-to-put-things](docs/en_US/where-to-put-things.md) | Where instructions belong — cheat sheet (most worth reading) |
| [FLOW](docs/en_US/FLOW.md) | Deliverable-driven end-to-end flow and gate trimming (5 diagrams + work-package table + three trims) |
| [role-skills-architecture](docs/en_US/role-skills-architecture.md) | The four skill layers (content / orchestration / platform / review) and the inventory |
| [artifact-conventions](docs/en_US/artifact-conventions.md) | Collaboration artifact conventions: content spec + sync skill (platforms are not written into role prompts; they sink into the orchestration-layer skills, e.g. `multica-artifact-*`, and are swappable per company) |
| [platform-collaboration](docs/en_US/platform-collaboration.md) | Platform capability written once: URLs / credentials / REST details exist only in `multica-platform-*` |
| [gates-and-evidence](docs/en_US/gates-and-evidence.md) | Gates G0–G4 (+G2.5 CI/CD) and evidence requirements |
| [cicd-and-test-pipeline](docs/en_US/cicd-and-test-pipeline.md) | CI/CD and test-pipeline methodology (G2.5, Tester three-phase, deploy branch) |
| [test-automation-in-repo](docs/en_US/test-automation-in-repo.md) | Automation assets in the repo: paths come only from `MULTICA.md` at the product repo root |
| [multi-repo-and-issue-links](docs/en_US/multi-repo-and-issue-links.md) | Multi-repo matrix routing and mandatory upstream reads of linked Issues |
| [common-mistakes](docs/en_US/common-mistakes.md) | Bad → Good examples |
| [adapt-and-scale](docs/en_US/adapt-and-scale.md) | Cut down, extend, pilot, roll out |
| [naming-conventions](docs/en_US/naming-conventions.md) | Naming rules (`<user>[<host>]-<role/squad>`) |
| [onboarding-validation](docs/en_US/onboarding-validation.md) | Isolated native-CLI terminal replay acceptance stages and sanitized evidence |

## Relationship to related projects

| Project | Relationship |
| --- | --- |
| [Multica](https://github.com/multica-ai/multica) | The runtime and collaboration foundation (Issue, Agent, Squad, Runtime) |
| [multica-agent-workflow-template](https://github.com/wksudud/multica-agent-workflow-template) | Methodology on Agent/Skill count and routing design; can be used together |
| [oh-my-multica](https://github.com/xiaohei-info/oh-my-multica) | Production-grade deterministic DAG / Loop; this repo focuses on the Squad and gate-convention layer |

## Contributing

Please don't submit "sounds nice" prompts. A valuable contribution includes:

1. The problem it solves
2. The scenarios it fits
3. The complete template
4. At least one real example
5. Known failure cases

Real-world experience is worth more than prompt complexity. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Resources

- [Multica GitHub](https://github.com/multica-ai/multica)
- [Multica docs](https://www.multica.ai/docs)
- [How Multica works](https://www.multica.ai/docs/how-multica-works)
- [Agents](https://www.multica.ai/docs/agents)
- [Squads](https://www.multica.ai/docs/squads)
- [Tasks](https://www.multica.ai/docs/tasks)

## Security

Read [SECURITY.md](SECURITY.md) before sharing configs: never upload tokens, absolute paths, or real workspaces / emails.

## License

[MIT](LICENSE)

## Friends

- [LinuxDo](https://linux.do)
