# CI/CD and Test Pipeline (methodology)

> This document describes the methodology behind **G2.5 (CI/CD deploy)** and **Tester three-phase (T1 / T2 / T3)** in the Squad pipeline. No concrete platform URL, Job name, or credential appears here — they live inside the `multica-platform-*` and `multica-artifact-*` placeholder shells; each team fills in its own internal network.

The stages below describe explicitly required deployment acceptance / formal testing, not mandatory routes for default development and fix Squads. Ordinary work is G0 → local implementation and relevant self-tests → Leader pre-merge verification → non-protected branch push / PR / required CI → dev merge → when integrated acceptance is needed, wait for the online dev revision signal and verify a synchronized pinned local snapshot → G4; G2/G3 may converge once, with Tester filling actual gaps. No mandatory full T1/T2/T3 or external case platform; required project checks remain.

## 1. Stage overview

```text
G2 implementation PASS
  │ non-protected branch PR / required CI → dev merge (or explicit deploy branch)
  ▼
G2.5 CI/CD deploy (@DevOps, multica-artifact-cicd-sync)
  │ this deployment path is only for explicit online acceptance; default to local pinned-snapshot acceptance after the dev revision signal
  ▼
G3 test acceptance (@Tester T3, multica-test-t3-ui-automation + multica-test-orchestration)
  │ run automation in the deploy env, produce test report
  ▼
G4 (auto-pass after AC closure; escalate high risk / production branches etc.)
```

**Key link**: G2.5 is the hard prerequisite for deployed T3; local-regression G3 does not require deployment. Without the deploy env URL, T3 must not start (never substitute local mock for deploy-env verification). @DevOps and @Tester are decoupled — deploy only produces the env, test execution only consumes it.

## 2. Tester three-phase

| Phase | Trigger | Output | Gate |
| --- | --- | --- | --- |
| **T1** feature cases | after design finalizes, in parallel with API contract | feature cases + design study (to team case platform) | Leader gates |
| **Parallel** API cases | after API contract ready, in parallel with frontend/backend impl | API test cases (for T3) | Leader gates |
| **T2** supplement + coverage | after G2 PASS, before T3 | case-supplement list + coverage assessment (not a report) | Leader gates |
| **T3** automation exec | **after G2.5 PASS** | automation log + test report (G3 input) | G3 (Leader reviews) |

Formal T1/T2 produce cases and assessments; deployed T3 executes real-environment automation. Default targeted local regression can run actual commands outside these phases. Retain explicitly required reviewed phases and professional reviews.

## 3. Deploy branch model

Default acceptance uses a local dev snapshot: local changes and self-tests → independent pre-merge verification → commit / push a non-protected branch and open a PR → required CI green → merge into `dev` → online dev deploys a revision containing the merge SHA → immediately fetch and synchronize local dev, pinning an acceptance SHA → non-producer executes ACs locally → G4 / Done. Online dev supplies revision readiness only, not the default acceptance environment; do not wait for continuous health or for merges to stop, and do not restart local acceptance whenever online dev advances. Synchronize a clean directory by fast-forward; preserve dirty / diverged work and use an isolated snapshot instead of reset / clean / force-push. Record the merge SHA, online deployed SHA and local acceptance SHA, verifying that the local snapshot contains the fix. After merging, the Leader registers and reads back a resumable wait: trusted deployment notifications first, otherwise revision checks every 5 minutes, at most 12 times within 1 hour, plus a deadline guard. Keep normal waiting in progress and silently check in without changes; on readiness close the wait and automatically synchronize for acceptance. Actually hand off repairable deployment failures and continue within existing authorization. Missing essential evidence / permissions, failures without automatic recovery or an expired wait mean BLOCKED. Perform online dev / test / sit or deployed T3 acceptance only when explicitly required by the user / product. Local results are not online deployed evidence; reviewed retains Required artifact two-layer gates. Follow `multica-verification` for synchronization, version pinning and recovery.

See `multica-verification` for post-deployment resumption and a copyable timed-rule template. PR merge or successful CI does not establish readiness: the actual deployed SHA must contain the merge SHA, including newer cumulative deployments.

- At G0 establish integration / deploy branch and environment mapping; default to a PR merge into `dev`, then synchronize local dev for acceptance once online deployment contains the change. Use `release/<ISSUE-KEY>-<slug>` only for an explicit product release-branch model. Never push directly to protected branches or add a test-release gate merely because the original bug came from test.
- @DevOps CI/CD **only honors the deploy branch**, never a feature branch.
- For multi-repo multi-service, every service shares the same deploy branch (don't guess a separate feature branch per frontend/backend).

## 4. Role split

| Role | Responsibility in the pipeline |
| --- | --- |
| @Leader | declare integration / deploy branch at G0 (default `dev`); after pre-merge verification and PR / required CI merge, await the online revision signal, synchronize the pinned local snapshot, and gate G2.5 (explicit online scope) and G3 |
| @DevOps | reuse automatic deployment and return deployed SHA by default; trigger build/deploy via `multica-artifact-cicd-sync` and return env URL only when automatic deployment is absent or separate online deployment is explicitly required (no business code) |
| @Tester | T1/T2 write cases & assess; run default acceptance on the synchronized pinned local dev snapshot, or deployed T3 after G2.5 when explicitly required |
| @FrontendDev / @BackendDev | implement and self-test on a non-protected feature branch, providing the changed-file list for pre-merge verification / T2 |

## 5. Degradation path without @DevOps / no CI

Reuse reachable same-revision environment evidence for Leader G2.5 without forcing DevOps participation or a new deployment. New build/deployment runs only after G2 PASS and required merge / push / release authorization.

- For library/CLI scope explicitly excluding deployment at G0, record reasoned N/A for G2.5 and deployed T3. The Leader independently verifies or dispatches Tester for local-regression gaps with commands, outputs and uncovered scope; this is not deployed T3 PASS. Work requiring deployment remains BLOCKED without CI/a real environment; missing DevOps alone does not waive the gate or permit local mocks.
- Trim gates by approved scope: absent CI does not mean deployment is unnecessary or automatically N/A. Retain independent verification, required review and necessary human G4 escalation; see `gates-and-evidence.md`.

## 6. Why it works

1. **Deploy and test decoupled**: DevOps only produces the env, Tester only consumes it — avoids "self-test, self-deploy, self-claim success".
2. **T1/T2 shift left**: cases prepared during design / coding, ready at implementation completion, not thought up after code is done.
3. **G2.5 hard-links T3**: testing must be on the real deploy env, avoids "tested on the dev machine then claim acceptance".
4. **Platform swappable**: all internal details live in the `multica-platform-*` layer; this methodology and the public role prompts carry zero internal binding.

## 7. Relationship to the three-layer skill model

```text
Role prompt (content) ── "use multica-artifact-cicd-sync to trigger CI/CD"
        │
Orchestration multica-artifact-cicd-sync ── calls ──┐
        │                                           │
Platform multica-platform-jenkins ─────────────────┘ (only place with CI URL / Job name / credentials)
```

A team onboarding its own internal network only fills the platform shell's `config.yaml` and `scripts/`; the upstream layers stay untouched.
