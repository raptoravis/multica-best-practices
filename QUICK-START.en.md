# Quick start: configure Multica through one entry point

English | [中文](./QUICK-START.md)

> **Language asset status:** both languages contain 29 skill names, but some English scripts/config/references are still pending. `--output-lang en` changes terminal output only; `--language en_US` selects imported assets without merging Chinese attachments. Keep the default `zh_CN` template language when you need the existing complete implementations; see [ROADMAP](./ROADMAP.md).

Use the unified entry point to import Skills, create or update Agents, install DevSquad and BugfixSquad by default, add members, bind skills and initialize product context. Add optional bridging to receive team tasks privately. Run all commands in **a terminal at this repository's root on Windows, macOS or Linux**.

Provide an API Token and select an execution workspace and product repository. Unified setup discovers project configuration, fills reliable facts, installs development/fix Squads and runs read-only host preflight. Only unresolved required facts prompt; confirmed selections are cached. Preserve all existing host skills and daily Codex configuration; G0/G4 remain human decisions.

After initialization, use the [daily-use guide](#after-setup-daily-use): independent mode normally needs no terminal commands; linked mode starts bridging as needed and enrolls individual tasks, without daily setup.

## Product Project and repository binding

Unified setup creates or reuses one Multica Project in the execution workspace and attaches product repositories. Repeated `--repo` belongs to that product Project. `--project` accepts an exact title or UUID; otherwise reuse cache or the first product directory name without a trailing `.git`. Ambiguous titles, archived or stale IDs block rather than create replacement Projects.

Each repository requires both its URL and actual local directory: `--repo` supplies the directory and `--repo-url` supplies a credential-free GitHub URL, paired in order when repeated. Reuse cached URLs or Git origin by default; missing URLs must be supplied and mismatches with a valid origin block setup. Attach and read back both github_repo and local_directory resources. Bind directories only to a verified same-device runtime daemon, using worktree for Git working trees and in_place otherwise; preserve existing resources/modes. Mirrors explicitly use the fixed execution Project; the interface skill creates children using the parent project_id with read-back. Team Project UUIDs are never copied across workspaces. One bridge configuration represents one product, without name-based cross-product routing.

```sh
python multica-setup.py --mode dry-run --repo '<PRODUCT_REPO>' --repo-url 'https://github.com/<owner>/<repo>' --project '<PROJECT_TITLE_OR_UUID>'
python multica-setup.py --mode run --non-interactive --repo '<PRODUCT_REPO>' --repo-url 'https://github.com/<owner>/<repo>' --project '<PROJECT_TITLE_OR_UUID>'
```

Dry-run creates no Projects/resources or saved bindings. Each write is read back; uncertain outcomes remain in `.cache/project-bindings.local.json`, guarded by `.cache/project-bindings.runtime/`. Recover the original operation without blind retries. Cleancache retains this recovery record; cleanup does not delete Projects/resources. Stop bridging before adding a Project binding to an old bridge; only empty v2 mappings can be upgraded. Nonempty mappings or changed bindings require reconciliation without moving old tasks. Setup success does not establish actual model execution.

## Choose a workspace mode

| Mode | Where tasks are created and executed | When to use |
| --- | --- | --- |
| Independent workspace | Create the Issue, assign the Squad and accept delivery in one selected workspace | Work directly in a private or team workspace without cross-workspace returns |
| Linked workspaces | Keep the source Issue in the team workspace; execute through an interface parent and execution child in the private workspace | Separate the team intake surface from the personal execution environment with controlled feedback |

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
        TASK["Create an Issue and select development or fix Squad<br/>No bridge / opt-in; ordinary host intake does not start a model"] --> G0["Start through normal workflow<br/>G0: human scope approval"]
        G0 --> WORK["Deliver, test and independently verify in product repositories<br/>Review and deployment as required by scope"]
        WORK --> G4["G4: human acceptance<br/>Retain in_review while waiting; return needed changes to the author"]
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
    ENTRY{"Workspace association complete?"} -->|No| SETUP["Initial association or add bridging to saved setup<br/>python multica-setup.py --mode run --bridge"]
    SETUP --> CONFIG["Select distinct team/private workspaces, runtime and repositories<br/>Install both Squads, owned interface and multica-create-issue/templates; save fixed routes"]
    CONFIG --> DAY["Daily / post-reboot entry<br/>Do not recreate Squads or reconfigure the interface"]
    ENTRY -->|Yes| DAY
    DAY --> RUNTIME{"How will the private runtime be prepared?"}
    RUNTIME -->|Usable runtime exists| READY["Confirm authorization, online status and private-workspace monitoring<br/>Check product access and required context; resolve gaps first"]
    RUNTIME -->|Use Desktop| DESKTOP["Open Desktop and authorize the model<br/>Confirm it watches the private execution workspace"]
    DESKTOP --> READY
    RUNTIME -->|Separate native CLI daemon| LOGIN["Authorize the model; only if native login is missing<br/>multica --server-url API_URL login --token"]
    LOGIN --> BOTH["Native daemon and bridge<br/>python multica-setup.py --mode start --start-daemon --start-bridge"]
    BOTH --> READY
    READY --> STATUS["Inspect bridge process state<br/>python multica-setup.py --mode status"]
    STATUS --> RUNNING{"Bridge running?"}
    RUNNING -->|No| START["Reuse runtime and start only bridging<br/>python multica-setup.py --mode start --start-bridge"]
    RUNNING -->|Yes| SOURCE
    START --> SOURCE
    subgraph TEAM["Team workspace: requirements and discussion"]
        SOURCE["Create a todo / in_progress Issue<br/>For initial external work add external first"] --> PICK{"Enrollment mode?"}
        PICK -->|Explicit --no-agent-intake or saved legacy choice| OPT["Assign configured member and add hand-off<br/>Optional CLI: replace APP-123<br/>python multica-setup.py --mode opt-in --issue APP-123"]
        PICK -->|New bridge default; explicit --agent-intake also supported| ASSIGN["Assign username接单Agent<br/>No hand-off required"]
        RETURN["Bridge validates done parent/child, interface summary and source eligibility<br/>Return public feedback and complete the team source Issue"]
    end
    OPT -->|Persist mapping before interface assignment| PARENT
    ASSIGN -->|Same background bridge and private workflow| PARENT
    subgraph PRIVATE["Private execution workspace: fixed interface and Squads"]
        PARENT["Owned interface Agent always holds the parent mirror"] --> INTAKE["Interface triages and invokes multica-create-issue<br/>Complete the template, recover/create one child and verify read-back"]
        INTAKE --> CHILD["Only the child goes to the fixed Squad<br/>Feature/requirement → development; Bug → fix"]
        CHILD --> G0["G0: human approves scope on the team source Issue<br/>Interface relays it and the Squad advances"]
        G0 --> MODE{"Carries external?"}
        MODE -->|No| WORK["Product delivery, tests, independent verification and required review"]
        MODE -->|Yes| EXTERNAL["Reuse valid G0; stop prior internal assignments<br/>Copy requirement externally; internal stages SKIPPED_EXTERNAL"]
        EXTERNAL --> WAIT["Child blocked, awaiting external completion"]
        WAIT --> CONFIRM["Authorized human confirms external completion on source Issue: G4"]
        CONFIRM --> DONE
        WORK --> G4["G4: human acceptance on the team source Issue<br/>Interface relays replies; retain in_review while waiting"]
        G4 -->|Accepted| DONE["Child done; interface verifies and completes parent<br/>Interface publishes a valid BRIDGE_RESULT summary"]
    end
    DONE --> RETURN
    RETURN -. Next task: no repeated setup or startup .-> SOURCE
    DAY -. Pause intake as needed .-> STOP["python multica-setup.py --mode stop<br/>Does not stop runtimes or cancel dispatched tasks"]
    STOP -. Return to daily entry when intake is needed .-> DAY
    DAY -. Optional read-only inspection .-> CHECK["python multica-setup.py --mode dry-run"]
    DAY -. Only when templates or product facts change .-> UPDATE["python multica-setup.py --mode run"]
    UPDATE --> DAY
```

With a usable existing runtime, start only the bridge. Before explicitly adding `--start-daemon` for a separate native CLI daemon, complete native login for that profile. `opt-in` only sets membership and a label while preserving status; it does not directly start a model. Pending acceptance or a missing valid summary prevents completion return. See the [bridge guide](./docs/en_US/workspace-bridge.md) for the full conditions.

Bridge setup installs this repository's interface-specific `multica-create-issue` package and three Issue templates, binding it only to the interface Agent rather than default development/fix Squads. The interface must invoke it for child intake/recovery; missing skill/templates mean BLOCKED. This branch uses private task-scoped credentials without host setup credentials or ordinary host intake's `--no-start`. Rerun `--mode run --bridge` to update an existing owned interface's Instructions and binding while retaining parent/child mappings.

The interface Agent always owns the parent; only the execution child is assigned to a Squad. Fixed mappings link the source, parent and child. Public returns exclude private discussion and triage reasons. Bridging provides controlled task enrollment and feedback rather than full bidirectional workspace synchronization.

## Optional shared Agent intake (default on)

New unified bridges default to Agent intake (initial setup still needs product/workspace selectors). Preserve saved/legacy choices; switch explicitly when needed:

```sh
python multica-setup.py --mode run --bridge --output-lang en
# Use --agent-intake to explicitly switch an existing configuration
python multica-setup.py --mode run --bridge --agent-intake --output-lang en
# Restore member + hand-off; retain the intake Agent and history
python multica-setup.py --mode run --bridge --no-agent-intake --output-lang en
```

New bridges default on; omission first reuses `agent_intake` from `.cache/setup.local.json`. Legacy bridges without that field retain their existing intake mode. Without bridging, no shared Agent is created. Enablement creates/reuses `<username>接单Agent`, for example `raptoravis接单Agent`. Assign active shared Issues directly without `hand-off`; add `external` before assignment for initial external work. Preserve the private interface/Squads/Project, G0/G4 and configured-member-only reply forwarding.

Repeated setup reuses managed resources and identical config. Skip matching Skill bodies/attachments, Agent Instructions and Squad configuration; fill only membership/binding gaps while refreshing read-only preflight evidence. Stop bridging and resolve pending mappings before changing intake modes; retain completed maps and transition backups. Match the shared runtime by private runtime daemon/provider, or use `--intake-runtime '<SHARED-RUNTIME-NAME-OR-UUID>'` on ambiguity. Verify identical running interfaces read-only; stop them before updates. See [configuration, recovery and boundaries](./docs/en_US/workspace-bridge.md#optional-shared-agent-intake-default-on).

## Optional: let an Agent guide setup

Start with [GET-STARTED](./GET-STARTED.en.md) for opening the repository, invoking the skill, required authorization and common prompts.

Open this template repository in an Agent supporting project-local skills and invoke the experimental `multica-setup` with your product repository path:

```text
Use multica-setup to configure <PRODUCT_REPO> following QUICK-START. Analyze the repo, fill evidenced settings, ask only for decisions I must make, and complete setup.
```

It reads project/test configuration, investigates context gaps and invokes unified setup below, preserving declarations and caches. Unknown facts remain `PENDING`, Tokens use local masked input and G0/G4 remain human decisions. This host onboarding skill stays outside product Squad bindings; real onboarding validation is pending in [ROADMAP](./ROADMAP.md).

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
6. **Team workspace:** select only with `--bridge` when not already specified; it must differ from the private workspace.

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

Use `python multica-setup.py --mode start --start-daemon --start-bridge --output-lang en` only when a local native CLI daemon must also start. **That CLI profile must first have a saved native login**. Unified setup does not write its API Token to native CLI login configuration, and environment credentials do not replace the saved login required by the current native daemon. If needed, run `multica --server-url '<API_URL>' login --token` for the matching API/profile and enter the Token at its masked prompt. This saves Multica CLI login without changing Codex configuration.

Then enroll the shared task with `python multica-setup.py --mode opt-in --issue APP-123 --output-lang en` and inspect bridge status with `--mode status`. Opt-in assigns membership and adds a label while preserving task status; **it does not directly start model execution**. The owned interface and execution Squad subsequently advance the workflow. Configured bridging skips repeat configuration, and each task still requires explicit enrollment: alternatively, assign an active Issue to the configured member and add `hand-off` directly in Multica, without a per-task CLI command. For external work from the outset, add `external` before `hand-off`.

No service starts by default. Add `--start-daemon` when daemon startup is wanted. After actual-host verification, use `--mode start` for the bridge. A running daemon does not establish that it watches the selected workspace; verify target runtimes and real execution records. Starting services does not replace model authentication, repository access, platform connectivity or per-role skill-isolation verification.

For self-hosting, pass `--api-url 'https://your-api.example.com'`. Explicit selectors are `--repo '<PRODUCT_REPO>' --workspace '<workspace-slug>' --runtime '<runtime-id-or-exact-name>'`; otherwise select interactively once. For split repos, repeat `--repo '<FRONTEND_REPO>' --repo '<BACKEND_REPO>'`. Keep Tokens out of command arguments; existing environment/local settings are reused. See [unified setup](./scripts/multica-sync/README.md#统一初始化--unified-setup) for all options.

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

All default local config, caches, ownership and recovery data live in repository-root `.cache/`, independent of caller cwd; source examples stay under `scripts/`. Legacy locations remain readable without writes and migrate during explicit configuration. Move bridge config with its mappings/logs, retaining task identities and intake progress. Active legacy bridge/intake operations block migration until stopped/finished; conflicting configurations or state directories preserve both sides and stop. Preview never creates directories or moves files; explicit --config/output paths still follow caller choices.

Terminal run collects and validates each repo's necessary answers before config writes or Squad synchronization. Explicitly deferred facts can remain pending, but execution requires necessary facts. Concurrent edits, conflicting definitions and unsafe paths stop without overwriting; cancellation leaves no half-filled context. Headless runs apply only reliable facts/proposals and report gaps; preview never prompts or writes.

Initialization also performs read-only host preflight: report selected runtime identity, selected-role required skills and workflow boundaries, user-level skill inventory and unavailable actual-task evidence separately. Preserve all existing skills, daily Codex configuration, Agent arguments and daemon state. Availability is not invocation, and online is not verified execution. Humans approve scope at G0 before implementation and accept delivery at G4 afterward; initialization signs neither gate.

Bootstrap `run` writes the target Codex Agent field `custom_args` directly: `["-c", "sandbox_mode=\"danger-full-access\"", "-c", "approval_policy=\"never\""]`. New Agents receive it in the create request; null/empty arguments are filled, while existing nonempty custom arguments are preserved token for token. Read back identity, runtime and the complete argument array after creation/filling and stop on failure. Other workspace Agents are never swept. Dry-run only previews. `--agent codex` is now a compatibility option, not a prerequisite. Host Codex settings, skills and read-only preflight remain unchanged.

At the end, read “Initialization and host preflight results” and “Installation complete”. Use `python multica-setup.py --output-lang en` for a read-only check. The local preflight report listed above contains details:

| Result | Meaning and next action |
| --- | --- |
| Context `STATIC_OK` / `PENDING` | Required metadata is complete or still has gaps; detected commands have not run. Normal run mode continues required completion |
| Inventory `COMPLETED` | The runtime user-level inventory was read; consult the report for repository, plugin and actual-task coverage |
| Selected roles `DECLARED` / `BLOCKED` | Per-Squad rosters, required skills and boundary declarations were checked, or gaps/conflicts remain; verify actual execution evidence separately |
| Actual task `UNOBSERVED` | Initialization has not executed a model task; proceed using actual invocation, test and review evidence |

### Start the first task

To avoid filling templates manually, invoke the experimental `multica-create-issue` in this template repository and describe the requirement. It selects a template, creates the task and assigns the Squad, recording ownership without starting a model by default. See [requirement intake](./GET-STARTED.en.md#4-describe-a-requirement-and-create-the-task).

Create a Multica task using the [development Issue template](./templates/en_US/squad/software-development/issue.md), specify the product repository, goal, scope and testable acceptance criteria, then assign it to the appropriate development or fix Squad. After the Leader summarizes scope and unresolved items, confirm **G0** before implementation is dispatched. Following independent verification and review, accept delivery at **G4**. Initialization approves neither gate.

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
| Member enrollment (explicit / legacy choice) | Assign an active Issue to the configured member, then add `hand-off` | Enroll in the private workspace; for external work from the outset, add `external` before `hand-off` |
| Agent intake (new bridge default) | Assign an active Issue to `<username>接单Agent` | No hand-off; add external before initial assignment for external work |
| Optional CLI enrollment | `python multica-setup.py --mode opt-in --issue APP-123 --output-lang en` | Replace APP-123 with its real key/UUID; set membership and `hand-off` without resetting status |
| Pause intake | `python multica-setup.py --mode stop --output-lang en` | Stop local bridging without stopping runtimes or cancelling dispatched tasks |

Create tasks in the **team workspace**. After explicit enrollment, the interface invokes `multica-create-issue` to create/recover a private execution child. Reply to questions and confirm G0/G4 on the team source Issue. Do not recreate or repeatedly enroll the same task. Opt-in does not directly start a model; the interface and Squad must advance through the normal workflow.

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
| Runtime unavailable or no Codex Agents | Prepare an authenticated runtime visible in the target workspace through Desktop / daemon, then use unified `--runtime` with its exact name or ID; `--agent codex` does not switch runtimes |
| Change execution workspace | Use unified `--mode run --workspace '<workspace-slug>'`; existing bridge routes are not retargeted automatically, so reconcile old mappings first |
| `Agent custom_args read-back verification failed` | Keep the Agent and its current arguments, inspect API read-back and rerun; nonempty custom arguments are never overwritten and Agents are reused by name |
| Missing routes or an unowned same-name interface | Use unified run mode with Bridge in a terminal to bootstrap both Squads; resolve interface-name conflicts through the bridge guide without overwriting unrelated Agents |
| Existing config has different routing | Stop the old bridge with unified stop mode and reconcile mappings; use the bridge guide for a separate `--config`, preserving original state |
| Bridge runs but tasks are not picked up / returned | Check member, label, status, daemon workspace, isolation, and gates; inspect redacted local logs as described in the bridge guide |

For detailed options and standalone helpers, see [sync and project setup](./scripts/multica-sync/README.md) and the [bridge guide](./docs/en_US/workspace-bridge.md).

See [unified-entry validation](./docs/en_US/onboarding-validation.md) for the scope and evidence of cold setup, repeated runs and automated macOS acceptance.

Product context and Squad synchronization are not written before authentication succeeds. An explicitly entered, validated replacement updates the validated API URL/credential pair at normal safe persistence, preserving other settings. Cancellation or another failure does not clear old files. Update an obsolete MULTICA_API_TOKEN exported by the calling shell for future runs: setup does not modify the parent environment or CLI login profile.

The 2/3/4/5 categories above are native CLI codes; the unified entry retains its documented 0/1/2/130 exit semantics.
