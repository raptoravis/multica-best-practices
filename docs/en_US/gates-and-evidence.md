# Gates and Evidence

The most common way multi-agent collaboration falls apart: **an agent says "done", but nobody knows whether it's actually true.**

Completion requires evidence and non-producer gating; reduce intermediate handoffs by default and add checks by risk.

## What is a gate

Default software-development / bug-fix use a short flow that runs straight through without interrupting humans unless truly necessary: G0 default-approved (human only for high risk / conflict / missing input) → one delivery by minimum implementers → Leader independent verification → push non-protected branch, open PR & verify required remote CI green (prefer a short bounded wait; do not register long-timeout PR event wakeups when the platform has not synced the PR) → Leader directly auto-merges non-high-risk non-production integration-branch PRs (e.g. `dev`, never blocking on interactive PR guides or post-merge downstream deployment re-checks) → G4 (auto-pass Done once all ACs close; merge first then continue post-deployment re-checks if needed; `in_review` human G4 only for high risk / production main branches / hard remote branch-protection blocks / fix uncertainty). A gate label does not require another agent session.

Pre-merge verification may PASS only for an explicitly listed pre-merge scope: code, relevant regressions and required reviews need independent evidence. Only ACs requiring the post-merge integrated revision (by default the synchronized local dev snapshot) remain pending, each with its dependency reason, Owner, target environment / revision and resumption trigger; never label them PASS or N/A. Other evidence gaps remain FAIL / BLOCKED and cannot be deferred this way. A pre-merge scope PASS is not whole-Issue acceptance PASS; G4 / Done still requires every AC to close.

Acceptance confirmation rule: once the Tester confirms per-AC PASS within the assigned acceptance scope using actual execution evidence, automatically report to the Leader and advance required next steps without asking a human whether to approve or continue. The Leader checks reusable independent evidence; reviewed automatically continues Required professional review. Once every AC, required gate and delivery condition closes, auto-pass G4 / Done instead of waiting for a human because of the G4 label. Definite FAIL returns automatically to the original author for repair and re-verification; transient environment blocks follow bounded recovery. Pause for human confirmation only when missing evidence, contradictory results, subjective acceptance uncertainty or essential input that cannot be obtained automatically prevents confirming acceptance. List concrete doubts and decisions once; no explicit reply means no approval. This rule governs acceptance confirmation; independent merge / release permissions still apply. Reuse applicable existing authorization without adding another acceptance confirmation.

Default acceptance uses a local dev snapshot: local changes and self-tests → independent pre-merge verification → commit / push a non-protected branch and open a PR → required CI green → merge into `dev` → online dev deploys a revision containing the merge SHA → immediately fetch and synchronize local dev, pinning an acceptance SHA → non-producer executes ACs locally → G4 / Done. Online dev supplies revision readiness only, not the default acceptance environment; do not wait for continuous health or for merges to stop, and do not restart local acceptance whenever online dev advances. Synchronize a clean directory by fast-forward; preserve dirty / diverged work and use an isolated snapshot instead of reset / clean / force-push. Record the merge SHA, online deployed SHA and local acceptance SHA, verifying that the local snapshot contains the fix. After merging, the Leader registers and reads back a resumable wait: trusted deployment notifications first, otherwise revision checks every 5 minutes, at most 12 times within 1 hour, plus a deadline guard. Keep normal waiting in progress and silently check in without changes; on readiness close the wait and automatically synchronize for acceptance. Actually hand off repairable deployment failures and continue within existing authorization. Missing essential evidence / permissions, failures without automatic recovery or an expired wait mean BLOCKED. Perform online dev / test / sit or deployed T3 acceptance only when explicitly required by the user / product. Local results are not online deployed evidence; reviewed retains Required artifact two-layer gates. Follow `multica-verification` for synchronization, version pinning and recovery.

| Gate | When needed | Decision |
| --- | --- | --- |
| G0 | Every task; default-approved: the Leader records goal, scope, non-goals, ACs, Owner, verification and risk, then proceeds | Human confirms only for real high-risk changes, scope conflicts or missing essential input; cite applicable existing explicit human approval |
| G1 | Risk or dependencies require a separate plan / contract | Necessary plan covers constraints and ACs; add independent Reviewer by risk |
| G2 | Implementation delivery | Leader checks diff and implementation evidence |
| G2.5 | Acceptance needs a real deployed environment | Reachable same-revision URL and deployment evidence; BLOCKED if missing |
| G3 | Acceptance evidence | Leader checks per-AC evidence, by default together with G2; local regression needs no deployment |
| G4 | Every delivery | For non-high-risk non-production integration branches (e.g. `dev`), the Leader directly auto-merges the PR and verifies the remote merge commit SHA once independent verification PASSes and required remote CI is all green with no conflicts (never block merging on interactive PR guides or post-merge downstream deployment re-checks): auto-pass Done once all ACs close, or merge first then continue downstream deployment verification; enter `in_review` for human acceptance only on high risk, production main branches, hard branch-protection/permission blocks, or uncertainty about the fix itself; never mark Done while CI is pending/failed or the PR is unmerged; agents cannot sign an escalated human G4 or merge/ship production branches without authorization |

Gate only Required work. Do not create artifacts or per-role N/A round trips for unused roles; record omitted steps and reasons once at G0. Security / permissions, money, data migration / loss, breaking compatibility, production incidents / releases and major architecture risks escalate to humans first, then add necessary design, independent review and regression. Missing required capability means BLOCKED. Explicitly selected reviewed retains its two-layer gates.

## The gatekeeping action: the multica-verification skill

- The Leader does not implement; independently inspect diff and per-AC evidence, never PASS from author self-report.
- Check revision, scope, environment and log provenance of trustworthy CI or non-producer Tester execution records. Do not repeat covered checks. With author-only self-tests, missing independent evidence, contradictions or gaps, independently rerun relevant commands.
- Tester-produced cases still need a non-producer to check coverage and evidence; another role saying PASS is not itself independence.
- Changes invalidate affected evidence only, which must be rechecked. Record revision-based reasons that unaffected evidence still applies. Scope / AC changes return to G0. Independent PASS auto-passes G4 when objectively confirmed with no high risk; wait for human G4 only for real high risk or acceptance uncertainty.

## Verification and review are two different kinds of checks

| | Verification | Review |
| --- | --- | --- |
| Question asked | Is the artifact acceptable? Is there evidence? | Is the design / change acceptable from a business standpoint? |
| How it's judged | Objectively decidable: command output, item-by-item mapping | Subjective judgment: business intent, risk, maintainability |
| Who runs it | Leader (multica-verification skill) / CI | Reviewer (independent role) / Human |

Verification can be standardized into a Skill and machine-run; review must be done by an independent person with a business perspective.

## Two-layer gate: generic gate + professional artifact review

This section applies only to explicitly selected software-development-reviewed: enabled regular artifacts pass Leader verification and then dedicated professional review; DevOps is the exception. Default development / fix Squads use the short flow and risk triggers above without automatically applying per-artifact two-layer loops.

### Why two layers

The generic gate answers "**is it correct?**" — does the artifact meet acceptance criteria, is the process complete. That's process-layer assurance; it doesn't judge professional depth. But that's not enough alone: a frontend implementation that "meets AC" may have only ineffective unit tests; a test report that "passes acceptance" may cover low-risk paths while missing a critical branch. These **professional-quality issues** need an independent reviewer in the relevant domain.

The professional artifact review answers "**is it professional?**" — a professional analysis of the artifact itself (is the design sound, are unit tests sufficient, are cases/coverage adequate) against requirements, upstream artifacts, and references.

### How the two layers run (fixed order)

```text
Producing role finishes artifact
  → Layer 1 Generic gate (Leader-triggered): multica-verification skill re-checks acceptance/process (only "correct?")
  → if PASS:
      Layer 2 Professional review (dedicated Reviewer-triggered): multica-review-* skill for professional analysis (only "professional?")
        → if PASS: artifact released, advance to next stage
        → if FAIL: dedicated Reviewer outputs conclusion + fix list, reports to Leader
             → Leader dispatches the producing role to fix
             → after changes, reverify affected evidence, then re-review by the same dedicated Reviewer
             → max 3 rounds; still FAIL at round 3 → escalate to human
  → if FAIL: return to author, counted as generic-gate FAIL (3 consecutive → escalate to human)
```

Either layer FAIL returns; professional-review rounds and generic-gate FAIL rounds are **counted independently but share the "3-strike cap"** — either layer hitting 3 unresolved strikes escalates to human.

### Role → dedicated Reviewer mapping (reviewed variant)

| Producing role | Dedicated Reviewer | Review skill | Review focus |
| --- | --- | --- | --- |
| @ProductManager (PRD) | @ProductReviewer | multica-review-product | scope/goal/acceptance clear & testable, no missing critical constraints |
| @Architect (design) | @ArchReviewer | multica-review-architect | soundness, extensibility, acceptance alignment, tech risk |
| @Designer (UI) | @DesignReviewer | multica-review-designer | interaction soundness, accessibility, design-system/acceptance consistency |
| @FrontendDev (frontend) | @FrontendReviewer | multica-review-frontend | fit to UI/API contract, component quality, unit tests reasonable & sufficient |
| @BackendDev (backend + API contract) | @BackendReviewer | multica-review-backend | contract quality, design fit, error handling, unit tests reasonable & sufficient |
| @Tester (cases / report) | @TestReviewer | multica-review-test | coverage depth, coverage doc reasonableness, line-by-line acceptance mapping |

> Leader and DevOps get **no** dedicated Reviewer: Leader is orchestrator (gate + review would be same-party / non-independent); DevOps artifact is a deploy URL already covered by CI hard gate. All other regular producing roles are covered.

### Three hard constraints (same as single-layer, stricter)

1. **Dedicated Reviewer doesn't modify on the author's behalf**: only outputs conclusion + fix list and reports to the Leader; the Leader dispatches the producing role to fix. This separates "review power" from "modify power", and advancement stays with the Leader.
2. **Reviewer verdicts do not replace generic verification**: the Leader independently checks evidence or reruns gaps with multica-verification. Reviewer PASS alone cannot release the artifact; trustworthy covered checks need no duplicate execution.
3. **Dedicated Reviewer and producer are independent**: the same artifact's re-review must be by the same dedicated Reviewer, keeping review criteria continuous; never let the producer review themselves, nor let the Leader both gatekeep and do professional review.

### When to use the reviewed variant

- You need more than "the process completed" — you need artifacts that are themselves professional and defensible.
- The team holds a high professional bar for architecture design, UI, requirements, frontend/backend implementation, and test artifacts.
- You want professional review opinions **independent of the implementer**, unified and dispatched by the Leader in a fix-and-re-review loop.

Use default software-development for the short flow. Explicitly select reviewed when enabled formal artifacts need two layers; confirm its required roles and evidence.

## What counts as evidence

"Done" has no evidentiary value. Valuable evidence:

- List of changed files (git diff summary)
- Actual commands + key output, revision / environment and stable full-log references (retain raw logs without repeating them)
- Item-by-item mapping to acceptance criteria (each criterion → the test or check covering it)
- Test / check results
- Known limitations and risks

## How to prevent "author self-certification"

The rule is simple: **don't let the person who did the work judge whether the work is acceptable.**

- Implementers don't pass themselves
- Gatekeeping is done by the Leader rerunning the multica-verification skill (or citing the CI verdict), not by citing the implementer's description
- The gatekeeper independently reruns checks lacking trustworthy independent evidence or coverage; reuse covered checks after inspecting evidence

## Soft gates (agent world) vs. hard gates (CI)

LLM instructions are guidance, not a safety boundary. **Rules that must be obeyed live outside the LLM:**

```text
Tests / Lint / Build / CI / branch protection / PR approval
```

- **Soft gate**: the Leader gatekeeps inside the Squad with the multica-verification skill (G1–G3), constrained by instructions and evidence — good for getting started, no CI, or an exploration phase.
- **Hard gate**: unforgeable checks produced by CI (deployment templates and practices live in the `multica-artifact-cicd-sync` skill: `templates/en_US/skills/devops/multica-artifact-cicd-sync/`). When you need results more trustworthy than manual checks, hand the critical gates to CI — the gate issuer must be a different party from the gated.

Soft and hard gates are **two execution environments of the same verification function**: the Skill in the agent world and CI in the engineering world. If it can run in CI, run it in CI.

Don't rely on "the agent was asked not to do this."

## A full walkthrough of a real requirement

For a CSV export missing-row bug that reuses existing APIs:

1. G0 is default-approved for scope and ACs; human confirms only for high risk / scope conflict / missing input (cite still-applicable prior approval).
2. BackendDev completes reproduction, root cause, brief plan, minimal fix and regression self-tests in one assignment, returning diff / revision and evidence without a new unchanged-interface contract.
3. The Leader independently inspects trustworthy same-revision CI or reruns relevant regression, mapping implementation / acceptance verdicts to ACs without full T1/T2/T3 dispatches.
4. After independent verification passes, the non-protected branch/PR is open, and all required remote CI checks on the current PR HEAD are green with no merge conflicts: when all ACs are objectively confirmed with no real high risk and the PR targets a non-production integration branch (e.g. `dev`), auto-pass G4 and auto-merge the PR, verify the remote merge commit SHA, then mark Done (if branch protection, missing permissions or required human review blocks auto-merge, move to `in_review` for human approval/merge). If permission / data-leak risks, a production main branch target (e.g. `main`), or acceptance uncertainty emerge, escalate to humans, add independent review and targeted checks, and pause in `in_review` after CI is green for human G4 acceptance and merge authorization.

Recheck affected work only after changes; retain revision-based reasons for unaffected evidence. Scope / AC changes require G0 reconfirmation. Deployed acceptance still requires G2.5, never local-mock substitution.

### Gate verdict values

A gate verdict isn't just PASS / FAIL; use these four values:

- **APPROVED**: the artifact stands; open the downstream.
- **APPROVED_NA (not applicable but passed)**: the artifact is confirmed out of scope (e.g. design when "no design"), the branch is treated as passed, **no artifact is produced**, and the downstream follows the "no such artifact" branch. Note its downstream differs from a normal APPROVED — the Leader must state that difference in the routing map; don't conflate the two.
- **REJECTED**: return to the original author with the blocking issue, locating evidence, owner, and verifiable pass condition; never vague notes like "keep optimizing".
- **BLOCKED**: waiting on missing info / dependency; not a pass; never pass it via "environment issue".

### Join gates (parallel branches)

When multiple artifacts advance in parallel and join at one gate (default G2 joins Required implementation and G3 joins Required acceptance evidence; reviewed labels follow its Squad), that gate requires **every Required branch APPROVED to open the downstream**; if any branch is REJECTED, only that branch is returned and the join stays closed. The gatekeeper judges each branch independently and doesn't vouch for a failed branch.

### "AI-readable" discipline for requirement / design artifacts

Requirements and product docs are not only for human review — downstream @Architect / @Designer / @FrontendDev / @BackendDev / @Tester use them to break down tasks. Apply the following discipline when formal requirement / design artifacts are required. Default small tasks need clear traceable ACs and necessary facts without mandatory full numbering or new documents:

1. **Stable headings**: heading levels and section names in a doc are fixed, so AI can locate (e.g. "Acceptance Criteria" is always AC-, not "acceptance" today and "pass criteria" tomorrow).
2. **Stable table columns**: field tables / metric definitions use fixed column names (e.g. "field / type / required / note").
3. **Numbered rules**: business rules, acceptance criteria, and goals always use G- / FR- / BR- / AC- / KPI- / OP- / RISK- numbering; no unnumbered prose demands.
4. **Centralized open questions**: all uncertainty goes only into the OP- list, not scattered in the body pretending to be confirmed; OP- must be closed before development.
5. **Cross-linked docs**: PRD / prototype notes / metric definitions / acceptance checklist link to each other; don't rely on "that table earlier".
6. **Conflict source-of-truth**: on conflicting sources, state "which doc is authoritative"; don't leave two contradictory docs unarbitrated.
7. **Ban vague words**: no "etc. / relevant / appropriate / optimize a bit" that can't be built or accepted; requirements must be testable.
8. **Rules as text**: important rules must exist as text, not only in images / prototypes (images supplement, never the sole source).

> Violating any point → G0/G1 verdict REJECTED, naming which point is missing; don't silently pass.

### The gatekeeper doesn't edit the artifact

The gatekeeper (the Leader rerunning with multica-verification, or an independent Reviewer) only outputs a verdict and a fix list — **never edits the reviewed artifact on the author's behalf**; the orchestrator also never approves on the reviewer's behalf. This makes the "authors don't self-review" hard constraint hold at the process level.
