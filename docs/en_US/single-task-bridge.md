# Shared workspace to private execution: one Issue

English | [中文](../zh_CN/single-task-bridge.md)

Internal documents store a `bridge_context` string in a JSON code block so editor Markdown serialization cannot corrupt machine evidence. Parse JSON before verifying the decoded context's UTF-8 SHA-256; legacy raw documents remain readable. Storage updates must also synchronize installed PrivateIntake Instructions, the mirror-intake skill and Leader reader guidance; restarting the bridge alone never updates these remote resources. Preflight requires the `MULTICA_BRIDGE_CONTEXT_JSON_V1` format marker in both installed Instructions and skill content; either missing marker blocks dispatch. The legacy `bridge_context` / `doc get` keywords alone do not establish compatibility.

Each enrolled shared Issue creates exactly one private mirror Issue titled `[APP-123] Original title`. Background code owns mapping, idempotent transport and recovery. There is no `BridgeInterface` parent mirror, child task (`parent_issue_id`) or interface-Agent relay.

Independent identity and route validation reads run with at most four concurrent requests. Identical reads, such as a shared Leader, are deduplicated within that validation; skill content is fetched afterward using the verified binding ID. Each validation fetches fresh data without reuse across cycles or write boundaries. Any read failure stops subsequent writes; mutations, read-back checks and task gates retain their original order. The 15-second polling interval is the wait after each cycle; synchronization latency also includes remote request time.

For stable tasks, each poll reads the source and mirror in parallel, then both full comment streams in parallel, fingerprinting their contents and the local event journal without assuming Issue timestamps include comment changes. An unchanged fingerprint skips full synchronization and remote writes. Baselines are held only in process memory after a successful full cycle, never in recovery journals; failures and restarts invalidate them. Every five minutes and on explicit `flush`, run a full check. Task/comment changes, retry intents and expiring attachment signatures also require full validation, preserving fresh checks before writes and all completion gates. Idle bridges still only query the source list (paginating as needed), synchronized history is skipped, and external mirrors skip comment reads and synchronization. Probing still fetches full comments: without a verified server revision or incremental API, timestamps alone cannot safely prevent missed messages.

Bridged tasks are synced to the private workspace and routed first to the private mirror-intake Agent (`PrivateIntake`), which invokes the mirror-intake branch of `multica-create-issue` (`MULTICA_CREATE_ISSUE_MIRROR`) to structure the template and fixed route in place, then dispatches that **SAME** mirror Issue to the matching Squad.

Single-task bridging uses fresh state without legacy-protocol compatibility or migration; retain completed historical tasks, configurations and evidence.

```mermaid
flowchart LR
  S["Shared Issue<br/>assign username[hostname]接单"] --> B["Background bridge<br/>unique mapping, read-only preflight, private mirror"]
  B --> PI["PrivateIntake Agent<br/>multica-create-issue in place → fixed Squad"]
  PI --> G0["G0 default-approved (human only for high risk / conflict / missing input)"]
  G0 --> W["Minimum implementers/self-tests → independent Leader verification"]
  W --> G4["G4: auto-pass when objectively confirmed (human if high risk / uncertain)"]
  G4 --> D["Same execution Issue done"]
  D --> C["Bridge validates real gate references<br/>one return; shared source done"]
```

## User actions

New bridges enable Agent intake by default, named `username[hostname]接单` (profile.username with name fallback, using the local machine hostname). Assign a shared `todo` / `in_progress` Issue directly without `hand-off`. Keep externally handled tasks in the shared workspace and do not assign this Agent. Reply normally on the shared source for scope, questions and acceptance. Users need no CLI, internal form or gate metadata.

In the private workspace, search the shared source identifier and open the single execution Issue. Native identifiers remain workspace-specific; the title prefix makes the relationship visible. Identity/recovery use pinned UUIDs and markers rather than titles. Repeated cycles do not duplicate creation, assignment or receipt.

After confirming the unique mirror is assigned to private intake, the bridge changes the shared source from `todo` to `in_progress`, reads it back, then posts the intake receipt. The status change uses `--no-start` to avoid another run. Later cycles reconcile active historical mappings whose receipts were already sent while the source stayed `todo`; failed dispatches do not announce acceptance, and cancelled or completed sources are never reopened.

## Fewer steps

Cross-workspace snapshots use signed `download_url` values from the source Issue's `attachments`, rather than copying authenticated `markdown_url` endpoints or constructing CDN URLs. Signatures expire: normal polling renews them when less than five minutes remain and repairs original endpoints in active mirrors. Healthy signatures remain unchanged. Updates only touch snapshot attachment URLs with matching source Issue and workspace identities, using `--no-start`, description revision conditions and verified read-back to preserve requirements and internal evidence. New mirrors persist a create intent only after attachment reads and source revalidation succeed, immediately before the actual create request. Preparation failures can retry on the next cycle; uncertain outcomes after a create request still block duplicate creation. Previews and fully synchronized historical tasks remain unchanged. Signatures may expire while the worker is stopped; resume polling to renew them.

The bridge creates one private mirror Issue carrying a complete source snapshot and task-bound preflight. Before dispatch it saves internal bindings, the execution protocol and full preflight to an internal document in the same workspace. String metadata `bridge_context` holds only `doc:` plus JSON (`id`, `sha256`), avoiding the 8KB total Issue metadata limit. After document read-back and UTF-8 SHA-256 verification, it removes legacy trusted prefixes or hidden comments without relying on HTML comment rendering. The description retains the identity marker and shows requirements and the source snapshot without diagnostics or formatting separators. Journaled active legacy tasks migrate on the next normal poll; previews never write, conflicts retain the body and block, and completed history is not rewritten automatically. Document create intents and IDs remain in the original mapping; uncertain writes block for explicit recovery rather than creating duplicates. Internal documents remain with historical evidence; metadata and documents are not additional confidentiality boundaries. Intake and execution Agents read and verify the original protocol and evidence through same-workspace `doc get <id>`.
Bridged tasks go first to the private mirror-intake Agent (`PrivateIntake`), which invokes `multica-create-issue` (`MULTICA_CREATE_ISSUE_MIRROR`) to fill the Issue template, derive testable ACs and assign that same Issue to the matching configured Squad (strictly respecting any `bridge_route_hint` or native Bug type).

This is configured routing/template structuring, not a verdict on actual required capability or human G0/G4. The Leader blocks and identifies a concrete mismatch instead of guessing, seizing ownership or creating another Issue. Shared intake stays tool-free and silent; new public bridge messages use the comment API with `suppress_agent_ids`, without a visible `/note` prefix or interface-parent relays.

Implementers combine a brief plan, implementation and relevant self-tests in one assignment. Leader verification remains independent. Add design, Tester, Reviewer or deployment only for actual dependency/risk; explicit reviewed layers and high-risk independent gates remain mandatory. Installed rosters are capability pools. Reuse independently inspected same-scope/environment evidence and recheck only affected evidence after changes.

## Correctness constraints

- **Creation/recovery:** persist intent before creation and UUID before assignment. Recover lost responses by a unique marker. Uncertain outcomes without a discovered Issue block instead of allowing another creation. Multiple matches or changed ownership/route/Project/preflight stop relevant writes.
- **G0:** default-approved so work proceeds automatically without a routine scope question, using the source UUID as `g0_ref`. Pause for explicit human G0 ONLY for real high-risk changes (security, billing/refund rules, data deletion, production/protected branches), scope conflicts or missing essential input, and reference the actual human approval when escalated. An Agent must never fabricate human approval.
- **Internal verification:** producer evidence and the independent Leader report remain on the same Issue; only a complete passing conclusion starts `BRIDGE_VERIFIED: PASS`. Partial/pending reports cannot release delivery. Code checks real authors, fixed-Squad membership and ordering; producers cannot approve themselves.
- **G4:** after verification PASS, for code-changing internal tasks the Leader pushes verified commits to a non-protected branch and opens a PR/MR first (never pushing directly to a protected branch or auto-merging without authorization). When all ACs are objectively met with no real high risk, G4 auto-passes and proceeds directly to completion below; ONLY on real high risk or acceptance uncertainty does the Leader publish one safe acceptance request with the PR link and wait for an explicit authorized-member approval after public evidence delivery (e.g. "Acceptance approved, merge PR" or "Acceptance approved, I will merge"; "Acceptance approved" for no-code tasks). When escalated for human G4, automated probes, vague acknowledgements and prior acceptance do not count, and a newer member reply invalidates the earlier G4 and requires renewed acceptance.
- Resolve explicit choices in context: present mutually exclusive options with unique numbers and explicitly allow numbered replies; state the approved implementation scope in G0 options, and start G4 options with "Acceptance approved" while distinguishing merge authorization. For an authorized member replying `1`, `option 1`, or a number plus an exact option excerpt, reference the actual reply and the latest preceding fixed-Leader question; use that question as `ready_ref` for G4. Never infer approval from context-free numbers, old questions, conditional replies or quoted examples, and do not request the same confirmation again after an explicit choice.
- **Completion:** after G4 auto-passes (code-changing tasks already pushed to a non-protected branch with a PR opened) or after escalated human merge authorization and verified remote merge (or confirmed human-managed merge; never marking a code-changing task done while commits remain local-only), the Leader records existing gate references once in `bridge_delivery`, publishes a fresh `BRIDGE_RESULT:` (with PR/merge status) after the latest member reply and completes this same execution Issue. The bridge requires done, G0, independent evidence, G4 (auto-passed for verified internal work; human G4 required when escalated for real high risk or acceptance uncertainty) and a valid summary before completing the source. Persist exact write intents and retry stable idempotency keys; comment/status writes recover separately. Cancellation is not completion.

`bridge_delivery` is internal Leader bookkeeping that references existing evidence/approval rather than adding another review stage or user form. See the [execution protocol](../../scripts/multica-bridge/single-task-protocol.md) for JSON. Only the fixed Leader's explicit public-protocol comments return; implementation/verification discussion, private identifiers/links, credentials and reasoning stay private.

When a private Issue is Done without a fixed-Leader `BRIDGE_RESULT:` or with invalid gate references, the bridge persists and sends one repair reminder (`completion_repair`) on that same private Issue, mentioning the fixed Leader instead of silently skipping completion. The reminder stays private and is neither human approval nor acceptance evidence. Lost responses retry the exact body and idempotency key without repeated wakeups. The Leader repairs actual independent verification → save/read back `bridge_delivery` → fresh `BRIDGE_RESULT:` → Done; the next cycle completes the shared source through the original gates. Missing evidence, required approval and real blockers remain blocking. The Leader and all Starters include this sequence; synchronize installed Leader/Squad instructions and restart running bridges to load the code.

Malformed or private-identifier-bearing `BRIDGE_UPDATE` comments stay private. The bridge records the comment ID, content digest and rejection reason in the local mapping's `rejected_updates`, then continues other feedback and member replies. Private Issue identifiers embedded in branch names are also rejected. To publish that progress, the Leader must post a new safe comment without private information. Quarantine receipts never count as public delivery or acceptance evidence; final-result and acceptance gates remain strict.

Automatic preflight records inventories, bindings, boundaries and visible instructions, not complete isolation or acceptance. Preserve UNOBSERVED/UNVERIFIED/execution_ready=false; each actual participant checks necessary capability and higher-priority inputs. Real gaps/conflicts stay BLOCKED without disabling host skills or installing another framework. Source-description edits after dispatch also block pending explicit scope reconciliation rather than silently completing stale requirements.

## External implementation

Keep externally handled tasks in the shared team workspace: manually copy the Issue to an external coding agent, then update and close the shared Issue manually after completion. Do not assign the intake Agent or enroll with member + `hand-off`. Before moving already-dispatched work outside, stop and record existing internal execution; retain the mirror and history.

## Configuration and daily operation

Use unified setup from this template repository root:

```sh
python multica-setup.py --mode run --bridge --output-lang en
python multica-setup.py --mode status --output-lang en
python multica-setup.py --mode start --start-bridge --output-lang en
python multica-setup.py --mode flush --output-lang en
python multica-setup.py --mode stop --output-lang en
```

Use preview-by-default `--mode bridge-config` and explicit `--apply` to refresh existing configuration without product/Project setup. Fixed identity/route changes with recorded mappings are refused. Old protocols are not imported: retain their tasks/local history before explicitly configuring fresh state. Do not delete historical tasks or claim reset state is a successful migration. Stopping bridging cancels neither dispatched work nor the daemon.

Legacy single-task journals may include runtime IDs in their identity. Setup pins a separate stable configuration fingerprint only after an exact original-configuration match and before switching runtimes, preserving the original identity for remote bindings and event deduplication; read-only queries never persist it. An existing mismatch requires a verifiable original configuration for recovery, never deleting `state.json` to bypass validation.

For standalone setup, install development/fix Squads first and supply validated native selectors:

```sh
python scripts/multica-bridge/bridge.py single-setup --team-workspace '<TEAM-UUID>' --private-workspace '<PRIVATE-UUID>' --development-squad '<DEV-NAME-OR-UUID>' --fix-squad '<FIX-NAME-OR-UUID>'
# Inspect preview, then add --setup-mode run; provisions private mirror intake + multica-create-issue without child tasks
```

Keep configuration, raw evidence, real workspace/task identities and recovery records in ignored `.cache/`. See [ROADMAP](../../ROADMAP.md) for validation scope and pending scenarios; templates/offline checks do not establish real business delivery or full host isolation.

Journaled source or mirror Issue reads explicitly reporting not-found retain the original mapping, phase, evidence and exact retry events. A local `read_hold` records the affected side and `not_found_or_inaccessible` reason. Health becomes `degraded`; `--mode status` shows the held count and next steps. Other tasks continue without cycle-failure accumulation or repeated notifications. This does not prove deletion, authorize mirror recreation or remote status changes, or count as acceptance. Native JSON status still includes held tasks in pending, never synced.

Held tasks are read again every five minutes in the current process; `flush` or restart forces an immediate check. Successful normal processing clears the hold when visibility returns. Check the original Issue and workspace access. Persisted diagnostics support recovery after restart without storing raw CLI output. Unknown responses, authentication, explicit permission and network failures retain existing error handling; uncertain writes and identity/gate conflicts still block. This isolates individual historical records while retaining the identities and evidence needed for recovery and duplicate prevention.

Run `python multica-setup.py --mode flush --output-lang en` for immediate synchronization. `flush` requests immediate synchronization from the running bridge without waiting for the poll interval. It runs serially after any current cycle; repeated requests may coalesce. Return means requested, not completed; inspect `status` and logs for results. Stopped/stopping bridges reject it. Restart workers launched before this upgrade with `stop` then `start`.
