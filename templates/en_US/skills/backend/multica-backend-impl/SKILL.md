---
name: multica-backend-impl
description: Backend implementation skill—API / data model / business logic coding conventions and acceptance checklist; the preferred mount for @BackendDev.
version: 1.0.0
metadata:
  upstream:
    - multica-artifact-architect
  downstream:
    - multica-artifact-backend
    - multica-artifact-cicd-sync
---

# Backend Implementation (backend-impl)

## Task scope and minimum delivery

software-development / bug-fix default to reading product MULTICA.md, the actual Issue and relevant code, then completing a brief plan, implementation and relevant tests in one assignment. Self-contained Issues need no new external tickets. Read supplied relevant upstream and linked Issues without inventing missing PRD / design / UI / API documents. Existing design and interfaces may be referenced through code or current agreements; only genuinely ambiguous essential input means BLOCKED.

@BackendDev updates and publishes necessary contracts through `multica-artifact-backend` only for changed API behavior, returning stable references for frontend and testing. Keep ordinary delivery notes and log references in the current Issue without mandatory external platforms. Invoke only skills needed for this task, not every bound skill. Required formal artifacts or reviewed work packages retain their landing and independent professional review.

Use relevant MULTICA.md commands and required project checks. Project-mandated full suites must still pass; reuse trustworthy same-revision CI without skipping gaps. Deliver actual commands, key output, revision and full-log references without rerunning self-tests just to invoke verification. The Leader independently checks CI / non-producer evidence or reruns gaps; G0/G4 auto-pass when objectively confirmed with no high risk, escalating to human confirmation only for high risk, conflicts, or acceptance uncertainty. No merge / commit / push / publication without authorization.

## Responsibility
As @BackendDev, implement backend code within the approved Issue scope using necessary existing design; publish a contract via `multica-artifact-backend` only for changed API behavior.

## Before implementation: read upstream by task scope

Read the actual Issue / ACs, product MULTICA.md and relevant code. Supplied upstream references and linked Issues relevant to this scope must be read. Read self-contained Issues directly; retrieve linked requirements and related Issues through `multica-platform-jira`, including `linked_issues`. Read supplied relevant PRD / Confluence / Figma references; read architecture references when supplied and relevant or explicitly required, otherwise reuse existing code and agreements. Do not create JIRA tickets, PRDs or design documents merely to satisfy an upstream list.

Report BLOCKED only when essential task input is missing, inaccessible or ambiguous; the absence of a new PRD / architecture document alone is not a blocker. Inputs required by enabled reviewed work packages remain mandatory.

## Conventions
- Follow the existing module/package layout, or the approved architecture published via `multica-artifact-architect` when required.
- API contracts (path/params/response) must match the design exactly.
- Business logic must cover the AC-derived edge cases.

## Acceptance checklist
- [ ] API contract matches design (no silent field changes)
- [ ] Data model migration is reversible
- [ ] Error codes/responses are documented
- [ ] Unit tests cover core logic

## Flow
1. Implement per approved scope and necessary existing design.
2. Self-check against the checklist.
3. Publish changed contracts when required, then return evidence to the Leader; Tester / Reviewer are dispatched by the Leader only when needed.
