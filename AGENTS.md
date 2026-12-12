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
│   ├── agents/      Shared Agent Instructions (9 core + 6 optional *-reviewer + 1 personal intake)
│   ├── skills/      Shared Skills (unified multica- prefix; see four-layer model)
│   │   ├── multica-artifact-*/  Orchestration skills landing content to team platforms (platform decoupled from roles)
│   │   └── multica-platform-*/  Platform-layer shells (Confluence/JIRA/Jenkins/Apifox/Figma/Knowledge Base) — only place holding company-specific URLs/credentials
│   └── squad/       Squad starters (copy the whole subdirectory and run)
│       ├── software-development/  Regular development (recommended)
│       ├── software-development-reviewed/  Same pipeline + dedicated Reviewers (two-layer gates)
│       └── bug-fix/               Minimal fix combination
└── en_US/           English templates (matching roles/Starters, complete skill assets and translated Markdown)
docs/                Methodology (split by language: zh_CN/ + en_US/)
├── FLOW.md                        Deliverable-driven flow, gate trimming, work-package table
├── role-skills-architecture.md    Why skills are layered and which layer a capability belongs to
├── platform-collaboration.md      Platform capability is written exactly once
├── test-automation-in-repo.md     Automation assets land in the product repo; paths come from MULTICA.md
└── multi-repo-and-issue-links.md  Multi-repo matrix routing + mandatory upstream reads
multica-setup.py            Unified onboarding, cached selectors and lifecycle
.cache/                    Git-ignored local configs, caches, ownership and recovery data
.agents/skills/            Experimental host onboarding and Issue intake; outside copyable Squad skills
scripts/             Optional automation (Python 3.9+, stdlib only)
├── multica-login.py  Standalone CLI login helper
├── multica-sync/    Python sync/project helpers: import skills -> agents -> squad -> members -> bindings
└── tests/          Native-CLI / real-terminal acceptance with isolated API and sanitized evidence
SECURITY.md          Security check before sharing templates
```

## Core conventions

- **Intake dispatch outcomes**: verify assignment and `run_outcome` separately. Normal queued/coalesced dispatch ends without a comment. An explicit `invocation_not_allowed` with no handoff run permits one idempotent exact-Squad mention using the live task context, followed by `trigger_outcomes` verification. Never widen private Squad access or substitute owner credentials. A2A judges the top-of-chain human; workspace access to Intake does not grant private Leader access. See the bilingual Intake templates for recovery and deduplication rules. This is compatibility for the upstream assign path resolving Issue provenance rather than the current caller's task lineage, not a server-side fix.

- **Single root script**: keep only `multica-setup.py` at the repository root. Standalone helpers live under `scripts/`; resolve sibling implementations from the helper's directory, default local data from repository-root `.cache/`, and caller-relative explicit arguments from the caller.
- **Local data**: all default connection configuration, setup caches (including `name_prefix`), ownership receipts, custom bootstrap settings, Issue recovery and reset backups live under root `.cache/`. Source examples stay under `scripts/`. Read legacy locations without mutation in previews; migrate during explicit writes with conflict/concurrency/link checks, preserving Issue identities. Active legacy intake operations block migration. `cleancache` resets configuration in both locations (and archives any legacy bridge state) while retaining ownership and archived recovery; never recursively erase `.cache/`.
- **Skill naming**: `multica-` prefix + lowercase hyphenated; the `name` field in `SKILL.md` matches the directory name.
- **Host onboarding skill**: project-local `multica-setup` guides repository adaptation through the unified entry point; it is experimental and outside product Squad bindings and the shared-skill count. Its Chinese source is `.agents/skills/multica-setup/SKILL.md`, with an English mirror in `references/workflow.en.md`; keep them synchronized. Track real onboarding validation in `ROADMAP.md` before promoting it as proven.
- **Host Issue-intake skill**: project-local `multica-create-issue` creates template-complete requirements directly in the target workspace and assigns an exact same-workspace Squad (using the user's prefixed Squad name by default) with `--no-start`. Never manufacture parent/child task trees. Retain request identity/recovery and G0/G4 gates.
- **Skills mount by name**: documents reference `multica-xxx` (in backticks), never a repo path.
- **Host preflight and required skills**: Squad tasks do not restrict non-`multica-*` skills; roles only require their assigned `multica-*` skills to be available and report BLOCKED when a required `multica-*` skill is missing, never installing skills or bypassing gates on their own. Host preflight is read-only: preserve all enabled host skills, daily Codex/Antigravity configuration, Agent arguments and daemon state. Bootstrap run is separate: `--provider` supports `codex`, `antigravity`, `claude`, `grok`, and `omp` to filter/verify runtimes by provider; write managed `custom_args` for new/empty target Codex Agents, keep empty default `custom_args` for other supported providers (`antigravity`, `claude`, `grok`, `omp`), switch existing target Agents' `runtime_id` when a different runtime is explicitly selected (clearing managed `CODEX_ARGS` while blocking on unmanaged custom arguments) and verify authoritative read-back, preserve nonempty custom arguments when runtime is unchanged and never sweep unrelated workspace Agents. Configure and read back Agent `model` and `thinking_level` by runtime provider and role. Switch managed model presets across providers and protect manual settings. Antigravity encodes effort in its model ID. See the [role defaults](scripts/multica-sync/README.md#各角色的模型与推理强度--role-models-and-effort). Report runtime identity, required bindings and actual execution evidence separately; templates, inventory or online status alone do not prove execution readiness. Both G0 (before implementation) and G4 (after independent verification) auto-pass when objectively confirmed so work proceeds automatically, pausing for human confirmation only for real high-risk changes, scope conflicts, missing essential input, or acceptance uncertainty. See `docs/en_US/role-skills-architecture.md#host-preflight-and-required-skills`.
- **Single-workspace model (no bridging)**: Do not split shared team workspaces and personal isolated workspaces; create Squads, Bots, Skills and the product Project directly in the selected target workspace without cross-workspace bridging.
- **Default delivery flow**: `software-development` and `bug-fix` use default-approved G0 (human only for real high risk / scope conflict / missing input) -> minimum implementers (brief plan, implementation, relevant self-tests in one assignment) -> Leader independent verification -> push non-protected branch, open PR and wait for required remote CI green with no merge conflicts (never pass G4, merge, or mark Done while CI is pending/running or failed) -> G4 (auto-pass and auto-merge PR for non-high-risk non-production integration branches such as `dev`, verifying remote merge commit SHA before Done; enter `in_review` for human G4 and merge authorization on real high risk, production main branches such as `main`, blocked auto-merge, or acceptance uncertainty; never mark code tasks Done with an unmerged PR unless a human explicitly directs closing without merging). Add design, formal contracts, Tester, Reviewer and deployment only for actual dependencies or risk; high-risk work requires human escalation and independent review. Reuse independently inspected same-revision/scope/environment CI or non-producer execution evidence; rerun gaps, never accept author self-report. Recheck only affected evidence after changes. Keep the explicit reviewed Starter's Required two-layer gates. Installed rosters are capability pools, not mandatory per-task participants.
- **Agent and Squad naming & permissions**: automatic setup prefixes every created Bot (Agent) and Squad with `<username|name>[<hostname>]-` (derived from the logged-in Multica user profile and local machine name, overridable via `--name-prefix`), e.g. `alice[pc-work]-Intake`, `alice[pc-work]-Leader`, `alice[pc-work]-BackendDev`, `alice[pc-work]-DevSquad`, `alice[pc-work]-BugfixSquad`. Unified setup also provisions a lightweight workspace-visible personal intake bot (`<prefix>-Intake`, `permission_mode: "public_to"` + workspace target, read-back verified, not a Squad member) that normalizes raw Issues in place and dispatches them to the owner's fixed development or bug-fix Squad. All Squad member Bots (`DevSquad` / `DevReviewSquad` / `BugfixSquad` roles) default to `permission_mode: "private"` and `visibility: "private"` (owner-only / "Only for me") with read-back verification so other workspace members cannot see or invoke them. This lets multiple team members and machines coexist directly in the same workspace without collisions or unintended cross-member use.
- **Automation is config-driven and secret-free**: `scripts/multica-sync/` holds optional sync scripts (Python 3.9+, stdlib only). They never contain a host, token, workspace or ID — those come from env vars or the git-ignored `config.local.json`; the join key is always the *name* (agent name, skill name, squad name), so no UUID is ever committed.
- **Directory semantics**: inside each language tree, `agents/` = roles, `skills/` = practices, `squad/` = squad combinations, and `docs/` = methodology. CI hard-gate templates live in the `multica-artifact-cicd-sync` skill; artifact landing lives in seven orchestration skills (four `multica-artifact-*`, `multica-pm-artifact-publish`, `multica-design-ui-impl`, and `multica-test-orchestration`) (see `artifact-conventions.md` — platforms are decoupled from role prompts, swappable per company); there is no standalone `gates/` directory.
- **Four-layer skill model**: **content** (`multica-pm-requirement-spec`, `multica-technical-design`, `multica-backend-impl`, `multica-frontend-impl`, `multica-test-t1-design` / `-t2-coverage` / `-t3-*`) defines what "good" means; **orchestration** (`multica-artifact-*`, `multica-pm-artifact-publish`, `multica-design-ui-impl`, `multica-test-orchestration`) lands artifacts and returns stable links; **platform** (`multica-platform-*`) is the only layer touching external systems; **review** (`multica-review-*`, plus `multica-verification` for gatekeeping) is executed by non-producers. Company-specific URLs/credentials live **only** in `multica-platform-*` shells. Public repo ships content + orchestration + platform shells; a team fills the shells' `config.yaml` / `scripts/` without touching roles. See `docs/en_US/role-skills-architecture.md`.
- **`MULTICA.md` per product repo**: automation paths differ per project, so the product repo (one copy per repo when frontend/backend are split) carries a root `MULTICA.md` declaring layout, test paths, build/verify commands, and branch conventions. Tester/FrontendDev/BackendDev read it instead of guessing; a missing file is BLOCKED. See `docs/en_US/test-automation-in-repo.md`.

Product setup creates/reuses one target-workspace Project for all supplied product repositories, with exact `--project` selection or cached identity. Every repository pairs a local `--repo` directory with a credential-free GitHub `--repo-url` (explicit, cached or Git origin); attach and read back both resource types, never treat URL/directory as alternatives. Repository resources require read-back; local paths require a verified same-device runtime daemon. Keep Project recovery in `.cache/project-bindings.local.json` with its process lock under `.cache/project-bindings.runtime/`; cleanup retains Projects/resources and cleancache retains recovery.

## i18n convention (how Chinese and English coexist)

- **Source language is Chinese**: the Chinese tree is the source of truth.
- **Language directories**: `templates/` and `docs/` each contain a `zh_CN/` and an `en_US/` directory with the same file names (e.g. `docs/zh_CN/where-to-put-things.md` ↔ `docs/en_US/where-to-put-things.md`).
- **Root docs**: `README.md` / `README.en.md`, `GET-STARTED.md` / `GET-STARTED.en.md` and `QUICK-START.md` / `QUICK-START.en.md` are separate Chinese / English files with a switcher at the top; `CHANGELOG.md`, `ROADMAP.md`, `SECURITY.md`, `CONTRIBUTING.md` are single files written Chinese-first with English alongside.
- **One exception**: `AGENTS.md` is a single file, always English (the working language for agents). It has no Chinese mirror — agents read English directly.
- **Links are language-aware**: inside an English file, relative links point into `en_US/` trees; the Chinese tree is never moved or rewritten for translation purposes.
- **No build tooling**: this is a plain Markdown repo — do not add a docs generator or symlinks.
- **Machine files are not translated**: `LICENSE`, `*.yml`, `*.json`, `*.sh` (CI gate files are copied into both `zh_CN/` and `en_US/` skill directories).
- **Complete bilingual skill packages**: both language trees contain the same 29 skill names and all supporting file paths. Keep non-Markdown assets byte-identical and translate English Markdown, preserving explicitly documented protocol literals (approval passphrase and serialized coverage enums). `scripts/check_docs.py` rejects missing mirrors, machine-asset drift and untranslated English prose. Import only the selected tree; package parity does not establish live platform validation.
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
