# Quick start: configure Multica through one entry point

English | [中文](./quick-start.md)

Use the unified entry point to import Skills, create or update Agents and a Squad, add members, bind skills and initialize product context. Add optional bridging to receive team tasks privately. Run all commands in **a terminal at this repository's root on Windows, macOS or Linux**.

Provide an API Token once, select an execution workspace and product repository, and start configuration. The unified entry point shares the Token between CLI and Python and reuses confirmed selections. Scope decisions, unknown project conventions, model authentication, independent review and final acceptance still need real evidence.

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
2. **Project recommendations:** scan existing configuration and test entry points, suggest a project identifier and branch conventions, then press Enter to continue. Unknown project type, testing and platform details remain pending instead of becoming a field-by-field form. A numbered guided path is available for immediate completion.
3. **API Token:** enter a Multica personal access token with masked input, or validate the environment/local Token. Authentication rejection identifies the step and cause, allowing a valid replacement in terminal run without repeating project choices.
4. **Execution workspace:** choose by number; select the private execution workspace when bridging.
5. **Runtime:** choose by number when multiple candidates exist and none was specified.
6. **Team workspace:** select only with `--bridge` when not already specified; it must differ from the private workspace.

Existing explicit selections are reused, and a sole available candidate is selected without another prompt. Context answers are written directly to each product repo's `MULTICA.md`; paths, commands and N/A declarations are validated in the terminal, with invalid input retried.

The default flow shows one compact recommendation summary. Existing declarations stay authoritative; reliably detected test entry points are reused. A project identifier can be suggested from the package/repo name, with recommended branch conventions. These are onboarding defaults, not verification of existing CI/deployment mappings or branches.

Press Enter to adopt recommendations and leave unknown facts as `PENDING` while account, environment and Squad initialization continues. Missing directories never imply inapplicability, and absent unit tests do not become invented commands or passing results. Normal onboarding does not require typing layout/service keys, test paths, branch patterns or N/A reasons.

Use the same entry to complete details now or later, when the project facts are known:

```sh
uv run multica-setup.py --output-lang en --mode run --configure-context
```

Numbered business questions ask whether the repo primarily contains a UI, API or multiple apps, and whether test entry points already exist. Enter / unknown keeps facts pending; only custom choices ask for exact names, paths or commands. A reasoned `N/A` is recorded only after an explicit responsibility choice. Optional platform details stay under an advanced choice, and credentials contain variable names only.

Repeated runs do not reopen the project confirmation for an initialized repo, even with pending facts. Without new evidence, file bytes remain unchanged; newly detected real test configuration can fill placeholders while valid declarations and notes remain intact. Advanced field meanings and examples remain available through `--help`.

Desktop / daemon must provide a model runtime with model authentication completed and visibility in the target workspace. The entry point discovers and selects it, reporting absence; it does not install model tools or authorize model accounts.

Optionally preview with `python multica-setup.py --output-lang en`; preview is not a mandatory first step. It remains read-only, reports missing tools, Token or selections with exit 2, and never launches login, prompts for a Token, writes files or starts services.

For later configuration updates, use `python multica-setup.py --output-lang en --mode run --language en_US`; no repeated paths, Token or UUID lookup is needed. Valid existing context and custom notes are preserved. Initialized repos do not repeat questions even with pending fields, and remain byte-identical when no new facts are found. Successful initialization does not establish execution readiness; unverified actual hosts remain `BLOCKED`.

For team → private bridging, add `--bridge` on the first run. Setup bootstraps both development and fix Squads and provisions the interface using the workspaces and routes already selected:

```sh
python multica-setup.py --output-lang en --mode run --bridge --language en_US
```

No service starts by default. Add `--start-daemon` when daemon startup is wanted. After actual-host verification, use `--mode start` for the bridge. A running daemon does not establish that it watches the selected workspace; verify target runtimes and real execution records. Starting services does not replace model authentication, repository access, platform connectivity or per-role skill-isolation verification.

For self-hosting, pass `--api-url 'https://your-api.example.com'`. Explicit selectors are `--repo '<PRODUCT_REPO>' --workspace '<workspace-slug>' --runtime '<runtime-id-or-exact-name>'`; otherwise select interactively once. For split repos, repeat `--repo '<FRONTEND_REPO>' --repo '<BACKEND_REPO>'`. Keep Tokens out of command arguments; existing environment/local settings are reused. See [unified setup](./scripts/multica-sync/README.md#统一初始化--unified-setup) for all options.

The entry point fills missing local settings and preserves existing values in these git-ignored files. Explicit environment variables still take precedence for the current run:

| File | Contents |
| --- | --- |
| `scripts/multica-sync/config.local.json` | API URL and Token; credentials remain local |
| `scripts/multica-sync/setup.local.json` | Confirmed product paths, workspace, runtime and setup options |
| `scripts/multica-bridge/config.local.json` | Fixed interface and both routes after bridge setup |

Terminal run collects and validates each repo's recommendation choice before config writes or Squad synchronization. Unknown context can remain a draft; actual development/test execution still requires necessary facts and stays BLOCKED until they are complete. Concurrent edits, conflicting definitions and unsafe paths still stop without overwriting; cancellation leaves no half-filled context. Unattended default runs apply safe recommendations and record unknowns, but missing authentication or target selectors still fails. Configure-context requires a terminal; previews never prompt.

At the end, read `Completed / 已完成`; use `python multica-setup.py --output-lang en` for a read-only check when needed. Context completion does not execute product commands. Verify actual model authentication, platform connections, host skill isolation and acceptance through the normal project process. Credential fields contain environment variable names only; keep secret values in local or platform secret settings.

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
