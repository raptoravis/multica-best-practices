# Workspace single-task bridge reference

English | [中文](../zh_CN/workspace-bridge.md)

> See the [single-task bridge guide](./single-task-bridge.md) for the full architecture, enrollment rules and public return protocol. This page covers shared Agent intake, automatic preflight, external implementation, Project binding and the local status JSON contract.

## Optional shared Agent intake (default on)

Unified `--mode run --bridge` defaults to shared Agent intake; `--agent-intake` explicitly enables it and `--no-agent-intake` disables it, with omission reusing cache. Prefer `profile.username`, falling back to `name`, to create or reuse `<username>[<hostname>]接单` (never derived from email). Match the shared runtime by the private runtime's daemon/provider, or supply `--intake-runtime` with an exact name or UUID on ambiguity.

The machine name comes from `socket.gethostname()` on the setup host. For an existing bridge, stop bridging and rerun setup or apply `--mode bridge-config --apply` to rename the saved legacy `username接单Agent` by its original Agent ID while preserving task mappings. Preview stays read-only; target-name conflicts or an existing name for another machine block the change. Fresh setup matches only the new name and does not adopt unlinked legacy entries.

| Mode | Shared-workspace action |
| --- | --- |
| Agent intake (default) | Assign an active Issue to `<username>[<hostname>]接单`, without `hand-off` |
| Member enrollment (`--no-agent-intake`) | Assign a `todo` / `in_progress` Issue to the configured member, then add `hand-off` |

Enabled configurations store `intake_agent_id` and `intake_runtime_id` (see the [Agent-intake example](../../scripts/multica-bridge/config.agent-intake.example.json)). The shared intake Agent is a tool-free silent identity that never implements, edits status or holds private credentials. After verifying the source and private mirror mapping, the bridge deterministically posts one acknowledgement via the comment API with `suppress_agent_ids` with a fixed idempotency key. Public progress, questions and final summaries show only their body while the API suppresses intake Agent wakeups; explicit human `/note` comments are not relayed into private execution.

New public bodies no longer include `/note`. Existing comments are not edited automatically, and persisted legacy intents retain their exact body and idempotency key during recovery to avoid duplicates. Public delivery reuses the native CLI default login (including `MULTICA_TASK_CONFIG_ROOT`) or `MULTICA_API_URL` / `MULTICA_API_TOKEN` (also accepting CLI `MULTICA_SERVER_URL` / `MULTICA_TOKEN`). Connection or delivery failures remain pending for retry rather than falling back to waking comments.

## Automatic read-only host preflight and config refresh

Before initial private mirror assignment, the bridge collects read-only host preflight and stores it alongside internal bindings and the execution protocol in a same-workspace internal JSON-block document, recording only the document reference and UTF-8 SHA-256 (`doc:{"id":...,"sha256":...}`) in string metadata `bridge_context` while persisting the `evidence_id` digest in the local mapping. Preflight preserves all enabled host skills and daily configuration, checking only role identities and required `multica-*` skill bindings. Unknowns stay `UNOBSERVED` with `execution_ready=false`, never replacing actual execution evidence or escalated human G0/G4 confirmation. See [host preflight and required skills](./role-skills-architecture.md#host-preflight-and-required-skills).

Refresh an existing bridge with `python multica-setup.py --mode bridge-config` (read-only preview) and `--apply` (reconcile). Identical configuration is reused read-only without restart; actual updates require no pending mappings and restore the prior service state.

## Keep external tasks in the shared workspace

Keep externally handled tasks in the shared team workspace: manually copy the Issue to an external coding agent, then update and close the shared Issue manually after completion. Do not assign the intake Agent or enroll with member + `hand-off`. Before moving already-dispatched work outside, stop and record existing internal execution; retain the mirror and history.

## Execution Project and standalone commands

Unified setup creates or reuses one product Project in the execution workspace, attaching and reading back both GitHub URLs (`--repo-url`) and local directories (`--repo`). Bridge mirrors belong to that fixed Project. Standalone commands:

```sh
python scripts/multica-bridge/bridge.py single-setup                   # read-only preview
python scripts/multica-bridge/bridge.py single-setup --setup-mode run  # save bridge config
python scripts/multica-bridge/bridge.py                                # runtime preview (dry-run)
python scripts/multica-bridge/bridge.py once                           # one cycle
python scripts/multica-bridge/bridge.py start                          # background start
python scripts/multica-bridge/bridge.py flush
python scripts/multica-bridge/bridge.py status --output json           # status JSON
python scripts/multica-bridge/bridge.py stop                           # safe stop
```

The default config is `.cache/bridge.local.json` (see the [config example](../../scripts/multica-bridge/config.example.json)), with runtime state, locks and redacted logs under `.cache/bridge.local.runtime/`.

Background `start` performs startup preflight once in the actual worker and reports success only after validation, a matching startup handshake and a held process lock. The parent no longer repeats remote preflight or scans tasks in advance. Task scanning and processing happen in the first background cycle; successful startup does not mean tasks have synchronized. Use `--mode status` to inspect heartbeats and counts. Remote validation still depends on network and CLI latency.

### Local status JSON

By default (or with explicit `--output text`), `status` prints only `running` or `stopped`. `--output json` is supported only for `status`; other modes with JSON fail with a nonzero exit code and an error only on stderr, without executing that mode.

Default JSON uses a single-line format. Add `--pretty` with `status --output json` for two-space indented multiline JSON with identical keys, types and counts.

With valid config, no state and no running process, stdout contains only one JSON object:

```json
{"running":false,"total":0,"pending":0,"synced":0,"phases":{"created":0,"assigned":0,"result_pending":0,"commented":0,"synced":0}}
```

`running` is a boolean detected through the OS single-instance lock, never inferred from a PID. All counts are nonnegative integers: `total` counts validated state mappings, `synced` counts mappings in the `synced` phase, and `pending = total - synced`. `phases` always includes all five phases above, including zero counts. Queries construct no CLI client, access no network, do not modify state and expose no workspace, task, Squad or Agent UUIDs, paths or credentials. Corrupt state or a config identity mismatch exits nonzero with empty stdout.

`flush` requests immediate synchronization from the running bridge without waiting for the poll interval. It runs serially after any current cycle; repeated requests may coalesce. Return means requested, not completed; inspect `status` and logs for results. Stopped/stopping bridges reject it. Restart workers launched before this upgrade with `stop` then `start`.
