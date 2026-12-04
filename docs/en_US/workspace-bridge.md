# Team workspace → private interface agent → development / fix child → public return

English | [中文](../zh_CN/workspace-bridge.md)

Use `scripts/multica-bridge/multica-interface-setup.ps1` for recommended v2 routing. A fixed private interface agent owns the parent mirror, classifies the task and assigns one execution child to the development or fix Squad. Python transports, validates and recovers; it does not classify tasks. Only sources assigned to the **configured team member, carrying the configured label, in todo / in_progress** qualify. Persist the parent mapping before assignment; never reassign the interface parent to a Squad.

Preserve Squad G0/G4, independent verification and review. G4 still requires human acceptance or explicit authorization, with `in_review` while waiting. Child execution ending, interface runs ending and producer reports do not establish acceptance. The bridge itself does not establish independent verification, review or human acceptance.

## Recommended v2 setup and operation

For fewer manual steps, run `.\multica-setup.ps1 -Mode run -Bridge -Language en_US` at this template library's root. It shares one Token and validated selections while explicitly composing development/fix bootstrap and interface setup; standalone interface setup below still does not bootstrap Squads. Use unified `-Mode status|start|stop` and `-Mode opt-in -Issue '<TEAM-ISSUE-ID>'`. Opt-in checks current membership and active-task ownership, preserves status and labels last; calls are not transactional. StartDaemon starts a process without proving workspace monitoring, model authentication or actual-host isolation. See the [unified setup guide](../../quick-start.en.md#recommended-unified-setup).

Require Python 3.9+ (stdlib only), PowerShell 5.1+ or 7, authenticated native Multica CLI **0.14.0**, two distinct workspaces and two existing distinct Squads in the private workspace. Development may use regular or reviewed development; fixes use Bug Fix. Setup does not bootstrap missing Squads. The local daemon / Desktop runtime must watch the private workspace, with a working runtime, repository permissions and environment; the bridge does not start it.

Before execution, verify that every role's actual new-session skill catalog contains only `multica-*` names and includes all required skills. Platform bindings and setup argument validation do not establish host isolation. Implementation self-checks require `multica-verification`, now included in the example bindings; read back existing Agents and keep missing-skill cases BLOCKED until a configuration owner adds the approved skill. Dynamically loaded skills count too: recheck after host catalog changes rather than relying only on local directories or an old list.

```powershell
# Bootstrap development and fix Squads in the private workspace first
.\scripts\multica-bridge\multica-interface-setup.ps1 -Interactive
# Default dry-run: read-only discovery, no agent or config writes
.\scripts\multica-bridge\multica-interface-setup.ps1 -TeamWorkspace '<TEAM_WORKSPACE_UUID>' `
  -PrivateWorkspace '<PRIVATE_WORKSPACE_UUID>'
# Create or reuse an owned interface agent and save validated v2 config
.\scripts\multica-bridge\multica-interface-setup.ps1 -TeamWorkspace '<TEAM_WORKSPACE_UUID>' `
  -PrivateWorkspace '<PRIVATE_WORKSPACE_UUID>' -Mode run
.\scripts\multica-bridge\multica-bridge.ps1                          # default dry-run
.\scripts\multica-bridge\multica-bridge.ps1 -Mode once               # one real cycle
.\scripts\multica-bridge\multica-bridge.ps1 -Mode run                # foreground polling
.\scripts\multica-bridge\multica-bridge.ps1 -Mode start              # hidden background, no autostart
.\scripts\multica-bridge\multica-bridge.ps1 -Mode status -Output json
.\scripts\multica-bridge\multica-bridge.ps1 -Mode stop
```

PowerShell fixed options are case-insensitive: both entry points forward `-Mode` in lowercase, and interface setup maps `-Language` to `zh_CN` or `en_US`. For example, `-Mode DRY-RUN -Language ZH_cn` matches the defaults; `-Mode STATUS -Output JSON -Pretty` retains pretty status output. PowerShell still rejects invalid options, and direct Python CLI usage still requires its prescribed casing.

Equivalent Python setup (default `--setup-mode dry-run`):

```powershell
python scripts/multica-bridge/bridge.py interface-setup --interactive
python scripts/multica-bridge/bridge.py interface-setup --team-workspace '<TEAM_WORKSPACE_UUID>' `
  --private-workspace '<PRIVATE_WORKSPACE_UUID>' --setup-mode run
```

Omitting workspaces in a terminal offers numbered menus; `-Interactive` explicitly enables them. Supply both full workspace UUIDs for unattended setup. Without `-Member`, match the current profile `id` exactly to team `user_id`, never the first member. Use `-DevelopmentSquad` / `-FixSquad` for exact Squad names or UUIDs. Naming shares bootstrap's `starter_names.py`; prefixes and list order do not select targets. Ambiguous development names, archived/cross-workspace targets or invalid Leaders fail; select explicitly.

`-InterfaceName` chooses the owned interface name; `-InterfaceAgent` selects an existing interface agent. `-Runtime` is optional and otherwise inferred from the development Squad Leader. Normal setup needs no manual Agent UUID lookup. Run reuses only agents whose Instructions contain `MULTICA_BRIDGE_INTERFACE_V1`; unrelated same-name agents, duplicates and arbitrary custom runtime args are not overwritten. The only allowed nonempty form is two `-c` pairs: canonical `skills.config=[{name="<non-multica-skill>",enabled=false},...]`, followed by `skills.bundled.enabled=false`. Rules may only disable non-`multica-*` skills; preserve existing arguments byte for byte. This validation neither proves isolation nor configures it. Use the [optional bilingual role template](../../templates/en_US/agents/bridge-interface.md); it adds no members to Starter rosters, receives no user PAT and needs no cross-workspace CLI access. Concrete route IDs are injected into private parent briefs, never committed in shared prompts.

Other options: `-Label` (default `private-agent`), `-PollSeconds` (15), `-CliPath`, `-PythonPath`, `-Config`. See the [credential-free v2 example](../../scripts/multica-bridge/config.example.json). Config `version: 2` fixes `agent_id` as the interface agent and stores `squad_id` / `leader_id` in each of `routes.development` and `routes.bug_fix`; the Squads differ and there is no top-level `squad_id`. Save atomically only after lookup/create read-back validation. Existing different routing cannot be replaced: choose a separate `-Config` and reconcile old mappings manually. V1 never migrates automatically and keeps its identity fingerprint.

Default config is `scripts/multica-bridge/config.local.json`; state, locks, stop signals and redacted `bridge.log` live in sibling `config.local.runtime/`. Keep local config, real identities, state and logs git-ignored; check `git check-ignore` for custom paths. `MULTICA_API_TOKEN` / `MULTICA_API_URL` map to CLI equivalents, otherwise reuse login without storing credentials. Only workspace discovery is unscoped; all later calls pin a workspace UUID and never change the CLI default.

The public `status -Output json` keys and five phases stay unchanged (`running`, `total`, `pending`, `synced`, `phases`). V2 status also constructs no CLI client, accesses no network and exposes no identities or task bodies. Corrupt state fails without resetting data or reporting zero. See legacy operation details below for the JSON shape and stop behavior.

## V2 triage and parent/child protocol

The interface reads full scope, acceptance criteria and context. Explicit task type/labels precede semantic inference: new capability or requirement changes use `development`; restoring existing correct behavior uses `bug_fix`. Conflicts or ambiguity require a question and a member response. The interface waits rather than implements or approves its own work; the selected Squad retains its normal process.

Discover existing execution children before creating one. Its description starts with `<!-- multica-interface:v1:<parent UUID>:execution -->`; recover it before recording metadata to prevent crash duplicates. The child must share the private workspace, have `parent_issue_id` equal to the interface parent and be owned by the selected allowed Squad. Carry full scope, AC and context into it; parent ownership stays with the interface agent. After recovery/creation, the interface records parent metadata:

| Key | Value |
| --- | --- |
| `bridge_route` | `development` or `bug_fix` |
| `bridge_child_id` | full child UUID |
| `bridge_route_reason` | brief private routing reason |

The bridge validates the real child, workspace, parent link, Squad and fixed Leader, rather than trusting metadata claims. A persisted route/child cannot silently change. Validate the interface agent and both fixed Squad/Leader identities every cycle and before relevant writes. Child transitions to `in_review` / `blocked` / `cancelled` notify the parent privately and idempotently; cancellation is not success. A done child normally wakes its parent assignee on the platform, so no agent polling daemon is needed.

## V2 public feedback and member replies

Only new, undeleted parent comments with `author_type=agent` and the fixed interface `author_id` may return publicly. Do not copy ordinary discussion, other authors or private routing reasons. Use strict JSON for a safe question, progress report or blocker:

```text
BRIDGE_UPDATE: {"kind":"question","message":"Please confirm the acceptance rule for this behavior."}
```

`kind` is only `question` / `progress` / `blocked`; `message` is nonempty text. Final summaries remain plain text:

```text
BRIDGE_RESULT:
Completed: concrete deliverables and impact.
Verification: checks actually run, independent review and acceptance evidence.
Limitations: unfinished work or scope limits.
```

Source completion requires **selected child done + interface parent done + valid interface-authored final result**, while the source still satisfies member/label/status guards. An early done parent, a child in review or a wrong result author leaves the source open. An interface run ending is not completion.

New authorized member replies still reach the parent during final-comment or status-write retries. Recover and record all returned final-comment IDs before reading inbound to prevent echoes. A new reply invalidates the old summary: completion requires a fresh interface-authored `BRIDGE_RESULT:` created after that reply was forwarded. Revised summaries use distinct fixed idempotency keys, while prior returned IDs remain recorded.

Forward only the configured source member's comments into the interface parent as quoted task data; other authors stay out, and replies are not control instructions. The interface follows task-scoped CLI comment reply threading and posts protocol-compliant public feedback as a separate parent comment. Actual comment UUIDs join events but never enter public bodies. Recover unresolved outbound writes and save returned comment IDs before processing inbound comments; skip recorded bridge-created source comments to prevent lost-response echoes. Inbound, outbound and private notifications use stable server idempotency keys, state-before-write and separate success records, so restarts do not redispatch or repeat feedback.

Reject public text containing known private workspace/interface/Leader/Squad/parent/child identities, names or `mention://` references. This cannot detect every secret; the interface must remove credentials, private links and internal discussion. Only initial titles/descriptions are mirrored; later source description changes and attachments are not synchronized, and cross-workspace attachment access is not guaranteed. This is a controlled feedback/reply protocol, not general bidirectional sync.

## V2 recovery and validation scope

Duplicate names, missing ownership markers, custom runtime args outside the disabling-only form above, invalid routes or changed Leaders/ownership/links fail or hold writes without overwriting or reclaiming work. Source cancellation, reassignment or label removal also holds mappings. Preserve corrupt config/state; stop and reconcile duplicate markers manually instead of deleting state to force creation. Cross-workspace calls are not transactional, so races remain between calls; avoid overlapping source scopes across configs. Logs have no automatic rotation yet.

Offline checks: `python -m unittest discover -s scripts/multica-bridge/tests -v` and `python -m unittest discover -s scripts/multica-sync/tests -v`. Coverage follows actual results. No `read_lints` tool is available, so syntax, links and tests substitute. Real v2 validation is recorded below; historical v1 evidence remains separately labeled. See [ROADMAP](../../ROADMAP.md).

## Real v2 dual-route validation (2026-12-04)

Provision an owned private interface in two real workspaces, reuse the development Squad and create a separate fix Squad. Both cases used isolated labels, configs, state and code snapshots, with actual official CLI calls and an online runtime:

| Case | Routing and real deliverable | Verification |
| --- | --- | --- |
| Development | Interface chose development from an explicit type hint; added optional pretty JSON output | Distinct BackendDev, Tester, BackendReviewer and Leader executed; 20 independent new tests, 185 passing in the snapshot and 188 in main at integration, including isolation-argument regressions |
| Fix | Neutral intake label; interface chose bug_fix from a regression in existing behavior; corrected Mode / Language casing across two PowerShell wrappers | BackendDev, independent Tester, fix-Squad Reviewer and Leader executed; 9 independent new tests, with Tester, Leader and main each passing the full 197-test suite |

Both routes held at `in_review` while the interface publicly requested acceptance. After independent checks and patch integration, the initiator replied with case-specific G4 only on the shared source. The bridge delivered that reply to the interface, which forwarded it to the original child owner. The owner verified and completed the child; the interface checked evidence, published a fresh summary and completed the parent; the background bridge returned the result and closed the source. Final API/state checks found exactly one interface parent, one correctly assigned Squad child and one final return per case, with every member reply delivered and no echoes. Stop each dedicated worker and repeat one cycle: no duplicate creation, execution or final return.

The runs exposed incomplete isolation of dynamically loaded skills and missing required verification bindings on implementation roles. Tasks stayed BLOCKED until questions and configuration corrections traveled through the shared source. Add the existing approved skill, verify actual fix-session catalogs and cover canonical disabling-argument preservation/rejection in setup tests. This does not guarantee isolation after future host catalog changes. Real identities, comments, run traces and acceptance receipts stay in Git-ignored `interface-live.runtime/`, outside shared templates.

Scope is a local CLI feature and fix, not cross-service business, UI/API contract or production-deployment acceptance; those stages were N/A. Setup run casing tests used an offline argv stub, while interface provisioning, task round trips and default configuration saving used the real service. Python 3.9 received syntax checks only; no commit, push, merge or deployment occurred. Save daily v2 defaults using the existing interface/routes, current member and `private-agent` label. Integration workers are stopped; continuous daily operation requires explicit `-Mode start`.

## V1 compatibility overview

Legacy `scripts/multica-bridge/multica-bridge-setup.ps1` keeps its parameters and read-only remote setup behavior. A version 1 config with `squad_id` assigns the fixed Squad and accepts its fixed Leader's final result; without it, the fixed agent owns the mirror. Explicit `-Agent` is incompatible with `-Squad` / `-Starter`. V1 remains final-only, without v2 progress/reply transport, and keeps legacy state fingerprints without automatic migration. All operation details and live evidence below describe v1.

## Legacy v1: Prerequisites and read-only discovery

- Python 3.9+, standard library only; PowerShell 5.1+ or 7; authenticated native Multica CLI **0.14.0**. Other versions are rejected; verify official flags and response structures before upgrading.
- Two distinct full workspace UUIDs. The logged-in user must belong to the team, and the private workspace must already have a uniquely resolvable Squad bootstrapped from this repository with a valid Leader. Normal setup needs no manual Agent / Squad UUID lookup. Workspace slugs / shortened IDs are not accepted; no default workspace is guessed.
- The local Multica daemon / Desktop runtime must be online and watching the personal workspace, with a working agent runtime, repository permissions and environment. A valid assignment can trigger execution without extra webhooks / autopilot. The bridge does not start the daemon.

Sign in using the existing workflow (skip if already authenticated). Existing login and squad bootstrap behavior stays unchanged:

```powershell
.\scripts\multica-login.ps1 -wks-slug 'your-team-workspace-slug'
multica workspace list --output json
multica --workspace-id '<TEAM_WORKSPACE_UUID>' workspace get '<TEAM_WORKSPACE_UUID>' --output json
multica --workspace-id '<TEAM_WORKSPACE_UUID>' user profile get --output json
multica --workspace-id '<TEAM_WORKSPACE_UUID>' workspace member list '<TEAM_WORKSPACE_UUID>' --output json
multica --workspace-id '<PRIVATE_WORKSPACE_UUID>' workspace get '<PRIVATE_WORKSPACE_UUID>' --output json
multica --workspace-id '<PRIVATE_WORKSPACE_UUID>' squad list --output json
multica --workspace-id '<PRIVATE_WORKSPACE_UUID>' agent list --output json
```

These are optional read-only diagnostic commands; normal setup only requires discovering the two workspace UUIDs. Every bridge CLI call explicitly supplies a workspace UUID; setup and execution never switch or change the CLI default workspace. Human assignees use `user_id`, not the membership row's `id`. Explicit member/Squad selectors accept exact names or UUIDs; ambiguous names fail.

Without `-Member`, setup matches the valid `id` from `user profile get` exactly against team members' `user_id`, without falling back to names or the first member. Default Squad names come from `scripts/multica-sync/squad-bootstrap.json`, falling back to the shipped `squad-bootstrap.example.json` only when the local file is absent; naming uses the same function as bootstrap. Prefer regular development's `DevSquad [software-development]`. If absent, select only when exactly one active Squad matches this repository's names, including the plain configured name without a Starter. Other ambiguity requires `-Starter software-development-reviewed` / `-Starter bug-fix` or `-Squad 'exact name'`. Custom `squad.name` follows the same bootstrap name and Starter suffix rules. Explicit `-Squad` takes precedence over automatic name/Starter selection. Setup lists and then gets the Squad to validate it; the result author comes from its `leader_id`, never from guessing a squad by Leader name.

Invalid local config never falls back to the example, and targets are never guessed from prefixes or list order. Missing, duplicate, archived or cross-workspace Squads and invalid Leaders fail without creating or replacing config. Bootstrap in the private workspace first, or select explicitly.

## Legacy v1: Configure, preview and run

Run `./scripts/multica-bridge/multica-bridge-setup.ps1` in a PowerShell terminal. It calls `workspace list --output json` and offers numbered choices for the team workspace, personal workspace (excluding the selected team), and active Squad in that workspace. No UUID copying or Member input is required. Targets come from `squad list`; `agent list` is queried internally to validate the Squad Leader, rather than assigning whole tasks directly to an agent. Enter `q` or Ctrl+C to cancel without saving config; invalid numbers prompt again. Menus show names, slugs and IDs, never credentials or full records.

```powershell
.\scripts\multica-bridge\multica-bridge-setup.ps1 -Interactive
```

Omitting workspace parameters in a terminal opens menus automatically. `-Interactive` forces menus and also allows numbered input from stdin. Supplying both workspace parameters without interactive mode preserves unattended automatic Squad selection; missing workspaces without a terminal fail immediately. Explicit `-Squad` / `-Starter` skips the target menu. Setup only reads remote data, never switches the default workspace or starts tasks.

Run these from the repository root, or invoke the scripts by absolute path from any directory. Default config paths are anchored to the script repository; an explicit relative `-Config` resolves against the caller's directory.

```powershell
.\scripts\multica-bridge\multica-bridge-setup.ps1 -TeamWorkspace '<TEAM_WORKSPACE_UUID>' `
  -PrivateWorkspace '<PRIVATE_WORKSPACE_UUID>'
.\scripts\multica-bridge\multica-bridge.ps1                    # default dry-run: no remote or state writes
.\scripts\multica-bridge\multica-bridge.ps1 -Mode once         # one real cycle: creates and assigns work
.\scripts\multica-bridge\multica-bridge.ps1 -Mode run          # foreground polling; Ctrl+C stops
.\scripts\multica-bridge\multica-bridge.ps1 -Mode start        # hidden background process; no boot task
.\scripts\multica-bridge\multica-bridge.ps1 -Mode status
.\scripts\multica-bridge\multica-bridge.ps1 -Mode status -Output json  # local machine-readable counts
.\scripts\multica-bridge\multica-bridge.ps1 -Mode status -Output json -Pretty  # two-space indentation for troubleshooting
.\scripts\multica-bridge\multica-bridge.ps1 -Mode stop         # file signal; waits for current task processing
```

Setup's `-Member`, `-Squad` (exact name or UUID) and `-Starter` are optional; only omitted values are resolved automatically, and exact member emails remain supported. Legacy `-Agent` explicitly selects direct-agent compatibility mode and cannot be combined with `-Squad` / `-Starter`; v1 whole-task compatibility uses a fixed Squad; prefer v2 interface mode for new config. Setup also accepts `-Label` (default `private-agent`), `-PollSeconds` (default 15), `-CliPath`, `-PythonPath` and `-Config`; the execution entry accepts the last three plus `-Mode` and `-Output text|json`. Missing workspace parameters produce query instructions and a nonzero exit. CLI discovery checks explicit path / `MULTICA_CLI_PATH`, PATH, then the Desktop bundle. `MULTICA_API_TOKEN` / `MULTICA_API_URL` map to CLI `MULTICA_TOKEN` / `MULTICA_SERVER_URL`; otherwise the existing CLI login config is reused. The bridge neither reads the squad bootstrap's local token config nor stores credentials.

The default config is `scripts/multica-bridge/config.local.json` (see the credential-free [v1 example](../../scripts/multica-bridge/config.legacy.example.json)). State, locks, stop signals and `bridge.log` live in the sibling `config.local.runtime/`, all git-ignored. For custom paths use `*.local.json` / `*.runtime/` outside the repo, or verify `git check-ignore` first. Never commit real identities, config, state or logs. Existing routing cannot be replaced with different members, Squads, result authors, modes, workspaces or labels: stop the old config, reconcile old mappings manually, then use a separate config path.

Config remains version 1: default setup saves concrete `member_id` / `squad_id` / `agent_id`. Here `agent_id` is the Squad's fixed `leader_id` for result authorship, not the task assignment target. Old configs without `squad_id` retain direct-agent mode and unchanged state fingerprints; Squad-mode fingerprints add `squad_id`. Polling never reselects targets. Each cycle and remote write validates the fixed Squad and Leader; a changed Leader, archived Squad or workspace mismatch holds writes for manual reconfiguration.

Equivalent Python commands (the script itself may be invoked by absolute path):

```powershell
python scripts/multica-bridge/bridge.py --help
python scripts/multica-bridge/bridge.py dry-run
python scripts/multica-bridge/bridge.py once
python scripts/multica-bridge/bridge.py run
python scripts/multica-bridge/bridge.py start
python scripts/multica-bridge/bridge.py status
python scripts/multica-bridge/bridge.py status --output json
python scripts/multica-bridge/bridge.py status --output json --pretty
python scripts/multica-bridge/bridge.py stop
```

### Local status JSON

By default (or with explicit `-Output text` / `--output text`), `status` still prints only `running` or `stopped`. PowerShell's `-Output json` and Python's `--output json` support only `status`; other modes with JSON fail with a nonzero exit code and an error only on stderr, without executing that mode.

Default JSON retains its original single-line format. For troubleshooting, add Python's `--pretty` or PowerShell's `-Pretty` to print multiline JSON with two-space indentation; keys, types and counts remain identical. Pretty output requires `status` with JSON output; default/explicit text or any other mode with pretty fails with a nonzero exit and an error only on stderr, before reading config or running/syncing. This option works with both v1 and v2 configs and preserves the local read-only and redaction guarantees below.

With valid config, no state and no running process, stdout contains only one JSON object:

```json
{"running":false,"total":0,"pending":0,"synced":0,"phases":{"created":0,"assigned":0,"result_pending":0,"commented":0,"synced":0}}
```

`running` is a boolean detected through the existing OS single-instance lock, never inferred from a PID. All counts are nonnegative integers: `total` counts validated state mappings, `synced` counts mappings in the `synced` phase, and `pending = total - synced`. `phases` always includes all five phases above, including zero counts. Queries construct no CLI client, access no network and do not modify state; probing a lock in an existing runtime directory may create `process.lock`. During execution this is a snapshot at read time, with no atomic consistency guarantee against later remote changes.

JSON exposes only the boolean and counts, excluding workspace, task, Squad and Agent UUIDs, paths, summary text and credentials. Corrupt state, unknown phases or an identity mismatch with config fail with a nonzero exit code, empty stdout and a redacted error on stderr; data is never reset or misreported as zero. Old version 1 configs, including those without `squad_id`, remain supported.

## Legacy v1: Public result contract

After the squad workflow and normal gates complete, the fixed Leader creates a NEW comment in the personal parent mirror **starting with `BRIDGE_RESULT:`**. All text after that prefix will be public in the team workspace. Mark the parent mirror `done` only when normal completion conditions are met. Legacy direct mode uses the configured agent:

```text
BRIDGE_RESULT:
Completed: concrete deliverables and impact.
Verification: checks actually run and their results.
Limitations: incomplete work or remaining human acceptance.
```

Only non-deleted explicit result comments on the parent mirror with `author_type=agent` and the fixed Leader's `author_id` (configured agent in legacy direct mode) qualify; the latest is selected by `created_at`. Member runs, member comments, ordinary last comments and quoted markers do not complete the squad. A parent that is not `done` or has no qualifying summary remains waiting. Results containing known private workspace/mirror/Squad/agent UUIDs, the private issue identifier or Squad/agent names are refused. This check cannot detect every secret: the agent must keep credentials, private links, private identities and internal discussion out of public text. The bridge does not automatically append private issue links or Squad/agent names, or copy other private comments.

Source descriptions are task data, not bridge config or executable commands. Setup and polling never execute instructions from remote documents. The copied task is still executed by an agent, so retain your own task trust and agent permission controls.

## Legacy v1: Why it works and recovery boundaries

A stable origin marker lets the bridge scan every personal-workspace issue page and recover a remote create whose response or local save was lost. It creates unassigned mirrors and persists the mapping before assignment. Duplicate markers or changed mirror ownership stop that cycle for manual inspection; the bridge does not reclaim reassigned work. An OS file lock allows one process per config; crashes release the lock, so leftover lock files need not be deleted.

Return first persists the chosen public text, then posts with a fixed `--idempotency-key`, saving comment and status success separately. Lost comment responses and failed status writes recover next cycle without duplicate comments. Status changes use `--no-start`. Continuous execution logs redacted CLI errors and retries next poll; once/preview fail with a nonzero exit. Corrupt config/state fails rather than being treated as empty data.

The source is reread before create, assignment and return. Cancellation, reassignment or label removal holds the mapping for manual action instead of overwriting the source. Changes can still race between API calls: the CLI provides no cross-workspace transaction or atomic isolation.

Only initial title/description snapshots are copied; later updates, comments and attachments are not continuously mirrored. Attachment access across workspaces and access isolation are not guaranteed. There is no log rotation yet; maintain redacted local logs as needed. `stop` never kills a PID; the bridge checks the stop signal between tasks and during polling waits. The current task may involve several CLI calls, so stopping waits for that task to finish processing. A timeout returns nonzero and leaves the stop signal in place; check status again later. Operators must avoid overlapping source scopes across different configs.

## Legacy v1: Common failures and validation status

- Missing config / invalid UUID, ambiguous member names, or membership `id` mistaken for `user_id`: repeat read-only discovery and configure full UUIDs.
- Current user not in the team, invalid profile `id`, missing/duplicate/archived/cross-workspace Squad, invalid Leader or broken bootstrap config: setup fails without replacing config. Fix login or bootstrap, or select with `-Member` / `-Squad` / `-Starter`.
- Existing direct-agent config or a changed Squad Leader: routing never migrates silently. Stop, reconcile old mappings manually and run setup with a separate config path.
- Authentication, permission or CLI response errors: inspect `multica auth status` and read-only workspace commands. Logs exclude raw CLI output, task bodies and credentials.
- Mirror not executing: confirm the daemon watches the personal workspace and the runtime/repository permissions work; the bridge does not repair access.
- Mirror done but source still open: check result author/format, known private identifiers and source ownership/label/status. Do not substitute the last internal comment.
- Corrupt state or duplicate origin markers: `stop`, back up local data and reconcile remote mirrors manually. Do not delete state to force creation.

Offline command: `python -m unittest discover -s scripts/multica-bridge/tests -v`. It covers simulated round trips, pagination, recovery, privacy and native Windows PowerShell/background entry points; non-Windows environments skip native entry tests. A real isolated dual-workspace smoke test passed on 2026-12-04: a source assigned to the current member was mirrored once and assigned to a Squad; its online Leader performed a read-only task and posted the public summary. The source remained open during `in_review`; after independent integration-observer acceptance marked the test mirror `done`, the background worker returned one comment and completed the source. Repeating a cycle left one mirror, one run and one team comment; the dedicated worker was stopped. The Leader used and removed a temporary UTF-8 comment file in its isolated task directory, with no business-code edits, commits or deployment operations. Multi-member collaboration and full software delivery remain outside this smoke test; see [ROADMAP](../../ROADMAP.md). Real identities and raw evidence stay in git-ignored local records. Refer to the [official guide](https://github.com/multica-ai/multica/blob/main/CLI_AND_DAEMON.md) and local `--help` for CLI / daemon behavior.

## Legacy v1: Real small-feature development round trip (2026-12-04)

After the reply-only smoke test, the bridge's status JSON feature was developed through the real pipeline: a team requirement was mirrored and assigned to the private-workspace Squad; its Leader dispatched implementation, independent testing and independent review through exact mentions. Each role has a distinct completed server-side run. The implementer changed the Python/PowerShell entry points and bilingual guides, the Tester independently added 32 cases, the Reviewer inspected and reran checks without editing, and the Leader verified results. All 125 tests (93 existing plus 32 new) passed through testing, review, coordination checks and main-workspace integration, with no failures, errors or skips.

Development used a credential-free isolated snapshot of current code, preserving existing tests and uncommitted main-workspace work. The verified six-file feature patch was applied back to the main workspace. While the mirror was in_review, the source stayed todo with no returned comment. After the independent integration observer verified code, tests and role evidence and authorized this development test's final acceptance, the Leader posted the final BRIDGE_RESULT before marking done; the background worker returned it automatically. Only feature, test and review conclusions return; private execution context stays in the private workspace.

This local CLI feature has no frontend, external API or deployment; those stages were explicitly N/A, so cross-service business releases and human business acceptance are not established by this test. Runtime verification used Windows, Python 3.15.2 and Windows PowerShell; Python 3.9 received syntax checks only. Real identities, raw execution evidence and dedicated config remain git-ignored locally. No commit, push or deployment was performed.
