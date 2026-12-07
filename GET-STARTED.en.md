# Get started with multica-setup

[中文](./GET-STARTED.md) | English

> **Language asset status:** both languages contain 29 skill names, but some English scripts/config/references are still pending. `--output-lang en` changes terminal output only; `--language en_US` selects imported assets without merging Chinese attachments. Keep the default `zh_CN` template language when you need the existing complete implementations; see [ROADMAP](./ROADMAP.md).

**Simplest usage**: open this template repository in an Agent tool supporting project-local skills, replace `<PRODUCT_REPO>` with your product repository path (and `<REPO_URL>` with its credential-free GitHub URL if the local repo does not already have a GitHub `origin` remote), and send:

```text
Use multica-setup to complete Multica setup for <PRODUCT_REPO> (GitHub repo: <REPO_URL>). Analyze and configure it for me, asking only for decisions I must make.
```

For example:

```text
Use multica-setup to complete Multica setup for D:\dev\product-repo (GitHub repo: https://github.com/org/product-repo). Analyze and configure it for me, asking only for decisions I must make.
```

Follow the prompts for required authorization and choices. The remaining sections provide details to consult when needed.

Let `multica-setup` investigate product repositories, fill evidenced configuration and perform setup. You normally provide the repository location, complete required account authorization and answer questions the repository cannot resolve.

Unified setup creates or reuses one Multica Project in the execution workspace and attaches product repositories. Repeated `--repo` belongs to that product Project. `--project` accepts an exact title or UUID; otherwise reuse cache or the first product directory name without a trailing `.git`. Ambiguous titles, archived or stale IDs block rather than create replacement Projects. Tell the Agent the existing Project title so it can verify identity and pass `--project`; see [Project binding](./QUICK-START.en.md#product-project-and-repository-binding).


For short tasks, the Agent fills the template from the title, labels, accessible context and replies, deriving minimal scope, observable acceptance and explicit inference evidence without a user form. An explicit bridge test can use the fixed development route for no-code workflow checks; clear goals with missing details permit bounded read-only investigation first. Ask one question only for consequential ambiguity in scope, route, permissions or acceptance; inference never approves human gates or proves verification.

## 1. Open this template repository in your Agent

Clone this template repository with Git and open it in an Agent tool supporting project-local skills. Keep its full source and `.git` metadata: the skill calls repository scripts, and local configuration persistence verifies Git ignore rules. Copying only `SKILL.md` is insufficient.

Your product repository can live elsewhere. Replace `<PRODUCT_REPO>` below with the actual product repository path, not this template repository. Prefer an absolute path to avoid working-directory ambiguity. Each repository also needs its credential-free GitHub repository URL (`<REPO_URL>` / `--repo-url`); if the local repository already has a GitHub `origin` remote, the Agent and script detect it automatically, otherwise provide it alongside the path.

The Agent checks these prerequisites and reuses existing configuration:

- Python 3.9+, Git and native Multica CLI >=0.14.0, which may come with Desktop.
- An accessible Multica workspace and an authorized personal API Token.
- A Desktop/daemon runtime with model account authorization, visible in the target workspace.

If the tool does not recognize the skill, ask the Agent to discover and read this project's `multica-setup` skill first. If project-local skills are unsupported, use the [script quick start](./QUICK-START.en.md).

## 2. Copy this request

Send this in the **Agent conversation**. It is a prompt, not a terminal command:

```text
Use multica-setup to complete Multica setup for <PRODUCT_REPO> (GitHub repo: <REPO_URL>) following this project's QUICK-START.
Investigate the repo, fill evidenced settings, ask only for decisions I must make, and perform setup.
Preserve valid existing configuration. Report remaining gaps and the smallest next action when finished.
```

The Agent reads repository documentation, project/test configuration and required facts. By default it installs development and fix Squads and creates or completes each product repository's `MULTICA.md`. You do not need to fill JSON, find UUIDs or run a chain of scripts yourself.

Choose workspaces, runtimes or test ownership in chat only when the Agent cannot determine them. The Agent passes settings as arguments without terminal menus. Answer “defer” for unknown project facts; these remain `PENDING`. Missing tests do not become passing tests.

**Provide Tokens only through local masked input or local secret configuration, never in chat.** Setup API credentials, saved native CLI-profile login and model account authorization are separate prerequisites; the Agent identifies the missing one. An existing usable runtime avoids starting another local daemon just for setup.

For a missing API Token, the Agent guides only `python multica-setup.py --mode auth` (or `uv run multica-setup.py --mode auth`) from the template-library root. Enter the Token at the masked prompt; the command then exits, and you return to chat. The Agent queries workspace/runtime candidates with `--mode discover`, guides necessary choices in chat and completes configuration with `--mode run --non-interactive`, without asking you to run full setup menus just to enter a Token.

## 3. Read the outcome

The Agent should identify the actual product repositories, workspace and runtime; Squads created or reused; remaining `MULTICA.md` gaps; and execution blockers. Paths, selections and credentials are persisted in Git-ignored local files as appropriate. Product `MULTICA.md` files contain no secret values.

After initialization, if a team workspace is not yet associated, the Agent proactively asks whether to associate it with the current private execution workspace. Choose “Associate now” to discover available workspaces and configure bridging, or “Not now” to finish and resume later. Existing verified associations are not asked about again. This concerns task sync between workspaces, not links between product repositories; agreeing does not automatically start services or enroll tasks.

Bootstrap `run` configures target Agents according to the selected runtime provider; `--provider` supports `codex`, `antigravity`, `claude`, `grok`, and `omp` to filter or verify runtimes by provider. New or empty/null Codex Agents receive managed `custom_args`: `["-c", "sandbox_mode=\"danger-full-access\"", "-c", "approval_policy=\"never\""]`; other supported providers (`antigravity`, `claude`, `grok`, `omp`) keep empty default `custom_args`; existing nonempty custom arguments are preserved token for token when the runtime stays the same. Switching an existing target Agent's runtime (e.g., from Codex to Antigravity) updates `runtime_id` and clears managed Codex defaults while refusing to overwrite unmanaged custom arguments; when single-task bridging is already configured, stop it first with `--mode stop` and rerun `--mode run --bridge --provider <provider>` to switch the Squad Agents, `PrivateIntake`, and shared `<username>接单Agent` in-place (preserving Agent identities and mappings without archiving/recreating an active intake Agent). Read back identity, runtime and the complete argument array after creation/updating and stop on failure. Other workspace Agents are never swept. Dry-run only previews. Host Codex/Antigravity settings, skills and read-only preflight remain unchanged.

Successful initialization does not establish actual model business execution. Humans confirm **G0 scope** before implementation and **G4 delivery acceptance** after independent verification/review. Request services and task enrollment explicitly when needed; initialization does not start them by default.

## Other useful requests

For Issue creation, use `multica-create-issue` in the next section; the following requests still concern setup and workspace association.

Replace placeholders with actual information and send directly to the Agent:

| Scenario                  | Prompt                                                                                                                                                                                                                    |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Preview only              | Use multica-setup to inspect onboarding gaps for `<PRODUCT_REPO>` in read-only mode, without writing files or synchronizing Squads.                                                                                       |
| Separate frontend/backend | Use multica-setup for frontend `<FRONTEND_REPO>` and backend `<BACKEND_REPO>`, maintaining separate MULTICA.md files and checking test ownership.                                                                         |
| Resume                    | Use multica-setup to continue setup for `<PRODUCT_REPO>`, reusing confirmed selections and addressing only remaining gaps.                                                                                                |
| Self-hosted API           | Use multica-setup for `<PRODUCT_REPO>` with API `<API_URL>`; guide me to provide credentials securely on this machine.                                                                                                    |
| Shared-workspace bridge   | Use multica-setup to bridge team workspace `<TEAM_WORKSPACE>` to private execution workspace `<EXECUTION_WORKSPACE>`; verify and reuse an existing usable runtime, starting only the bridge without another local daemon. |
| Enroll a named task       | Use multica-setup to explicitly opt in shared task `<TEAM-ISSUE-ID>` and report bridge status.                                                                                                                            |

Each bridged task needs explicit opt-in. Opt-in assigns membership and adds a label while preserving task status; it does not directly start a model. Starting a separate native daemon also requires saved native login for the matching CLI profile/API, which setup credentials do not replace. See the [quick start](./QUICK-START.en.md) for commands and troubleshooting.

Repository evidence reduces repeated questions, and unified setup reuses caches and valid configuration. Common failures include opening the product instead of the template repository, using the template as the product, an unloaded skill, or treating initialization as permission to skip authorization/acceptance. This skill remains experimental; see [ROADMAP](./ROADMAP.md) for real onboarding validation scope.

## Clean created resources or caches

Connection/bridge configuration, selections, creation receipts and intake/bridge recovery all live in root `.cache/`; legacy locations remain readable without writes and migrate during configuration without changing task identities.

In Agent chat, use `multica-setup cleanup` to clean Agents, Squads and Skills created by this entry in the configured private execution workspace, or `multica-setup cleancache` to reset saved connection credentials, selection/preflight and bridge configuration for fresh setup next time. Both may combine. Older settings without receipts are supported: corroborate templates, bindings and memberships, then preview `[legacy]` candidates. Historical creation/reuse cannot be fully reconstructed; normal confirmation authorizes those IDs without handwritten records. Reset keeps creation receipts and archives bridge mappings without changing native CLI login or parent-terminal variables. See [cleanup commands and boundaries](./QUICK-START.en.md#clean-setup-resources-and-caches).

## What to run after setup

Do not rerun setup daily. **Independent workspaces** normally need no terminal commands: keep the selected runtime authenticated/online and create/assign Issues in that workspace. **Linked workspaces** keep the private runtime online, use `python multica-setup.py --mode start --start-bridge --output-lang en` when bridging is stopped (runs in the background by default with desktop notifications on repeated failures or crashes; add `--foreground` for live terminal heartbeats and errors), enroll each new team task with `python multica-setup.py --mode opt-in --issue APP-123 --output-lang en`, inspect running state/heartbeats/errors with `--mode status` and pause bridging with `--mode stop`.

Run from the template-library root and replace APP-123 with its actual key/UUID. Leave a running bridge alone; resume it as needed after reboot. Only a separate native CLI daemon needs its matching native-profile login; reuse an existing Desktop/daemon runtime. See [QUICK-START daily use](./QUICK-START.en.md#after-setup-daily-use) for inspection/update commands and the copyable checklist. The Agent should deliver these instructions at setup completion without executing them automatically.

## 4. Describe a requirement and create the task

In linked mode, non-`external` private mirror Issues route through the managed `PrivateIntake` Agent using the portable `multica-create-issue` mirror-intake branch (`MULTICA_CREATE_ISSUE_MIRROR`) installed by bridge setup: it structures that SAME mirror Issue in place and assigns it to the fixed Squad without child tasks, while `external` tasks bypass it straight to the Squad. It runs without host credentials or the ordinary host helper; default no-start assignment below applies to ordinary host intake.

After setup, send this in your Agent conversation in the template repository:

```text
Use multica-create-issue to create and assign a task for <PRODUCT_REPO>:
<Describe the feature or problem; include screenshots, logs or a requirement link if available.>
Choose the appropriate Issue template and ask only for decisions I must make.
```

The Agent selects the regular/reviewed development or Bug template, reads existing product context, organizes scope and testable acceptance, creates a real Issue and verifies assignment. It reuses workspace, Squad and language selections; ambiguities require only meaningful names or essential business decisions, not JSON or UUIDs. Add “draft only, do not create” when you only want a draft.

By default it creates in this product's private execution workspace and assigns the Squad without directly starting a model; humans still confirm G0/G4. Explicit team intake creates a source task and opts it into existing bridging, reporting source enrollment separately from private mirror intake/dispatch. Failed assignment or lost creation responses recover the original request rather than creating duplicates. This skill remains experimental; see [ROADMAP](./ROADMAP.md) for real creation validation.
