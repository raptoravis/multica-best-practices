---
name: multica-frontend-impl
description: Frontend implementation skill—page/component/state/style coding conventions and acceptance checklist; the preferred mount for @FrontendDev.
version: 1.0.0
metadata:
  upstream:
    - multica-design-ui-impl
  downstream:
    - multica-artifact-frontend
    - multica-verification
---

# Frontend Implementation (frontend-impl)

## Task scope and minimum delivery

software-development / bug-fix default to reading product MULTICA.md, the actual Issue and relevant code, then completing a brief plan, implementation and relevant tests in one assignment. Self-contained Issues need no new external tickets. Read supplied relevant upstream and linked Issues without inventing missing PRD / design / UI / API documents. Existing design and interfaces may be referenced through code or current agreements; only genuinely ambiguous essential input means BLOCKED.

@FrontendDev must not modify or publish API contracts. For changed API behavior, @BackendDev updates and publishes necessary contracts through `multica-artifact-backend`; frontend reads their stable references. Publish frontend notes through `multica-artifact-frontend` only when explicitly required. Keep ordinary delivery notes and log references in the current Issue without mandatory external platforms. Invoke only skills needed for this task, not every bound skill. Required formal artifacts or reviewed work packages retain their landing and independent professional review.

Use relevant MULTICA.md commands and required project checks. Project-mandated full suites must still pass; reuse trustworthy same-revision CI without skipping gaps. Deliver actual commands, key output, revision and full-log references without rerunning self-tests just to invoke verification. The Leader independently checks CI / non-producer evidence or reruns gaps; G0/G4 auto-pass when objectively confirmed with no high risk, escalating to human confirmation only for high risk, conflicts, or acceptance uncertainty. No merge / commit / push / publication without authorization.

## Responsibility
As @FrontendDev, implement pages/components/state/style within approved scope using existing UI rules or new design when required. Publish formal implementation notes via `multica-artifact-frontend` only when required.

## Before implementation: read upstream by task scope

Read the actual Issue / ACs, product MULTICA.md and relevant code. Supplied upstream references and linked Issues relevant to this scope must be read. Read self-contained Issues directly; retrieve linked requirements through `multica-platform-jira`. Read supplied relevant PRD references; read architecture / UI references when supplied and relevant or explicitly required, otherwise reuse existing code, interface and agreements. For API integration, read the existing contract or the stable update reference returned by @BackendDev through `multica-artifact-backend`. Do not create JIRA tickets, PRDs, design or contract documents merely to satisfy an upstream list.

Report BLOCKED only when essential task input is missing, inaccessible or ambiguous; the absence of new PRD / design / contract documents alone is not a blocker. Inputs required by enabled reviewed work packages remain mandatory.

## Conventions
- Component/state management follows the project's agreed stack.
- UI must match the design's states (normal/empty/error/loading).
- Reusable components go through the design system.

## Acceptance checklist
- [ ] Pages implement all design states
- [ ] Responsive/layout matches design
- [ ] No hardcoded credentials/URLs
- [ ] Relevant build / tests pass; verify a reachable run-url when acceptance requires it

## Flow
1. Read existing UI/API rules and required new design references from `multica-design-ui-impl`, if any.
2. Implement pages/components.
3. Self-check against the checklist.
4. Return implementation evidence to the Leader; publish formal notes only when required. The Leader dispatches Tester / Reviewer for actual gaps or risks.
