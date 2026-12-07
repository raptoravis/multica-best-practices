# Shared workspace to private execution: one Issue

English | [中文](../zh_CN/single-task-bridge.md)

Each shared Issue creates exactly one private mirror Issue titled `[APP-123] Original title`. Background code owns mapping, idempotent transport and recovery. There is no `BridgeInterface` parent mirror, child task (`parent_issue_id`) or interface-Agent relay.
- **Non-`external` tasks**: after syncing to the private workspace, routed first to the private mirror-intake Agent (`PrivateIntake`), which invokes the mirror-intake branch of `multica-create-issue` (`MULTICA_CREATE_ISSUE_MIRROR`) to structure the template and fixed route in place, then dispatches that **SAME** mirror Issue to the matching Squad.
- **`external` tasks**: exempt from `multica-create-issue` template intake; routed directly to the fixed Squad Leader for manual external handoff.

Single-task bridging uses fresh state without legacy-protocol compatibility or migration; retain completed historical tasks, configurations and evidence.

```mermaid
flowchart LR
  S["Shared Issue<br/>assign username[hostname]接单"] --> B["Background bridge<br/>unique mapping, read-only preflight, private mirror"]
  B --> M{"external?"}
  M -->|No| PI["PrivateIntake Agent<br/>multica-create-issue in place → fixed Squad"]
  M -->|Yes| E2["Exempt template intake<br/>direct fixed-Squad assignment"]
  PI --> G0["G0 default-approved (human only for high risk / conflict / missing input)"]
  E2 --> G0
  G0 --> M2{"external?"}
  M2 -->|No| W["Minimum implementers/self-tests → independent Leader verification"]
  W --> G4["Deliver evidence, then human G4"]
  M2 -->|Yes| X["External work; internally blocked"]
  X --> H["Human confirms external completion: G4"]
  G4 --> D["Same execution Issue done"]
  H --> D
  D --> C["Bridge validates real gate references<br/>one return; shared source done"]
```

## User actions

New bridges enable Agent intake by default, named `username[hostname]接单` (profile.username with name fallback, using the local machine hostname). Assign a shared `todo` / `in_progress` Issue directly without `hand-off`. For initial external work, add `external` before assignment; ordinary internal work needs no such label. Reply normally on the shared source for scope, questions and acceptance. Users need no CLI, internal form or gate metadata.

In the private workspace, search the shared source identifier and open the single execution Issue. Native identifiers remain workspace-specific; the title prefix makes the relationship visible. Identity/recovery use pinned UUIDs and markers rather than titles. Repeated cycles do not duplicate creation, assignment or receipt.

## Fewer steps

The bridge creates one private mirror Issue carrying a complete source snapshot and task-bound preflight:
- **Non-`external` tasks** go first to the private mirror-intake Agent (`PrivateIntake`), which invokes `multica-create-issue` (`MULTICA_CREATE_ISSUE_MIRROR`) to fill the Issue template, derive testable ACs and assign that same Issue to the matching configured Squad (strictly respecting any `bridge_route_hint` or native Bug type).
- **`external` tasks** skip `multica-create-issue` template formatting and go straight to the fixed Squad Leader; if `external` is added mid-flight while still in intake, `PrivateIntake` immediately hands the Issue to the fixed Squad without running internal template intake.

This is configured routing/template structuring, not a verdict on actual required capability or human G0/G4. The Leader blocks and identifies a concrete mismatch instead of guessing, seizing ownership or creating another Issue. Shared intake stays tool-free and silent; new public bridge messages use the comment API with `suppress_agent_ids`, without a visible `/note` prefix without interface-parent relays.

Implementers combine a brief plan, implementation and relevant self-tests in one assignment. Leader verification remains independent. Add design, Tester, Reviewer or deployment only for actual dependency/risk; explicit reviewed layers and high-risk independent gates remain mandatory. Installed rosters are capability pools. Reuse independently inspected same-scope/environment evidence and recheck only affected evidence after changes.

## Correctness constraints

- **Creation/recovery:** persist intent before creation and UUID before assignment. Recover lost responses by a unique marker. Uncertain outcomes without a discovered Issue block instead of allowing another creation. Multiple matches or changed ownership/route/Project/preflight stop relevant writes.
- **G0:** default-approved so work proceeds automatically without a routine scope question, using the source UUID as `g0_ref`. Pause for explicit human G0 ONLY for real high-risk changes (security, billing/refund rules, data deletion, production/protected branches), scope conflicts or missing essential input, and reference the actual human approval when escalated. An Agent must never fabricate human approval.
- **Internal verification:** producer evidence and the independent Leader report remain on the same Issue; only a complete passing conclusion starts `BRIDGE_VERIFIED: PASS`. Partial/pending reports cannot release delivery. Code checks real authors, fixed-Squad membership and ordering; producers cannot approve themselves.
- **G4:** after verification PASS, for code-changing internal tasks the Leader pushes verified commits to a non-protected branch and opens a PR/MR first (never pushing directly to a protected branch or auto-merging without authorization), then publishes one safe acceptance request with the PR link. Only an explicit authorized-member approval after public evidence delivery counts (e.g. "Acceptance approved, merge PR" or "Acceptance approved, I will merge"; "Acceptance approved" for no-code tasks). Automated probes, vague acknowledgements and prior acceptance do not. A newer member reply invalidates the earlier G4 and requires renewed acceptance.
- Resolve explicit choices in context: present mutually exclusive options with unique numbers and explicitly allow numbered replies; state the approved implementation scope in G0 options, and start G4 options with "Acceptance approved" while distinguishing merge authorization. For an authorized member replying `1`, `option 1`, or a number plus an exact option excerpt, reference the actual reply and the latest preceding fixed-Leader question; use that question as `ready_ref` for G4. Never infer approval from context-free numbers, old questions, conditional replies or quoted examples, and do not request the same confirmation again after an explicit choice.
- **Completion:** after human merge authorization, the Leader merges the PR and verifies the remote merge first (or confirms the human takes over merging; never marking a code-changing task done while commits remain local-only), records existing gate references once in `bridge_delivery`, publishes a fresh `BRIDGE_RESULT:` (with PR/merge status) after the latest member reply and completes this same execution Issue. The bridge requires done, G0, independent evidence, G4 (auto-passed for verified internal work; human G4 required when escalated or in `external` mode) and a valid summary before completing the source. Persist exact write intents and retry stable idempotency keys; comment/status writes recover separately. Cancellation is not completion.

`bridge_delivery` is internal Leader bookkeeping that references existing evidence/approval rather than adding another review stage or user form. See the [execution protocol](../../scripts/multica-bridge/single-task-protocol.md) for JSON. Only the fixed Leader's explicit public-protocol comments return; implementation/verification discussion, private identifiers/links, credentials and reasoning stay private.

Automatic preflight records inventories, bindings, boundaries and visible instructions, not complete isolation or acceptance. Preserve UNOBSERVED/UNVERIFIED/execution_ready=false; each actual participant checks necessary capability and higher-priority inputs. Real gaps/conflicts stay BLOCKED without disabling host skills or installing another framework. Source-description edits after dispatch also block pending explicit scope reconciliation rather than silently completing stale requirements.

## External implementation

Exact `external` selects manual external work; the same Issue waits blocked, retaining G0, route and Project and stopping prior internal dispatch. Users copy requirements externally and explicitly confirm completion as G4. PR/hash/artifact links are optional. Internal implementation/testing/verification/review/deployment are `SKIPPED_EXTERNAL`, never false PASS. Only this explicit branch omits internal producer/verification references; no second acceptance round. The bridge still validates actual human completion references and done execution. Label removal does not resume internal work.

## Configuration and daily operation

Use unified setup from this template repository root:

```sh
python multica-setup.py --mode run --bridge --output-lang en
python multica-setup.py --mode status --output-lang en
python multica-setup.py --mode start --start-bridge --output-lang en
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
