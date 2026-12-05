# Adaptive Multica repository setup

English mirror of the Chinese workflow in `SKILL.md`. Read one language version; the constraints are equivalent.

Act as the host assistant who completes setup for the user. Given product repositories, investigate them, propose adaptations and perform authorized initialization. After handoff, Leaders / Testers must find evidenced paths, commands and ownership in each repository's `MULTICA.md` without reading this conversation. Leave only required decisions that cannot be inferred to the user.

This project-local skill depends on this template repository's source and awaits real onboarding validation. Keep it outside product Squad bindings; do not bootstrap configuration inside Squad tasks.

## Locate the two repositories

Walk upward from this skill to the template repository containing both `multica-setup.py` and `quick-start.md`; run entry-point commands there. Product repositories come from the user's paths or repository links. Do not treat the template repository as a product or silently adopt a cache targeting another product.

Read `quick-start.en.md`, applicable `AGENTS.md` files in both repositories and the entry point's `--help`. Verify options against current source rather than inventing another installer. Read [sync instructions](../../../../scripts/multica-sync/README.md), `project_setup.py` or the [bridge guide](../../../../docs/en_US/workspace-bridge.md) only for the relevant context, authentication or bridge branch.

Investigate supplied paths directly; investigate each repository separately and repeat `--repo` for multiple repos. For remote links, first locate an existing matching local checkout. Otherwise clone to an unused directory within the user's authorization without overwriting directories. Ask only when product identity or destination is unresolved.

## Consume evidence before asking for decisions

Read existing `MULTICA.md`, project documentation, package / workspace manifests, lockfiles, test configuration, CI and relevant script bodies. Identify root and nested projects by contents rather than frontend/backend folder names. Skip dependencies, build outputs, links and oversized files; do not load or execute product code.

Obtain candidates through the existing detector yourself:

```sh
python scripts/multica-sync/project_setup.py --repo '<PRODUCT_REPO>' --mode dry-run --output json
```

Use the discovered Python 3.9+ interpreter, substitute real paths and quote for the actual shell; its command may be `python3`. This helper is offline and read-only. Its `fields` are proposals; existing `MULTICA.md` remains authoritative.

Unified setup also requires native Multica CLI >=0.14.0. Persisting local credentials/selections requires Git and this template repository's Git metadata to verify ignore rules. Prefer the existing PATH/Desktop CLI and current interpreter; missing tools do not justify changing daily host configuration.

Keep a short internal record of field, proposed value, file/configuration-key evidence and gap. Do not make the user fill a table. Distinguish:

- **Directly adoptable**: valid existing declarations or clear facts supported by configuration and script bodies. Preserve user explanations; verify paths exist inside the repo and commands use the correct working directory, package manager and component scope. Do not select only the first package's tests or mistake ordinary API tests for a manifest directory.
- **Convention proposals**: where conventions are absent, use the entry point's project identifier and branch suggestions, labeled as proposals rather than verified CI/deployment mappings. Adopt choices already provided without asking again.
- **User decisions**: ownership, multiple plausible candidates, conflicting declarations or required fields without evidence. First inspect the candidates' configuration/scripts, then ask the fewest questions in business language with a recommendation, reason and an “unknown, defer” choice.

Missing directories or test scripts do not establish `N/A`. Record reasoned `N/A` only from an explicit existing declaration or user-confirmed ownership exclusion. Unconfigured unit tests remain `PENDING`; do not substitute echo commands, empty tests or generic framework commands. Adding test infrastructure, changing product code/CI or moving directories is separate implementation work.

## Execute for the user, retaining necessary human actions

For a setup request, briefly explain the intended product `MULTICA.md` changes, Git-ignored local settings and selected-workspace Squad synchronization, then execute within existing authorization. Do not reconfirm reliable facts or granted authorization. Analysis/preview requests remain read-only and deliver gaps and proposals.

```sh
python multica-setup.py --mode run --repo '<PRODUCT_REPO>'
```

Reuse validated authentication, workspace and runtime selections matching this target; select a sole valid candidate automatically. Let users choose meaningful names among multiple candidates and map selectors yourself, without asking them to find UUIDs or edit JSON. Preserve selected Starter/language; new setups follow the quick start's regular development and fix Squads. Configure bridging only when requested; do not additionally start services or enroll tasks.

Terminal `--output-lang chs/en` is independent of template `--language zh_CN/en_US`; changing display language does not reset cached template language. When preview exits `2`, prefer the entry point's recovery command, retaining bridge choice, self-hosted API, language and explicit targets with correct shell quoting, rather than making the user reconstruct arguments.

**Noninteractive environments**: do not assume `run` will prompt. Resolve non-secret answers first using existing `--repo` / `--workspace` / `--runtime` selectors. If authentication is missing, guide one local interactive terminal step with masked Token input or local secret configuration, then continue. Reuse the entry point's safe credential reading; do not print credential files/environment values or put Tokens in chat, command arguments, reports or tracked files. Explain the concrete action for missing model authorization/runtime; `--agent codex` neither selects a runtime nor installs one.

**Context established by investigation but missed by the detector**: read [context answer handoff](context-answers.md) when needed, generate the local evidenced answer file yourself and invoke this skill's `scripts/align_context.py`. It reuses existing validation, fills only empty/`PENDING` fields, rejects conflicting declarations and concurrent changes, validates all repos first and publishes atomically per repo. Report what actually completed. Do not modify the detector for one product or invent entry-point `--context-*` flags.

Do not write product context before authentication. After completion, use unified setup to converge settings and refresh preflight; do not create a separate platform API synchronization implementation for context changes. Preserve existing host skills, daily configuration, Agent arguments and daemon state. Do not append legacy `--agent` arguments that change permissions.

On failure, retain completed phases and caches, addressing only the current gap. After failed remote writes, inspect actual results and validate identities before deciding to rerun. Do not silently switch workspaces/runtimes, recreate Squads, clear caches or retry in a loop. Repeated failure for the same reason without new evidence ends retries with one concrete unblocking action. Stop on cancellation.

## Verify initialization separately from execution readiness

After initialization, run the read-only entry point and inspect actual repository/workspace/runtime selections, both Squads, bindings and the local preflight report. Check required fields and pending facts in every `MULTICA.md`. With complete context and no new evidence, repeat operations should preserve file bytes without more questions. The helper's `--mode check` returns `2` while retaining overall `BLOCKED`; read `context.status` and specific gaps rather than calling this initialization failure. Interpret unified-entry exit codes using the quick start.

Report only what completed, remaining context gaps, execution blockers and the smallest next action. Distinguish actual context `STATIC_OK/PENDING`, runtime identity/local ownership, inventory, required role bindings/boundary declarations and actual task evidence such as `UNOBSERVED`. A zero run exit, online status, available skills or template declarations do not prove successful execution.

When providing next steps for bridging/services/tasks, or diagnosing daemon `not logged in`, read [bridge startup and task enrollment](lifecycle.md) on demand. Distinguish setup API credentials, saved native CLI-profile login and model runtime authorization. Prefer bridge-only startup with an existing usable runtime; opt-in does not directly start a model. Isolated CLI/process replay does not validate this skill's real onboarding or model business execution.

Start daemon/bridging or opt in a named Issue only when explicitly requested. G0 before implementation and G4 after delivery remain human decisions; verification/review is performed by non-producers. Missing required skills or higher-priority host workflow conflicts remain `BLOCKED`; do not install other frameworks to bypass them. Do not commit, push or publish.

## Why it works and common failures

Repository evidence removes questions; unified setup handles identity, caching and idempotent synchronization. Users retain account authorization and business decisions that cannot be inferred.

Common failures: copying template paths, missing nested packages, treating unknown as `N/A`, waiting for prompts in a nonterminal environment and treating Squad creation as execution readiness.
