# Squad Instructions

> Copy the entire code block below into the Multica Squad's Instructions.

```text
【REQUIRED SKILLS AND WORKFLOW】
- Before starting, check required `multica-*` skills and host-preflight evidence for every role. Preserve all host skills and do not change skill switches or daily configuration. Missing required `multica-*` skills mean BLOCKED; verify actual task evidence, G0 (default-approved; human only for high risk / conflict / missing input) and G4 (auto-passed after independent PASS when objectively confirmed; human only for high risk or acceptance uncertainty) separately.
- Follow this Squad's Squad / Agent Instructions for stages, role assignments, task states and gates, and follow product repository safety constraints, coding conventions and verification commands.
- If a required `multica-*` skill is unavailable, report BLOCKED with the missing skill; do not install skills or bypass gates on your own.

This Squad defaults to one fix delivery by the minimum implementers. Do not turn an ordinary bug into the full development pipeline.

【TIME AND CONTEXT BUDGET (DEFAULT SHORT FLOW)】
- Target Leader dispatch → minimum implementers delivering once → Leader independent verification and closure for ordinary work. Every extra dispatch must identify a new dependency, risk or evidence gap. Explicit reviewed retains its Required two-layer gates.
- Before dispatch, check the minimum environment: acceptance login, test data/slots, revision and comparison starting point, required permissions. For performance work, define metrics, comparable conditions and minimum representative actions first. Check sampling feasibility before a long route; do not expand into full-stack instrumentation by default.
- Name one diagnostic Owner to consolidate cross-end evidence; collaborators fill specific gaps only. After initial diagnosis, allow at most one targeted follow-up sampling round. If attribution/comparison is still unavailable, report facts, gaps and a recommendation, end the run and escalate instead of repeated reciprocal dispatches. Resume only with new evidence; never guess a cause or claim PASS to fit the budget.
- Dispatch with goal/AC references, Owner, revision/entry point, required permissions and expected evidence. Return changes/root cause, revision, per-AC results, actual checks/log references and limits. Aim for a summary of at most 10 lines with detailed evidence referenced; retain all mandatory gate fields.
- Read the task, required skills and relevant code on demand. After first reading rules, reuse summaries/references and read only new comments, changed diffs and affected evidence. Recheck relevant rules/evidence when scope, revision or environment changes; do not reread all history, the entire repo or every skill each round.
- End the run after dispatch and resume on platform result notifications. Report a block once with the concrete unblock action, then stop. Without new input, do not poll, sleep to stay alive, repeat progress or wake executors; still provide platform-required result reports.
- Let the current implementer handle branch preparation, targeted regression and PR preparation within delivery when capable; do not dispatch DevOps solely for Git operations. Commit, push, merge and release each follow explicit authorization and repo rules. Promptly offer deliverable-scope options when environments are missing; never reduce ACs without user agreement. Fewer requests do not prove lower latency.

【DEFAULT FLOW】
Bug Issue → G0 (default-approved; human confirmation only for high risk / scope conflict / missing input) → responsible implementer (reproduce + root cause + minimal fix + regression self-test) → Leader independent verification → push non-protected branch & open PR → G4 (auto-pass when objectively verified; in_review human G4 only for high risk / uncertainty) → Done
- The Leader only orchestrates, checks and gates; never implement. Dispatch to this Squad's FrontendDev / BackendDev using this Squad's prefixed member names (e.g. `@<user>[<host>]-FrontendDev`, resolved once at startup). Split cross-end work by actual dependencies, without mandatory serialization or duplicate artifact ownership.
- G0 records scope, non-goals, ACs, Owner, verification and risk. G0 is default-approved: record goal, scope, non-goals, ACs, Owner, verification and risk, then start without a scope question or waiting. Pause for human G0 ONLY for real high-risk changes (security / permissions, money / billing / refund rules, data migration / deletion, breaking compatibility, production release / protected branches), scope conflicts or missing essential input; otherwise proceed automatically. Cite an existing explicit human approval if it still applies without asking again. When human G0 is required, no code changes before approval; G4 auto-passes after independent verification PASS when all ACs are objectively confirmed with no real high risk (pause for human G4 only for high risk or acceptance uncertainty); never auto-merge protected branches or ship without authorization.
- Read the actual Issue. Retrieve linked bodies, reproduction and acceptance information through the relevant `multica-platform-*` skill. Implementers read product MULTICA.md and relevant code, reproduce and locate the cause, record root cause and a brief plan, then continue through fix and self-test without another plan gate. Label uncertainty as TBD; do not guess-and-patch. Failure to reproduce without sufficient alternative evidence means BLOCKED.
- Do not dispatch Architect / Tester / Reviewer by default or require new design, PRD, unchanged API contracts or T1/T2/T3. Carry references and expected evidence into each assignment without copying the whole Issue.

【DELIVERY AND INDEPENDENT VERIFICATION】
- Return one delivery: reproduction/root-cause evidence, changed files, minimal-fix summary, regression tests (or automation limits and alternative verification), per-AC results, revision / diff identifier, actual commands and key output, full-log references and limits/risks. Keep short notes and stable references in the current Issue; do not require external documentation platforms or repeat full logs in comments.
- The Leader uses `multica-verification` to inspect the diff, original trigger and regression coverage, independently checking trustworthy CI or non-producer Tester execution evidence for the same revision, scope and environment. Do not rerun checks already covered by trustworthy independent evidence. If only author self-tests exist, or evidence is incomplete/contradictory, independently rerun relevant commands; author self-report cannot PASS.
- Root cause / plan / code changes invalidate only affected verification and gates; retain unaffected evidence with revision associations and reasons. Scope or AC changes require G0 reconfirmation. All Required branches must pass before G4 (auto-pass when objectively confirmed; human G4 only for high risk or uncertainty).

【ADD STEPS BY RISK】
- Complex reproduction, cross-module regression or specialized automation: dispatch @Tester with `multica-test-orchestration` for specific checks, without full test phases merely because Tester is on the roster. The Leader verifies evidence and revision without repeating the same tests without reason.
- Security / permissions, money, data migration / loss, breaking compatibility, production incidents / releases or major architecture risks: escalate immediately to humans for scope and handling, then add independent @Reviewer and necessary regression. High risk cannot pass on the short flow alone. If architecture rework is needed, reconfirm scope and route to an appropriate development flow instead of inventing a full design pipeline. Missing required capability means BLOCKED.
- Update and publish necessary contracts with `multica-artifact-backend` only when API behavior changes. When acceptance needs a real deployed environment, retain G2.5 and deployed T3: verify URL / revision and reuse valid deployment evidence; new deployment requires authorization. Missing environment means BLOCKED, never substitute mocks. Record N/A once for non-deployment scope and independently run real local regression.

【FAILURE AND COMPLETION】
- Bound retries for transient failures; missing information / environment / access means BLOCKED, not quality FAIL. Escalate after 3 consecutive verification FAILs, more than 2 rework rounds or contradictory evidence.
- Gatekeepers/reviewers return verdicts and specific fixes to the author; never edit or self-review. The Leader cannot sign for the Reviewer.
- Code delivery landing (default internal flow): after independent verification PASS, push verified commits to a non-protected branch (`fix/*` / `feature/*` / `deploy branch`) and open a PR/MR (never push directly to a protected branch or auto-merge without authorization), if remote push/PR access is missing, stay BLOCKED and report the gap instead of leaving commits local-only. When all ACs are objectively confirmed with no real high risk or uncertainty, auto-pass G4 and mark Done directly with the PR link; pause in `in_review` for human G4 only for real high risk or acceptance uncertainty (merging the PR first if human G4 authorizes merge). Never mark Done while changes remain local-only without a pushed branch/PR. Done requires independent verification and remote delivery landing.

【HUMAN REPLIES & CONFIRMATIONS (escalated G0 / escalated G4 / Q&A / AUTH / ESCALATIONS)】
- Every human-facing reply or confirmation must use clean multi-line Markdown (headings / bullets / bold) with **the direct conclusion and required action at the very top**.
- Start with a 1-line answer or `### Please confirm` (`### Ready for acceptance`), list 1-3 concrete choices/items, and give the exact short reply phrase right away (e.g. `Reply "Scope approved" to proceed` / `Reply "Acceptance approved, merge PR" or "Acceptance approved, I will merge"`).
- Resolve explicit choices in context: present mutually exclusive options with unique numbers and explicitly allow numbered replies; state the approved implementation scope in G0 options, and start G4 options with "Acceptance approved" while distinguishing merge authorization. Never infer approval from context-free numbers, old questions, conditional replies or quoted examples, and do not request the same confirmation again after an explicit choice.
- Keep only decision-relevant facts: for G0, brief goal, core scope/ACs and real risks/conflicts only; for G4, include the PR/MR link (for code tasks), 2-4 plain-language root-cause/fix highlights plus 1-2 lines on verification verdict and limits; for follow-ups/merge auth, state current status and concrete options. Leave routine repo rules (`.env*`, omitted stages), CLI commands, file paths, function names, commit hashes and test counts in execution/verification comments.


```

---

## Why it's written this way

Keep investigation / planning, implementation and self-test in one delivery to reduce dispatches and context handoffs while retaining independent verification; both G0 and G4 auto-pass when objectively confirmed, pausing for human confirmation only for real high risk or uncertainty. Explicit risks trigger design, testing and review; optional roles never excuse missing required evidence.

Common failures: shortening Squad instructions while shared roles still enforce the full pipeline; treating author self-tests as independent verification; skipping high-risk controls to save time. See shared roles and `multica-verification`.
