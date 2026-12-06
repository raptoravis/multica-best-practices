# Team workspace → private interface agent → development / fix child → public return

English | [中文](../zh_CN/workspace-bridge.md)

> Historical v2 guidance and validation records. Current entry points use [v3 single-task bridging](single-task-bridge.md), without this page's interface-parent/child setup or compatibility migration. Retain this page as historical evidence, not current operating instructions.

Use `scripts/multica-bridge/bridge.py interface-setup` for recommended v2 routing. A fixed private interface agent owns the parent mirror, classifies the task and assigns one execution child to the development or fix Squad. Python transports, validates and recovers; it does not classify tasks. By default only sources assigned to the **configured team member, carrying the configured label, in todo / in_progress** qualify. Optional Agent mode requires the **fixed intake Agent and todo / in_progress**, without an enrollment label. Persist the parent mapping before assignment; never reassign the interface parent to a Squad.

Default internal work retains Squad G0/G4, independent verification and review; the explicit external branch skips internal stages and uses authorized human completion confirmation as G4. Internal acceptance waits in `in_review`; external work waits `blocked` and authorized human completion is G4 without another status round. Child execution ending, interface runs ending and producer reports do not establish acceptance. The bridge itself does not establish independent verification, review or human acceptance.


For short tasks, the Agent fills the template from the title, labels, accessible context and replies, deriving minimal scope, observable acceptance and explicit inference evidence without a user form. An explicit bridge test can use the fixed development route for no-code workflow checks; clear goals with missing details permit bounded read-only investigation first. Ask one question only for consequential ambiguity in scope, route, permissions or acceptance; inference never approves human gates or proves verification.

For default member mode, enroll directly in Multica: assign an active (`todo` / `in_progress`) shared Issue to the configured member, then add `hand-off`; no per-task CLI command is required. For external work from the outset, add `external` before `hand-off` so internal dispatch does not start first. `external` alone never enrolls a task. Adding it after enrollment is a handover that first stops existing internal assignments. Custom configurations use their actual enrollment label.

## Optional shared Agent intake (default on)

Unified `--mode run --bridge` defaults to Agent intake for new bridges; --agent-intake explicitly enables it and --no-agent-intake disables it. Omission preserves cache or the existing mode of a legacy bridge without the new field. Standalone interface-setup keeps its member-mode compatibility default; use the same flags to enable intake explicitly and --intake-runtime to select its runtime. Prefer current profile.username, falling back to name, to create/reuse `<username>接单Agent`, for example `raptoravis接单Agent`; never derive it from email. Match shared runtime by private runtime daemon/provider, or require an exact --intake-runtime name/UUID on ambiguity, without guessing machines or creating runtimes.

| Mode | Shared-workspace action |
| --- | --- |
| Member enrollment (explicit / legacy choice) | Assign a todo / in_progress Issue to the configured member, then add hand-off |
| Agent intake | Assign an active Issue to `<username>接单Agent`, without hand-off |
| Agent intake with external work | Add external before assigning the intake Agent |

Only enabled v2 configurations add `intake_agent_id` / `intake_runtime_id`; existing member-mode fingerprints stay unchanged. See the [Agent-mode example](../../scripts/multica-bridge/config.agent-intake.example.json). Every cycle/relevant write validates workspace, owner, workspace invocation grant, runtime, managed instructions and binding. Intake only acknowledges: no implementation, state changes, private credentials or substitution for the private interface/Squad. Lightweight receipt runs may occur; zero model calls are not guaranteed. Background bridging retains unique parent/child tasks, Project/routes, configured-member-only replies and public return. Assignment by any member or intake-Agent replies never approve human G0/G4.

Repeats reuse identities and identical configuration bytes; identical running interfaces may be verified read-only, while updates require stopped bridging. Recover lost creation responses by managed name/binding read-back instead of creating duplicates. Unrelated same-name resources, identity conflicts, pending mappings and different routes block automatic transitions. Explicit mode changes require stopped bridging and no pending maps, preserving completed maps, event receipts and transition backups. A durable transition receipt coordinates config/state recovery: use bridge-config --apply below to validate and recover interruptions; retain conflicts and stop instead of resetting state.

Optional CLI opt-in in Agent mode only assigns with --no-start/read-back, preserving labels/status and adding no hand-off. Direct Multica UI assignment works. Disabling retains the entry/history for reuse. Explicit cleanup includes only the owned shared intake associated with this execution workspace, preserving unrelated team resources. The native CLI/API control-plane path was validated below; browser UI and remaining scenarios remain tracked in ROADMAP.

### Live no-code integration on 2026-12-06

Native CLI/API validation switched an existing v2 bridge to Agent intake, derived/read back its user-named shared entry, and preserved history/routes without migrating its legacy null Project. Repeating identical interface setup while running reused the Agent and left configuration bytes unchanged. Direct assignment of an unlabeled active source produced a real receipt run and exactly one private parent/execution child.

Execution correctly stayed blocked without task-scoped host preflight. The host supplied read-only inventory, bindings/boundaries and inspected-instruction evidence; the original Leader assessed applicability and resumed. Tester executed actual checks and Leader independently reran them. One probe request/reply traversed the existing relationship without being treated as human approval. After explicit post-evidence human G4, the child, parent and shared source completed with one public final summary; bridging remained running.

This is control-plane evidence, not acceptance of browser UI, business code/deployment, external mode, real fault recovery or full host isolation; retain those [ROADMAP](../../ROADMAP.md) items. Generic UNOBSERVED/UNVERIFIED/execution_ready=false fields stayed intact; online status/inventory did not substitute for actual execution. Real identities, thread/run references and read-back evidence remain only in ignored local recovery data.

## Quiet intake, automatic preflight and existing-bridge migration

The shared intake Agent is a tool-free silent identity and never runs CLI commands or generates receipts. After source/mapping verification, the bridge deterministically posts one receipt from persisted intent and a fixed idempotency key, without repeating it on comments. Public bridge progress/questions/final summaries use platform `/note` comments, which do not wake Agents. Humans reply normally, including acceptance, with no extra labels. Ordinary human comments may still cause one silent intake run; prompts alone do not guarantee zero model calls. Explicit human /note comments stay human-only and are not relayed into private execution.

Before initial private-interface assignment, v2 collects read-only host preflight into the parent's trusted section, bound to source/config/runtime/capture time with an evidence_id digest persisted in the mapping. Preserve the full record in the unique execution child. Distinguish inventory, required bindings, boundaries and actual invocation; unknowns and execution_ready=false never become PASS automatically. The record is not G0/G4. Actual participants still check higher-priority inputs; missing necessary capability/conflicts remain blocked without installing frameworks or disabling host skills. Check only selected pools, excluding unselected dedicated Reviewers. Recover the original evidence rather than presenting a fresh snapshot as the basis of a previous dispatch.

For intake-only changes to an existing bridge, avoid product setup and incidental Project creation:

```sh
# Read-only preview, preserving routes and Project (including legacy null)
python multica-setup.py --mode bridge-config --agent-intake --output-lang en
# Explicit apply; pause only when needed, then restore the original bridge state
python multica-setup.py --mode bridge-config --agent-intake --apply --output-lang en
# Restore member + hand-off; retain the intake Agent and history
python multica-setup.py --mode bridge-config --no-agent-intake --apply --output-lang en
```

This mode accepts existing v2 intake/connection options, never --repo/--project/workspace/route retargeting, repository-resource changes or daemon startup; no automatic v1 conversion. Changes require no pending maps; identical config is reused read-only without restart. Save recovery evidence first, read back, then synchronize cache. Recover interrupted config/state pairs with the same --apply command after checking original/target endpoints. Concurrent edits, routing conflicts or corrupt receipts stop without resetting state. Project upgrades remain separate.

Final summaries identify interface-reported completion and the selected workflow's acceptance records. They neither claim automatic verification nor incorrectly say verification is still pending after acceptance. Persist rendered write intents and retry identical keys/bytes; retain old formats for uncertain pre-upgrade deliveries. Human post-evidence G4 remains mandatory, never replaced by automatic probes or preflight.

### 2026-12-06 optimized live validation

Native CLI/API validation confirmed matching automatic preflight in the initial parent/child descriptions without manual preflight uploads, one execution child, one probe round trip and one deterministic receipt. Source runs across an ordinary root-comment window were 2→3→3; the added run precisely referenced that comment, used zero tools and produced no visible intake-Agent comment. Complete observed lists and trigger associations showed no additional runs caused by machine /note messages. The host authenticated source-side full comment/run reads with timestamps, pagination completeness and delivery records; Tester recomputed them and Leader reran independently. Private tasks did not access the source workspace. Unknown preflight fields and unverified isolation stayed unchanged.

The initial prompt depended on shared-Agent CLI execution, which encountered a Windows helper launch cancellation (1223); completed task status did not mean the tools succeeded. After switching to a tool-free silent identity and deterministic bridge receipt, the explicit rerun and ordinary-comment run used no tools. Shared-role privileges were not expanded, the Windows launcher itself was not claimed fixed, and the failed attempt remained in history.

Unified bridge-config preview, apply and reapply preserved configuration bytes, routes and completed history on an existing null-Project configuration while bridging stayed running. Independent verification reached in_review; after explicit human G4 traveled through the original message chain, read-back confirmed done execution child, interface parent and shared source, a synced mapping and zero pending mappings. There was one neutral final summary and one receipt; the acceptance comment added one normal silent run, while the final /note caused no additional intake run. Repeated observation added no summary or receipt and bridging stayed running. Browser UI, external mode, business/deployment, real lost-response recovery and complete host isolation remain outside this validation.

## Optional external implementation: label external

**Add `external` → copy the requirement to an external workflow → return to the original Issue and say “External work is complete”.** PRs, commit hashes and artifact links are all optional. No technical form or second acceptance reply is required: the authorized human's explicit completion confirmation is G4.

| What you want | Action |
| --- | --- |
| Select external work | Add `external`; retain the selected enrollment condition (member + hand-off or fixed intake-Agent assignment) |
| Start externally | Copy requirement/ACs into external Codex or another workflow; reuse valid G0 |
| Work remains or changes are needed | Continue externally, optionally report progress; internal task keeps waiting |
| Confirm everything is complete | Explicitly say “External work is complete; close the task” on the original Issue |
| Add optional traceability | Voluntarily include a commit hash, PR or note; absence never blocks completion |

Implementation, tests, commits, merges and deployment all belong to the external workflow. Multica does not fetch/verify remote PR/hash or rerun internal stages, and never claims independent internal verification from human confirmation. A hash/link alone, “received/OK/continue”, external Agent claims or “awaiting acceptance” are not human task-completion decisions.

### End to end: shared Issue to completion return

1. **Enroll the original task**: an active source Issue meets its configured enrollment condition: member + `hand-off` by default, or optional fixed intake-Agent assignment. Bridge saves its interface parent; the interface recovers/creates one development/fix Squad child. `external` only changes implementation method; route/Project/ownership stay fixed.
2. **G0 and handoff**: reuse human scope approval; stop/reconcile existing internal dispatches. The user copies the requirement externally. Internal design, implementation, tests, verification, review and deployment are `SKIPPED_EXTERNAL`.
3. **Wait**: child is `blocked`, model run ends and the user/external workflow owns delivery. No PR/hash prerequisite or model/artifact polling.
4. **Human completion is G4**: the authorized member confirms external completion on the original source; bridge → same interface → same Leader forwards it. No artifact or separate acceptance round. Record the comment/optional commit and complete the original child.
5. **Return and close**: the interface verifies human confirmation and the done child, posts fresh `BRIDGE_RESULT:` and completes the parent. Bridge retains both-done/valid-summary return/closure, without internal gating of implementation details.

```mermaid
flowchart TD
  S["Shared Issue: todo / in_progress"] --> A{"Agent intake configured?"}
  A -->|Explicitly disabled or legacy choice| E{"Configured member + hand-off?"}
  A -->|New bridge default| AE{"Assigned fixed username接单Agent?"}
  AE -->|No| O
  AE -->|Yes| P
  E -->|No| O["Do not enroll in private workspace"]
  E -->|Yes| P["Interface parent → one development/fix child"]
  P --> M{"external?"}
  M -->|No| N["Original internal workflow"]
  M -->|Yes| G["Reuse G0; stop prior internal assignments"]
  G --> X["User copies requirement externally"]
  X --> W["Wait blocked internally; all implementation stays external"]
  W -->|Ongoing work or changes| W
  W --> H["Human confirms external completion on original Issue: G4"]
  H --> D["Record confirmation; PR/commit optional; original child done"]
  N --> D
  D --> F["Same interface verifies/parent done → bridge returns/closes source"]
```

### States and responsibilities

Users only need “await external completion” and “confirmed complete”. Child statuses are `blocked` and `done`; never force another `in_review` round. The shared source keeps its waiting status. Users copy requirements and own external work/completion confirmation; Leader/interface record handoff/human decisions; bridge only transports/deduplicates/wakes/returns. Repeated confirmation never recreates/redispatches tasks; label removal never resumes internal work.

### Example

After external delivery, either statement suffices:

```text
External work is complete; close the task.
External work is complete. Optional commit reference: <commit-hash>
```

Commit is neither required nor verified. Ordinary internal work retains implementation/verification/human acceptance gates. See [EXTERNAL_IMPLEMENTATION_V1](../../templates/en_US/skills/leader/multica-verification/references/external-implementation.md) for recovery. Old PR-mode records remain historical without demanding PR/hash.

This is an Agent-executed manual handoff protocol; bridge never signs/parses the completion decision itself. Live model validation remains on ROADMAP. Existing online Squads need Leader/Squad Instructions, `multica-verification` attachments and managed interface package refreshes. Repository changes do not update online settings automatically.

## Execution Project

Each repository requires both its URL and actual local directory: `--repo` supplies the directory and `--repo-url` supplies a credential-free GitHub URL, paired in order when repeated. Reuse cached URLs or Git origin by default; missing URLs must be supplied and mismatches with a valid origin block setup. Attach and read back both github_repo and local_directory resources. Bind directories only to a verified same-device runtime daemon, using worktree for Git working trees and in_place otherwise; preserve existing resources/modes. Mirrors explicitly use the fixed execution Project; the interface skill creates children using the parent project_id with read-back. Team Project UUIDs are never copied across workspaces. One bridge configuration represents one product, without name-based cross-product routing.

Dry-run creates no Projects/resources or saved bindings. Each write is read back; uncertain outcomes remain in `.cache/project-bindings.local.json`, guarded by `.cache/project-bindings.runtime/`. Recover the original operation without blind retries. Cleancache retains this recovery record; cleanup does not delete Projects/resources. Stop bridging before adding a Project binding to an old bridge; only empty v2 mappings can be upgraded. Nonempty mappings or changed bindings require reconciliation without moving old tasks. Setup success does not establish actual model execution.

## Recommended v2 setup and operation

For fewer manual steps, run `python multica-setup.py --mode run --bridge --output-lang en --language en_US` at this template library's root. It shares one Token and validated selections while explicitly composing development/fix bootstrap and interface setup; standalone interface setup below still does not bootstrap Squads. Use unified `--mode status|start|stop` and `--mode opt-in --issue '<TEAM-ISSUE-ID>'`. Opt-in checks current membership and active-task ownership, preserves status and labels last; calls are not transactional. StartDaemon starts a process without proving workspace monitoring, model authentication or actual-host isolation. See the [unified setup guide](../../QUICK-START.en.md#recommended-unified-setup).

Require Python 3.9+ (stdlib only), authenticated native Multica CLI **>=0.14.0**, two distinct workspaces and two existing distinct Squads in the private workspace. Development may use regular or reviewed development; fixes use Bug Fix. Setup does not bootstrap missing Squads. The local daemon / Desktop runtime must watch the private workspace, with a working runtime, repository permissions and environment; the bridge does not start it.

Initialization reads required skills, workflow boundaries and host evidence for selected Squads, Leaders, members and the owned interface, preserving every enabled skill, daily Codex configuration and Agent arguments. Host availability is not invocation; tasks still use only the `multica-*` workflow. Implementation roles require `multica-verification`; missing skills or higher-priority workflow conflicts remain BLOCKED. Report user inventory, bindings and actual-task evidence separately; online or completed inventory does not verify isolation. Humans confirm G0 before implementation and accept G4 after delivery. See [workflow and host preflight](./role-skills-architecture.md#workflow-isolation).

```sh
# Bootstrap development and fix Squads in the private workspace first
python scripts/multica-bridge/bridge.py interface-setup --interactive
# Default dry-run: read-only discovery, no agent or config writes
python scripts/multica-bridge/bridge.py interface-setup --team-workspace '<TEAM_WORKSPACE_UUID>' --private-workspace '<PRIVATE_WORKSPACE_UUID>'
# Create or reuse an owned interface agent and save validated v2 config
python scripts/multica-bridge/bridge.py interface-setup --team-workspace '<TEAM_WORKSPACE_UUID>' --private-workspace '<PRIVATE_WORKSPACE_UUID>' --setup-mode run
python scripts/multica-bridge/bridge.py                          # default dry-run
python scripts/multica-bridge/bridge.py once               # one real cycle
python scripts/multica-bridge/bridge.py run                # foreground polling
python scripts/multica-bridge/bridge.py start              # hidden background, no autostart
python scripts/multica-bridge/bridge.py status --output json
python scripts/multica-bridge/bridge.py stop
```

Python options are case-sensitive; use the documented lowercase modes and `zh_CN` / `en_US` language values.

Omitting workspaces in a terminal offers numbered menus; `--interactive` explicitly enables them. Supply both full workspace UUIDs for unattended setup. Without `--member`, match the current profile `id` exactly to team `user_id`, never the first member. Use `--development-squad` / `--fix-squad` for exact Squad names or UUIDs. Naming shares bootstrap's `starter_names.py`; prefixes and list order do not select targets. Ambiguous development names, archived/cross-workspace targets or invalid Leaders fail; select explicitly.

`--interface-name` chooses the owned interface name; `--interface-agent` selects an existing interface agent. `--runtime` is optional and otherwise inferred from the development Squad Leader. Normal setup needs no manual Agent UUID lookup. Run reuses only agents whose Instructions contain `MULTICA_BRIDGE_INTERFACE_V1`; unrelated same-name agents, duplicates and arbitrary custom runtime args are not overwritten. New Codex interfaces set custom_args to the managed execution defaults (sandbox_mode="danger-full-access", approval_policy="never"); fill empty arguments and verify read-back. Accept only empty arguments or this managed array, preserving other nonempty arguments by refusing reuse; choose a separate interface. Other providers keep empty arguments. This check does not prove skill isolation. V2 previously used the optional bilingual role template (`templates/en_US/agents/bridge-interface.md`, retired and removed in v3 in favor of `templates/en_US/agents/bridge-private-intake.md`); it adds no members to Starter rosters, receives no user PAT and needs no cross-workspace CLI access. Concrete route IDs are injected into private parent briefs, never committed in shared prompts.

Other options: `--label` (default `hand-off`), `--poll-seconds` (15), `--cli-path`, `--config`. See the [credential-free v2 example](../../scripts/multica-bridge/config.example.json). Config `version: 2` fixes `agent_id` as the interface agent and stores `squad_id` / `leader_id` in each of `routes.development` and `routes.bug_fix`; the Squads differ and there is no top-level `squad_id`. Save atomically only after lookup/create read-back validation. Existing different routing cannot be replaced: choose a separate `--config` and reconcile old mappings manually. V1 never migrates automatically and keeps its identity fingerprint.

Default config is `.cache/bridge.local.json`; state, locks, stop signals and redacted `bridge.log` live in sibling `.cache/bridge.local.runtime/`. The `hand-off` default applies only to new configurations; existing ones keep their explicit `label`. The label participates in the identity fingerprint: stop the bridge, back up and reconcile mappings before coordinating a remote rename with local config/state. Never migrate by changing only the field or clearing state. Keep local config, real identities, state and logs git-ignored; check `git check-ignore` for custom paths. `MULTICA_API_TOKEN` / `MULTICA_API_URL` map to CLI equivalents, otherwise reuse login without storing credentials. Only workspace discovery is unscoped; all later calls pin a workspace UUID and never change the CLI default.

The public `status --output json` keys and five phases stay unchanged (`running`, `total`, `pending`, `synced`, `phases`). V2 status also constructs no CLI client, accesses no network and exposes no identities or task bodies. Corrupt state fails without resetting data or reporting zero. See legacy operation details below for the JSON shape and stop behavior.

## V2 triage and parent/child protocol

New private parent and execution-child titles carry `[shared source identifier]`, for example `[APP-123] Fix login failure`. The bridge reads the source identifier and passes it through the parent brief; the child retains the same prefix. Fall back to the source UUID when no valid readable identifier exists, never a private identifier or a repeated prefix. Titles are display only: recovery still uses marker/UUID/metadata, never title matching or recreation. Existing tasks are not automatically renamed; explicit renames use `--no-start` and verify unchanged state, ownership and links.

V2 parents own triage, incremental replies and public return, while children own Squad execution and acceptance. This adds issue-creation and model-relay overhead; two private tasks are a current protocol choice rather than an inherent requirement. A single-task design must keep mapping/return in the background and adjust ownership validation and recovery from triage to Squad execution while retaining G0/G4. Never simply delete or merge existing mappings. That simplification is not implemented; see ROADMAP.

The interface reads full scope, acceptance criteria and context. Explicit task type/labels precede semantic inference: new capability or requirement changes use `development`; restoring existing correct behavior uses `bug_fix`. Conflicts or ambiguity require a question and a member response. The interface waits rather than implements or approves its own work; the selected Squad retains its normal process.

Discover existing execution children before creating one. Its description starts with `<!-- multica-interface:v1:<parent UUID>:execution -->`; recover it before recording metadata to prevent crash duplicates. The child must share the private workspace, have `parent_issue_id` equal to the interface parent and be owned by the selected allowed Squad. Carry full scope, AC and context into it; parent ownership stays with the interface agent. After recovery/creation, the interface records parent metadata:

| Key | Value |
| --- | --- |
| `bridge_route` | `development` or `bug_fix` |
| `bridge_child_id` | full child UUID |
| `bridge_route_reason` | brief private routing reason |

The bridge validates the real child, workspace, parent link, Squad and fixed Leader, rather than trusting metadata claims. A persisted route/child cannot silently change. Validate the interface agent and both fixed Squad/Leader identities every cycle and before relevant writes. Child transitions to `in_review` / `blocked` / `cancelled` notify the parent privately and idempotently; cancellation is not success. A done child normally wakes its parent assignee on the platform, so no agent polling daemon is needed.

## Required interface child-intake skill

`interface-setup --setup-mode run` installs/updates the owned `multica-create-issue` interface package marked `MULTICA_CREATE_ISSUE_INTERFACE_V1`, plus development/reviewed/Bug templates, and adds the interface binding. It stays outside default product Squads and the 29 shared template skills. Ordinary host intake still needs the full repository; the interface package carries only the task-scoped child protocol without host credentials/setup scripts. Preview is read-only; an unowned same-name skill or failed upload/binding read-back prevents configuration persistence.

The interface owns triage and must invoke this skill for template content, marker discovery, unique-child recovery/creation, parent_issue_id verification and exact fixed-Squad assignment. Parent metadata `bridge_child_intake` records creating/assigned phases and the fixed route; uncertain outcomes require recovery rather than duplicate creation. Preserve bridge execution dispatch rather than ordinary host `--no-start`; the Leader still obtains G0 before advancing. Reconfiguration refreshes owned interface Instructions without reassigning parents or migrating mappings. Bridge runtime and host preflight require the enabled skill; absence means BLOCKED.

Offline checks cover protocol, installation and binding. Real model invocation of both new routes remains pending in ROADMAP; older v2 live evidence does not validate this branch.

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

Duplicate names, missing ownership markers, custom runtime args outside the managed argument forms above, invalid routes or changed Leaders/ownership/links fail or hold writes without overwriting or reclaiming work. Source cancellation, reassignment or label removal also holds mappings. Preserve corrupt config/state; stop and reconcile duplicate markers manually instead of deleting state to force creation. Cross-workspace calls are not transactional, so races remain between calls; avoid overlapping source scopes across configs. Logs have no automatic rotation yet. Before each cycle and relevant write, reread interface details and owned intake content, checking ownership markers, private permissions, managed arguments and interface_runtime_id. New configurations pin the runtime; rerun interface-setup to add it to older v2 configurations without changing identity fingerprints or migrating mappings.

Offline checks: `python -m unittest discover -s scripts/multica-bridge/tests -v` and `python -m unittest discover -s scripts/multica-sync/tests -v`. Coverage follows actual results. No `read_lints` tool is available, so syntax, links and tests substitute. Real v2 validation is recorded below; historical v1 evidence remains separately labeled. See [ROADMAP](../../ROADMAP.md).

## Real v2 dual-route validation (2026-12-04)

Provision an owned private interface in two real workspaces, reuse the development Squad and create a separate fix Squad. Both cases used isolated labels, configs, state and code snapshots, with actual official CLI calls and an online runtime:

| Case | Routing and real deliverable | Verification |
| --- | --- | --- |
| Development | Interface chose development from an explicit type hint; added optional pretty JSON output | Distinct BackendDev, Tester, BackendReviewer and Leader executed; 20 independent new tests, 185 passing in the snapshot and 188 in main at integration, including isolation-argument regressions |
| Fix | Neutral intake label; interface chose bug_fix from a regression in existing behavior; corrected Mode / Language casing across two PowerShell wrappers | BackendDev, independent Tester, fix-squad Reviewer and Leader executed; 9 independent new tests, with Tester, Leader and main each passing the full 197-test suite |

Both routes held at `in_review` while the interface publicly requested acceptance. After independent checks and patch integration, the initiator replied with case-specific G4 only on the shared source. The bridge delivered that reply to the interface, which forwarded it to the original child owner. The owner verified and completed the child; the interface checked evidence, published a fresh summary and completed the parent; the background bridge returned the result and closed the source. Final API/state checks found exactly one interface parent, one correctly assigned Squad child and one final return per case, with every member reply delivered and no echoes. Stop each dedicated worker and repeat one cycle: no duplicate creation, execution or final return.

The runs exposed incomplete isolation of dynamically loaded skills and missing required verification bindings on implementation roles. Tasks stayed BLOCKED until questions and configuration corrections traveled through the shared source. At that time, the approved skill was added, actual fix-session catalogs were verified and setup tests covered canonical disabling-argument preservation/rejection. That argument compatibility has since been removed; historical test counts describe those snapshots only. This does not guarantee isolation after future host catalog changes. Real identities, comments, run traces and acceptance receipts stay in Git-ignored `interface-live.runtime/`, outside shared templates.

Scope is a local CLI feature and fix, not cross-service business, UI/API contract or production-deployment acceptance; those stages were N/A. Setup run casing tests used an offline argv stub, while interface provisioning, task round trips and default configuration saving used the real service. Python 3.9 received syntax checks only; no commit, push, merge or deployment occurred. Save daily v2 defaults using the existing interface/routes, current member and `hand-off` label. Integration workers are stopped; continuous daily operation requires explicit `start`.

## V1 compatibility overview

Legacy `scripts/multica-bridge/bridge.py setup` keeps its parameters and read-only remote setup behavior. A version 1 config with `squad_id` assigns the fixed Squad and accepts its fixed Leader's final result; without it, the fixed agent owns the mirror. Explicit `--agent` is incompatible with `--squad` / `--starter`. V1 remains final-only, without v2 progress/reply transport, and keeps legacy state fingerprints without automatic migration. All operation details and live evidence below describe v1.

## Legacy v1: Prerequisites and read-only discovery

- Python 3.9+, standard library only; authenticated native Multica CLI **>=0.14.0**. Versions below the minimum or unparseable versions are rejected; actual requests still validate identities and response structures.
- Two distinct full workspace UUIDs. The logged-in user must belong to the team, and the private workspace must already have a uniquely resolvable Squad bootstrapped from this repository with a valid Leader. Normal setup needs no manual Agent / Squad UUID lookup. Workspace slugs / shortened IDs are not accepted; no default workspace is guessed.
- The local Multica daemon / Desktop runtime must be online and watching the personal workspace, with a working agent runtime, repository permissions and environment. A valid assignment can trigger execution without extra webhooks / autopilot. The bridge does not start the daemon.

Sign in using the existing workflow (skip if already authenticated). Existing login and squad bootstrap behavior stays unchanged:

```sh
python scripts/multica-login.py --workspace 'your-team-workspace-slug'
multica workspace list --output json
multica --workspace-id '<TEAM_WORKSPACE_UUID>' workspace get '<TEAM_WORKSPACE_UUID>' --output json
multica --workspace-id '<TEAM_WORKSPACE_UUID>' user profile get --output json
multica --workspace-id '<TEAM_WORKSPACE_UUID>' workspace member list '<TEAM_WORKSPACE_UUID>' --output json
multica --workspace-id '<PRIVATE_WORKSPACE_UUID>' workspace get '<PRIVATE_WORKSPACE_UUID>' --output json
multica --workspace-id '<PRIVATE_WORKSPACE_UUID>' squad list --output json
multica --workspace-id '<PRIVATE_WORKSPACE_UUID>' agent list --output json
```

These are optional read-only diagnostic commands; normal setup only requires discovering the two workspace UUIDs. Every bridge CLI call explicitly supplies a workspace UUID; setup and execution never switch or change the CLI default workspace. Human assignees use `user_id`, not the membership row's `id`. Explicit member/Squad selectors accept exact names or UUIDs; ambiguous names fail.

Without `--member`, setup matches the valid `id` from `user profile get` exactly against team members' `user_id`, without falling back to names or the first member. Default Squad names come from `.cache/squad-bootstrap.json`, falling back to the shipped `squad-bootstrap.example.json` only when the local file is absent; naming uses the same function as bootstrap. Prefer regular development's `DevSquad`. If absent, select only when exactly one active Squad matches this repository's names, including the plain configured name without a Starter. Other ambiguity requires `--starter software-development-reviewed` / `--starter bug-fix` or `--squad 'exact name'`. Custom `squad.name` is preserved without an automatic Starter suffix, following bootstrap rules. Explicit `--squad` takes precedence over automatic name/Starter selection. Setup lists and then gets the Squad to validate it; the result author comes from its `leader_id`, never from guessing a squad by Leader name.

Invalid local config never falls back to the example, and targets are never guessed from prefixes or list order. Missing, duplicate, archived or cross-workspace Squads and invalid Leaders fail without creating or replacing config. Bootstrap in the private workspace first, or select explicitly.

## Legacy v1: Configure, preview and run

Run `python scripts/multica-bridge/bridge.py setup` in a terminal. It calls `workspace list --output json` and offers numbered choices for the team workspace, personal workspace (excluding the selected team), and active Squad in that workspace. No UUID copying or Member input is required. Targets come from `squad list`; `agent list` is queried internally to validate the Squad Leader, rather than assigning whole tasks directly to an agent. Enter `q` or Ctrl+C to cancel without saving config; invalid numbers prompt again. Menus show names, slugs and IDs, never credentials or full records.

```sh
python scripts/multica-bridge/bridge.py setup --interactive
```

Omitting workspace parameters in a terminal opens menus automatically. `--interactive` forces menus and also allows numbered input from stdin. Supplying both workspace parameters without interactive mode preserves unattended automatic Squad selection; missing workspaces without a terminal fail immediately. Explicit `--squad` / `--starter` skips the target menu. Setup only reads remote data, never switches the default workspace or starts tasks.

Run these from the repository root, or invoke the scripts by absolute path from any directory. Default config paths are anchored to the script repository; an explicit relative `--config` resolves against the caller's directory.

```sh
python scripts/multica-bridge/bridge.py setup --team-workspace '<TEAM_WORKSPACE_UUID>' --private-workspace '<PRIVATE_WORKSPACE_UUID>'
python scripts/multica-bridge/bridge.py                    # default dry-run: no remote or state writes
python scripts/multica-bridge/bridge.py once         # one real cycle: creates and assigns work
python scripts/multica-bridge/bridge.py run          # foreground polling; Ctrl+C stops
python scripts/multica-bridge/bridge.py start        # hidden background process; no boot task
python scripts/multica-bridge/bridge.py status
python scripts/multica-bridge/bridge.py status --output json  # local machine-readable counts
python scripts/multica-bridge/bridge.py status --output json --pretty  # two-space indentation for troubleshooting
python scripts/multica-bridge/bridge.py stop         # file signal; waits for current task processing
```

Setup's `--member`, `--squad` (exact name or UUID) and `--starter` are optional; only omitted values are resolved automatically, and exact member emails remain supported. Legacy `--agent` explicitly selects direct-agent compatibility mode and cannot be combined with `--squad` / `--starter`; v1 whole-task compatibility uses a fixed Squad; prefer v2 interface mode for new config. Setup also accepts `--label` (default `hand-off`), `--poll-seconds` (default 15), `--cli-path` and `--config`; execution accepts `--cli-path`, `--config`, a positional mode and `--output text|json`. Missing workspace parameters produce query instructions and a nonzero exit. CLI discovery checks explicit path / `MULTICA_CLI_PATH`, PATH, then the Desktop bundle. `MULTICA_API_TOKEN` / `MULTICA_API_URL` map to CLI `MULTICA_TOKEN` / `MULTICA_SERVER_URL`; otherwise the existing CLI login config is reused. The bridge neither reads the squad bootstrap's local token config nor stores credentials.

The default config is `.cache/bridge.local.json` (see the credential-free [v1 example](../../scripts/multica-bridge/config.legacy.example.json)). State, locks, stop signals and `bridge.log` live in the sibling `.cache/bridge.local.runtime/`, all git-ignored. For custom paths use `*.local.json` / `*.runtime/` outside the repo, or verify `git check-ignore` first. Never commit real identities, config, state or logs. Existing routing cannot be replaced with different members, Squads, result authors, modes, workspaces or labels: stop the old config, reconcile old mappings manually, then use a separate config path.

Config remains version 1: default setup saves concrete `member_id` / `squad_id` / `agent_id`. Here `agent_id` is the Squad's fixed `leader_id` for result authorship, not the task assignment target. Old configs without `squad_id` retain direct-agent mode and unchanged state fingerprints; Squad-mode fingerprints add `squad_id`. Polling never reselects targets. Each cycle and remote write validates the fixed Squad and Leader; a changed Leader, archived Squad or workspace mismatch holds writes for manual reconfiguration.

### Local status JSON

By default (or with explicit `--output text`), `status` still prints only `running` or `stopped`. `--output json` support only `status`; other modes with JSON fail with a nonzero exit code and an error only on stderr, without executing that mode.

Default JSON retains its original single-line format. For troubleshooting, add `--pretty` to print multiline JSON with two-space indentation; keys, types and counts remain identical. Pretty output requires `status` with JSON output; default/explicit text or any other mode with pretty fails with a nonzero exit and an error only on stderr, before reading config or running/syncing. This option works with both v1 and v2 configs and preserves the local read-only and redaction guarantees below.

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
- Current user not in the team, invalid profile `id`, missing/duplicate/archived/cross-workspace Squad, invalid Leader or broken bootstrap config: setup fails without replacing config. Fix login or bootstrap, or select with `--member` / `--squad` / `--starter`.
- Existing direct-agent config or a changed Squad Leader: routing never migrates silently. Stop, reconcile old mappings manually and run setup with a separate config path.
- Authentication, permission or CLI response errors: inspect `multica auth status` and read-only workspace commands. Logs exclude raw CLI output, task bodies and credentials.
- Mirror not executing: confirm the daemon watches the personal workspace and the runtime/repository permissions work; the bridge does not repair access.
- Mirror done but source still open: check result author/format, known private identifiers and source ownership/label/status. Do not substitute the last internal comment.
- Corrupt state or duplicate origin markers: `stop`, back up local data and reconcile remote mirrors manually. Do not delete state to force creation.

Offline command: `python -m unittest discover -s scripts/multica-bridge/tests -v`. It covers simulated round trips, pagination, recovery, privacy and Python and background entry points. A real isolated dual-workspace smoke test passed on 2026-12-04: a source assigned to the current member was mirrored once and assigned to a Squad; its online Leader performed a read-only task and posted the public summary. The source remained open during `in_review`; after independent integration-observer acceptance marked the test mirror `done`, the background worker returned one comment and completed the source. Repeating a cycle left one mirror, one run and one team comment; the dedicated worker was stopped. The Leader used and removed a temporary UTF-8 comment file in its isolated task directory, with no business-code edits, commits or deployment operations. Multi-member collaboration and full software delivery remain outside this smoke test; see [ROADMAP](../../ROADMAP.md). Real identities and raw evidence stay in git-ignored local records. Refer to the [official guide](https://github.com/multica-ai/multica/blob/main/CLI_AND_DAEMON.md) and local `--help` for CLI / daemon behavior.

## Legacy v1: Real small-feature development round trip (2026-12-04)

After the reply-only smoke test, the bridge's status JSON feature was developed through the real pipeline: a team requirement was mirrored and assigned to the private-workspace Squad; its Leader dispatched implementation, independent testing and independent review through exact mentions. Each role has a distinct completed server-side run. The implementer changed the Python/PowerShell entry points and bilingual guides, the Tester independently added 32 cases, the Reviewer inspected and reran checks without editing, and the Leader verified results. All 125 tests (93 existing plus 32 new) passed through testing, review, coordination checks and main-workspace integration, with no failures, errors or skips.

Development used a credential-free isolated snapshot of current code, preserving existing tests and uncommitted main-workspace work. The verified six-file feature patch was applied back to the main workspace. While the mirror was in_review, the source stayed todo with no returned comment. After the independent integration observer verified code, tests and role evidence and authorized this development test's final acceptance, the Leader posted the final BRIDGE_RESULT before marking done; the background worker returned it automatically. Only feature, test and review conclusions return; private execution context stays in the private workspace.

This local CLI feature has no frontend, external API or deployment; those stages were explicitly N/A, so cross-service business releases and human business acceptance are not established by this test. Runtime verification used Windows, Python 3.15.2 and Windows PowerShell; Python 3.9 received syntax checks only. Real identities, raw execution evidence and dedicated config remain git-ignored locally. No commit, push or deployment was performed.
