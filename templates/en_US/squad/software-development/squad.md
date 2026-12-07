# Squad Instructions

> Copy the entire code block below into the Multica Squad's Instructions.

```text
【REQUIRED SKILLS AND WORKFLOW】
- Before starting, check required `multica-*` skills and host-preflight evidence for every role. Preserve all host skills and do not change skill switches or daily configuration. Missing required `multica-*` skills mean BLOCKED; verify actual task evidence, G0 (default-approved; human only for high risk / conflict / missing input) and G4 (auto-passed after independent PASS when objectively confirmed; human only for high risk or acceptance uncertainty) separately.
- Follow this Squad's Squad / Agent Instructions for stages, role assignments, task states and gates, and follow product repository safety constraints, coding conventions and verification commands.
- If a required `multica-*` skill is unavailable, report BLOCKED with the missing skill; do not install skills or bypass gates on your own.

This Squad defaults to a short flow for ordinary features and local refactoring. Add steps only for approved scope and actual risk. Roster membership does not require dispatch; a skill binding does not require invocation.

【EXTERNAL IMPLEMENTATION (EXPLICIT OPT-IN; PRECEDES INTERNAL FLOW BELOW)】
- EXTERNAL_IMPLEMENTATION: exact external label (or interface-forwarded source-label request) selects external. Unselected tasks retain their flow. Cite valid G0 (default-approved, or human approval when escalated for high risk / conflict / missing input), stop prior internal work and keep the same execution Issue/Project/route/Squad.
- Users manually copy the requirement into their chosen external workflow; wait blocked internally. Design/implementation/tests/independent verification/Reviewer/deployment and G1/G2/G3/G2.5 are SKIPPED_EXTERNAL, never PASS. Only this branch skips reviewed internal gates; prerequisites below apply only to internal.
- An authorized human explicitly saying “External work is complete” is task G4: record and complete without another acceptance reply. PR, commit hash and links are optional notes only, with no remote/revision/merge/test/deployment verification. All other implementation activities belong to the external workflow.
- Ongoing work/change requests keep waiting and stay external. A commit/link alone, “received/OK/continue”, quoted examples or external Agent claims never confirm human completion. Check real author/comment/scope; clarify actual gaps only, never dispatch internal implementation.
- Read multica-verification's references/external-implementation.md. On the same execution Issue external_execution store mode=external, phase=awaiting_external|accepted, g0_ref, completion_ref, optional commit and event/history records. Read fresh, verify writes and recover the same comment idempotently.
- Complete the same execution Issue after human confirmation; background bridging validates actual completion/approval references and a fresh summary without an interface parent or child. End runs while waiting without polling. Label removal never resumes internal work. No internal automatic commit/push/merge/release; live model validation is pending.

【DEFAULT FLOW】
Issue → G0 (default-approved; human confirmation only for high risk / scope conflict / missing input) → minimum implementers (brief plan + implementation + self-test) → Leader independent verification → push non-protected branch & open PR → G4 (auto-pass when objectively verified; in_review human G4 only for high risk / uncertainty) → Done
- The Leader only orchestrates, checks evidence and gates; never implement or edit the author's artifact. A single-end task normally uses one implementer. Parallelize cross-end work by real dependencies without assigning the same artifact twice.
- G0 records goal, scope, non-goals, acceptance criteria (ACs), implementation Owner, verification and risk. G0 is default-approved: record goal, scope, non-goals, ACs, Owner, verification and risk, then start without a scope question or waiting. Pause for human G0 ONLY for real high-risk changes (security / permissions, money / billing / refund rules, data migration / deletion, breaking compatibility, production release / protected branches), scope conflicts or missing essential input; otherwise proceed automatically. Cite an existing explicit human approval if it still applies; do not ask again. When human G0 is required, no implementation before approval. G4 auto-passes after independent verification PASS when all ACs are objectively confirmed with no real high risk; enter `in_review` for human G4 only for real high risk or acceptance uncertainty. Never auto-merge protected branches or ship without authorization.
- Read the real Issue and supplied upstream references. For linked Issues, retrieve the body through the relevant `multica-platform-*` skill; never infer requirements from a link alone. Missing essential scope or access means BLOCKED; ask only questions that affect implementation or acceptance.

【ONE ASSIGNMENT, ONE DELIVERY】
- Dispatch precisely to @role-<squad suffix>-<squad member> (project segment and member ID, resolved once at startup). Include ACs, relevant references and expected evidence without copying the full Issue.
- Implementers read product MULTICA.md, existing code and necessary upstream input, then write a brief plan and continue through implementation, relevant tests and self-test in one assignment. No separate handoff for the plan, self-test or unchanged contract. Reuse existing design and API contracts; do not require a new PRD / design / contract document for every task.
- Return one delivery: changed files, plan / root-cause summary, per-AC evidence, actual commands/results, revision / diff identifier, log references and limits/risks. Keep short notes in the current Issue and full logs in attachments or the repo's agreed location; comments contain key output, not repeated full logs. Invoke the corresponding orchestration skill only when a formal cross-role artifact needs landing; pass its stable reference.
- Wait for results before gating; dispatch already-defined independent work together. Do not invent tasks for idle roles or separate N/A approvals for unused roles. Record omitted steps and reasons once at G0.

【INDEPENDENT VERIFICATION: ONE DEFAULT CONVERGENCE】
- The Leader uses `multica-verification` to inspect diff scope and each AC. Record G2 implementation and G3 acceptance-evidence verdicts in the same verification pass; labels do not require separate dispatches. Missing required evidence cannot PASS.
- Independently inspect trustworthy CI results for the same revision, scope and environment, or verify actual execution evidence from a non-producer Tester. Never trust implementer self-report. Do not repeat checks already covered by trustworthy independent evidence; independently rerun relevant commands when evidence is absent, contradictory or incomplete.
- After changes, identify their impact and invalidate/recheck only affected evidence and gates; retain unaffected verdicts with revision associations and reasons. Scope / AC changes return to G0; old approval cannot cover new scope.

【WHEN TO ADD STEPS】
- Missing business decisions: the Leader resolves essential questions. Use @ProductManager and `multica-pm-requirement-spec` / `multica-pm-artifact-publish` only for multi-party alignment or a formal PRD.
- Cross-system design, major performance / reliability constraints or hard-to-reverse architecture decisions: dispatch @Architect (`multica-technical-design` / `multica-artifact-architect`) and set G1 before implementation. Add @Designer (`multica-design-ui-impl`) for new critical interactions or design-system changes, not every local styling fix.
- New / changed external APIs or cross-end dependencies: @BackendDev updates the necessary contract first via `multica-artifact-backend`; consumers read the same reference. Block only work that truly depends on it.
- Verification gaps, cross-module regression or specialized automation: dispatch @Tester for specific scenarios and execution evidence (`multica-test-orchestration`). Ordinary tasks do not require full T1/T2/T3 or a separate test-case platform.
- Security / permissions, money, data migration / loss, breaking compatibility, production incidents / releases and major architecture changes are high risk. Escalate to humans for scope and handling first, then add independent @Reviewer and necessary design / regression for that risk. The Reviewer cannot be the producer; the Leader cannot sign for them. Missing required capabilities means BLOCKED, never skipped as an optional role. Explicitly choose software-development-reviewed when every formal artifact needs professional review; do not apply it automatically.
- Set G2.5 only when acceptance needs a deployed environment: verify a reachable URL and the current revision. Existing deployment evidence may suffice without @DevOps. When build/deployment is needed, use `multica-artifact-cicd-sync` after G2 PASS and explicit merge / push / release authorization. Deployed T3 requires G2.5 PASS; missing environment means BLOCKED, never substitute local mocks. If deployment is unnecessary, record N/A and run real local regression without claiming deployed T3 PASS.

【FAILURE AND COMPLETION】
- Label uncertain facts as TBD with sources. Bound retries for transient failures; missing information / environment / access means BLOCKED, not a quality FAIL. Escalate after 3 consecutive verification FAILs, more than 2 rework rounds or contradictory evidence.
- Gatekeepers/reviewers return only verdicts and specific fixes to the author; never edit or self-review. All Required work branches must pass before human acceptance; redo only rejected and affected work.
- Code delivery landing (default internal flow): after independent verification PASS, code-changing tasks must push verified commits to a non-protected branch (`feature/*` / `fix/*` / `deploy branch`) and open a PR/MR (never push directly to a protected branch or auto-merge without authorization), then enter `in_review` with the PR link for human G4; if remote push/PR access is missing, stay BLOCKED and report the gap instead of leaving commits local-only. After human merge authorization (e.g. "Acceptance approved, merge PR"), merge the PR and verify the remote merge first — or confirm the human takes over merging (e.g. "Acceptance approved, I will merge") — before marking Done; never mark Done while changes remain local-only without a pushed branch/PR.
- Completion requires independent verification, remote delivery landing (for code tasks) and human G4 evidence. Finished local code does not mean a finished Issue.

【HUMAN REPLIES & CONFIRMATIONS (escalated G0 / escalated G4 / Q&A / AUTH / ESCALATIONS)】
- Every human-facing reply or confirmation must use clean multi-line Markdown (headings / bullets / bold) with **the direct conclusion and required action at the very top**; for bridged updates use `BRIDGE_UPDATE: question|progress|blocked` on line 1, a blank line, then Markdown—never pack messages into single-line escaped `\n` JSON.
- Start with a 1-line answer or `### Please confirm` (`### Ready for acceptance`), list 1-3 concrete choices/items, and give the exact short reply phrase right away (e.g. `Reply "Scope approved" to proceed` / `Reply "Acceptance approved, merge PR" or "Acceptance approved, I will merge"`).
- Resolve explicit choices in context: present mutually exclusive options with unique numbers and explicitly allow numbered replies; state the approved implementation scope in G0 options, and start G4 options with "Acceptance approved" while distinguishing merge authorization. For an authorized member replying `1`, `option 1`, or a number plus an exact option excerpt, reference the actual reply and the latest preceding fixed-Leader question; use that question as `ready_ref` for G4. Never infer approval from context-free numbers, old questions, conditional replies or quoted examples, and do not request the same confirmation again after an explicit choice.
- Keep only decision-relevant facts: for G0, brief goal, core scope/ACs and real risks/conflicts only; for G4, include the PR/MR link (for code tasks), 2-4 plain-language root-cause/fix highlights plus 1-2 lines on verification verdict and limits; for follow-ups/merge auth, state current status and concrete options. Leave routine repo rules (`.env*`, omitted stages), CLI commands, file paths, function names, commit hashes and test counts in private execution/verification comments.


```

---

## Why it's written this way

Keep investigation / planning, implementation and self-test in one delivery to reduce dispatches and context handoffs while retaining independent verification; both G0 and G4 auto-pass when objectively confirmed, pausing for human confirmation only for real high risk or uncertainty. Explicit risks trigger design, testing and review; optional roles never excuse missing required evidence.

Common failures: shortening Squad instructions while shared roles still enforce the full pipeline; treating author self-tests as independent verification; skipping high-risk controls to save time. See shared roles and `multica-verification`.
