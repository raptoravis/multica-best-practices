# Quick start: configure Multica through one entry point

English | [中文](./QUICK-START.md)

> **Language asset status:** both languages contain 29 complete skill packages, including scripts/configuration and translated Markdown. `--output-lang en` changes terminal output only; `--language en_US` selects imported assets without cross-language merging. Scripts/configuration remain identical to the Chinese source; package completeness does not establish live platform validation. See [ROADMAP](./ROADMAP.md).

Use the unified entry point to import Skills, directly create or update `<user>[<host>]-` prefixed Agents and dual Squads (default `<user>[<host>]-DevSquad` and `<user>[<host>]-BugfixSquad`) in your chosen workspace, add members, bind skills and initialize product context — no shared-vs-private workspace split or bridging is needed. Run all commands in **a terminal at this repository's root on Windows, macOS or Linux**.

Provide an API Token and select a target workspace and product repository. Unified setup discovers project configuration, fills reliable facts, installs prefixed development/fix Squads and runs read-only host preflight. Only unresolved required facts prompt; confirmed selections are cached. Preserve all enabled host skills and daily configuration across supported providers (`codex` / `antigravity` / `claude` / `grok` / `omp`); G0/G4 auto-pass when objectively confirmed and escalate to humans only for real high risk or uncertainty (initialization signs neither gate).

After initialization, use the [daily-use guide](#after-setup-daily-use): daily use normally needs no terminal commands — just create Issues in the target workspace and assign your prefixed Squads without daily setup.

Repeated setup reuses resources by name and computes deterministic per-setting version numbers (`v1-<hash>`): Skills stamp `config.multica_setup_version` remotely (paired with `updated_at` drift checks), while Agents, skill bindings, Squads, Intake, Project resources, and whole Starters compare live remote listings against desired versions for fast early exit without blindly trusting local cache. Remaining independent skill-package reads and role preflight use at most four workers, with sequential writes. `run` already includes read-back and preflight, so complete evidence does not require another full `dry-run`; preview remains available for checks when needed.

Preflight status `DESKTOP_SAME_DEVICE` means Desktop runtime device metadata matches this machine; a stopped separate native CLI daemon does not mean Desktop is unavailable. `actual_task=UNOBSERVED` / `execution_ready=false` means initialization has not executed a real task, not a setup failure by itself. Check context, role bindings, Project resources and runtime status for specific configuration gaps.

## Product Project and repository binding

For unattended takeover, use [self-contained Squad supervision](docs/en_US/native-supervision.md): the Leader registers native Multica events and one-time timeouts at startup, with an independent same-Squad member confirming and resuming gaps. Install no OS task or persistent script. Ordinary setup updates Instructions / skills without registering real-task rules; supervision diagnosis still consumes model resources.

Unified setup creates or reuses one Multica Project directly in the target workspace and attaches product repositories. Repeated `--repo` belongs to that product Project. `--project` accepts an exact title or UUID; otherwise reuse cache or the first product directory name without a trailing `.git`. Ambiguous titles, archived or stale IDs block rather than create replacement Projects.

Each repository requires both its URL and actual local directory: `--repo` supplies the directory and `--repo-url` supplies a credential-free GitHub URL, paired in order when repeated. Reuse cached URLs or Git origin by default; missing URLs must be supplied and mismatches with a valid origin block setup. Attach and read back both `github_repo` and `local_directory` resources. Bind directories only to a verified same-device runtime daemon, using `worktree` for Git working trees and `in_place` otherwise; preserve existing resources/modes.

```sh
python multica-setup.py --mode dry-run --repo '<PRODUCT_REPO>' --repo-url 'https://github.com/<owner>/<repo>' --project '<PROJECT_TITLE_OR_UUID>'
python multica-setup.py --mode run --non-interactive --repo '<PRODUCT_REPO>' --repo-url 'https://github.com/<owner>/<repo>' --project '<PROJECT_TITLE_OR_UUID>'
```

Dry-run creates no Projects/resources or saved bindings. Each write is read back; uncertain outcomes remain in `.cache/project-bindings.local.json`, guarded by `.cache/project-bindings.runtime/`. Recover the original operation without blind retries. Cleancache retains this recovery record; cleanup does not delete Projects/resources. Setup success does not establish actual model execution.

## Workspace & name prefix: from setup to daily use

There is no shared-vs-private workspace split: select one target workspace and unified setup directly creates `<user>[<host>]-` prefixed Squads, Squad member Bots, and one lightweight personal Intake Bot in it (for example `alice[pc-work]-Intake`, `alice[pc-work]-DevSquad`, `alice[pc-work]-BugfixSquad`, `alice[pc-work]-Leader`, `alice[pc-work]-BackendDev`):
- **Personal Intake Bot (`<user>[<host>]-Intake`)**: set to **workspace-visible and usable** (`permission_mode: "public_to"` + `--public-to-workspace`, read-back verified) so teammates or you can assign raw natural-language Issues directly to it; it writes no code and creates no duplicates — it only normalizes the Issue in place and dispatches it to your prefixed development or fix Squad.
- **All Squad member Bots**: default to **Only for me (`permission_mode: "private"` / `visibility: "private"`, read-back verified)** so other workspace members cannot see or directly invoke them.

Access to Intake does not grant access to a private Squad: A2A authorization judges the top-of-chain human, so other members still need permission to invoke the Leader. Intake verifies assignment and start outcomes separately, with no comment after normal enqueue. Only an explicit invocation denial with no handoff run permits one precise `@Squad` compatibility handoff carrying the current task's lineage, without widening access or waking twice. Explicitly ask Intake to recover an existing failure. Rerun unified setup to update existing Intake instructions; see the [Intake template](./templates/en_US/agents/intake.md).

`<user>` comes automatically from the logged-in Multica user profile (`username`, falling back to `name`), and `<host>` comes from `socket.gethostname()`, allowing multiple team members and multiple machines to coexist in the same workspace without collisions; override explicitly with `--name-prefix <prefix>`. The reviewed option replaces `DevSquad` with `DevReviewSquad`. See [naming conventions](./docs/en_US/naming-conventions.md).

```mermaid
flowchart TB
    ENTRY{"Initial setup complete?"} -->|No| SETUP["Initial setup<br/>python multica-setup.py --mode run --output-lang en"]
    SETUP --> CONFIG["Select target workspace, runtime and product repositories<br/>Create user[host]- prefixed Squads, Bots & Project; complete MULTICA.md"]
    CONFIG --> DAY["Daily / post-reboot entry<br/>No daily initialization"]
    ENTRY -->|Yes| DAY
    DAY --> RUNTIME{"How will runtime be prepared?"}
    RUNTIME -->|Usable runtime exists| READY["Confirm authorization, online status and workspace monitoring<br/>Check product access and required context; resolve gaps first"]
    RUNTIME -->|Use Desktop| DESKTOP["Open Desktop and authorize the model<br/>Confirm it watches the target workspace"]
    DESKTOP --> READY
    RUNTIME -->|Separate native CLI daemon| LOGIN["Authorize the model; only if native login is missing<br/>multica --server-url API_URL login --token"]
    LOGIN --> DAEMON["Start local daemon<br/>python multica-setup.py --mode start --start-daemon --output-lang en"]
    DAEMON --> READY
    READY --> TASK
    subgraph WORKSPACE["Target workspace (user[host]- prefix isolates members)"]
        TASK["Create an Issue and assign your prefixed development or fix Squad<br/>Ordinary host intake does not start a model"] --> G0["Start through normal workflow<br/>G0: auto-pass; human on high risk / conflict / missing input"]
        G0 --> WORK["Deliver, test and independently verify in product repositories<br/>Review and deployment as required by scope"]
        WORK --> G4["G4: auto-pass when objectively confirmed<br/>Keep in_review for human acceptance on high risk or uncertainty; return fixes to author"]
        G4 -->|Accepted| DONE["Original Issue completed"]
        DONE -. Next task .-> TASK
    end
    DAY -. Optional read-only inspection .-> CHECK["python multica-setup.py --mode dry-run --output-lang en"]
    DAY -. Only when templates or product facts change .-> UPDATE["python multica-setup.py --mode run --output-lang en"]
    UPDATE --> DAY
```

## Optional: let an Agent guide setup

Start with [GET-STARTED](./GET-STARTED.en.md) for opening the repository, invoking the skill, required authorization and common prompts.

Open this template repository in an Agent supporting project-local skills and invoke the experimental `multica-setup` with your product repository path (plus its GitHub URL if local `origin` is not a GitHub URL):

```text
Use multica-setup to configure <PRODUCT_REPO> (GitHub repo: <REPO_URL>) following QUICK-START. Analyze the repo, fill evidenced settings, ask only for decisions I must make, and complete setup.
```

It reads project/test configuration, investigates context gaps and invokes unified setup below, preserving declarations and caches. Unknown facts remain `PENDING`, Tokens use local masked input, and setup never signs G0/G4 (runtime auto-passes when objectively confirmed and escalates to humans on real high risk or uncertainty). This host onboarding skill stays outside product Squad bindings; real onboarding validation is pending in [ROADMAP](./ROADMAP.md).

With the skill, terminal input is limited to a missing Token: run `python multica-setup.py --mode auth` (or `uv run multica-setup.py --mode auth`) from the template-library root. It validates/saves credentials and exits. The Agent guides workspace, runtime and project facts in chat, queries candidates with `--mode discover`, then passes selectors with `--mode run --non-interactive`. `discover --workspace '<WORKSPACE_SELECTOR>'` verifies the target workspace and returns its runtime candidates as JSON without writes or old selection caches. Retain matching `--api-url` / `--cli-path` for custom services/CLIs; never pass Tokens as arguments.

## Recommended: unified setup

Only `multica-setup.py` remains at the repository root. Called helpers live in `scripts/multica-sync/`, with standalone login at `scripts/multica-login.py`.

With Python 3.9+ and native Multica CLI >=0.14.0 (also bundled with Desktop) installed, run at this repository's root. Persisting local credentials and selections also requires Git and this repository's Git metadata to verify ignore rules:

```sh
python multica-setup.py --output-lang en --mode run --language en_US
```

The same command works on Windows, macOS and Linux without PowerShell. Use `python3` if that is your interpreter name; child processes reuse the current interpreter by default.

With uv, use `uv run multica-setup.py --output-lang en --mode run`. Run `python multica-setup.py --output-lang en --help` or `uv run multica-setup.py --output-lang en --help` for option meanings, effective defaults, complete commands and interactive-field guidance. Help does not read local credentials or start setup.

Terminal output defaults to Chinese (`--output-lang chs`); select English with `--output-lang en`. Progress is grouped by phase, recommendations/gaps/errors use separate lines, and text wraps to terminal width. This per-invocation display option is independent of `--language zh_CN/en_US` for generated templates/context and its saved selection.

Direct run mode automatically asks for missing settings in an interactive terminal; the skill adds `--non-interactive` to disable all terminal prompts. Existing settings are reused. Non-terminal sessions, including redirected input and typical CI jobs, do not prompt and report missing authentication/target selections instead; unknown project facts may remain pending.

This one command reuses the current Python interpreter and finds the CLI on PATH (also checking the Desktop bundle on Windows), collects missing settings, bootstraps the Squad, initializes product context and saves selections. Follow the terminal prompts.

When initial settings are missing, prompts appear in this order:

1. **Product repository path:** enter the actual product repo, not this template library.
2. **Project facts:** discover root and nested projects by manifests/configuration rather than directory names; fill reliable facts and ask only about unresolved or ambiguous required fields.
3. **API Token:** enter a Multica personal access token with masked input, or validate the environment/local Token. Authentication rejection identifies the step and cause, allowing a valid replacement in terminal run without repeating project choices.
4. **Target workspace:** choose by number; Squads, Bots and Project are created directly in this workspace.
5. **Runtime:** choose by number when multiple candidates exist and none was specified.
6. **Repository GitHub URL:** when a local repo has no GitHub `origin` remote and `--repo-url` was omitted, enter a credential-free GitHub URL per repo in order.

Existing explicit selections are reused, and a sole available candidate is selected without another prompt. Context answers are written directly to each product repo's `MULTICA.md`; paths, commands and N/A declarations are validated in the terminal, with invalid input retried.

After validating selections and saving context/connection settings, setup caches choices (including the auto-derived `<user>[<host>]` name prefix) before bootstrap. Later bootstrap failures retain repos, workspace, prefix and runtime and revalidate them on retry; only unresolved required project facts prompt again. Cache does not prove setup success. Choices never saved by an older failed run must be selected once again.

Default setup preserves existing declarations and performs bounded discovery of project manifests, test configuration and real test directories, excluding dependencies, build artifacts and links. Reliable facts are filled automatically; ambiguity or missing evidence triggers concise numbered questions. Project identifiers and branch conventions remain proposals, not verified CI/deployment mappings.

Answer only unsettled required facts; explicit deferral preserves PENDING without inventing evidence. Missing directories never imply inapplicability, and absent tests do not become invented commands or passing results. Detected commands are recorded but never executed during setup.

Completion is part of the default flow. Use the same command for first setup and later facts, with no extra option:

```sh
uv run multica-setup.py --output-lang en --mode run
```

Numbered questions use business language about repository purpose and test responsibility. Only custom choices require exact values. Record reasoned N/A only after an explicit responsibility choice. Advanced optional fields stay out of default questions; credentials contain variable names only.

Complete required context repeats without questions; remaining required gaps are the only questions. New real configuration can fill placeholders while valid declarations and notes remain intact. Without new facts, file bytes stay unchanged. Field meanings and examples remain available through `--help`.

Desktop / daemon must provide a model runtime with model authentication completed and visibility in the target workspace. The entry point discovers and selects it, reporting absence; it does not install model tools or authorize model accounts.

Optionally preview with `python multica-setup.py --output-lang en`; preview is not a mandatory first step. It remains read-only, reports missing tools, Token or selections with exit 2, and never launches login, prompts for a Token, writes files or starts services.

If preview needs information or selections, copy its printed `--mode run` command. It preserves language, name prefix and explicit target options, quoting values for the current system shell. Terminal prompts collect any missing repo, Token or workspace selection; no optional-argument notation needs replacing.

For later updates, keep using `python multica-setup.py --output-lang en --mode run --language en_US`; no repeated paths, Token or UUID lookup is needed. Default setup discovers new evidence and asks only unresolved required facts, preserving valid context and notes. Initialization success does not replace execution evidence or human gates.

Setup installs both `<user>[<host>]-` prefixed development and fix Squads by default. `--starter software-development-reviewed` replaces the development Squad with `<user>[<host>]-DevReviewSquad` while still installing `<user>[<host>]-BugfixSquad`.

No service starts by default. Use `python multica-setup.py --mode start --start-daemon --output-lang en` (or add `--start-daemon` to `run`) only when a local native CLI daemon must also start. **That CLI profile must first have a saved native login**. Unified setup does not write its API Token to native CLI login configuration, and environment credentials do not replace the saved login required by the current native daemon. If needed, run `multica --server-url '<API_URL>' login --token` for the matching API/profile and enter the Token at its masked prompt. This saves Multica CLI login without changing Codex configuration. A running daemon does not establish that it watches the selected workspace; verify target runtimes and real execution records.

For self-hosting, pass `--api-url 'https://your-api.example.com'`. Explicit selectors are `--repo '<PRODUCT_REPO>' --repo-url 'https://github.com/<owner>/<repo>' --workspace '<workspace-slug>' --runtime '<runtime-id-or-exact-name>'` (`--repo-url` may be omitted when local Git `origin` is already a matching credential-free GitHub URL); otherwise select interactively once. Pass `--name-prefix '<prefix>'` to override the automatic `<user>[<host>]` prefix. For split repos, repeat paired `--repo '<FRONTEND_REPO>' --repo-url '<FRONTEND_URL>' --repo '<BACKEND_REPO>' --repo-url '<BACKEND_URL>'`. Keep Tokens out of command arguments; existing environment/local settings are reused. See [unified setup](./scripts/multica-sync/README.md#统一初始化--unified-setup) for all options.

The entry point fills missing local settings and preserves existing values in these git-ignored files. Explicit environment variables still take precedence for the current run:

| File | Contents |
| --- | --- |
| `.cache/config.local.json` | API URL and Token; credentials remain local |
| `.cache/setup.local.json` | Confirmed product paths, target workspace, runtime, name prefix and setup options |
| `.cache/preflight.local.json` | Context/host preflight statuses, counts, version summary and evidence gaps, without raw configuration or credentials |
| `.cache/setup-versions.local.json` | Verified per-setting version numbers and remote `updated_at` timestamps scoped by API and workspace (enables live early exit with UI-edit drift detection; cleared by `cleancache`) |
| `.cache/setup-owned.local.json` | Resource creation and cleanup recovery receipts |
| `.cache/squad-bootstrap.json` | Optional machine-local bootstrap overrides; source example remains the fallback |
| `.cache/issue-intake/` | Request-scoped intake recovery and idempotency state |
| `.cache/project-bindings.local.json` | Uncertain-write recovery journal for product Project and repository bindings (retained by `cleancache`) |
| `.cache/project-bindings.runtime/` | Process-lock directory for Project binding recovery |

All default local config, caches, ownership and recovery data live in repository-root `.cache/`, independent of caller cwd; source examples stay under `scripts/`. Legacy locations remain readable without writes and migrate during explicit configuration, retaining task identities and intake progress. Active legacy intake operations block migration until finished; conflicting configurations or state directories preserve both sides and stop. Preview never creates directories or moves files; explicit `--config`/output paths still follow caller choices.

Terminal run collects and validates each repo's necessary answers before config writes or Squad synchronization. Explicitly deferred facts can remain pending, but execution requires necessary facts. Concurrent edits, conflicting definitions and unsafe paths stop without overwriting; cancellation leaves no half-filled context. Headless runs apply only reliable facts/proposals and report gaps; preview never prompts or writes.

Initialization also performs read-only host preflight: report selected runtime identity, selected-role required skills and workflow boundaries, user-level skill inventory and unavailable actual-task evidence separately. Preserve all existing skills, daily Codex/Antigravity configuration, Agent arguments and daemon state. Availability is not invocation, and online is not verified execution. Both G0 and G4 auto-pass when objectively confirmed, pausing for human confirmation only for real high risk or uncertainty; initialization signs neither gate.

### Set or switch provider (skill and CLI)

Use `--provider` with `codex`, `antigravity`, `claude`, `grok`, or `omp` to filter or verify the runtime (`--provider` never installs or authorizes runtimes; prepare an authenticated runtime visible in the target workspace through Desktop / daemon first). `dry-run` previews target runtimes, role default models, reasoning effort, and argument changes read-only; `run` applies and verifies them while preserving unmanaged custom arguments, manual model settings, and host configuration.

**Option 1: Set or switch via the `multica-setup` skill**

Open this template repository in an Agent supporting project-local skills and state your target provider (for initial setup or switching existing Squads). The skill queries matching runtime candidates with `--mode discover` (asking you to pick a name in chat only if multiple runtimes share that provider) and runs unified setup with `--provider` and `--non-interactive`:

```text
# Initial setup with a chosen provider
Use multica-setup to configure <PRODUCT_REPO> (GitHub repo: <REPO_URL>) following QUICK-START, using provider codex (or antigravity / claude / grok / omp).

# Switch provider on existing Squads
Use multica-setup to switch the current product's Multica Agent provider from antigravity to codex.
```

**Option 2: Set or switch via `multica-setup.py`**

Run from the template-library root (cached repos, workspace and name prefix are reused automatically; if multiple runtimes share a provider, add `--runtime "<name-or-UUID>"` — inspect candidates with `python multica-setup.py --mode discover --workspace "<workspace>"`):

```sh
# Initial setup or in-place provider switch (preview, then run)
python multica-setup.py --output-lang en --provider codex                  # or antigravity / claude / grok / omp
python multica-setup.py --output-lang en --mode run --provider codex
```

Default models and reasoning effort by provider and role:

| Provider | Leader / Architect / All Reviewers | Designer / FrontendDev / BackendDev / Tester | ProductManager / DevOps |
| --- | --- | --- | --- |
| `codex` | `gpt-6.2-sol` · high | `gpt-6.2-sol` · high | `gpt-6.2-sol` · medium |
| `antigravity` | `gemini-4-neon-high` | `gemini-4-carbon-high` | `gemini-4-carbon-medium` |
| `claude` | `opus` · high | `sonnet` · high | `sonnet` · medium |
| `grok` | `grok-4.6` · high | `grok-4.6` · high | `grok-4.6` · medium |
| `omp` | `openai-codex/gpt-5.5` · high | `openai-codex/gpt-5.4` · high | `openai-codex/gpt-5.4` · medium |

Antigravity includes the reasoning level in its model ID. OMP uses the `openai-codex` backend and requires model access through that backend.

Every provider selects models by role: high effort for technical judgment, implementation and independent testing; medium for product intake and DevOps. Reruns upgrade legacy medium Tester presets. No managed Codex role uses `astra`: native astra selections migrate to the role-specific sol preset while retaining nonempty effort. CLI arguments selecting astra block setup rather than silently retaining it. Other manual model settings remain protected. See [how setup handles defaults and manual settings](./scripts/multica-sync/README.md#各角色的模型与推理强度--role-models-and-effort).

At the end, read “Initialization and host preflight results” and “Installation complete”. Use `python multica-setup.py --output-lang en` for a read-only check. The local preflight report listed above contains details:

| Result | Meaning and next action |
| --- | --- |
| Context `STATIC_OK` / `PENDING` | Required metadata is complete or still has gaps; detected commands have not run. Normal run mode continues required completion |
| Inventory `COMPLETED` | The runtime user-level inventory was read; consult the report for repository, plugin and actual-task coverage |
| Selected roles `DECLARED` / `BLOCKED` | Per-Squad rosters, required skills and boundary declarations were checked, or gaps/conflicts remain; verify actual execution evidence separately |
| Actual task `UNOBSERVED` | Initialization has not executed a model task; proceed using actual invocation, test and review evidence |

### Start the first task

To avoid filling templates manually, invoke the experimental `multica-create-issue` in this template repository and describe the requirement. It selects a template, creates the task and assigns the Squad, recording ownership without starting a model by default. See [requirement intake](./GET-STARTED.en.md#4-describe-a-requirement-and-create-the-task).

Create a Multica task using the [development Issue template](./templates/en_US/squad/software-development/issue.md), specify the product repository, goal, scope and testable acceptance criteria, then assign it to the appropriate development or fix Squad. **G0** auto-passes to dispatch implementation when scope is clear with no real high risk (pausing for your confirmation only on real high risk, scope conflicts, or missing essential input); **G4** auto-passes after independent verification PASS when all ACs are objectively met with no real high risk (code tasks still push a non-protected branch and open a PR), pausing for your confirmation only on real high risk or acceptance uncertainty. Initialization approves neither gate.

Context completion never executes product commands; verify model authentication, platform connectivity and actual-task evidence through the project process. Credential fields contain variable names only; keep secret values in local or platform secret settings.

| Exit code | Meaning and action |
| --- | --- |
| `0` | Requested operation succeeded; initialization still requires actual readiness verification |
| `2` | Read-only preview found prerequisites, first-time selections or pending project facts; run can initialize first, with execution facts verified later |
| `1` | Configuration, identity or execution error; inspect completed stages and preserve existing data before retrying |
| `130` | User cancelled; completed stages are retained |

## After setup: daily use

**Do not rerun `--mode run` every day after initialization.** Successful setup prints your `<user>[<host>]-` prefixed Squad names, daily steps and copyable commands. Run the commands below from the **template-library root**, not the product repository. Substitute `python3` when that is your interpreter's command.

### Daily use: normally no terminal commands

Keep the selected Desktop / daemon runtime authenticated, online and watching the target workspace. Create an Issue directly in that workspace and assign features/requirements to `<user>[<host>]-DevSquad` (`<user>[<host>]-DevReviewSquad` for reviewed development) or Bugs to `<user>[<host>]-BugfixSquad`. Use the actual installation names if customized. Confirm G0/G4 and continue discussion on that Issue — **no workspace bridging or opt-in is needed**.

In an Agent conversation in this library, you may also ask: “Use `multica-create-issue` to create and assign a task for the current product: `<requirement>`.” Host intake does not start a model by default; start execution through normal Multica workflow afterward. Creation does not establish execution.

### Only for a separately managed native CLI daemon

**Skip this section with a usable Desktop / daemon runtime.** If you need to start a separate local native daemon, first complete model authorization and native login for the same CLI profile. For missing login run locally, replacing `API_URL` with the setup API endpoint. Append no secret after `--token`; enter it at the masked prompt:

```sh
multica --server-url '<API_URL>' login --token
```

If `multica` is not on PATH, use the discovered CLI path printed at successful setup. That output also uses the safely validated API endpoint. Setup's saved API Token does not automatically log in a native profile.

Once native login and model authorization are ready, start the local daemon:

```sh
python multica-setup.py --mode start --start-daemon --output-lang en
```

### Inspection and updates: only as needed

| When | Command |
| --- | --- |
| Read-only inspection of context, identities and bindings | `python multica-setup.py --mode dry-run --output-lang en` |
| Synchronize templates or complete changed product facts | `python multica-setup.py --mode run --output-lang en` |
| Switch provider | `python multica-setup.py --output-lang en --mode run --provider <codex\|antigravity\|claude\|grok\|omp>` (see [Set or switch provider](#set-or-switch-provider-skill-and-cli)) |

Saved selections and name prefix are reused automatically; daily use needs no repeated Token, paths or workspace selection.

## Clean setup resources and caches

```sh
# Read-only previews; either flag can be used alone
python multica-setup.py --cleanup
python multica-setup.py --cleancache
# After reviewing scope, execute either or both flags
python multica-setup.py --cleanup --cleancache --mode run --yes
```

`--cleanup` cleans Squads, Agents and Skills created by this entry in the configured target workspace (scoped to your receipts, current prefix or legacy unprefixed resources — never touching another member's prefixed bots/Squads). Native commands archive Squads/Agents and delete Skills, preserving Issues and runtimes. Use recorded creation IDs where available. Without receipts, corroborate configured names with template content, skill bindings and Squad membership/Leader relationships; display `[legacy]` candidates, including historical Starter suffixes, without handwritten receipts. Names alone are insufficient.

Invoke `$multica-setup cleanup` in the skill. Bots map to Agents, groups to Squads, and automations to Autopilots. Delete recorded automations, or corroborated legacy automations both created by cleanup bots and assigned within the same cleanup scope, before cleaning Squads, bots and Skills. Unowned automation references, unrelated targets or shared access/subscribers stop cleanup with blocking IDs. Incomplete inventories and changed trigger configuration after confirmation also block deletion. Setup itself currently creates no automations; matching titles or bot targets alone do not establish ownership. Preserve Issue wakeups, existing Issues, Projects/repository bindings and schedules belonging to other hosts.

Missing historical receipts cannot fully reconstruct creation/reuse. Normal terminal confirmation or `--yes` authorizes the displayed candidate IDs. Save recovered IDs and fingerprints before deletion, then read back and persist each result; discover older resources in mixed journals too. Changed identity/content/membership, unrelated references or uncertain creations block cleanup; retry using saved IDs.

`--cleancache` resets local configuration so the next `--mode run` starts setup afresh, including offline/corrupt JSON cases. Delete `.cache/config.local.json` (saved API URL/Token), `.cache/setup.local.json`, `.cache/preflight.local.json`, `.cache/setup-versions.local.json`, and residual caches at legacy paths (if a legacy `.cache/bridge.local.json` or its mapping file exists, clean it and archive the mapping to `.cache/config.reset-<id>.runtime/`).

Keep `setup-owned.local.json` creation receipts, Issue recovery, host settings and product `MULTICA.md`, without deleting remote resources. Native CLI login, model authorization and exported parent-terminal variables remain unchanged; exported `MULTICA_API_*` values still apply next time. Resource cleanup and local reset may combine. After reset, standalone cleanup can use journal targets or explicit `--workspace` with fresh authentication.

Preview remains the default. Only `--mode run` cleans; terminals require confirmation and unattended execution requires `--yes`. Combined cleanup completes resources before clearing caches; remote failures preserve caches.

## Common blockers

| Symptom | Action |
| --- | --- |
| Unified preview exits 2 | First-time selections, credentials or tools are missing; prepare the listed items and use run mode in a terminal. Preview never logs in or writes settings |
| Cached selectors stale, names ambiguous, or config corrupt | No automatic retarget/reset; provide explicit selectors or inspect preserved config/state before retrying |
| `python` / `multica` unavailable | Install Python 3.9+ before running setup; provide the CLI on PATH or via `--cli-path`. If your macOS / Linux interpreter is named `python3`, use it instead of `python` in the examples |
| Workspace query fails with CLI exit 3 | Native CLI 3 means authentication/permission rejection (401/403), not invalid context. Check the API origin, supply a new valid Multica personal access token and verify workspace permission; self-hosting needs the matching `--api-url`. Initial workspace discovery accepts replacement; failures after identity selection stop for fresh validation. Preview/CI never prompts |
| Network, address or input error | Errors name the failed operation/category. CLI 2 is network-related, 4 is not found and 5 is validation failure. Follow the API/proxy/target/input remedy |
| Daemon startup says `not logged in` | API Token validation and native daemon login are separate prerequisites. Complete native login for the matching CLI profile/API before starting; skip this if an existing Desktop/daemon runtime is already usable |
| Runtime unavailable or no matching Codex/Antigravity runtime | Prepare an authenticated runtime visible in the target workspace through Desktop / daemon, then use unified `--runtime` with its exact name or ID, or pass `--provider codex` / `--provider antigravity` to filter by provider; `--provider` does not install or authorize runtimes |
| Change target workspace or name prefix | Pass explicit `--mode run --workspace '<workspace-slug>'` or `--name-prefix '<prefix>'` |
| `read-back verification failed` | Check the Agent identity, runtime, model, effort, and custom arguments in the API response before rerunning setup |

For detailed options and standalone helpers, see [sync and project setup](./scripts/multica-sync/README.md).

See [unified-entry validation](./docs/en_US/onboarding-validation.md) for the scope and evidence of cold setup, repeated runs and automated macOS acceptance.

Product context and Squad synchronization are not written before authentication succeeds. An explicitly entered, validated replacement updates the validated API URL/credential pair at normal safe persistence, preserving other settings. Cancellation or another failure does not clear old files. Update an obsolete `MULTICA_API_TOKEN` exported by the calling shell for future runs: setup does not modify the parent environment or CLI login profile.

The 2/3/4/5 categories above are native CLI codes; the unified entry retains its documented 0/1/2/130 exit semantics.
