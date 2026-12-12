# MULTICA — Squad context for this repo

> **Copy this to the root of the product repo** (with split frontend/backend repos, **one copy per repo**).
> Default setup discovers project manifests/configuration and fills reliable facts, asking only about unresolved required fields without an extra switch. Explicitly deferred facts remain PENDING, not inapplicable or execution-ready.
> @Tester / @FrontendDev / @BackendDev / Leader: **read this before starting**. Paths come from this file — **never guess them**.
> **Host preflight and required skills**: Host preflight is read-only, preserving all skills and daily configuration without restricting other skills. Missing required `multica-*` skills mean BLOCKED. Both G0 and G4 auto-pass when objectively confirmed with no real high risk, pausing for human confirmation only for high-risk changes, scope conflicts, missing essential input, or acceptance uncertainty.

---

## 1. Repo identity

| Field | Fill in |
| --- | --- |
| **layout** | `monorepo` (multiple packages/apps/services in one repo) \| `frontend` \| `backend` \| `fullstack` \| `other` |
| **Service name** (CI `--service`) | <!-- e.g. acme-web; for a library or no deployment use N/A: this project has no deployment --> |
| **Related repos** (when split) | <!-- frontend: acme-frontend → backend: acme-api --> |

---

## 2. Test automation paths (read before Tester writes scripts / T3 runs)

### 2.1 Paths in this repo (list only what actually exists)

| Type | Path | Note |
| --- | --- | --- |
| **UI E2E (Playwright)** | `tests/e2e/` | pytest + playwright; 1 CASE = 1 `test_*.py` |
| **API manifest** | `tests/api/` | one subdirectory per Issue: `tests/api/<ISSUE-KEY>/manifest.json` |
| **Unit tests** | <!-- e.g. `npm test` / `pytest tests/unit` --> | Backend / Frontend self-check; must be green at G2 |
| **Local case draft** (optional) | `docs/test/<ISSUE-KEY>/` | draft before publishing to the team platform; not required |

**Single repo (monorepo / fullstack)**: fill the table **completely** — UI + API + unit-test commands — so the Tester only needs this file.

**Split repos**:

- **Frontend repo** `MULTICA.md`: fill in `tests/e2e/` (the real path if it exists); if there is no API manifest write `N/A (see the backend repo's MULTICA.md)`
- **Backend repo** `MULTICA.md`: fill in `tests/api/` and the unit-test command; if there is no UI E2E write `N/A (see the frontend repo's MULTICA.md)`
- The Issue **repo matrix** must list every repo name; the Tester **reads one `MULTICA.md` per repo** in that matrix

### 2.2 API test platform (optional)

Git stores **an index, not the steps**.

| Field | Value |
| --- | --- |
| Default projectId | <!-- or "see the team registry" --> |
| Manifest path | see `tests/api/` above |

Scenario steps live on a branch in the API platform; the manifest records the branch / scenarioIds.

---

## 3. Build and verification commands (Leader G2 / CI, optional)

```text
install:   <!-- pnpm install / pip install -r ... -->
lint:      <!-- optional -->
unit_test: <!-- required; G2 evidence -->
build:     <!-- optional -->
e2e:       <!-- cd tests/e2e && pytest . -->
```

When the repo already has CI, the Leader **cites the CI verdict** at G2 instead of re-running (see `multica-verification`).

---

## 4. Branch conventions (aligned with the Issue deploy branch)

| Type | Naming |
| --- | --- |
| integration branch | `dev` / `develop` (non-production; non-high-risk PRs auto-merge after pre-merge scope verification PASS + required CI green + no conflicts, with local dev snapshot acceptance after merge) |
| production branch | `main` / `master` (production release main; merging/shipping requires `in_review` human G4 authorization, never auto-merged) |
| deploy branch | `dev` (default, same as integration branch; use `release/<ISSUE-KEY>-<slug>` only for an explicit product release-branch model) |
| feature branch | `feature/<ISSUE-KEY>-<side>-<slug>` |

By default merge through a PR into `dev`, use online dev deployment containing the fix as the resumption signal, then immediately synchronize and pin local dev for independent acceptance. Do not depend on continuous stability of the shared online environment. Enable online acceptance / deployed T3 only for explicit scope; local evidence cannot replace explicit online ACs.

### 4.1 dev revision readiness, local acceptance and automatic resumption

| Field | Fill in |
| --- | --- |
| Acceptance environment / revision signal source | Default local dev; online dev deployment is only a resumption signal, from branch `dev` |
| Online dev revision probe | Reference in the corresponding `multica-platform-*` configuration; must expose actual deployed commit SHA, not only a version number |
| Local startup / configuration / verification commands | Actual local dev startup and health checks, isolated data / dependency configuration and per-AC commands; credentials use environment variable names only |
| Local synchronization and acceptance snapshot | Pin `origin/dev` SHA after fetch; only fast-forward clean dev that equals or precedes the target, isolate ahead / diverged / dirty work; actual HEAD after sync and before / after execution must exactly match the pinned SHA without losing existing work |
| Deployment trigger | Automatic after merge, or a reference to an authorized deployment command / pipeline; never guess or trigger twice |
| Deployment completion signal | Trusted notification and source writing back to the original Issue; otherwise, or when notification precedes revision readiness, use bounded timed checks with the original absolute deadline |
| Wait interval / checks / deadline | Default 5 minutes / 12 checks / 1 hour; adjust to real deployment duration without indefinite renewal |
| Acceptance Owner / required checks | Original Leader, non-producer verification method and per-AC / command references |

After merging, the Leader retains the full merge SHA and follows `multica-verification` to register, read back and deduplicate the wait; once the online deployed revision contains the commit, close the wait and synchronize local dev at a pinned acceptance SHA; do not chase subsequent online commits during acceptance. Keep waiting in progress; actual failure / missing essential evidence / expiry means BLOCKED. G4 / Done still requires every AC to close. Mark missing essential configuration such as URLs / revision probes PENDING rather than claiming automatic resumption is enabled.

---

## 5. Credentials (never commit them)

| Purpose | Environment variable |
| --- | --- |
| UI login | <!-- e.g. APP_UI_USERNAME / APP_UI_PASSWORD --> |
| API test platform | `API_TEST_TOKEN` (agent secret) |

`.env` is gitignored; `MULTICA.md` carries **variable names only**, never values.

---

## Why this file exists

- Automation paths differ per project; **the Issue matrix names repos, `MULTICA.md` owns the paths**.
- With split repos each side reads its own copy, so the Tester cannot put e2e into the backend repo or misplace the manifest.
- Missing file or necessary execution facts marked PENDING = **BLOCKED**: initialization can finish first; use numbered unified completion and independent verification before execution.
