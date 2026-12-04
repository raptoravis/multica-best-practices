# Quick start: configure Multica through one entry point

English | [中文](./quick-start.md)

Use the unified entry point to import Skills, create or update Agents and a Squad, add members, bind skills and initialize product context. Add optional bridging to receive team tasks privately. Run all commands in **PowerShell at this repository's root**.

Provide an API Token once, select an execution workspace and product repository, and start configuration. The unified entry point shares the Token between CLI and Python and reuses confirmed selections. Scope decisions, unknown project conventions, model authentication, independent review and final acceptance still need real evidence.

## Recommended: unified setup

Only `multica-setup.ps1` remains at the repository root. Called helpers live in `scripts/multica-sync/` and `scripts/multica-bridge/`, with standalone login at `scripts/multica-login.ps1`.

With PowerShell 7.3+, Python 3.9+ and native Multica CLI 0.14.0 (also bundled with Desktop) installed, run at this repository's root. Persisting local credentials and selections also requires Git and this repository's Git metadata to verify ignore rules:

```powershell
.\multica-setup.ps1 -Mode run -Language en_US
```

Run mode automatically asks for missing settings in an interactive terminal. Existing settings are reused. Non-terminal sessions, including redirected input and typical CI jobs, do not prompt and report missing requirements instead.

This one command discovers Python and the bundled CLI, collects missing settings, bootstraps the Squad, initializes product context and saves selections. Follow the terminal prompts.

When initial settings are missing, prompts appear in this order:

1. **Product repository path:** enter the actual product repo, not this template library.
2. **API Token:** enter it once with masked input; skipped when an environment or local Token exists.
3. **Execution workspace:** choose by number; select the private execution workspace when bridging.
4. **Runtime:** choose by number when multiple candidates exist and none was specified.
5. **Team workspace:** select only with `-Bridge` when not already specified; it must differ from the private workspace.

Existing explicit selections are reused, and a sole available candidate is selected without another prompt.

Desktop / daemon must provide a model runtime with model authentication completed and visibility in the target workspace. The entry point discovers and selects it, reporting absence; it does not install model tools or authorize model accounts.

Optionally preview with `.\multica-setup.ps1`; preview is not a mandatory first step. It remains read-only, reports missing tools, Token or selections with exit 2, and never launches login, prompts for a Token, writes files or starts services.

For later configuration updates, use `.\multica-setup.ps1 -Mode run -Language en_US`; no repeated paths, Token or UUID lookup is needed. Existing `MULTICA.md` is preserved, with unknown fields reported. Successful initialization does not establish execution readiness; unverified actual hosts remain `BLOCKED`.

For team → private bridging, add `-Bridge` on the first run. Setup bootstraps both development and fix Squads and provisions the interface using the workspaces and routes already selected:

```powershell
.\multica-setup.ps1 -Mode run -Bridge -Language en_US
```

No service starts by default. Add `-StartDaemon` when daemon startup is wanted. After actual-host verification, use `-Mode start` for the bridge. A running daemon does not establish that it watches the selected workspace; verify target runtimes and real execution records. Starting services does not replace model authentication, repository access, platform connectivity or per-role skill-isolation verification.

For self-hosting, pass `-ApiUrl 'https://your-api.example.com'`. Explicit selectors are `-Repo '<PRODUCT_REPO>' -Workspace '<workspace-slug>' -Runtime '<runtime-id-or-exact-name>'`; otherwise select interactively once. Split repos can use PowerShell `-Repo @('<FRONTEND_REPO>', '<BACKEND_REPO>')`. Keep Tokens out of command arguments; existing environment/local settings are reused. See [unified setup](./scripts/multica-sync/README.md#统一初始化--unified-setup) for all options.

The entry point fills missing local settings and preserves existing values in these git-ignored files. Explicit environment variables still take precedence for the current run:

| File | Contents |
| --- | --- |
| `scripts/multica-sync/config.local.json` | API URL and Token; credentials remain local |
| `scripts/multica-sync/setup.local.json` | Confirmed product paths, workspace, runtime and setup options |
| `scripts/multica-bridge/config.local.json` | Fixed interface and both routes after bridge setup |

At the end, read `Completed / 已完成` and each repository's required gaps. Fill real values for fields such as `layout` and `unit_test` in that product repo's `MULTICA.md`, then use `.\multica-setup.ps1` for a read-only check. Verify actual model authentication, platform connections, host skill isolation and acceptance through the project's normal process.

| Exit code | Meaning and action |
| --- | --- |
| `0` | Requested operation succeeded; initialization still requires actual readiness verification |
| `2` | Read-only preview is missing prerequisites or first-time selections; prepare them and use run mode in a terminal |
| `1` | Configuration, identity or execution error; inspect completed stages and preserve existing data before retrying |
| `130` | User cancelled; completed stages are retained |

Keep using the same entry point afterward:

| Daily operation | Command |
| --- | --- |
| Sync templates / settings | `.\multica-setup.ps1 -Mode run` |
| Add bridging to saved setup | `.\multica-setup.ps1 -Mode run -Bridge` |
| Inspect bridge | `.\multica-setup.ps1 -Mode status` |
| Start bridge | `.\multica-setup.ps1 -Mode start` |
| Stop bridge | `.\multica-setup.ps1 -Mode stop` |
| Preview task enrollment | `.\multica-setup.ps1 -Issue '<TEAM-ISSUE-ID>'` |
| Enroll an existing eligible task | `.\multica-setup.ps1 -Mode opt-in -Issue '<TEAM-ISSUE-ID>'` |

## Common blockers

| Symptom | Action |
| --- | --- |
| Unified preview exits 2 | First-time selections, credentials or tools are missing; prepare the listed items and use run mode in a terminal. Preview never logs in or writes settings |
| Cached selectors stale, names ambiguous, or config corrupt | No automatic retarget/reset; provide explicit selectors or inspect preserved config/state before retrying |
| PowerShell blocks scripts | If local policy permits, use `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in the current terminal; organizational restrictions need administrator handling |
| `python` / `multica` unavailable | Try unified discovery first; install missing tools. Standalone scripts accept `-CliPath` / `-PythonPath`, including the launcher's PythonPath override |
| API authentication or URL error | Check `MULTICA_API_TOKEN` / `MULTICA_API_URL` and local API settings; use unified `-ApiUrl` for self-hosting |
| Runtime unavailable or no Codex Agents | Prepare an authenticated runtime visible in the target workspace through Desktop / daemon, then use unified `-Runtime` with its exact name or ID; `-Agent codex` does not switch runtimes |
| Change execution workspace | Use unified `-Mode run -Workspace '<workspace-slug>'`; existing bridge routes are not retargeted automatically, so reconcile old mappings first |
| `Existing custom args need manual merging` | Preserve current arguments and backups; merge permissions / isolation manually. Bootstrap may already have completed; do not clear arguments to bypass the check |
| Missing routes or an unowned same-name interface | Use unified run mode with Bridge in a terminal to bootstrap both Squads; resolve interface-name conflicts through the bridge guide without overwriting unrelated Agents |
| Existing config has different routing | Stop the old bridge with unified stop mode and reconcile mappings; use the bridge guide for a separate `-Config`, preserving original state |
| Bridge runs but tasks are not picked up / returned | Check member, label, status, daemon workspace, isolation, and gates; inspect redacted local logs as described in the bridge guide |

For detailed options and standalone helpers, see [sync and project setup](./scripts/multica-sync/README.md) and the [bridge guide](./docs/en_US/workspace-bridge.md).
