# Executability and permissions (mandatory across systems)

Consolidated from `test-case-generator-squad`. Use with [`generation-workflow.md`](generation-workflow.md) and [`test-case-template.md`](test-case-template.md). Cases must be executable in real business workflows and traceable to acceptance criteria.

## 1. Both goals are mandatory

| Goal | Requirement |
| --- | --- |
| **Executable** | Real entry points/menu paths, loading waits and named test data; an operator can follow the case in the environment |
| **Traceable** | Critical numeric boundaries, AND/OR rules and empty states map to Jira AC/PRD; a defect can cite the acceptance row |

Neither abstract rule lists nor polished steps without AC traceability are sufficient.

## 2. Login/account wording

- Never hardcode login names/passwords, personal domain accounts or private test phone numbers.
- Never leave literal `XXX` or generic permission placeholders in the final case; use **real permission names in the current system**.

### Permission discovery order

1. Current requirement's permission/role definitions
2. Linked Confluence/design
3. KB terminology for that module (third Step 0.5b question)
4. Verifiable minimum permissions inferred from real menus/features

### Template

`Log in with an account authorized for {system/product} [{module or operation}].`

| Context | Example (do not copy into unrelated systems) |
| --- | --- |
| Module B order search | Account with Module B [Order search] permission |
| Module B dashboard | Account with Module B [Dashboard view] permission |
| Another system | Use its actual role, e.g. read-only order-detail access |
| Role-specific | Administrator authorized to recalculate labels |

Exception: when the requirement itself tests account policy/allowlists, cite those account rules, still never passwords.
Unresolved permission placeholders mean generation failed; complete them before persistence.

## 3. Executable steps

- Name actual entry paths such as `System A → Module B → Order search`, sourced from current/linked docs or KB; never invent menus.
- State “wait for loading to finish” where needed.
- Use stable aliases such as `A_ant_ok`, with key field values in preconditions.
- When labels have aliases, say “use the actual page wording” while keeping the verification point precise.

## 4. Module naming

- `module` paths reflect real navigation: search, detail, dashboard, background jobs, etc.
- Do not attach order-search checks under unrelated dashboard or monthly-data nodes.
- Follow `/` hierarchy and the Issue Key system-prefix root in generation-workflow.

## 5. History/KB: operations enter steps, rules do not enter acceptance

- Operational context (paths, permissions, wording aliases) **must** be reflected in relevant steps.
- Historical rules remain references and cannot become current acceptance criteria.
- If KB supplied a concrete Module B → Order search path but steps still say “open search page”, operational context was not applied; revise.

## 6. Required self-check

- [ ] No personal credentials or unresolved permission placeholders
- [ ] Current-system permission semantics, not boilerplate
- [ ] Real entry points or explicit backend triggers
- [ ] Preconditions include permissions, test-data aliases and key values
- [ ] Core AC, including strict boundaries, is traceable; explain uncovered items
- [ ] Module paths match product navigation
- [ ] No TBD/missing-content expectations; unresolved decisions belong in blockers
- [ ] Correct P1/P2/P3 priorities; no P0

At review, use `multica-review-test` checklist §5–§6.
