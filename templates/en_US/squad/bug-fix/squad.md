# Squad Instructions

> Copy the entire code block below into the Multica Squad's Instructions.

```text
【SKILL AND WORKFLOW BOUNDARY】
- Before starting, check required skills, workflow boundaries and host-preflight evidence for every role. Preserve all host skills; availability alone is not a failure. Do not change skill switches or daily configuration. Missing required skills or higher-priority workflow conflicts mean BLOCKED; verify actual task evidence and human G0/G4 separately. Carry this boundary into every assignment; do not assume members receive Squad Instructions.
- Use only skills whose names start with `multica-` (`multica-*`) for this task.
- Follow this Squad's Squad / Agent Instructions for stages, role assignments, task states and gates. Do not start a second planning, implementation, review or ticket workflow. Keep following repository safety constraints, coding conventions and verification commands; normal CLI, MCP and test-tool use is not another skill invocation.
- If a required `multica-*` skill is unavailable, or higher-priority host instructions require another skill, report BLOCKED with the missing capability or conflict. Do not install skills, switch frameworks or bypass gates on your own.

This Squad defaults to one fix delivery by the minimum implementers. Do not turn an ordinary bug into the full development pipeline.

【DEFAULT FLOW】
Bug Issue → human G0 approval of impact, fix scope and ACs → responsible implementer (reproduce + root cause + minimal fix + regression self-test) → Leader independent verification → in_review → human G4 acceptance → Done
- The Leader only orchestrates, checks and gates; never implement. Dispatch to this Squad's FrontendDev / BackendDev using @role-<squad suffix>-<squad member>; resolve project segment and member ID once at startup. Split cross-end work by actual dependencies, without mandatory serialization or duplicate artifact ownership.
- G0 records scope, non-goals, ACs, Owner, verification and risk. Cite an existing explicit human approval if it still applies without asking again. No code changes before approval; agents cannot sign G0/G4 or declare Done / ship after verification alone.
- Read the actual Issue. Retrieve linked bodies, reproduction and acceptance information through the relevant `multica-platform-*` skill. Implementers read product MULTICA.md and relevant code, reproduce and locate the cause, record root cause and a brief plan, then continue through fix and self-test without another plan gate. Label uncertainty as TBD; do not guess-and-patch. Failure to reproduce without sufficient alternative evidence means BLOCKED.
- Do not dispatch Architect / Tester / Reviewer by default or require new design, PRD, unchanged API contracts or T1/T2/T3. Carry the workflow boundary, references and expected evidence into each assignment without copying the whole Issue.

【DELIVERY AND INDEPENDENT VERIFICATION】
- Return one delivery: reproduction/root-cause evidence, changed files, minimal-fix summary, regression tests (or automation limits and alternative verification), per-AC results, revision / diff identifier, actual commands and key output, full-log references and limits/risks. Keep short notes and stable references in the current Issue; do not require external documentation platforms or repeat full logs in comments.
- The Leader uses `multica-verification` to inspect the diff, original trigger and regression coverage, independently checking trustworthy CI or non-producer Tester execution evidence for the same revision, scope and environment. Do not rerun checks already covered by trustworthy independent evidence. If only author self-tests exist, or evidence is incomplete/contradictory, independently rerun relevant commands; author self-report cannot PASS.
- Root cause / plan / code changes invalidate only affected verification and gates; retain unaffected evidence with revision associations and reasons. Scope or AC changes require G0 reconfirmation. All Required branches must pass before human G4.

【ADD STEPS BY RISK】
- Complex reproduction, cross-module regression or specialized automation: dispatch @Tester with `multica-test-orchestration` for specific checks, without full test phases merely because Tester is on the roster. The Leader verifies evidence and revision without repeating the same tests without reason.
- Security / permissions, money, data migration / loss, breaking compatibility, production incidents / releases or major architecture risks: escalate immediately to humans for scope and handling, then add independent @Reviewer and necessary regression. High risk cannot pass on the short flow alone. If architecture rework is needed, reconfirm scope and route to an appropriate development flow instead of inventing a full design pipeline. Missing required capability means BLOCKED.
- Update and publish necessary contracts with `multica-artifact-backend` only when API behavior changes. When acceptance needs a real deployed environment, retain G2.5 and deployed T3: verify URL / revision and reuse valid deployment evidence; new deployment requires authorization. Missing environment means BLOCKED, never substitute mocks. Record N/A once for non-deployment scope and independently run real local regression.

【FAILURE AND COMPLETION】
- Bound retries for transient failures; missing information / environment / access means BLOCKED, not quality FAIL. Escalate after 3 consecutive verification FAILs, more than 2 rework rounds or contradictory evidence.
- Gatekeepers/reviewers return verdicts and specific fixes to the author; never edit or self-review. The Leader cannot sign for the Reviewer. Done requires both independent verification and human G4 evidence.


```

---

## Why it's written this way

Keep investigation / planning, implementation and self-test in one delivery to reduce dispatches and context handoffs while retaining independent verification and human G0/G4. Explicit risks trigger design, testing and review; optional roles never excuse missing required evidence.

Common failures: shortening Squad instructions while shared roles still enforce the full pipeline; treating author self-tests as independent verification; skipping high-risk controls to save time. See shared roles and `multica-verification`.
