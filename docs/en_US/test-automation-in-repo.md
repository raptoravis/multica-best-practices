# Test automation assets in the repo

> T1/T2 case prose lives in **Confluence**; executable automation lives in **Git**.
> **Never guess paths** — read **`MULTICA.md`** at the root of the target repo (with split repos, read one copy per repo listed in the Issue matrix).

Template: [`templates/en_US/MULTICA.md`](../../templates/en_US/MULTICA.md) (unified setup can generate and complete it in the product repo).

Run `python multica-setup.py --mode run --output-lang en --language en_US` at this library's root to discover root and nested projects by manifests/configuration, fill reliable facts and ask only unresolved required fields. Discovery is not limited to directory names and excludes dependencies, build artifacts and links; it never executes product code or tests. Explicitly deferred facts remain PENDING without invented commands. Preserve valid declarations/notes; complete required context repeats without questions and stays byte-identical without new facts. New configuration can fill placeholders without an extra switch. The standalone helper retains read-only inspection/create-only defaults.

Initialization may produce a pending draft; **actual execution must not treat PENDING as usable configuration**. Missing test paths/commands or necessary project facts keep Tester/Leader BLOCKED until completion and independent verification. Default identifiers and branch conventions also do not verify existing CI/deployment mappings. See [unified setup](../../QUICK-START.en.md#recommended-unified-setup) and [parameters](../../scripts/multica-sync/README.md#项目初始化与开工检查--project-setup-and-readiness).

---

The actual run's writable roots must cover the product directory; path existence or bindings do not prove write access. An isolated integration may create an identical baseline inside the current task's allowed working directory and explicitly update task context. Preserve originals and verify hashes/role access, without changing host sandbox settings, Agent arguments or daily configuration.

## 0. Path resolution (mandatory)

| Situation | What Tester / T3 must do |
| --- | --- |
| **Single repo** | Read that repo's `MULTICA.md` §2 — it must contain UI e2e, API manifest, and unit-test commands |
| **Frontend / backend split** | The Issue matrix lists the frontend repo + backend repo → **read `MULTICA.md` in each**; UI paths live only in the frontend repo, manifest / unit tests follow the backend repo (unless the frontend repo's `MULTICA.md` declares its own manifest) |
| **`MULTICA.md` missing or necessary facts PENDING** | Execution is **BLOCKED**; default unified setup discovers facts and asks remaining required fields without guessing commands or inferring N/A from missing directories |
| **Path differs from the skill default** | **`MULTICA.md` wins** (`tests/e2e/` in the skill is only a recommended default) |

---

## 1. Division of labour

| Asset | System of record | Git (path per `MULTICA.md`) |
| --- | --- | --- |
| T1/T2 **functional case prose** | Confluence | optional `docs/test/<ISSUE-KEY>/` draft |
| **Issue tracker** | Issue tracker | 👤 after the human go-ahead: XMind → import |
| **API automation** | API platform branch | `tests/api/<ISSUE-KEY>/manifest.json` (or the path `MULTICA.md` names) |
| **UI automation** | Git (Playwright) | `MULTICA.md` §2 `UI E2E` path (usually `tests/e2e/`) |

---

## 2. Directory example (single repo · must be written down in `MULTICA.md`)

```text
<product-repo>/
├── MULTICA.md                 # source of truth for paths
├── tests/
│   ├── e2e/                   # Playwright (MULTICA §2)
│   └── api/<ISSUE-KEY>/manifest.json
└── docs/test/<ISSUE-KEY>/     # optional draft
```

With split repos: the frontend repo usually only has `tests/e2e/`; the backend repo usually has `tests/api/` plus unit tests.

---

## 3. Phases and when assets land in the repo

| Phase | Confluence | API platform | Git (paths from `MULTICA.md`) |
| --- | --- | --- | --- |
| **T1** | full `t1-cases`; no XMind | add scenarios once the contract exists | optional manifest placeholder |
| **T2** | incremental `t2-coverage` | add scenarios per checklist | e2e skeleton + manifest → commit |
| **T3** | report pasted into the comment | run batch | run the e2e command from `MULTICA.md` against the deploy env; commit fixes |

---

## 4. `manifest.json` example

See `multica-test-orchestration` → `references/automation-assets-lifecycle.md`.

---

## 5. Relationship to gates

- **G2**: Leader runs `multica-verification` against the ACs + unit-test evidence (may cite CI — see `gates-and-evidence.md`)
Default integrated acceptance: once online dev deploys a revision containing the fix, immediately synchronize local dev and pin its acceptance SHA. Follow repo commands to start actual local application / dependencies for non-producer acceptance. Do not pull during acceptance or wait for shared online dev stability; local evidence is not explicit deployed T3 evidence.

- **G3**: check relevant regression and per-AC evidence, by default together with G2; an unused Tester does not waive acceptance evidence. Run relevant **e2e** / API automation from `MULTICA.md` after G2.5 only when deployed T3 is required. Enabled reviewed work packages retain **TestReviewer** professional review.

---

## 6. Common mistakes

| Bad | Better |
| --- | --- |
| Hard-coding `tests/e2e/` without reading `MULTICA.md` | Read `MULTICA.md` §2 of every repo first |
| Reading only one `MULTICA.md` with split repos | Read one copy per repo in the matrix |
| Keeping paths only in an Issue comment | Write them into `MULTICA.md` so they are reusable |
