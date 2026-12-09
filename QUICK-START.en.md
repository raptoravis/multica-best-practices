# Quick start: configure Multica through one entry point

English | [中文](./QUICK-START.md)

> **Language asset status:** both languages contain 29 complete skill packages, including scripts/configuration and translated Markdown. `--output-lang en` changes terminal output only; `--language en_US` selects imported assets without cross-language merging. Scripts/configuration remain identical to the Chinese source; package completeness does not establish live platform validation. See [ROADMAP](./ROADMAP.md).

Use the unified entry point to import Skills, create or update Agents, install DevSquad and BugfixSquad by default, add members, bind skills and initialize product context. Add optional bridging to receive team tasks privately. Run all commands in **a terminal at this repository's root on Windows, macOS or Linux**.

Provide an API Token and select an execution workspace and product repository. Unified setup discovers project configuration, fills reliable facts, installs development/fix Squads and runs read-only host preflight. Only unresolved required facts prompt; confirmed selections are cached. Preserve all enabled host skills and daily configuration across supported providers (`codex` / `antigravity` / `claude` / `grok` / `omp`); G0/G4 auto-pass when objectively confirmed and escalate to humans only for real high risk or uncertainty (initialization signs neither gate).

After initialization, use the [daily-use guide](#after-setup-daily-use): independent mode normally needs no terminal commands; linked mode starts bridging as needed and enrolls individual tasks, without daily setup.

## Product Project and repository binding

Unified setup creates or reuses one Multica Project in the execution workspace and attaches product repositories. Repeated `--repo` belongs to that product Project. `--project` accepts an exact title or UUID; otherwise reuse cache or the first product directory name without a trailing `.git`. Ambiguous titles, archived or stale IDs block rather than create replacement Projects.

Each repository requires both its URL and actual local directory: `--repo` supplies the directory and `--repo-url` supplies a credential-free GitHub URL, paired in order when repeated. Reuse cached URLs or Git origin by default; missing URLs must be supplied and mismatches with a valid origin block setup. Attach and read back both github_repo and local_directory resources. Bind directories only to a verified same-device runtime daemon, using worktree for Git working trees and in_place otherwise; preserve existing resources/modes. Mirrors explicitly use the fixed execution Project (mirrors preserve `project_id` in place during private intake dispatch); team Project UUIDs are never copied across workspaces. One bridge configuration represents one product, without name-based cross-product routing.

```sh
python multica-setup.py --mode dry-run --repo '<PRODUCT_REPO>' --repo-url 'https://github.com/<owner>/<repo>' --project '<PROJECT_TITLE_OR_UUID>'
python multica-setup.py --mode run --non-interactive --repo '<PRODUCT_REPO>' --repo-url 'https://github.com/<owner>/<repo>' --project '<PROJECT_TITLE_OR_UUID>'
```

Dry-run creates no Projects/resources or saved bindings. Each write is read back; uncertain outcomes remain in `.cache/project-bindings.local.json`, guarded by `.cache/project-bindings.runtime/`. Recover the original operation without blind retries. Cleancache retains this recovery record; cleanup does not delete Projects/resources. Stop bridging before updating a Project binding on an existing bridge; legacy configurations are never auto-migrated—retain historical tasks before configuring fresh without moving old tasks. Setup success does not establish actual model execution.

## Choose a workspace mode

| Mode | Where tasks are created and executed | When to use |
| --- | --- | --- |
| Independent workspace | Create the Issue, assign the Squad and accept delivery in one selected workspace | Work directly in a private or team workspace without cross-workspace returns |
| Linked workspaces | Keep the source Issue in the team workspace; create one private mirror Issue (formatted by `PrivateIntake` in place; no child tasks) | Separate the team intake surface from the personal execution environment with controlled feedback |

Both modes install development and fix Squads; each task selects one by type. The reviewed option replaces `DevSquad` with `DevReviewSquad`. Initialization, service startup, task enrollment and human acceptance are separate steps. Each mode has one complete flowchart below; configured users continue at the daily/post-reboot entry. Replace API_URL and APP-123 with the actual endpoint and task key/UUID; append no secret after --token. Add --output-lang en to Python commands for English terminal output.

### Independent workspace: from setup to daily use

```mermaid
flowchart TB
    ENTRY{"Independent setup complete?"} -->|No| SETUP["Initial setup<br/>python multica-setup.py --mode run --no-bridge"]
    SETUP --> CONFIG["Select execution workspace, runtime and product repositories<br/>Install both Squads, complete MULTICA.md and run read-only preflight"]
    CONFIG --> DAY["Daily / post-reboot entry<br/>No daily initialization"]
    ENTRY -->|Yes| DAY
    DAY --> RUNTIME{"How will runtime be prepared?"}
    RUNTIME -->|Usable runtime exists| READY["Confirm authorization, online status and workspace monitoring<br/>Check product access and required context; resolve gaps first"]
    RUNTIME -->|Use Desktop| DESKTOP["Open Desktop and authorize the model<br/>Confirm it watches the execution workspace"]
    DESKTOP --> READY
    RUNTIME -->|Separate native CLI daemon| LOGIN["Authorize the model; only if native login is missing<br/>multica --server-url API_URL login --token"]
    LOGIN --> DAEMON["Daemon only, without bridging<br/>python multica-setup.py --mode start --start-daemon"]
    DAEMON --> READY
    READY --> TASK
    subgraph WORKSPACE["One execution workspace: independent mode"]
        TASK["Create an Issue and select development or fix Squad<br/>No bridge / opt-in; ordinary host intake does not start a model"] --> G0["Start through normal workflow<br/>G0: auto-pass; human on high risk / conflict / missing input"]
        G0 --> WORK["Deliver, test and independently verify in product repositories<br/>Review and deployment as required by scope"]
        WORK --> G4["G4: auto-pass when objectively confirmed<br/>Keep in_review for human acceptance on high risk or uncertainty; return fixes to author"]
        G4 -->|Accepted| DONE["Original Issue completed"]
        DONE -. Next task .-> TASK
    end
    DAY -. Optional read-only inspection .-> CHECK["python multica-setup.py --mode dry-run"]
    DAY -. Only when templates or product facts change .-> UPDATE["python multica-setup.py --mode run"]
    UPDATE --> DAY
```

Start with `python multica-setup.py --mode run --no-bridge --output-lang en`, then create and assign tasks in that workspace. This mode needs neither a bridge service nor `opt-in`; model execution still requires a usable Desktop / daemon runtime. If a bridge is already running, stop it with `--mode stop` first. `--no-bridge` controls this initialization without deleting saved bridge configuration.

### Linked workspaces: from setup to daily use

```mermaid
flowchart TB
  SETUP["Configure and both Squads; Agent intake defaults on<br/>python multica-setup.py --mode run --bridge"] --> R["Reuse authenticated online runtime<br/>Start bridging as needed, no daily setup"]
  R --> S["Assign shared Issue to username[hostname]接单"]
  S --> B["Background: preflight, create intent, single private mirror"]
  B --> PI["PrivateIntake Agent<br/>multica-create-issue in place → fixed Squad"]
  PI --> G0["G0: auto-pass; human on high risk / conflict / missing input"]
  G0 --> W["Minimum implementers/self-tests → independent Leader verification"]
  W --> A["Deliver evidence → G4 (auto-pass when objectively confirmed;<br/>human confirmation on shared source or same private Issue if high risk / uncertain)"]
  A --> D["Same execution Issue done"]
  D --> C["Background validates real evidence/approval/fresh summary<br/>One silent return, source done"]
```

With a usable existing runtime, start only the bridge. Before explicitly adding `--start-daemon` for a separate native CLI daemon, complete native login for that profile. `opt-in` only sets membership and a label while preserving status; it does not directly start a model. Pending acceptance or a missing valid summary prevents completion return. See the [bridge guide](./docs/en_US/single-task-bridge.md) for the full conditions.

Bridge setup installs this repository's mirror-intake `multica-create-issue` package (`MULTICA_CREATE_ISSUE_MIRROR`) and three Issue templates, binding it only to the private mirror-intake Agent (`PrivateIntake`) rather than default development/fix Squads. Mirrors pass through `PrivateIntake` to format the template in place and assign that same Issue to the matching Squad (no interface parent or child tasks). This branch uses private task-scoped credentials without host setup credentials or ordinary host intake's `--no-start`.

Fixed mappings link the source and single private mirror. Public returns exclude private discussion and triage reasons. Bridging provides controlled task enrollment and feedback rather than full bidirectional workspace synchronization.

## Optional shared Agent intake (default on)

New unified bridges default to Agent intake (initial setup still needs product/workspace selectors). Preserve saved/legacy choices; switch explicitly when needed:

```sh
python multica-setup.py --mode run --bridge --output-lang en
# Use --agent-intake to explicitly switch an existing configuration
python multica-setup.py --mode run --bridge --agent-intake --output-lang en
# Restore member + hand-off; retain the intake Agent and history
python multica-setup.py --mode run --bridge --no-agent-intake --output-lang en
```

New bridges default on; omission first reuses `agent_intake` from `.cache/setup.local.json`. Legacy bridges without that field retain their existing intake mode. Without bridging, no shared Agent is created. Enablement creates/reuses `<username>[<hostname>]接单`, for example `alice[pc-work]接单`. Assign active shared Issues directly without `hand-off`; External tasks stay shared for manual status updates; do not enroll them in bridging. Preserve the private mirror intake/Squads/Project, G0/G4 and configured-member-only reply forwarding.

The machine name comes from `socket.gethostname()` on the setup host. For an existing bridge, stop bridging and rerun setup or apply `--mode bridge-config --apply` to rename the saved legacy `username接单Agent` by its original Agent ID while preserving task mappings. Preview stays read-only; target-name conflicts or an existing name for another machine block the change. Fresh setup matches only the new name and does not adopt unlinked legacy entries.

Repeated setup reuses managed identities and unchanged config/bindings. Match shared runtime by daemon/provider or exact --intake-runtime. One private source-prefixed execution Issue replaces interface parents/children, retaining independent verification, G0/G4 (auto-pass when objectively confirmed; human confirmation on high risk or uncertainty) and idempotent recovery. See [single-task guidance](./docs/en_US/single-task-bridge.md).

### Change only an existing bridge's intake

Use `--mode bridge-config` only to preview/refresh, with explicit --apply and no product setup. Fixed identity/route changes with recorded mappings are refused. No old-protocol compatibility migration: retain historical tasks/evidence before explicitly configuring fresh.

```sh
python multica-setup.py --mode bridge-config --agent-intake --output-lang en
python multica-setup.py --mode bridge-config --agent-intake --apply --output-lang en
```

New tasks carry read-only preflight with unknowns preserved, all machine public feedback uses the silent API without `/note` in the body and one receipt is emitted. Humans may approve G0/G4 on the shared source or same private Issue with real author/order checks. See [correctness constraints](./docs/en_US/single-task-bridge.md#correctness-constraints).

## Optional: let an Agent guide setup

Start with [GET-STARTED](./GET-STARTED.en.md) for opening the repository, invoking the skill, required authorization and common prompts.

Open this template repository in an Agent supporting project-local skills and invoke the experimental `multica-setup` with your product repository path (plus its GitHub URL if local `origin` is not a GitHub URL):

```text
Use multica-setup to configure <PRODUCT_REPO> (GitHub repo: <REPO_URL>) following QUICK-START. Analyze the repo, fill evidenced settings, ask only for decisions I must make, and complete setup.
```

It reads project/test configuration, investigates context gaps and invokes unified setup below, preserving declarations and caches. Unknown facts remain `PENDING`, Tokens use local masked input, and setup never signs G0/G4 (runtime auto-passes when objectively confirmed and escalates to humans on real high risk or uncertainty). This host onboarding skill stays outside product Squad bindings; real onboarding validation is pending in [ROADMAP](./ROADMAP.md).

With the skill, terminal input is limited to a missing Token: run `python multica-setup.py --mode auth` (or `uv run multica-setup.py --mode auth`) from the template-library root. It validates/saves credentials and exits. The Agent guides workspace, runtime, project facts and bridging choices in chat, queries candidates with `--mode discover`, then passes selectors with `--mode run --non-interactive`. `discover --workspace '<WORKSPACE_SELECTOR>'` verifies the execution workspace and returns its runtime candidates as JSON without writes or old selection caches. Retain matching `--api-url` / `--cli-path` for custom services/CLIs; never pass Tokens as arguments.

After initialization, if no team workspace is associated and no explicit choice was made in this flow, the skill asks “Associate now / Not now.” Confirmation configures team-to-private bridging without automatically starting services or enrolling tasks. Existing verified associations are not asked about again.

## Recommended: unified setup

Only `multica-setup.py` remains at the repository root. Called helpers live in `scripts/multica-sync/` and `scripts/multica-bridge/`, with standalone login at `scripts/multica-login.py`.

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
4. **Execution workspace:** choose by number; select the private execution workspace when bridging.
5. **Runtime:** choose by number when multiple candidates exist and none was specified.
6. **Repository GitHub URL:** when a local repo has no GitHub `origin` remote and `--repo-url` was omitted, enter a credential-free GitHub URL per repo in order.
7. **Team workspace:** select only with `--bridge` when not already specified; it must differ from the private workspace.

Existing explicit selections are reused, and a sole available candidate is selected without another prompt. Context answers are written directly to each product repo's `MULTICA.md`; paths, commands and N/A declarations are validated in the terminal, with invalid input retried.

After validating selections and saving context/connection settings, setup caches choices before bootstrap. Later bootstrap or interface failures retain repos, workspaces and runtime and revalidate them on retry; only unresolved required project facts prompt again. Cache does not prove setup success. Choices never saved by an older failed run must be selected once again.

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

If preview needs information or selections, copy its printed `--mode run` command. It preserves this invocation's bridge choice, language and explicit target options, quoting values for the current system shell. Terminal prompts collect any missing repo, Token or workspace selection; no optional-argument notation needs replacing.

For later updates, keep using `python multica-setup.py --output-lang en --mode run --language en_US`; no repeated paths, Token or UUID lookup is needed. Default setup discovers new evidence and asks only unresolved required facts, preserving valid context and notes. Initialization success does not replace execution evidence or human gates.

Regular setup and `--no-bridge` both install development and fix Squads. `--starter software-development-reviewed` replaces the development Squad with DevReviewSquad while still installing BugfixSquad. For shared (team) → private task sync, add `--bridge` on the first or a later run to reuse the selected Squads and configure the interface:

```sh
python multica-setup.py --output-lang en --mode run --bridge --language en_US
```

Successful installation prints bridge configuration, service startup, task enrollment and status commands. Configure bridging and confirm that the target runtime is authenticated and watches the intended workspace. When an existing Desktop / daemon runtime is usable, start only the bridge:

```sh
python multica-setup.py --mode start --start-bridge --output-lang en
```

By default this starts a background worker (recording a redacted `.cache/bridge.local.runtime/health.json` snapshot and sending deduplicated desktop notifications on repeated failures, recovery, or crashes); add `--foreground` to stream live heartbeats and errors in the current terminal until `Ctrl+C`.

Use `python multica-setup.py --mode start --start-daemon --start-bridge --output-lang en` only when a local native CLI daemon must also start. **That CLI profile must first have a saved native login**. Unified setup does not write its API Token to native CLI login configuration, and environment credentials do not replace the saved login required by the current native daemon. If needed, run `multica --server-url '<API_URL>' login --token` for the matching API/profile and enter the Token at its masked prompt. This saves Multica CLI login without changing Codex configuration.

Then enroll the shared task with `python multica-setup.py --mode opt-in --issue APP-123 --output-lang en` and inspect bridge status with `--mode status`. Opt-in assigns membership and adds a label while preserving task status; **it does not directly start model execution**. The owned interface and execution Squad subsequently advance the workflow. Configured bridging skips repeat configuration, and each task still requires explicit enrollment: alternatively, assign an active Issue to the configured member and add `hand-off` directly in Multica, without a per-task CLI command. External tasks stay shared for manual status updates; do not enroll them in bridging.

No service starts by default. Add `--start-daemon` when daemon startup is wanted. After actual-host verification, use `--mode start` for the bridge. A running daemon does not establish that it watches the selected workspace; verify target runtimes and real execution records. Starting services does not replace model authentication, repository access, platform connectivity or required skill-binding verification.

For self-hosting, pass `--api-url 'https://your-api.example.com'`. Explicit selectors are `--repo '<PRODUCT_REPO>' --repo-url 'https://github.com/<owner>/<repo>' --workspace '<workspace-slug>' --runtime '<runtime-id-or-exact-name>'` (`--repo-url` may be omitted when local Git `origin` is already a matching credential-free GitHub URL); otherwise select interactively once. For split repos, repeat paired `--repo '<FRONTEND_REPO>' --repo-url '<FRONTEND_URL>' --repo '<BACKEND_REPO>' --repo-url '<BACKEND_URL>'`. Keep Tokens out of command arguments; existing environment/local settings are reused. See [unified setup](./scripts/multica-sync/README.md#统一初始化--unified-setup) for all options.

The entry point fills missing local settings and preserves existing values in these git-ignored files. Explicit environment variables still take precedence for the current run:

| File | Contents |
| --- | --- |
| `.cache/config.local.json` | API URL and Token; credentials remain local |
| `.cache/setup.local.json` | Confirmed product paths, workspace, runtime and setup options |
| `.cache/preflight.local.json` | Context/host preflight statuses, counts and evidence gaps, without raw configuration or credentials |
| `.cache/bridge.local.json` | Fixed interface and both routes after bridge setup |
| `.cache/setup-owned.local.json` | Resource creation and cleanup recovery receipts |
| `.cache/squad-bootstrap.json` | Optional machine-local bootstrap overrides; source example remains the fallback |
| `.cache/issue-intake/` | Request-scoped intake recovery and idempotency state |
| `.cache/bridge.local.runtime/` | Bridge mappings, locks, stop signals and logs |
| `.cache/project-bindings.local.json` | Uncertain-write recovery journal for product Project and repository bindings (retained by `cleancache`) |
| `.cache/project-bindings.runtime/` | Process-lock directory for Project binding recovery |

All default local config, caches, ownership and recovery data live in repository-root `.cache/`, independent of caller cwd; source examples stay under `scripts/`. Legacy locations remain readable without writes and migrate during explicit configuration. Move bridge config with its mappings/logs, retaining task identities and intake progress. Active legacy bridge/intake operations block migration until stopped/finished; conflicting configurations or state directories preserve both sides and stop. Preview never creates directories or moves files; explicit --config/output paths still follow caller choices.

Terminal run collects and validates each repo's necessary answers before config writes or Squad synchronization. Explicitly deferred facts can remain pending, but execution requires necessary facts. Concurrent edits, conflicting definitions and unsafe paths stop without overwriting; cancellation leaves no half-filled context. Headless runs apply only reliable facts/proposals and report gaps; preview never prompts or writes.

Initialization also performs read-only host preflight: report selected runtime identity, selected-role required skills and workflow boundaries, user-level skill inventory and unavailable actual-task evidence separately. Preserve all existing skills, daily Codex/Antigravity configuration, Agent arguments and daemon state. Availability is not invocation, and online is not verified execution. Both G0 and G4 auto-pass when objectively confirmed, pausing for human confirmation only for real high risk or uncertainty; initialization signs neither gate.

### Set or switch provider (skill and CLI)

Use `--provider` with `codex`, `antigravity`, `claude`, `grok`, or `omp` to filter or verify the runtime (`--provider` never installs or authorizes runtimes; prepare an authenticated runtime visible in the target workspace through Desktop / daemon first). `dry-run` previews target runtimes, role default models, reasoning effort, and argument changes read-only; `run` applies and verifies them while preserving unmanaged custom arguments, manual model settings, and host configuration.

**Option 1: Set or switch via the `multica-setup` skill**

Open this template repository in an Agent supporting project-local skills and state your target provider (for initial setup or switching existing Squads). The skill queries matching runtime candidates with `--mode discover` (asking you to pick a name in chat only if multiple runtimes share that provider) and runs unified setup with `--provider` and `--non-interactive`:

```text
# Initial setup with a chosen provider
Use multica-setup to configure <PRODUCT_REPO> (GitHub repo: <REPO_URL>) following QUICK-START, using provider codex (or antigravity / claude / grok / omp).

# Switch provider on existing Squads (stop bridging first if enabled)
Use multica-setup to switch the current product's Multica Agent provider from antigravity to codex.
```

**Option 2: Set or switch via `multica-setup.py`**

Run from the template-library root (cached repos and workspaces are reused automatically; if multiple runtimes share a provider, add `--runtime "<name-or-UUID>"` — inspect candidates with `python multica-setup.py --mode discover --workspace "<workspace>"`):

```sh
# 1. Initial setup or independent-mode switch (preview, then run)
python multica-setup.py --output-lang en --provider codex                  # or antigravity / claude / grok / omp
python multica-setup.py --output-lang en --mode run --provider codex

# 2. In-place switch with single-task bridging enabled (preserves Agent IDs and mappings; flush before stop if draining first)
python multica-setup.py --output-lang en --mode flush
python multica-setup.py --output-lang en --mode stop
python multica-setup.py --output-lang en --mode run --bridge --provider codex
python multica-setup.py --output-lang en --mode start --start-bridge

# 3. Switch only the shared intake Agent runtime (optional)
python multica-setup.py --output-lang en --mode bridge-config --intake-runtime "<shared-runtime-name-or-UUID>" --apply
```

Default models and reasoning effort by provider and role:

| Provider | Leader / Architect / All Reviewers | Designer / FrontendDev / BackendDev / Tester | ProductManager / DevOps / PrivateIntake | Shared intake Agent |
| --- | --- | --- | --- | --- |
| `codex` | `gpt-6.2-sol` · high | `gpt-6.2-sol` · high | `gpt-6.2-sol` · medium | `gpt-6-luna` · low |
| `antigravity` | `gemini-4-neon-high` | `gemini-4-carbon-high` | `gemini-4-carbon-medium` | `gemini-4-hydrogen-low` |
| `claude` | `opus` · high | `sonnet` · high | `sonnet` · medium | `haiku` · low |
| `grok` | `grok-4.6` · high | `grok-4.6` · high | `grok-4.6` · medium | `grok-4.6` · low |
| `omp` | `openai-codex/gpt-5.5` · high | `openai-codex/gpt-5.4` · high | `openai-codex/gpt-5.4` · medium | `openai-codex/gpt-5-mini` · low |

Antigravity includes the reasoning level in its model ID. OMP uses the `openai-codex` backend and requires model access through that backend.

Every provider selects models by role: high effort for technical judgment, implementation and independent testing; medium for product intake, DevOps and private intake; lightweight for shared intake. Reruns upgrade legacy medium Tester presets. No managed Codex role, including intake, uses `astra`: native astra selections migrate to the role-specific sol / luna preset while retaining nonempty effort. CLI arguments selecting astra block setup rather than silently retaining it. Other manual model settings remain protected.

With bridging enabled, provider setup also configures and verifies the lightweight model for the shared `<username>[<hostname>]接单` and the medium-effort model for `PrivateIntake`. Rerunning setup fills missing defaults and replaces managed models left over from a previous provider after a runtime switch. See [how setup handles defaults and manual settings](./scripts/multica-sync/README.md#各角色的模型与推理强度--role-models-and-effort).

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

**Do not rerun `--mode run` every day after initialization.** Successful setup prints the selected Squad names, mode-specific daily steps and copyable commands. Run the commands below from the **template-library root**, not the product repository. Substitute `python3` when that is your interpreter's command.

See the complete [independent-workspace flow](#independent-workspace-from-setup-to-daily-use) and [linked-workspace flow](#linked-workspaces-from-setup-to-daily-use) above; the following sections provide daily instructions and copyable command references.

### Independent workspace: normally no terminal commands

Keep the selected Desktop / daemon runtime authenticated, online and watching the execution workspace. Create an Issue in that **same workspace** and assign features/requirements to `DevSquad` (`DevReviewSquad` for reviewed development) or Bugs to `BugfixSquad`. Use the actual installation names if customized. Confirm G0/G4 and continue discussion on that Issue.

This mode **needs neither bridging nor opt-in**. In an Agent conversation in this library, you may ask: “Use multica-create-issue to create and assign a task for the current product: <requirement>.” Ordinary host intake does not start a model by default; start execution through normal Multica workflow afterward. Creation does not establish execution.

### Linked workspaces: start services as needed, enroll each task

Keep the private-workspace runtime authenticated, online and watching that workspace, then use the table. An already running bridge does not need restarting for each task. Resume it when intake is needed after a reboot or process stop.

In the diagrams replace API_URL with the setup API endpoint and APP-123 with the real task key/UUID; append no secret after --token and use its masked prompt. Add `--output-lang en` to Python commands for English terminal output. Status proves bridge process/mapping state, not successful task execution.

| When | Action / command | Effect |
| --- | --- | --- |
| Before intake | `python multica-setup.py --mode status --output-lang en` | Inspect bridge process/local mappings only, not runtime readiness or execution success |
| Bridge stopped and intake needed | `python multica-setup.py --mode start --start-bridge --output-lang en` | Reuse the existing runtime and start only the bridge |
| Member enrollment (explicit / legacy choice) | Assign an active Issue to the configured member, then add `hand-off` | Enroll in the private workspace; external tasks stay shared for manual status updates |
| Agent intake (new bridge default) | Assign an active Issue to `<username>[<hostname>]接单` | No hand-off; do not assign intake for external work |
| Optional CLI enrollment | `python multica-setup.py --mode opt-in --issue APP-123 --output-lang en` | Replace APP-123 with its real key/UUID; set membership and `hand-off` without resetting status |
| Pause intake | `python multica-setup.py --mode stop --output-lang en` | Stop local bridging without stopping runtimes or cancelling dispatched tasks |

Create tasks in the **team workspace**. Background bridging creates/recovers one private mirror Issue, routes it first to `PrivateIntake` to format the template in place via `multica-create-issue`, and then assigns that same Issue to its fixed Squad. When human confirmation is needed, reply and approve G0/G4 on the shared source or same private Issue without duplicate intake, interface-Agent relays or parent/child completion rounds.

### Only for a separately managed native CLI daemon

**Skip this section with a usable Desktop / daemon runtime.** If you need to start a separate local native daemon, first complete model authorization and native login for the same CLI profile. For missing login run locally, replacing API_URL with the setup API endpoint. Append no secret after `--token`; enter it at the masked prompt:

```sh
multica --server-url '<API_URL>' login --token
```

If `multica` is not on PATH, use the discovered CLI path printed at successful setup. That output also uses the safely validated API endpoint. Setup's saved API Token does not automatically log in a native profile.

Once native login and model authorization are ready, choose **one** command for the current mode:

```sh
# Independent workspace: native daemon only
python multica-setup.py --mode start --start-daemon --output-lang en

# Configured linked workspaces: native daemon and bridge
python multica-setup.py --mode start --start-daemon --start-bridge --output-lang en
```

### Inspection, updates and later association: only as needed

| When | Command |
| --- | --- |
| Read-only inspection of context, identities and bindings | `python multica-setup.py --mode dry-run --output-lang en` |
| Synchronize templates or complete changed product facts | `python multica-setup.py --mode run --output-lang en` |
| Add team association to previously independent setup | `python multica-setup.py --mode run --bridge --output-lang en` |
| Switch provider (independent / stopped bridge) | `python multica-setup.py --output-lang en --mode run --provider <codex\|antigravity\|claude\|grok\|omp>` (add `--bridge` when bridged; see [Set or switch provider](#set-or-switch-provider-skill-and-cli)) |
| Preview eligibility of a team task | `python multica-setup.py --issue APP-123 --output-lang en` |

Saved selections are reused; daily use needs no repeated Token, paths or workspace selection. Retained bridge configuration is not validation of its routes. Verify fixed targets before enabling it; `--no-bridge` does not stop an existing bridge process.

## Clean setup resources and caches

```sh
# Read-only previews; either flag can be used alone
python multica-setup.py --cleanup
python multica-setup.py --cleancache
# After reviewing scope, execute either or both flags
python multica-setup.py --cleanup --cleancache --mode run --yes
```

`--cleanup` cleans Squads, Agents and Skills created by this entry in the configured private execution workspace, including older installations and bridge interface resources. Native commands archive Squads/Agents and delete Skills, preserving Issues and runtimes. Use recorded creation IDs where available. Without receipts, corroborate configured names with template content, skill bindings, Squad membership/Leader relationships and bridge ownership markers; display `[legacy]` candidates, including historical Starter suffixes, without handwritten receipts. Names alone are insufficient.

Missing historical receipts cannot fully reconstruct creation/reuse. Normal terminal confirmation or `--yes` authorizes the displayed candidate IDs. Save recovered IDs and fingerprints before deletion, then read back and persist each result; discover older resources in mixed journals too. Stop bridging first (`--mode stop`). Changed identity/content/membership, unrelated references or uncertain creations block cleanup; retry using saved IDs.

`--cleancache` resets local configuration so the next `--mode run` starts setup afresh, including offline/corrupt JSON cases. Delete `.cache/config.local.json` (saved API URL/Token), `.cache/setup.local.json`, `.cache/preflight.local.json` and `.cache/bridge.local.json`, including residual caches at legacy paths. Archive old `.cache/bridge.local.runtime/state.json` with bridge config into a sibling ignored `config.reset-<id>.runtime/` directory so old mappings do not block fresh setup. Stop a running bridge first with `--mode stop`.

Keep `setup-owned.local.json` creation receipts, bridge logs, Issue recovery, host settings and product `MULTICA.md`, without deleting remote resources. Native CLI login, model authorization and exported parent-terminal variables remain unchanged; exported `MULTICA_API_*` values still apply next time. Resource cleanup and local reset may combine. After reset, standalone cleanup can use journal targets or explicit `--workspace` with fresh authentication. Archived bridge backups never activate automatically.

Preview remains the default. Only `--mode run` cleans; terminals require confirmation and unattended execution requires `--yes`. Combined cleanup completes resources before clearing caches; remote failures preserve caches.

## Common blockers

| Symptom | Action |
| --- | --- |
| Unified preview exits 2 | First-time selections, credentials or tools are missing; prepare the listed items and use run mode in a terminal. Preview never logs in or writes settings |
| Cached selectors stale, names ambiguous, or config corrupt | No automatic retarget/reset; provide explicit selectors or inspect preserved config/state before retrying |
| `python` / `multica` unavailable | Install Python 3.9+ before running setup; provide the CLI on PATH or via `--cli-path`. If your macOS / Linux interpreter is named `python3`, use it instead of `python` in the examples |
| Workspace query fails with CLI exit 3 | Native CLI 3 means authentication/permission rejection (401/403), not invalid context. Check the API origin, supply a new valid Multica personal access token and verify workspace permission; self-hosting needs the matching --api-url. Initial workspace discovery accepts replacement; failures after identity selection stop for fresh validation. Preview/CI never prompts |
| Network, address or input error | Errors name the failed operation/category. CLI 2 is network-related, 4 is not found and 5 is validation failure. Follow the API/proxy/target/input remedy |
| Daemon startup says `not logged in` | API Token validation and native daemon login are separate prerequisites. Complete native login for the matching CLI profile/API before starting; an existing usable runtime only needs `--mode start --start-bridge` for the bridge |
| Runtime unavailable or no matching Codex/Antigravity runtime | Prepare an authenticated runtime visible in the target workspace through Desktop / daemon, then use unified `--runtime` with its exact name or ID, or pass `--provider codex` / `--provider antigravity` to filter by provider; `--provider` does not install or authorize runtimes |
| Change execution workspace | Use unified `--mode run --workspace '<workspace-slug>'`; existing bridge routes are not retargeted automatically, so reconcile old mappings first |
| `read-back verification failed` | Check the Agent identity, runtime, model, effort, and custom arguments in the API response before rerunning setup |
| Missing routes or an unowned same-name interface | Use unified run mode with Bridge in a terminal to bootstrap both Squads; resolve interface-name conflicts through the bridge guide without overwriting unrelated Agents |
| Existing config has different routing | Stop the old bridge with unified stop mode and reconcile mappings; use the bridge guide for a separate `--config`, preserving original state |
| Bridge runs but tasks are not picked up / returned | Check member, label, status, daemon workspace, required skill bindings, and gates; inspect redacted local logs as described in the bridge guide |

For detailed options and standalone helpers, see [sync and project setup](./scripts/multica-sync/README.md) and the [bridge guide](./docs/en_US/single-task-bridge.md).

See [unified-entry validation](./docs/en_US/onboarding-validation.md) for the scope and evidence of cold setup, repeated runs and automated macOS acceptance.

Product context and Squad synchronization are not written before authentication succeeds. An explicitly entered, validated replacement updates the validated API URL/credential pair at normal safe persistence, preserving other settings. Cancellation or another failure does not clear old files. Update an obsolete MULTICA_API_TOKEN exported by the calling shell for future runs: setup does not modify the parent environment or CLI login profile.

The 2/3/4/5 categories above are native CLI codes; the unified entry retains its documented 0/1/2/130 exit semantics.

Run `python multica-setup.py --mode flush --output-lang en` for immediate synchronization. `flush` requests immediate synchronization from the running bridge without waiting for the poll interval. It runs serially after any current cycle; repeated requests may coalesce. Return means requested, not completed; inspect `status` and logs for results. Stopped/stopping bridges reject it. Restart workers launched before this upgrade with `stop` then `start`.
