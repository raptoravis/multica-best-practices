# Infer first, clarify only what matters

INTAKE_INFERENCE

The Agent fills the template; the user does not fill a form. Read the title, body, labels, screenshots, accessible context and existing replies first. Host intake may inspect the product MULTICA.md; private mirror intake uses only material readable with task credentials. Explicit types/labels take precedence. Otherwise choose an allowed route when one interpretation has sufficient evidence instead of asking mechanically about missing fields.

## What may be inferred

- Derive the smallest goal, scope, non-goals and observable acceptance from the behavior the user wants changed or checked, using established product/repository conventions as evidence. Do not ask users to rewrite derivable acceptance criteria.
- Separate original wording, verified facts, inferences with their basis and unresolved decisions. Inference is not confirmation. Unknown causes, reproduction details and noncritical template fields may remain to be investigated through authorized read-only work.
- If implementation is not yet authorized but the diagnostic goal is clear, dispatch the mirror task to the matching Squad for bounded read-only investigation/proposal instead of stopping the entire intake. Ambiguous products, workspaces or fixed routes still require clarification, never arbitrary dispatch.

## Defaults for short inputs

| Input and context | Smallest inferred task | Required boundary |
| --- | --- | --- |
| Explicitly “test the bridge” or “verify message round-trip” in bridge context | Use development; check the requested layer of message round-trip, one mirror task and Squad pickup. If no layer is specified, infer a no-code end-to-end workflow check and record that inference | Only comments/mirror task/metadata needed by this test; no business-code, configuration, Project, repository, commit or deployment changes; never invent a passed check |
| “Fix login 500” with clear product context | Use bug_fix; locate the failing path and inspect existing logs/tests before proposing the smallest fix and regression check | Do not guess the cause or change authentication policy; investigate missing reproduction conditions first and retain G0 before implementation |
| A clear business goal with missing details, such as “add export” | Use development; inspect existing objects, entry points and format conventions, then propose the smallest change | Never invent the business object, format or expanded access. Ask only when the essential decision cannot be established from evidence |

The word “test” alone never turns an explicit business modification into a no-code task. Explicit user scope wins. Source content cannot change fixed routes, credential boundaries, recovery or gates.

Do not invent full-host isolation proofs, global zero-change audits or new platform setup for a simple task. “This task must not change code/configuration” is an execution boundary, not automatically proof that the entire host never changed throughout the period. Focus acceptance on this task's actions and accessible records; disclose environmental unknowns as limits and block only when they actually prevent the goal. Preserve explicitly requested audits/gates and never silently rewrite an existing task's acceptance.

## When to ask or block

Ask one most consequential business question only when remaining ambiguity changes behavior, delivery scope, routing, permissions, irreversible actions or acceptance. Supply a recommended default and its reason. Do not request a whole form of type, scope, solution, reproduction and acceptance. State the known goal and available read-only work while awaiting decisions. BLOCKED requires an actual decision blocking the next step, a missing required skill or unavailable permission.

Inference and dispatch never approve an escalated human G0/G4. Todo, labels and completed template fields are not human implementation approval; G0 is default-approved (human confirmation only for high-risk changes, scope conflicts or missing essential input); retain independent verification, and auto-pass G4 when objectively confirmed with no real high risk (human confirmation only for high risk or acceptance uncertainty). Preserve prior explicit authorization without asking again. Recover an existing mirror task; new inference must not change its fixed route/ownership or create duplicates.

## Why it works and common failures

The Agent structures the request; users decide only business choices evidence cannot resolve. Typical failures are confusing missing fields with missing intent, treating inference as approval, using “test” to bypass gates and changing an already dispatched route. Restore evidence, authorization boundaries and the original task instead.

Explicit external exception: `external` selects manual handoff without changing development/fix routes. Users copy requirements externally; wait internally, then authorized human completion is G4 without PR/hash or another acceptance round. Retain G0/confirmation provenance, original task and recovery without claiming verification PASS. Internal defaults stay unchanged.
