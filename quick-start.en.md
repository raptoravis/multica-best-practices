# Quick start: configure Multica through one entry point

English | [中文](./quick-start.md)

Use the unified entry point to import Skills, create or update Agents, install DevSquad and BugfixSquad by default, add members, bind skills and initialize product context. Add optional bridging to receive team tasks privately. Run all commands in **a terminal at this repository's root on Windows, macOS or Linux**.

Provide an API Token and select an execution workspace and product repository. Unified setup discovers project configuration, fills reliable facts, installs development/fix Squads and runs read-only host preflight. Only unresolved required facts prompt; confirmed selections are cached. Preserve all existing host skills and daily Codex configuration; G0/G4 remain human decisions.

## Optional: let an Agent guide setup

Start with [GET-STARTED](./GET-STARTED.md#english) for opening the repository, invoking the skill, required authorization and common prompts.

Open this template repository in an Agent supporting project-local skills and invoke the experimental `multica-setup` with your product repository path:

```text
Use multica-setup to configure <PRODUCT_REPO> following quick-start. Analyze the repo, fill evidenced settings, ask only for decisions I must make, and complete setup.
```

It reads project/test configuration, investigates context gaps and invokes unified setup below, preserving declarations and caches. Unknown facts remain `PENDING`, Tokens use local masked input and G0/G4 remain human decisions. This host onboarding skill stays outside product Squad bindings; real onboarding validation is pending in [ROADMAP](./ROADMAP.md).

## Recommended: unified setup

Only `multica-setup.py` remains at the repository root. Called helpers live in `scripts/multica-sync/` and `scripts/multica-bridge/`, with standalone login at `scripts/multica-login.py`.

With Python 3.9+ and native Multica CLI >=0.14.0 (also bundled with Desktop) installed, run at this repository's root. Persisting local credentials and selections also requires Git and this repository's Git metadata to verify ignore rules:

```sh
python multica-setup.py --output-lang en --mode run --language en_US
```

The same command works on Windows, macOS and Linux without PowerShell. Use `python3` if that is your interpreter name; child processes reuse the current interpreter by default.

With uv, use `uv run multica-setup.py --output-lang en --mode run`. Run `python multica-setup.py --output-lang en --help` or `uv run multica-setup.py --output-lang en --help` for option meanings, effective defaults, complete commands and interactive-field guidance. Help does not read local credentials or start setup.

Terminal output defaults to Chinese (`--output-lang chs`); select English with `--output-lang en`. Progress is grouped by phase, recommendations/gaps/errors use separate lines, and text wraps to terminal width. This per-invocation display option is independent of `--language zh_CN/en_US` for generated templates/context and its saved selection.

Run mode automatically asks for missing settings in an interactive terminal. Existing settings are reused. Non-terminal sessions, including redirected input and typical CI jobs, do not prompt and report missing authentication/target selections instead; unknown project facts may remain pending.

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

Then enroll the shared task with `python multica-setup.py --mode opt-in --issue APP-123 --output-lang en` and inspect bridge status with `--mode status`. Opt-in assigns membership and adds a label while preserving task status; **it does not directly start model execution**. The owned interface and execution Squad subsequently advance the workflow. Configured bridging skips repeat configuration, and each task still requires explicit enrollment.

No service starts by default. Add `--start-daemon` when daemon startup is wanted. After actual-host verification, use `--mode start` for the bridge. A running daemon does not establish that it watches the selected workspace; verify target runtimes and real execution records. Starting services does not replace model authentication, repository access, platform connectivity or per-role skill-isolation verification.

For self-hosting, pass `--api-url 'https://your-api.example.com'`. Explicit selectors are `--repo '<PRODUCT_REPO>' --workspace '<workspace-slug>' --runtime '<runtime-id-or-exact-name>'`; otherwise select interactively once. For split repos, repeat `--repo '<FRONTEND_REPO>' --repo '<BACKEND_REPO>'`. Keep Tokens out of command arguments; existing environment/local settings are reused. See [unified setup](./scripts/multica-sync/README.md#统一初始化--unified-setup) for all options.

The entry point fills missing local settings and preserves existing values in these git-ignored files. Explicit environment variables still take precedence for the current run:

| File | Contents |
| --- | --- |
| `scripts/multica-sync/config.local.json` | API URL and Token; credentials remain local |
| `scripts/multica-sync/setup.local.json` | Confirmed product paths, workspace, runtime and setup options |
| `scripts/multica-sync/preflight.local.json` | Context/host preflight statuses, counts and evidence gaps, without raw configuration or credentials |
| `scripts/multica-bridge/config.local.json` | Fixed interface and both routes after bridge setup |

Terminal run collects and validates each repo's necessary answers before config writes or Squad synchronization. Explicitly deferred facts can remain pending, but execution requires necessary facts. Concurrent edits, conflicting definitions and unsafe paths stop without overwriting; cancellation leaves no half-filled context. Headless runs apply only reliable facts/proposals and report gaps; preview never prompts or writes.

Initialization also performs read-only host preflight: report selected runtime identity, selected-role required skills and workflow boundaries, user-level skill inventory and unavailable actual-task evidence separately. Preserve all existing skills, daily Codex configuration, Agent arguments and daemon state. Availability is not invocation, and online is not verified execution. Humans approve scope at G0 before implementation and accept delivery at G4 afterward; initialization signs neither gate.

At the end, read “Initialization and host preflight results” and “Installation complete”. Use `python multica-setup.py --output-lang en` for a read-only check. The local preflight report listed above contains details:

| Result | Meaning and next action |
| --- | --- |
| Context `STATIC_OK` / `PENDING` | Required metadata is complete or still has gaps; detected commands have not run. Normal run mode continues required completion |
| Inventory `COMPLETED` | The runtime user-level inventory was read; consult the report for repository, plugin and actual-task coverage |
| Selected roles `DECLARED` / `BLOCKED` | Per-Squad rosters, required skills and boundary declarations were checked, or gaps/conflicts remain; verify actual execution evidence separately |
| Actual task `UNOBSERVED` | Initialization has not executed a model task; proceed using actual invocation, test and review evidence |

### Start the first task

Create a Multica task using the [development Issue template](./templates/en_US/squad/software-development/issue.md), specify the product repository, goal, scope and testable acceptance criteria, then assign it to the appropriate development or fix Squad. After the Leader summarizes scope and unresolved items, confirm **G0** before implementation is dispatched. Following independent verification and review, accept delivery at **G4**. Initialization approves neither gate.

Context completion never executes product commands; verify model authentication, platform connectivity and actual-task evidence through the project process. Credential fields contain variable names only; keep secret values in local or platform secret settings.

| Exit code | Meaning and action |
| --- | --- |
| `0` | Requested operation succeeded; initialization still requires actual readiness verification |
| `2` | Read-only preview found prerequisites, first-time selections or pending project facts; run can initialize first, with execution facts verified later |
| `1` | Configuration, identity or execution error; inspect completed stages and preserve existing data before retrying |
| `130` | User cancelled; completed stages are retained |

Keep using the same entry point afterward:

| Daily operation | Command |
| --- | --- |
| Sync templates / settings | `python multica-setup.py --output-lang en --mode run` |
| Add bridging to saved setup | `python multica-setup.py --output-lang en --mode run --bridge` |
| Inspect bridge | `python multica-setup.py --output-lang en --mode status` |
| Start bridge | `python multica-setup.py --output-lang en --mode start` |
| Stop bridge | `python multica-setup.py --output-lang en --mode stop` |
| Preview task enrollment | `python multica-setup.py --output-lang en --issue '<TEAM-ISSUE-ID>'` |
| Enroll an existing eligible task | `python multica-setup.py --output-lang en --mode opt-in --issue '<TEAM-ISSUE-ID>'` |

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
| `Existing custom args need manual merging` | Preserve current arguments and backups; merge permissions / isolation manually. Bootstrap may already have completed; do not clear arguments to bypass the check |
| Missing routes or an unowned same-name interface | Use unified run mode with Bridge in a terminal to bootstrap both Squads; resolve interface-name conflicts through the bridge guide without overwriting unrelated Agents |
| Existing config has different routing | Stop the old bridge with unified stop mode and reconcile mappings; use the bridge guide for a separate `--config`, preserving original state |
| Bridge runs but tasks are not picked up / returned | Check member, label, status, daemon workspace, isolation, and gates; inspect redacted local logs as described in the bridge guide |

For detailed options and standalone helpers, see [sync and project setup](./scripts/multica-sync/README.md) and the [bridge guide](./docs/en_US/workspace-bridge.md).

See [unified-entry validation](./docs/en_US/onboarding-validation.md) for the scope and evidence of cold setup, repeated runs and automated macOS acceptance.

Product context and Squad synchronization are not written before authentication succeeds. An explicitly entered, validated replacement updates the validated API URL/credential pair at normal safe persistence, preserving other settings. Cancellation or another failure does not clear old files. Update an obsolete MULTICA_API_TOKEN exported by the calling shell for future runs: setup does not modify the parent environment or CLI login profile.

The 2/3/4/5 categories above are native CLI codes; the unified entry retains its documented 0/1/2/130 exit semantics.
