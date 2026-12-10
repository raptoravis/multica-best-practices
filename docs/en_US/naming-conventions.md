# Naming Convention: User & Machine Prefix + Role / Squad

> Purpose: without splitting shared team workspaces and personal isolated workspaces, multiple members and machines create their own Squads and bots directly in the same workspace. A uniform `<user>[<host>]-` prefix distinguishes every instance without modifying template instructions — keeping the flow reusable with zero name collisions.

## Automatic setup naming rules (default)

1. **Bot (Agent) name** = `<user>[<host>]-<role>`
   - `<user>`: automatically read from the logged-in Multica user profile (`username`, falling back to `name`).
   - `<host>`: automatically read from `socket.gethostname()`, allowing the same account to run independent bots on multiple machines.
   - `<role>`: fixed vocabulary: `Intake` (standalone workspace-visible personal intake entry point, not a Squad member), plus Squad member roles `Leader / ProductManager / Architect / Designer / FrontendDev / BackendDev / Tester / DevOps / Reviewer` (plus dedicated `ProductReviewer / ArchReviewer / DesignReviewer / FrontendReviewer / BackendReviewer / TestReviewer` in the reviewed Starter; all Squad bots are Only for me / `private`).
2. **Squad name** = `<user>[<host>]-<base-squad-name>`
   - Default Starter names are `<user>[<host>]-DevSquad`, `<user>[<host>]-DevReviewSquad`, and `<user>[<host>]-BugfixSquad`.
3. **Explicit override**: `multica-setup.py`, `scripts/multica-sync/launch.py`, and `scripts/multica-sync/bootstrap_squad.py` all accept `--name-prefix <prefix>` to override the default prefix; standalone `bootstrap_squad.py` also accepts `--no-name-prefix` when raw config names are desired.
4. **The name only distinguishes instances; it carries no responsibility.** Responsibilities always come from Agent Instructions / Squad Instructions.
5. `Architect` is technical architecture design (change plan / files / verification); `Designer` is UI / interaction design (design platform decided by the `multica-design-ui-impl` skill). Different expertise and artifacts — don't merge them.

## Examples

| Type / Role | Example name | Meaning |
| --- | --- | --- |
| Intake (personal triage) | `alice[pc-work]-Intake` | alice's workspace-visible intake entry on pc-work; normalizes in place and dispatches to alice's Squads |
| Squad (regular dev) | `alice[pc-work]-DevSquad` | alice's development Squad on pc-work |
| Squad (bug fix) | `alice[pc-work]-BugfixSquad` | alice's bug-fix Squad on pc-work |
| Leader | `alice[pc-work]-Leader` | alice's Squad Leader on pc-work |
| BackendDev | `alice[pc-work]-BackendDev` | alice's backend developer on pc-work |
| FrontendDev | `alice[pc-work]-FrontendDev` | alice's frontend developer on pc-work |
| Tester | `bob[mac-studio]-Tester` | bob's tester on mac-studio |

## Role resolution across coexisting instances

Squad Instructions refer to members by logical role names (`@Architect` / `@FrontendDev` / …) rather than hardcoding any member's prefix — keeping `squad.md` copy-paste-ready. When a workspace hosts instances for multiple members (e.g. `alice[pc-work]-FrontendDev`, `bob[mac-studio]-FrontendDev`), the Leader pins the one belonging to *this* Squad:

1. This Squad and all its roles share the same `<user>[<host>]-` prefix (applied automatically at bootstrap, never written into `squad.md`).
2. Wherever Squad Instructions write `@role`, the Leader resolves it to this Squad's prefixed member name before dispatching the exact `@mention` (e.g. with prefix `alice[pc-work]`, `@FrontendDev` → `alice[pc-work]-FrontendDev`).
3. If a role is out of the Squad's scope (the Issue [Scope] section doesn't include that layer), skip its artifact per the existing rule — don't resolve, don't dispatch.

> For manual multi-service splits, `<role>-<project>-<member-id>` (e.g. `BackendDev-user-service-u1024`) follows the same principle: names distinguish instances while templates stay unchanged. See [sync instructions](../../scripts/multica-sync/README.md).

## Why

- In Multica, Agent names must be unique; multiple instances of the same role are the norm (multi-service / multi-domain), so names must be distinguishable.
- The role is in the name, so `@mention` routing is readable and unambiguous — `@BackendDev-user-service` tells you who it is at a glance.
- **Changing the name doesn't change behavior; changing behavior means editing Instructions, not the name**: switching members only changes `<member-id>` and switching projects only changes `<project>`, while the template is reused as-is.
- Naming is the last piece that makes "reusable flows" work: the same `squad.md`, with a different set of instance names, is a brand-new squad.
- **The prefix wildcard solves "coexisting instances"**: Squad instructions only write the role prefix (reusable); the squad configuration supplies the suffix (locatable). Separating the two keeps reuse intact while still letting the orchestrator dispatch precisely to this squad's members in a crowded workspace.
