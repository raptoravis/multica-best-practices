# Adaptive Multica repository setup

English mirror of the Chinese workflow in `SKILL.md`. Read one language version; the constraints are equivalent.

Act as the host assistant who completes setup for the user. Given product repositories, investigate them, propose adaptations and perform authorized initialization. After handoff, Leaders / Testers must find evidenced paths, commands and ownership in each repository's `MULTICA.md` without reading this conversation. Leave only required decisions that cannot be inferred to the user.

This project-local skill depends on this template repository's source and awaits real onboarding validation. Keep it outside product Squad bindings; do not bootstrap configuration inside Squad tasks.

## cleanup / cleancache branch

For `cleanup` / `--cleanup` (for example, `$multica-setup cleanup`), clean this entry's bots (Agents), groups (Squads), Skills and verified owned automations (Autopilots) in the configured target workspace. Include older installations, scoped to your prefix or legacy unprefixed resources; never touch another member's resources. For `cleancache` / `--cleancache`, reset local connection, selection, preflight and any legacy cache remnants for fresh setup next time. Both may combine. Locate the template repository and read entry-point `--help`; skip product investigation and initialization.

Clean automations by exact Autopilot IDs in creation receipts. Without receipts, recover an automation as a `[legacy]` candidate only when both its creating bot and its target bot/Squad are in the cleanup scope. Delete automations before archiving Squads/Agents and deleting Skills; read back and save per-item recovery progress. Matching titles, targets alone or write permission do not establish creation. Stop and report blocking IDs when unowned automations reference cleanup resources, owned automations target unrelated objects or have shared access/subscribers. Also stop on incomplete inventory or changed task/trigger configuration after confirmation; never widen scope. Setup currently creates no Autopilots itself; do not claim automation cleanup without verified ownership. Preserve Issue wakeups, existing Issues, Projects/repository resources and schedules belonging to other hosts.

```sh
python multica-setup.py --cleanup
python multica-setup.py --cleancache
# After reviewing the preview, execute the authorized scope; either flag may be omitted
python multica-setup.py --cleanup --cleancache --mode run --yes
```

Default `dry-run` displays scope; only `--mode run` mutates. Terminals require confirmation, while unattended runs require `--yes`. Show the workspace, resource IDs and cache paths first. If destructive scope is not yet authorized, request confirmation of this concrete preview; continue under existing explicit authorization.

The Git-ignored `.cache/setup-owned.local.json` journal records API origin, workspace and returned creation IDs; new updates/reuse are not recorded as creations. Older installations without receipts remain cleanable: automatically corroborate your prefixed (or legacy unprefixed) configured names with template Instructions, actual skill bindings and Squad membership/Leader relationships. Support historical Starter suffixes and evidenced older prompt revisions, including legacy resources missing from mixed journals. Never require users to handwrite receipts.

Mark recovered candidates `[legacy]` in the preview. Explain that historical creation/reuse cannot be fully reconstructed; terminal confirmation or `--yes` authorizes the displayed candidate IDs without another enrollment step. Save recovered IDs and content/membership fingerprints after confirmation and before deletion. Stop on changed evidence, uncertain creations or unrelated references. Exclude names without corroboration. Native commands archive Squads/Agents and delete Skills; read back and save per-item progress for retry by the same IDs. Reuse cached workspace identity; use explicit `--workspace` when no cache remains.

All default local data lives in root `.cache/`: `config.local.json` for connection settings, `setup.local.json` for selections and name prefix, `setup-owned.local.json` for creation receipts, `issue-intake/` for intake recovery, and `squad-bootstrap.json` for custom bootstrap settings. Source examples stay in scripts and explicit configuration/output arguments respect caller paths. Read legacy locations without writes and migrate during configuration. Active legacy intake operations block migration; conflicts preserve both sides and stop without resetting task state.

`cleancache` resets `.cache` connection/environment files, custom bootstrap settings, selection/preflight and legacy remnants offline, covering corrupt JSON too. Archive any legacy bridge mapping file to `.cache/config.reset-<id>.runtime/`. Never recursively erase `.cache`: preserve creation receipts, intake recovery and historical backups. Preview creates/moves nothing.

Preserve creation receipts, Issue recovery, host settings and product `MULTICA.md`. Do not delete remote resources or reset native CLI login/model authorization. Exported parent-terminal `MULTICA_API_*` variables still apply; explain this without printing values or changing the parent environment. Combined cleanup completes remote work before removing connection settings, preserving local configuration on remote failure. The next `--mode run` follows first-time setup.

## Locate the two repositories

Walk upward from this skill to the template repository containing both `multica-setup.py` and `QUICK-START.md`; run entry-point commands there. Product repositories come from the user's paths or repository links. Do not treat the template repository as a product or silently adopt a cache targeting another product.

Read `QUICK-START.en.md`, applicable `AGENTS.md` files in both repositories and the entry point's `--help`. Verify options against current source rather than inventing another installer. Read [sync instructions](../../../../scripts/multica-sync/README.md) or `project_setup.py` only for the relevant context or authentication branch.

Investigate supplied paths directly; investigate each repository separately and repeat `--repo` for multiple repos. For remote links, first locate an existing matching local checkout. Otherwise clone to an unused directory within the user's authorization without overwriting directories. Besides the local directory `--repo`, each repository also requires a credential-free GitHub repository URL `--repo-url` (paired in order when repeated): check `git -C '<PRODUCT_REPO>' remote get-url origin` (or cached `repo_urls`) during investigation; if `origin` is missing or not a GitHub URL, ask the user for the GitHub repository URL upfront and pass `--repo-url` rather than failing later in `--non-interactive` mode; if the user already supplied a URL, verify it does not conflict with a valid `origin` and pass `--repo-url`. Ask only when product identity, destination or missing repository URL is unresolved.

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
python multica-setup.py --mode run --non-interactive --repo '<PRODUCT_REPO>' --repo-url '<REPO_URL>' --workspace '<WORKSPACE_SELECTOR>' --runtime '<RUNTIME_SELECTOR>'
# Or filter/verify the runtime by provider (codex / antigravity / claude / grok / omp); --repo-url may be omitted when local Git origin is already a matching credential-free GitHub URL
python multica-setup.py --mode run --non-interactive --repo '<PRODUCT_REPO>' --repo-url '<REPO_URL>' --workspace '<WORKSPACE_SELECTOR>' --provider antigravity
```

Reuse validated authentication, workspace and runtime selections matching this target; select a sole valid candidate automatically. Let users choose meaningful names among multiple candidates and map selectors yourself, without asking them to find UUIDs or edit JSON. There is no shared-vs-private workspace split: create `<user>[<host>]-` prefixed Squads and Bots directly in the chosen workspace (auto-derived from logged-in `username`/`name` and local hostname; override with `--name-prefix`). Preserve selected Starter/language; new setups follow the quick start's regular development and fix Squads.

Terminal `--output-lang chs/en` is independent of template `--language zh_CN/en_US`; changing display language does not reset cached template language. When preview exits `2`, use its recovery command only to retain arguments: resolve selectors, add `--non-interactive` and execute yourself, preserving self-hosted API, language, name prefix and explicit targets with correct shell quoting. Do not send users to terminal menus or make them reconstruct arguments.

**Separate chat guidance from authentication, even when the host has a terminal**: guide every non-secret choice in coding-agent chat. For missing or rejected credentials, ask the user to run only this authentication command locally. It masks input, validates and saves the Token, then exits without product-context, workspace or runtime menus. Append confirmed `--api-url` / `--cli-path` / `--output-lang` as needed; omit `--repo`, workspace and initialization options. Never hand the user a full `--mode run` command just to enter a Token.

```sh
python multica-setup.py --mode auth
```

After the user completes authentication, run read-only discovery yourself without printing credentials or raw CLI output:

```sh
python multica-setup.py --mode discover
python multica-setup.py --mode discover --workspace '<WORKSPACE_SELECTOR>'
```

The first returns workspace candidates as JSON. Reuse verified choices matching this product; ask for meaningful names in chat only when several plausible candidates remain. The second verifies the target workspace and returns runtime candidates including `provider`. **When the user has not explicitly specified a provider/runtime and the discovered runtimes span multiple providers (such as `codex`, `antigravity`, `claude`, `grok`, `omp`)**, proactively present each candidate's name and `provider` in chat (using the host's question tool when available, otherwise asking directly and waiting for an answer) so the user explicitly chooses the target provider (and the specific runtime name when multiple runtimes share that provider), rather than silently choosing or keeping another provider. When the user explicitly requests a supported provider (`codex` / `antigravity` / `claude` / `grok` / `omp`, including switching existing target Agents' runtime), filter by that provider and pass `--provider <provider>`; if the workspace has no available runtime for that provider, report the missing prerequisite instead of silently falling back to another provider. Keep the same API/CLI arguments; do not read Token values or construct native commands containing credentials. Discover does not load old selections that could target another product; authentication saves no target selections.

Then pass `--repo` / `--repo-url` (may be omitted when local Git `origin` or cache already provides a valid, non-conflicting credential-free GitHub URL; otherwise required and paired in order with `--repo`; add `--project` for a manual Project) / `--workspace` / `--runtime` (plus `--provider codex|antigravity|claude|grok|omp` to filter/verify by provider, and `--name-prefix` if overriding the default `<user>[<host>]` prefix) and execute unified setup with `--non-interactive`, preventing menus even with a TTY. Investigate missing candidates or ask essential questions in chat; never fall back to user-run full setup. Complete evidenced context through the existing handoff; unknowns may remain `PENDING`. Reuse safe credential reading; do not print credential files/environment values or put Tokens in chat, command arguments, reports or tracked files. Explain the concrete action for missing model authorization/runtime; `--provider` only filters or verifies existing runtimes by provider and neither installs nor authorizes one.

**Context established by investigation but missed by the detector**: read [context answer handoff](context-answers.md) when needed, generate the local evidenced answer file yourself and invoke this skill's `scripts/align_context.py`. It reuses existing validation, fills only empty/`PENDING` fields, rejects conflicting declarations and concurrent changes, validates all repos first and publishes atomically per repo. Report what actually completed. Do not modify the detector for one product or invent entry-point `--context-*` flags.

After authentication, use unified setup to write product context, converge resources, and refresh read-only preflight. Apply and verify the model and reasoning effort for each Agent's runtime and role. Codex, Antigravity, Claude, Grok and Omp all use role-specific tiers, with high effort for Tester. No managed Codex Agent uses astra: migrate native selections to role presets and block astra CLI overrides. To switch providers, run `--mode run --provider <provider>` to update target Squad Agents in place while preserving identities and manual settings. See [role models and effort](../../../../scripts/multica-sync/README.md#各角色的模型与推理强度--role-models-and-effort).

On failure, retain completed phases and caches, addressing only the current gap. After failed remote writes, inspect actual results and validate identities before deciding to rerun. Do not silently switch workspaces/runtimes, recreate Squads, clear caches or retry in a loop. Repeated failure for the same reason without new evidence ends retries with one concrete unblocking action. Stop on cancellation.

Repeated setup reuses resources by name and skips matching managed content and bindings, but still reads the remote state for verification; local caches cannot establish that remote resources are unchanged. Independent skill-package and role-preflight reads use at most four workers. Writes remain sequential, with changed skill packages read again before writing to detect concurrent edits. Full sync duration depends on resource counts and network latency; wait for completion rather than launching concurrent reruns that can cause lock conflicts or duplicate `pending` receipts.

## Verify initialization separately from execution readiness

Unified setup also creates/reuses a Multica Project in the target workspace and attaches product repositories, separately from local `MULTICA.md` initialization. One setup represents one product Project; repeated `--repo` attaches its multiple repositories. Use `--project <exact title or UUID>` for a manual Project; otherwise reuse cache or the first product directory name. Ambiguous titles, archived or stale IDs stop rather than create replacements. Require both URL and actual directory per repository: pair repeated `--repo` and `--repo-url` in order, default URLs to cache/origin, and block missing/conflicting URLs. Attach/read back both resource types, requiring a same-device runtime for directories and worktree for Git working trees. Preserve existing resources/modes. Report the real Project and attachments. Recover uncertain writes through `.cache/project-bindings.local.json`, never blind retries; cleancache retains this record and cleanup does not delete Projects/resources.

After initialization, first reuse authoritative read-backs, terminal results and `.cache/preflight.local.json` from the current `run` to inspect actual repository/workspace/runtime selections, both prefixed Squads, bindings and the local preflight report. Check required fields and pending facts in every `MULTICA.md`. Do not run another full `dry-run` when current-run evidence is complete and scope is unchanged; use the read-only entry point only for evidence gaps, target changes or troubleshooting. Historical caches do not replace current verification. With complete context and no new evidence, repeat operations should preserve file bytes without more questions. The helper's `--mode check` returns `2` while retaining overall `BLOCKED`; read `context.status` and specific gaps rather than calling this initialization failure. Interpret unified-entry exit codes using the quick start.

Report only what completed, the target workspace / Project, actual name prefix and Squad names, remaining gaps, their effect on starting work and the smallest next action. Explain verification results in plain language. Do not display internal status codes, Boolean fields or exit codes, including parenthetical values after conclusions, or copy terminal/JSON reports into the handoff. Include relevant raw values with explanations only when the user explicitly asks for diagnostic details. See the [daily handoff examples](lifecycle.md#设置完成后的日常交付--post-setup-daily-handoff).

Internal verification must still distinguish repository context, runtime identity/local ownership, inventory, required role bindings/boundary declarations and actual task evidence. Explain context `STATIC_OK` as “Required repository information, including directories, test commands and branch rules, is filled in”; do not claim that commands ran or tests passed. For `PENDING`, name the specific missing information and its impact. For query `UNAVAILABLE`, explain what could not yet be verified rather than treating it as a pass or a missing resource. A zero run exit, online status, available skills or template declarations do not prove successful execution.

`DESKTOP_SAME_DEVICE` means device metadata for the selected workspace's Desktop runtime matches this machine, separate from an exact native CLI daemon match (`EXACT_LOCAL`); tell the user which runtime arrangement was verified and whether it belongs to this machine. A stopped separate native daemon is not a setup failure when Desktop is available. Setup does not run actual tasks, so explain `actual_task=UNOBSERVED` / `execution_ready=false` as “Setup is complete; execution has not yet been verified with a real task”, not a configuration fault by itself. Identify specific gaps from context, role bindings, Project resources and runtime status rather than starting services or models to remove the message.

**Deliver post-setup daily usage instructions**: read [lifecycle and daily use](lifecycle.md). Give actual prefixed Squad names, runtime requirements, copyable commands and the execution directory. Daily use does not require `--mode run`: create and assign Issues directly in the target workspace (or via `multica-create-issue`) with no workspace bridging. Separate optional native-daemon login prerequisites and reserve inspection/update for when needed. Printed commands are not execution or authorization to start services without an explicit request.

Start the native CLI daemon only when explicitly requested. Both G0 and G4 auto-pass when objectively confirmed (pausing for human confirmation only for real high-risk changes or uncertainty), and verification/review is performed by non-producers. Missing required skills or higher-priority host workflow conflicts remain `BLOCKED`; do not install other frameworks to bypass them. Do not commit, push or publish.

## Self-contained Squad supervision

For self-contained unattended takeover, follow [native supervision](../../../../docs/en_US/native-supervision.md): update Leader, Tester and Squad Instructions plus verification skills. Actual tasks register / read back native events and one-time timeouts at startup, with a same-Squad supervisor and no OS task or persistent script. Test registration, natural platform firing, independent role startup, checkpointing, lawful cancellation, reliable exit, one successor and terminal cleanup. Template updates do not prove activation, and model diagnosis is not model-free detection. This repository maintains only this native approach and provides no separate host-monitor installation or lifecycle entry point.

## Why it works and common failures

Repository evidence removes questions; unified setup handles identity, caching and idempotent synchronization. Users retain account authorization and business decisions that cannot be inferred.

Common failures: copying template paths, missing nested packages, treating unknown as `N/A`, waiting for prompts in a nonterminal environment and treating Squad creation as execution readiness.
