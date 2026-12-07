# Adaptive Multica repository setup

English mirror of the Chinese workflow in `SKILL.md`. Read one language version; the constraints are equivalent.

Act as the host assistant who completes setup for the user. Given product repositories, investigate them, propose adaptations and perform authorized initialization. After handoff, Leaders / Testers must find evidenced paths, commands and ownership in each repository's `MULTICA.md` without reading this conversation. Leave only required decisions that cannot be inferred to the user.

This project-local skill depends on this template repository's source and awaits real onboarding validation. Keep it outside product Squad bindings; do not bootstrap configuration inside Squad tasks.

## cleanup / cleancache branch

For `cleanup` / `--cleanup`, clean Squads, Agents and Skills created by this entry in the configured private execution workspace, including older installations and bridge interface resources. For `cleancache` / `--cleancache`, reset local connection, selection, preflight and bridge configuration for fresh setup next time. Both may combine. Locate the template repository and read entry-point `--help`; skip product investigation, initialization and the post-setup association question.

```sh
python multica-setup.py --cleanup
python multica-setup.py --cleancache
# After reviewing the preview, execute the authorized scope; either flag may be omitted
python multica-setup.py --cleanup --cleancache --mode run --yes
```

Default `dry-run` displays scope; only `--mode run` mutates. Terminals require confirmation, while unattended runs require `--yes`. Show the workspace, resource IDs and cache paths first. If destructive scope is not yet authorized, request confirmation of this concrete preview; continue under existing explicit authorization. Resource cleanup requires the bridge to be stopped; report `--mode stop` when running without stopping runtimes or canceling tasks implicitly.

The Git-ignored `.cache/setup-owned.local.json` journal records API origin, workspace and returned creation IDs; new updates/reuse are not recorded as creations. Older installations without receipts remain cleanable: automatically corroborate configured names with template Instructions, actual skill bindings, Squad membership/Leader relationships and bridge ownership markers. Support historical Starter suffixes and evidenced older prompt revisions, including legacy resources missing from mixed journals. Never require users to handwrite receipts.

Mark recovered candidates `[legacy]` in the preview. Explain that historical creation/reuse cannot be fully reconstructed; terminal confirmation or `--yes` authorizes the displayed candidate IDs without another enrollment step. Save recovered IDs and content/membership fingerprints after confirmation and before deletion. Stop on changed evidence, uncertain creations or unrelated references. Exclude names without corroboration. Native commands archive Squads/Agents and delete Skills; read back and save per-item progress for retry by the same IDs. Reuse cached workspace or bridge private-workspace identity; use explicit `--workspace` when neither remains.

All default local data lives in root `.cache/`: config.local.json for connection settings, bridge.local.json for routes, setup-owned.local.json for creation receipts, issue-intake/ and bridge.local.runtime/ for recovery/logs, and squad-bootstrap.json for custom bootstrap settings. Source examples stay in scripts and explicit configuration/output arguments respect caller paths. Read legacy locations without writes and migrate during configuration, moving bridge config with mappings/logs. Active legacy bridge/intake operations block migration; conflicts preserve both sides and stop without resetting task state.

`cleancache` resets .cache connection/environment files, custom bootstrap settings, selection/preflight and bridge configuration offline, covering legacy remnants and corrupt JSON too. Archive old bridge mappings/config to .cache/config.reset-<id>.runtime/. Never recursively erase .cache: preserve creation receipts, intake recovery and historical backups. Stop a running bridge first with --mode stop. Preview creates/moves nothing.

Preserve creation receipts, bridge logs, Issue recovery, host settings and product `MULTICA.md`. Do not delete remote resources or reset native CLI login/model authorization. Exported parent-terminal `MULTICA_API_*` variables still apply; explain this without printing values or changing the parent environment. Combined cleanup completes remote work before removing connection settings, preserving local configuration on remote failure. The next `--mode run` follows first-time setup; backups never automatically restore old routes.

## Locate the two repositories

Walk upward from this skill to the template repository containing both `multica-setup.py` and `QUICK-START.md`; run entry-point commands there. Product repositories come from the user's paths or repository links. Do not treat the template repository as a product or silently adopt a cache targeting another product.

Read `QUICK-START.en.md`, applicable `AGENTS.md` files in both repositories and the entry point's `--help`. Verify options against current source rather than inventing another installer. Read [sync instructions](../../../../scripts/multica-sync/README.md), `project_setup.py` or the [bridge guide](../../../../docs/en_US/workspace-bridge.md) only for the relevant context, authentication or bridge branch.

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

Reuse validated authentication, workspace and runtime selections matching this target; select a sole valid candidate automatically. Let users choose meaningful names among multiple candidates and map selectors yourself, without asking them to find UUIDs or edit JSON. Preserve selected Starter/language; new setups follow the quick start's regular development and fix Squads. Configure bridging only when requested; do not additionally start services or enroll tasks.

Terminal `--output-lang chs/en` is independent of template `--language zh_CN/en_US`; changing display language does not reset cached template language. When preview exits `2`, use its recovery command only to retain arguments: resolve selectors, add `--non-interactive` and execute yourself, preserving bridge choice, self-hosted API, language and explicit targets with correct shell quoting. Do not send users to terminal menus or make them reconstruct arguments.

**Separate chat guidance from authentication, even when the host has a terminal**: guide every non-secret choice in coding-agent chat. For missing or rejected credentials, ask the user to run only this authentication command locally. It masks input, validates and saves the Token, then exits without product-context, workspace or runtime menus. Append confirmed `--api-url` / `--cli-path` / `--output-lang` as needed; omit `--repo`, workspace and initialization options. Never hand the user a full `--mode run` command just to enter a Token.

```sh
python multica-setup.py --mode auth
```

After the user completes authentication, run read-only discovery yourself without printing credentials or raw CLI output:

```sh
python multica-setup.py --mode discover
python multica-setup.py --mode discover --workspace '<WORKSPACE_SELECTOR>'
```

The first returns workspace candidates as JSON. Reuse verified choices matching this product; ask for meaningful names in chat only when several plausible candidates remain. The second verifies the execution workspace and returns runtime candidates including `provider`. **When the user has not explicitly specified a provider/runtime and the discovered runtimes span multiple providers (such as `codex`, `antigravity`, `claude`, `grok`, `omp`)**, proactively present each candidate's name and `provider` in chat (using the host's question tool when available, otherwise asking directly and waiting for an answer) so the user explicitly chooses the target provider (and the specific runtime name when multiple runtimes share that provider), rather than silently choosing or keeping another provider. When the user explicitly requests a supported provider (`codex` / `antigravity` / `claude` / `grok` / `omp`, including switching existing target Agents' runtime), filter by that provider and pass `--provider <provider>`; if the workspace has no available runtime for that provider, report the missing prerequisite instead of silently falling back to another provider. Select any bridge source from workspace candidates, distinct from execution. Keep the same API/CLI arguments; do not read Token values or construct native commands containing credentials. Discover does not load old selections that could target another product; authentication saves no target selections.

Then pass `--repo` / `--repo-url` (may be omitted when local Git `origin` or cache already provides a valid, non-conflicting credential-free GitHub URL; otherwise required and paired in order with `--repo`; add `--project` for a manual Project) / `--workspace` / `--runtime` (plus `--provider codex|antigravity|claude|grok|omp` to filter/verify by provider, and `--bridge --team-workspace` when requested) and execute unified setup with `--non-interactive`, preventing menus even with a TTY. Investigate missing candidates or ask essential questions in chat; never fall back to user-run full setup. Complete evidenced context through the existing handoff; unknowns may remain `PENDING`. Reuse safe credential reading; do not print credential files/environment values or put Tokens in chat, command arguments, reports or tracked files. Explain the concrete action for missing model authorization/runtime; `--provider` only filters or verifies existing runtimes by provider and neither installs nor authorizes one.

**Context established by investigation but missed by the detector**: read [context answer handoff](context-answers.md) when needed, generate the local evidenced answer file yourself and invoke this skill's `scripts/align_context.py`. It reuses existing validation, fills only empty/`PENDING` fields, rejects conflicting declarations and concurrent changes, validates all repos first and publishes atomically per repo. Report what actually completed. Do not modify the detector for one product or invent entry-point `--context-*` flags.

Do not write product context before authentication. After completion, use unified setup to converge settings and refresh preflight; do not create a separate platform API synchronization implementation for context changes. Preserve host skills, daily Codex/Antigravity settings, nonempty Agent custom arguments and daemon state. Bootstrap configures target Agents by selected runtime provider with read-back: new/empty Codex Agents receive managed `custom_args`, other supported providers (`antigravity`, `claude`, `grok`, `omp`) keep empty default `custom_args`, and switching an existing target Agent's runtime (e.g. from Codex to Antigravity or Claude) updates `runtime_id` and clears managed Codex defaults while blocking on unmanaged custom arguments; never edit unrelated Agents. When single-task bridging is already configured, stop the bridge with `--mode stop` and rerun `--mode run --bridge --provider <provider>` to switch Squad Agents, `PrivateIntake`, and the shared `<username>接单Agent` in-place (preserving Agent identities and mappings without archiving/recreating an active intake Agent). Host preflight stays read-only.

On failure, retain completed phases and caches, addressing only the current gap. After failed remote writes, inspect actual results and validate identities before deciding to rerun. Do not silently switch workspaces/runtimes, recreate Squads, clear caches or retry in a loop. Repeated failure for the same reason without new evidence ends retries with one concrete unblocking action. Stop on cancellation.

When cached state points to an expired workspace with bridging enabled, initialize the new execution workspace with `--no-bridge` first before configuring `--bridge --team-workspace`. Full dual-Squad and bridge sync typically takes 2–4 minutes; wait for completion rather than launching concurrent reruns that can cause lock conflicts or duplicate `pending` receipts. If a stale team `<username>接单Agent` name conflict or dead `pending` receipts in `.cache/setup-owned.local.json` block convergence, verify remote state and follow [shared intake Agent replacement troubleshooting](lifecycle.md#更换个人区--provider-重配接单-agent-排障--troubleshooting-shared-intake-agent-replacement).

## Verify initialization separately from execution readiness

Unified setup also creates/reuses a Multica Project in the execution workspace and attaches product repositories, separately from local `MULTICA.md` initialization. One setup represents one product Project; repeated `--repo` attaches its multiple repositories. Use `--project <exact title or UUID>` for a manual Project; otherwise reuse cache or the first product directory name. Ambiguous titles, archived or stale IDs stop rather than create replacements. Require both URL and actual directory per repository: pair repeated --repo and --repo-url in order, default URLs to cache/origin, and block missing/conflicting URLs. Attach/read back both resource types, requiring a same-device runtime for directories and worktree for Git working trees. Preserve existing resources/modes. Report the real Project and attachments. Recover uncertain writes through `.cache/project-bindings.local.json`, never blind retries; cleancache retains this record and cleanup does not delete Projects/resources. Mirrors use the fixed execution Project and children inherit it. Stop bridging before adding a Project to an old configuration; nonempty old mappings or a different Project require explicit reconciliation without moving tasks automatically.

After initialization, run the read-only entry point and inspect actual repository/workspace/runtime selections, both Squads, bindings and the local preflight report. Check required fields and pending facts in every `MULTICA.md`. With complete context and no new evidence, repeat operations should preserve file bytes without more questions. The helper's `--mode check` returns `2` while retaining overall `BLOCKED`; read `context.status` and specific gaps rather than calling this initialization failure. Interpret unified-entry exit codes using the quick start.

Report only what completed, remaining context gaps, execution blockers and the smallest next action. Distinguish actual context `STATIC_OK/PENDING`, runtime identity/local ownership, inventory, required role bindings/boundary declarations and actual task evidence such as `UNOBSERVED`. A zero run exit, online status, available skills or template declarations do not prove successful execution.

**Deliver post-setup daily usage instructions**: read [lifecycle and daily use](lifecycle.md). For the verified independent/linked mode, give actual Squad names, runtime requirements, copyable commands and the execution directory. Daily use does not require --mode run. Independent mode needs no bridge/opt-in; linked mode should reuse runtime, start only bridging and enroll each task. Separate optional native-daemon login prerequisites, explain that stopping bridging does not cancel dispatched tasks, and reserve inspection/update for when needed. Printed commands are not execution or authorization to start services or enroll tasks without an explicit request.

**Proactively ask about workspace association after initialization**: after reporting results, if team-to-private bridging is unconfigured and the user has not explicitly chosen to associate or defer during this flow, ask: “Would you like to associate a team workspace with the current private execution workspace to sync team tasks now?” Offer “Associate now / Not now” using the host's question tool when available; otherwise ask directly and await an answer. Listing an optional next-step command alone does not finish this handoff. Ask even when host evidence or workflow conflicts still leave actual execution `BLOCKED`, after explaining those blockers; association does not resolve them. Read-only previews, failed initialization and cancellation do not enter this post-completion question.

On “Associate now,” read [bridge startup and task enrollment](lifecycle.md), discover accessible team workspaces and reuse the current private execution workspace, runtime and Squads. Ask for a meaningful name only when several plausible candidates remain, then configure bridging through unified setup. On “Not now,” give independent-mode daily instructions and end this flow without writing bridge configuration or asking again in the same flow; the user can resume later. Report an existing verified association's team/private workspaces without repeating the question or configuration. If a configuration file merely exists without verification, inspect its saved routes first rather than claiming association succeeded.

When providing next steps for bridging/services/tasks, or diagnosing daemon `not logged in`, read [bridge startup and task enrollment](lifecycle.md) on demand. Distinguish setup API credentials, saved native CLI-profile login and model runtime authorization. Prefer bridge-only startup with an existing usable runtime; opt-in does not directly start a model. Isolated CLI/process replay does not validate this skill's real onboarding or model business execution.

Start daemon/bridging or opt in a named Issue only when explicitly requested. Both G0 and G4 auto-pass when objectively confirmed (pausing for human confirmation only for real high-risk changes or uncertainty), and verification/review is performed by non-producers. Missing required skills or higher-priority host workflow conflicts remain `BLOCKED`; do not install other frameworks to bypass them. Do not commit, push or publish.

## Single-task bridging and idempotency

Configure single-task bridging only: one source-prefixed private execution Issue per shared source, with background mapping/idempotent return and no private interface Agent, parent mirror, execution child or portable child-intake skill. New bridges default to username接单Agent intake; no bridging means no shared identity. Match shared runtime by daemon/provider or exact --intake-runtime, preserving Agent custom arguments, host configuration and daemon state.

Reuse identical identities/configuration, skip unchanged bodies/files and fill only missing memberships/bindings. --mode bridge-config previews existing bridge configuration and --apply refreshes without product/Project setup. Identical config is reused read-only; fixed identity/route changes require explicit fresh configuration. No old-protocol compatibility migration: retain historical tasks/config/state/evidence rather than deleting or claiming reset state is migration. Updates require no pending work, durable recovery intent and restoration of original service state.

Automatically attach task-bound read-only preflight before assigning the sole execution Issue to its Squad. Preserve UNKNOWN/UNOBSERVED/UNVERIFIED/execution_ready=false, never approving G0/G4 from inventory. Minimum implementers combine a brief plan, implementation and relevant self-tests, followed by independent Leader verification. Add design/Tester/Reviewer/deployment only for actual dependency/risk; explicit reviewed layers and high-risk gates remain mandatory. Missing necessary capability/conflicts stay BLOCKED without installing frameworks or disabling host skills.

Real humans may confirm G0/G4 on the source or same private Issue. Background code checks actual producer, independent verification, delivery ordering and human-approval references; newer member input invalidates prior acceptance. Source completion requires the same done execution, valid fresh summary and real gates. Shared intake is tool-free/silent, machine feedback uses /note and one cross-run idempotent receipt; ordinary human comments may still cause silent model runs. Add external before intake; human external-completion confirmation is G4 with skipped internal stages never called PASS. See the [single-task guide](../../../../docs/en_US/single-task-bridge.md).

## Why it works and common failures

Repository evidence removes questions; unified setup handles identity, caching and idempotent synchronization. Users retain account authorization and business decisions that cannot be inferred.

Common failures: copying template paths, missing nested packages, treating unknown as `N/A`, waiting for prompts in a nonterminal environment and treating Squad creation as execution readiness.
