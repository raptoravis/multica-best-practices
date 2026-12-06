# software-development-reviewed

**Optional external implementation (experimental)**: add `external` (member intake retains `hand-off`; Agent intake adds `external` before assignment), copy requirements externally and wait blocked. Authorized human completion is G4 without required PR/commit hash or another acceptance reply; all other work stays external. Internal stages are `SKIPPED_EXTERNAL`; unselected tasks retain defaults below. See the [manual handoff protocol](../../skills/leader/multica-verification/references/external-implementation.md); live validation is pending.

> **Workflow isolation**: Squad tasks invoke only `multica-*` skills, declared in Squad and all member Instructions. Setup reads host evidence while preserving all enabled skills and daily configuration. Availability is not invocation; inventory and templates do not verify actual tasks. G0/G4 remain human decisions. See [isolation checks](../../../../docs/en_US/role-skills-architecture.md#workflow-isolation).

Extends `software-development` by giving **every regular producing role except Leader and DevOps** a **dedicated Reviewer**, forming a two-layer quality assurance: "generic gate + professional artifact review".

## When to use

For first setup, use the [unified entry point](../../../../QUICK-START.en.md#recommended-unified-setup): `python multica-setup.py --mode run --starter software-development-reviewed --output-lang en --language en_US`. It discovers tools, reuses auth/selections, installs reviewed development and fix Squads and initializes context; add `--bridge` for the shared workspace sync interface, then follow the terminal's next steps. Standalone operations remain below.

For Agent-assisted initial setup, invoke the experimental `multica-setup` host skill in the template repository and request this reviewed Starter; it stays outside this Squad's bindings. See [getting started](../../../../GET-STARTED.en.md).

See [unified-entry validation](../../../../docs/en_US/onboarding-validation.md) for automated cold-setup and repeat acceptance scope.

Automatic setup: run `python scripts/multica-sync/launch.py --starter software-development-reviewed` from the repository root to preview the 15-agent squad; add `--mode run` to synchronize. See [sync instructions](../../../../scripts/multica-sync/README.md).

Optional team → private interface-agent execution: bootstrap development and fix Squads, preview with `scripts/multica-bridge/bridge.py interface-setup`, and add `--setup-mode run` to create or reuse an owned interface agent and save v2 config. Select workspaces and routes interactively; optional selectors are `--development-squad` / `--fix-squad` / `--interface-name` / `--interface-agent` / `--runtime`, with no routine Agent UUID lookup. The interface agent keeps parent ownership and assigns one execution child to the development or fix Squad; this Starter roster stays unchanged. `scripts/multica-bridge/bridge.py` previews by default. Complete the source only after both selected child and parent are `done` and the interface agent provides a valid public summary; preserve G0/G4, independent review and `in_review`. Legacy `scripts/multica-bridge/bridge.py setup` retains v1 fixed-squad / explicit `--agent` modes without migration. See the [bridge guide](../../../../docs/en_US/workspace-bridge.md).

Default setup discovers project manifests and test configuration and fills reliable facts, asking only about unresolved required fields. Complete repos repeat without questions; explicitly deferred facts remain PENDING. See [unified setup](../../../../QUICK-START.en.md#recommended-unified-setup).

Default squad name: `DevReviewSquad`.

The bundled `squad-bootstrap.example.json` also pairs this Starter's instructions with 15 agents; direct Python calls use this combination when no local config is present.

- You need more than "the process completed"—you need artifacts that are themselves professional and defensible.
- The team holds high professional bar for architecture design, UI, requirements, frontend/backend implementation, and test artifacts.
- You want professional review opinions **independent of the implementer**, unified and dispatched by the Leader in a fix-and-re-review loop.

If you only want the lightweight flow, use `software-development` (just the Leader-triggered multica-verification generic gate).

## Difference from software-development

| Dimension | software-development | software-development-reviewed |
| --- | --- | --- |
| Gate layers | 1: Leader generic gate (multica-verification) | 2: generic gate + dedicated Reviewer professional review |
| Reviewer role | G1 business review only (single point) | Dedicated Reviewer per role, per-artifact professional review |
| Review trigger | Leader-triggered | Leader dispatches after generic gate PASS |
| Review conclusion flow | Directly into design gate | Reports to Leader → Leader dispatches author fix → re-review (≤3 rounds) |
| Use case | General collaboration | High professional bar |

## Role → dedicated Reviewer mapping

| Producing role | Dedicated Reviewer | Review skill | Review focus |
| --- | --- | --- | --- |
| @ProductManager (PRD) | @ProductReviewer | multica-review-product | scope/goal/acceptance clear & testable, no missing critical constraints |
| @Architect (design) | @ArchReviewer | multica-review-architect | soundness, extensibility, acceptance alignment, tech risk |
| @Designer (UI) | @DesignReviewer | multica-review-designer | interaction soundness, accessibility, design-system/acceptance consistency |
| @FrontendDev (frontend) | @FrontendReviewer | multica-review-frontend | fit to UI/API contract, component quality, unit tests reasonable & sufficient |
| @BackendDev (backend + API contract) | @BackendReviewer | multica-review-backend | contract quality, design fit, error handling, unit tests reasonable & sufficient |
| @Tester (cases / report) | @TestReviewer | multica-review-test | coverage depth, coverage doc reasonableness, line-by-line acceptance mapping |

> Leader and DevOps get **no** dedicated Reviewer: Leader is orchestrator (gate + review would be同源); DevOps artifact is a deploy URL already covered by CI hard gate.

## How the two-layer gate runs

```
Producing role finishes artifact
   → Leader generic gate: multica-verification skill re-checks acceptance/process (only "correct?")
   → if PASS: dispatch matching dedicated Reviewer with multica-review-* skill for professional analysis (only "professional?")
       → if review PASS: artifact released, advance to next stage
       → if review FAIL: dedicated Reviewer outputs conclusion + fix list, reports to Leader
            → Leader dispatches the producing role to fix
            → after fix, re-review by same dedicated Reviewer
            → max 3 rounds; still FAIL at round 3 → escalate to human
   → if FAIL: return to author, counted as generic-gate FAIL (3 consecutive → escalate to human)
```

Either layer FAIL returns; **rounds counted independently but share the "3-strike cap"**.

## Key constraints

- Dedicated Reviewer **doesn't modify on the author's behalf**; only outputs conclusion + fix list and reports to Leader.
- Leader **must not substitute review conclusion for generic gate**, nor approve on the dedicated Reviewer's behalf.
- Dedicated Reviewer and producing role are **independent**; same artifact re-review must be by the same dedicated Reviewer.
- All other routing / stage-gate / evidence / failure / escalation rules are identical to `software-development`.

## Companion files

Use experimental host skill `multica-create-issue` with this reviewed Starter to create and assign a task from a requirement without starting a model by default, retaining G0/G4. See [requirement intake](../../../../GET-STARTED.en.md#4-describe-a-requirement-and-create-the-task).

- `squad.md`: full Squad instructions (incl. two-layer gate and professional review sub-loop).
- `issue.md`: Issue template (same as software-development; no extra fields needed for review).
- Dedicated Reviewer Agents: `arch-reviewer` / `design-reviewer` / `product-reviewer` / `frontend-reviewer` / `backend-reviewer` / `test-reviewer`.
- Dedicated review Skills: `multica-review-architect` / `multica-review-designer` / `multica-review-product` / `multica-review-frontend` / `multica-review-backend` / `multica-review-test`.
