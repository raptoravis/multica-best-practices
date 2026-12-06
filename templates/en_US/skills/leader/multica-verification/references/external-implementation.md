# External implementation: human completion confirmation (experimental)

EXTERNAL_IMPLEMENTATION_V1

This branch hands the entire execution Issue to the user's chosen external workflow. The user copies the requirement and owns external implementation. Internally use only **human G0 → blocked waiting → explicit human confirmation that external work is complete (G4) → Done**. No PR, commit hash or artifact link is required; supplied references are optional notes without remote/revision verification. Do not dispatch internal design, implementation, Tester, Reviewer or DevOps, or run Leader verification/G1/G2/G3/G2.5. Record `SKIPPED_EXTERNAL`, never PASS. Unselected tasks retain their workflow, including reviewed internal layers.

## Trigger and handoff

- Exact label `external` selects this Issue's `external` mode, retaining enrollment: member + `hand-off` when selected, or fixed intake-Agent assignment without `hand-off` when enabled. The bridge may forward the source-label request without cross-workspace label UUIDs. Hashes, links or completion text never switch an ordinary internal task's mode.
- Human G0 approves scope/ACs; cite applicable approval without repeating it for handoff. The user copies the original requirement into an external workflow. If needed, the Leader supplies only a copyable goal/scope/AC/reference summary, without another planning stage, private identities, credentials or bridge configuration.
- Stop/reconcile prior internal assignments first. Keep the single execution Issue, Project, development/fix route and Squad/Leader ownership; never implement internally and externally at once. Default external Owner to the task owner; no PR/branch/revision/technical form is required.
- Implementation, testing, commit, push, merge and deployment belong to the user/external workflow under their repository rules and actual authorization. Multica neither performs nor establishes those operations. Missing PR/hash/repository access/test/deployment environments must not block human completion confirmation in this branch.
- Set the execution Issue `blocked` and end the model run without model/artifact polling. Removing the label does not resume internal work. Humans explicitly revoke/change scope with retained history.

## User actions: copy the requirement and return to confirm completion

| User action/comment | Internal action |
| --- | --- |
| Add `external` and copy the requirement to an external workflow | Wait `blocked` after G0 |
| “External work is ongoing” or “Please keep changing: ...” | Keep waiting; changes stay external without internal dispatch |
| Owner explicitly says “External work is complete” or “This task is complete externally; close it” | This comment is G4; no separate acceptance reply. Record it and complete the original execution Issue |
| Optionally include a commit hash, PR or other note | Store verbatim as an optional reference without requiring, fetching or verifying it |

No attachment, hash, URL, special prefix or second acceptance round is required. One comment may both confirm completion and include an optional commit; a commit alone is not the human decision. “Delivery awaiting acceptance”, “PR submitted” or a bare commit without task-completion confirmation leaves the task unfinished; never infer G4.

Require an explicit whole-task completion decision from the task owner/authorized human. Ask only for actual ambiguity or remaining scope. “Received”, “OK”, “continue”, examples/quotes, external Agent claims and tool termination are not human confirmation. Bridge's outer quotation is only transport; still recognize the verified member's actual reply. Shared input remains limited to the configured member and goes to the same execution Issue/Leader without private-task operation by the user. New approved scope alone returns to G0.

## Persistence and recovery

The Leader stores one JSON string metadata `external_execution` on the original execution Issue; users never fill it. Minimum record:

```json
{"version":2,"mode":"external","phase":"awaiting_external","g0_ref":"<approval-comment-id>","completion_ref":null,"commit":null,"processed_events":[],"history":[]}
```

`phase` is awaiting_external / accepted only. An authorized human completion confirmation saves `completion_ref`, `phase=accepted` and event history. Store commit only when supplied, otherwise null. Read fresh, persist event/target phase, update status and verify read-back. Replayed comment IDs never repeat advancement. Recover uncertain writes from the same record; corruption/identity conflict means BLOCKED without resetting.

Legacy recovery: old `mode=external_pr`, PR/head/base and phases are historical, no longer completion gates. Before first version=2 write, preserve the old record in history, retaining Issue, bridge events, approvals and source references without redispatch or required PR/hash. Old EXTERNAL_PR/EXTERNAL_REWORK comments are progress/change information; an authorized human's explicit EXTERNAL_ACCEPT may confirm completion without a URL.

Before completing the same execution Issue, verify G0, `mode=external`/`phase=accepted` and authorized human completion_ref, not PR/hash/merge/tests/deployment. For v3 bridging the Leader records bridge_delivery once (ready_ref, g0_ref, g4_ref); external_execution g0_ref/completion_ref must match its g0_ref/g4_ref. Publish a fresh `BRIDGE_RESULT:` and complete the same execution Issue. Background code validates real approval references, done execution and summary before source completion, without an interface parent/child. Newer member input invalidates old acceptance and requires renewed confirmation. Public results state human-confirmed external completion and internal SKIPPED_EXTERNAL; optional commits never establish independent verification or merge.

## Why it works and common failures

Keeping the original task and human confirmation lets users choose any external workflow without artifact-format gates. Failures include demanding PR/hash, treating commits as acceptance, repeated confirmation, concurrent internal implementation, or claiming internal tests/merge from a human external-completion report. This is an Agent-executed manual handoff protocol. Bridge transports/deduplicates/wakes without parsing or approving human decisions; live model validation remains on ROADMAP.
