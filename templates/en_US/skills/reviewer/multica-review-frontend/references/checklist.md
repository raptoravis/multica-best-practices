# Frontend review checklist

Use with [`review-workflow.md`](review-workflow.md). Read-only by default. **Must Fix** causes FAIL; **Suggest** and **Nit** alone do not.

## 0. Inputs and scope

- [ ] Read Issue, latest comments and producer's completion report
- [ ] Read Leader-supplied impl-spec, UI and API contracts
- [ ] Diff matches changed-file list and covers the Issue goal
- [ ] Review code in the **product repository**, not the Multica task's temporary directory

## 1. Requirements and user flow

- [ ] Implementation meets the user goal and every AC-
- [ ] UI, interfaces and state form a **complete user flow**, not isolated pages
- [ ] No unauthorized product scope or business-rule expansion

## 2. Interaction and UI states

- [ ] **loading**: asynchronous operations show progress
- [ ] **empty**: absent data has explanation or guidance
- [ ] **error**: understandable errors and retry where appropriate
- [ ] **disabled / permission**: unavailable/unauthorized states are correct
- [ ] **responsive**: no obvious misalignment where required by PRD/design
- [ ] Forms validate, show submission progress and prevent duplicate submission appropriately

## 3. Lists and data

- [ ] List **keys** are stable and unique
- [ ] Pagination, filters and refresh work without losing state
- [ ] Fields, enums and pagination parameters match the API contract

## 4. TypeScript and component boundaries

- [ ] Clear types; avoid excessive `any`
- [ ] Props / Emits / Expose / Slots have explicit types
- [ ] Components do **not** make direct HTTP calls; use project API clients/hooks
- [ ] Clean up subscriptions, timers and listeners; no leaked side effects

## 5. Project patterns

- [ ] Reuse existing components, hooks, stores, clients, types, styles and utilities
- [ ] No unrelated refactoring or expanded change scope
- [ ] Follow documented directories and naming conventions

## 6. Impact

- [ ] Assess shared-component effects on other pages/teams
- [ ] Check unintended route, navigation, permission or cache changes
- [ ] Assess regression risk to core flows such as login, ordering and approval

## 7. API contracts

- [ ] Parameters, response structures and error handling match the contract
- [ ] Error UX (toast / inline / retry) is appropriate
- [ ] Behavior matches impl-spec

## 8. Tests and verification

- [ ] Key interactions have unit tests or traceable manual verification
- [ ] No meaningless always-green tests or mock-only assertions
- [ ] Producer verification is credible; list insufficient evidence as remaining risk

## 9. Accessibility and performance

Usually Suggest; severe defects may be Must Fix.

- [ ] No obvious accessibility blocker: focus, labels, color-only state distinctions
- [ ] No obvious performance defect such as huge unvirtualized lists or duplicate requests, considering Issue requirements

## 10. Before reporting

- [ ] Distinguish Must Fix / Suggest / Nit
- [ ] Every Must Fix includes location and correction
- [ ] State checks/tests run or why they could not run
- [ ] List unverified items
- [ ] Even PASS states inspected areas and remaining risks
