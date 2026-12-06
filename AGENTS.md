# AGENTS.md

This repository is a practical **Copy. Paste. Run.** library of Agent · Squad · Skill · Issue templates for [Multica](https://github.com/multica-ai/multica). Every template can be copied and used as-is. Chinese is the source language of the content; this file is the agent entry point and is intentionally always in English (see the i18n convention below).

## Project structure

```text
README.md            Project entry: quick start / principles / structure (bilingual switcher)
GET-STARTED.md / GET-STARTED.en.md  Chinese / English guides for host setup and Issue-intake skills
AGENTS.md            Agent entry: project conventions and change rules (always English)
templates/           Everything copy-paste-ready (split by language)
├── zh_CN/           Chinese templates (default)
│   ├── MULTICA.md   Repo-context template: copy to the root of each product repo
│   │                (layout, test-automation paths, build/verify commands, branch conventions)
│   ├── agents/      Shared Agent Instructions (9 core + 6 optional *-reviewer + optional bridge-private-intake / bridge-intake)
│   ├── skills/      Shared Skills (unified multica- prefix; see four-layer model)
│   │   ├── multica-artifact-*/  Orchestration skills landing content to team platforms (platform decoupled from roles)
│   │   └── multica-platform-*/  Platform-layer shells (Confluence/JIRA/Jenkins/Apifox/Figma) — only place holding company-specific URLs/credentials
│   └── squad/       Squad starters (copy the whole subdirectory and run)
│       ├── software-development/  Regular development (recommended)
│       ├── software-development-reviewed/  Same pipeline + dedicated Reviewers (two-layer gates)
│       └── bug-fix/               Minimal fix combination
└── en_US/           English templates (same roles/Starters/skill names; some skill attachments pending)
docs/                Methodology (split by language: zh_CN/ + en_US/)
├── FLOW.md                        Deliverable-driven flow, gate trimming, work-package table
├── role-skills-architecture.md    Why skills are layered and which layer a capability belongs to
├── platform-collaboration.md      Platform capability is written exactly once
├── test-automation-in-repo.md     Automation assets land in the product repo; paths come from MULTICA.md
└── multi-repo-and-issue-links.md  Multi-repo matrix routing + mandatory upstream reads
multica-setup.py            Unified onboarding, cached selectors, lifecycle and explicit task opt-in
.cache/                    Git-ignored local configs, caches, ownership and recovery data
.agents/skills/            Experimental host onboarding and Issue intake; outside copyable Squad skills
scripts/             Optional automation (Python 3.9+, stdlib only)
├── multica-login.py  Standalone CLI login helper
├── multica-sync/    Python sync/project helpers: import skills -> agents -> squad -> members -> bindings
├── multica-bridge/  Python v3 bridge helpers: opt-in snapshots -> private mirror -> multica-create-issue/Squad -> public feedback
└── tests/          Native-CLI / real-terminal acceptance with isolated API and sanitized evidence
SECURITY.md          Security check before sharing templates
```

## Core conventions

- **Single root script**: keep only `multica-setup.py` at the repository root. Standalone helpers live under `scripts/`; resolve sibling implementations from the helper's directory, default local data from repository-root `.cache/`, and caller-relative explicit arguments from the caller.
- **Local data**: all default connection/bridge configuration, setup caches, ownership receipts, custom bootstrap settings, Issue recovery, bridge runtime/logs and reset backups live under root `.cache/`. Source examples stay under `scripts/`. Read legacy locations without mutation in previews; migrate during explicit writes with conflict/concurrency/link checks, preserving bridge and Issue identities. Active legacy bridge/intake operations block migration. `cleancache` resets configuration in both locations while retaining ownership and archived recovery; never recursively erase `.cache/`.
- **Skill naming**: `multica-` prefix + lowercase hyphenated; the `name` field in `SKILL.md` matches the directory name.
- **Host onboarding skill**: project-local `multica-setup` guides repository adaptation through the unified entry point; it is experimental and outside product Squad bindings and the shared-skill count. Its Chinese source is `.agents/skills/multica-setup/SKILL.md`, with an English mirror in `references/workflow.en.md`; keep them synchronized. Track real onboarding validation in `ROADMAP.md` before promoting it as proven.
- **Host Issue-intake skill**: project-local `multica-create-issue` has two active paths: (1) host intake creates template-complete requirements and assigns an exact same-workspace Squad with `--no-start`, or creates/enrolls a shared source through existing v3 bridging (setting/reading back `bridge_route_hint` before enrollment); (2) for non-`external` v3 bridge mirrors in the private workspace, the private mirror-intake Agent (`MULTICA_PRIVATE_INTAKE_V1`) invokes its portable `mirror-intake` branch (`MULTICA_CREATE_ISSUE_MIRROR_V1`) to format that SAME mirror Issue in place and assign the chosen Squad. Child-task creation (`interface-child`) and `BridgeInterface` are removed; never manufacture parent/child task trees. Retain request identity/recovery and human G0/G4.
- **Skills mount by name**: documents reference `multica-xxx` (in backticks), never a repo path.
- **Squad workflow isolation**: Squad tasks may use only skills whose names start with `multica-` (`multica-*`). Keep the boundary inside every copyable Agent and Squad block because Squad Instructions reach only the Leader. Host preflight is read-only: preserve all enabled host skills, daily Codex configuration, Agent arguments and daemon state. Bootstrap run is separate: write custom_args for new/empty target Codex Agents and verify authoritative read-back, preserve nonempty custom arguments and never sweep unrelated workspace Agents. Skill availability is not invocation and is not itself a violation. Report runtime identity, required bindings, declared boundaries and actual execution evidence separately; templates, inventory or online status alone do not prove task isolation. Missing required skills or higher-priority host conflicts mean BLOCKED, never automatic framework setup. G0 is human scope approval before implementation; G4 is human delivery acceptance afterward. See `docs/en_US/role-skills-architecture.md#workflow-isolation`.
- **External implementation opt-in**: exact `external` label selects manual external handoff for this Issue only. Reuse human G0, stop prior internal dispatches and retain route/child/Project/ownership. Users copy the requirement to their own external workflow; wait `blocked` internally. Authorized human confirmation that external work is complete is G4 and can complete the original child without a second acceptance or mandatory in_review round. PR, commit hash and artifact links are optional notes, never remote/revision/merge/test/deployment gates; all implementation activities stay external. Skip internal design/implementation/testing/Leader verification/review/deployment as `SKIPPED_EXTERNAL`, including reviewed layers only in this explicit branch. Preserve version=2, mode=external, phase=awaiting_external|accepted, g0_ref/completion_ref, optional commit and event/history receipts in child string metadata `external_execution`; retain old external_pr receipts as history, never require their old PR/hash fields. Parent/child done and valid interface-summary bridge gates remain unchanged. Label removal never resumes internal work; internal defaults stay intact. No automatic artifact watcher or live validation claim.
- **Default delivery flow**: `software-development` and `bug-fix` use human G0 -> minimum implementers (brief plan, implementation, relevant self-tests in one assignment) -> Leader independent verification -> human G4. Add design, formal contracts, Tester, Reviewer and deployment only for actual dependencies or risk; high-risk work requires human escalation and independent review. Reuse independently inspected same-revision/scope/environment CI or non-producer execution evidence; rerun gaps, never accept author self-report. Recheck only affected evidence after changes. Keep the explicit reviewed Starter's Required two-layer gates. Installed rosters are capability pools, not mandatory per-task participants.
- **Agent naming**: `role + project + member-id` (e.g. `BackendDev-user-service-u1024`).
- **Quiet intake and task evidence**: shared intake is a tool-free silent identity; background code emits one durable idempotent receipt after source/execution validation. All v3 public machine feedback uses /note without wakeups. Normal human comments may still start silent runs. Attach task-bound read-only preflight directly to the one execution Issue before Squad assignment, preserving unknowns and all enabled host skills/configuration. Inventory/declarations are not invocation or isolation proof. Human G0/G4 may be confirmed on the source or that same private Issue. V3 checks actual producer/independent verification/acceptance references and a fresh final result; never confuse done status or a producer report with acceptance.
- **Existing bridge migration**: `multica-setup.py --mode bridge-config` previews only; `--apply` reconciles an existing v3 bridge without product/Project bootstrap, route retargeting or daemon startup. Reuse identical configuration without restart, require quiescent mappings for actual changes, restore prior bridge service state and never silently convert v1/v2 or infer human acceptance.
- **Optional shared Agent intake**: unified setup accepts cached `--agent-intake` / `--no-agent-intake` (new unified bridges default on; saved/legacy modes are preserved), with `--bridge` required. Create/reuse only the owned shared entry named `<username>接单Agent` (username, then profile name); never copy private credentials across workspaces. Resolve a shared runtime by the private runtime's daemon/provider or exact `--intake-runtime`. Keep configured-member reply authorization, G0/G4, unique private mirror Issue, Project/routes and public-return gates. The shared role only acknowledges, has no private credentials and may have a lightweight run. Cleanup includes specifically owned shared intake and private mirror-intake resources linked to this execution workspace, without sweeping other team resources. Live Agent-intake validation remains experimental.
- **Automation is config-driven and secret-free**: `scripts/multica-sync/` holds optional sync scripts (Python 3.9+, stdlib only). They never contain a host, token, workspace or ID — those come from env vars or the git-ignored `config.local.json`; the join key is always the *name* (agent name, skill name, squad name), so no UUID is ever committed.
- **Workspace bridge is separate**: Current bridging uses version=3 and one private mirror Issue per shared source. `bridge.py single-setup` previews by default, with explicit `--setup-mode run`; unified setup defaults to shared Agent intake named username + 接单Agent and provisions the private mirror-intake Agent (`PrivateIntake`) + portable `multica-create-issue` (`MULTICA_CREATE_ISSUE_MIRROR_V1`). No `BridgeInterface`, parent mirror, execution child (`parent_issue_id`) or `interface-child` branch exists. Background code creates/persists one source-bound mirror Issue and attaches read-only preflight: non-`external` tasks go first to `PrivateIntake`, which uses `multica-create-issue` to format the template in place (preserving marker/binding/preflight) and assign that SAME mirror Issue to the fixed Squad; `external` tasks skip `PrivateIntake` and `multica-create-issue` directly to the fixed Squad Leader. Structured `bridge_route_hint` or explicit Bug type selects the fix route when pinned; otherwise `PrivateIntake` picks from the two fixed routes and the Squad Leader assesses capability, blocking real mismatch. New titles carry the shared source identifier. Never use title as identity or retarget an existing dispatch. Preserve durable create intents, ownership/Project checks, uncertain-outcome holds and exact idempotent comment retries. Only explicit public updates/results from `PrivateIntake` (updates before Squad dispatch) and the fixed Squad Leader are returned; private evidence remains private. Internal completion requires actual non-Leader producer evidence, Leader BRIDGE_VERIFIED evidence, delivered acceptance request, real human G0/G4 and a fresh BRIDGE_RESULT on the same done Issue, referenced by bridge_delivery. Human approval may occur on the shared source or the same private mirror Issue; quotes/probes/vague replies are not approval and newer member input invalidates earlier acceptance. Exact external opt-in uses human completion instead of skipped internal proof. No v2 interface migration branch exists: retain historical completed tasks and archived evidence while configuring fresh v3 state. See `docs/en_US/single-task-bridge.md`.
- **Directory semantics**: inside each language tree, `agents/` = roles, `skills/` = practices, `squad/` = squad combinations, and `docs/` = methodology. CI hard-gate templates live in the `multica-artifact-cicd-sync` skill; artifact landing lives in seven orchestration skills (four `multica-artifact-*`, `multica-pm-artifact-publish`, `multica-design-ui-impl`, and `multica-test-orchestration`) (see `artifact-conventions.md` — platforms are decoupled from role prompts, swappable per company); there is no standalone `gates/` directory.
- **Four-layer skill model**: **content** (`multica-pm-requirement-spec`, `multica-technical-design`, `multica-backend-impl`, `multica-frontend-impl`, `multica-test-t1-design` / `-t2-coverage` / `-t3-*`) defines what "good" means; **orchestration** (`multica-artifact-*`, `multica-test-orchestration`) lands artifacts and returns stable links; **platform** (`multica-platform-*`) is the only layer touching external systems; **review** (`multica-review-*`, plus `multica-verification` for gatekeeping) is executed by non-producers. Company-specific URLs/credentials live **only** in `multica-platform-*` shells. Public repo ships content + orchestration + platform shells; a team fills the shells' `config.yaml` / `scripts/` without touching roles. See `docs/en_US/role-skills-architecture.md`.
- **`MULTICA.md` per product repo**: automation paths differ per project, so the product repo (one copy per repo when frontend/backend are split) carries a root `MULTICA.md` declaring layout, test paths, build/verify commands, and branch conventions. Tester/FrontendDev/BackendDev read it instead of guessing; a missing file is BLOCKED. See `docs/en_US/test-automation-in-repo.md`.

Product setup creates/reuses one execution-workspace Project for all supplied product repositories, with exact `--project` selection or cached identity. Every repository pairs a local `--repo` directory with a credential-free GitHub `--repo-url` (explicit, cached or Git origin); attach and read back both resource types, never treat URL/directory as alternatives. Repository resources require read-back; local paths require a verified same-device runtime daemon. Keep Project recovery in `.cache/project-bindings.local.json` with its process lock under `.cache/project-bindings.runtime/`; cleanup retains Projects/resources and cleancache retains recovery. V3 single executions use the fixed Project; identity mismatches block without moving tasks. Fixed routing/Project changes with recorded executions require explicit fresh configuration while preserving historical tasks and evidence.

## i18n convention (how Chinese and English coexist)

- **Source language is Chinese**: the Chinese tree is the source of truth.
- **Language directories**: `templates/` and `docs/` each contain a `zh_CN/` and an `en_US/` directory with the same file names (e.g. `docs/zh_CN/where-to-put-things.md` ↔ `docs/en_US/where-to-put-things.md`).
- **Root docs**: `README.md` / `README.en.md`, `GET-STARTED.md` / `GET-STARTED.en.md` and `QUICK-START.md` / `QUICK-START.en.md` are separate Chinese / English files with a switcher at the top; `CHANGELOG.md`, `ROADMAP.md`, `SECURITY.md`, `CONTRIBUTING.md` are single files written Chinese-first with English alongside.
- **One exception**: `AGENTS.md` is a single file, always English (the working language for agents). It has no Chinese mirror — agents read English directly.
- **Links are language-aware**: inside an English file, relative links point into `en_US/` trees; the Chinese tree is never moved or rewritten for translation purposes.
- **No build tooling**: this is a plain Markdown repo — do not add a docs generator or symlinks.
- **Machine files are not translated**: `LICENSE`, `*.yml`, `*.json`, `*.sh` (CI gate files are copied into both `zh_CN/` and `en_US/` skill directories).
- **Known English skill gap**: both language trees contain 29 skill names, but some English skills lack Chinese-source scripts/config/references. Track these gaps in ROADMAP and CHANGELOG; do not claim attachment parity or silently mix language trees during import.
- **Keep both in sync**: content changes to a Chinese file must be mirrored to its English counterpart in the same change (or explicitly tracked as pending in `CHANGELOG.md`).

## Change conventions

- **Repo-wide sync**: once a path, name, or structure diagram changes, sync README / Starter README / docs / ROADMAP, and grep the repo for stale names to confirm no residue (historical CHANGELOG entries excluded).
- **Record CHANGELOG**: every user-visible change appends an entry to `CHANGELOG.md` (version + date + Added / Changed / Removed).
- **Keep starters copy-paste-ready**: `templates/zh_CN/squad/software-development` is the MVP; changes must not break "copy → paste → run".
- **New templates come with explanation**: provide "why it works" and "common failure modes"; templates not yet proven on real tasks go to `ROADMAP.md` first.
- **Template style**: prefer directly copyable Markdown code blocks; agent templates state responsibilities / prohibitions / delivery format.

## Don't

- Commit secrets or sensitive information (tokens, API keys, private keys, local absolute paths, real workspace slugs / emails). Use placeholders (`YOUR_API_KEY`, `<workspace-slug>`).
- Claim there is a single "correct" number of agents — pick the smallest viable combination for the task.
- Replace the official Multica documentation — link to it instead.
- Introduce large binaries without good reason.
- Let completers approve their own work — gatekeeping is done by a non-producer (the Leader reruns `multica-verification` or relies on the CI verdict).

## How to work

1. `read_file` before editing.
2. Make minimal edits (`replace_in_file`); never rewrite whole files.
3. Confirm before destructive operations (delete, move, external publish).
4. After changes, grep for stale names/paths and run `python -B scripts/check_docs.py` with zero errors. Run `read_lints` when available, plus relevant offline regressions for code/config changes.
