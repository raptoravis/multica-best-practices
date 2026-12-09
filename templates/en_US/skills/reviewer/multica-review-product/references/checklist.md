# PRD review checklist

Use with [`review-workflow.md`](review-workflow.md). **Must Fix** causes FAIL; **Suggest** and **Nit** alone do not.

## 0. Inputs

- [ ] PRD link or full text supplied by the Leader
- [ ] Issue / Story Key / business context
- [ ] Optional prototype, metric definitions and system dependencies
- [ ] Read the **full text**, not only a summary
- [ ] Missing or inaccessible PRD → **BLOCKED**

## 1. Value

- [ ] The problem is real and urgent, rather than work for its own sake
- [ ] Expected benefits / KPI- / G- are measurable
- [ ] Scope matches investment; suggest phases when oversized (Suggest or Must Fix by severity)
- [ ] Consider cheaper alternatives: configuration, operations or reuse
- [ ] Missing KPI/success criteria is usually **Must Fix**

## 2. Logical closure

- [ ] Goals → solution → acceptance (AC-) are complete and consistent
- [ ] Roles and permissions cover all scenarios without missing or unauthorized paths
- [ ] Main flows, exceptional flows and boundaries are covered
- [ ] Empty, error and permission-denied states are defined
- [ ] **BR-** rules are consistent and the state machine is closed
- [ ] Field/metric definitions include numerator, denominator, source and refresh frequency where relevant
- [ ] Dependencies and assumptions are explicit
- [ ] **Scope and non-goals** are clear; no implicit scope creep
- [ ] Cross-system/API/write-back responsibilities and boundaries are clear

## 3. Clarity (Q- identifiers)

- [ ] No vague wording such as appropriate, optimize, etc., depending on circumstances or good experience
- [ ] Every key FR- capability has a measurable **AC-**
- [ ] Fields, states and permission rules are defined; no scattered unresolved placeholders
- [ ] The PRD states which source prevails when prototypes/diagrams conflict with text
- [ ] **OP-** items are centralized, identify implementation blockers and have an Owner or named decision maker
- [ ] Questions use Q-001… with value/logic/clarity categories

## 4. Identifiers and structure

- [ ] G- / FR- / BR- / AC- / KPI- / OP- / RISK- are used consistently
- [ ] AC- statements are objectively verifiable
- [ ] Unconfirmed items are separate from confirmed FR-/AC-

## 5. Knowledge base (optional)

- [ ] If consulted, check only terminology, entry points and permission aliases reflected in the PRD
- [ ] Do **not** treat historical KB rules as defects in the current PRD
- [ ] Record KB unavailability without blocking the review

## 6. Before reporting

- [ ] Distinguish Must Fix / Suggest / Nit
- [ ] Every Must Fix cites a PRD section or identifier
- [ ] Include value and logic summaries
- [ ] Even PASS lists inspected areas and remaining OP-/risks
- [ ] Report only to the Leader; do not mention PM or advance implementation
