# Unified-entry validation

English | [中文](../zh_CN/onboarding-validation.md)

See the [quick start](../../QUICK-START.en.md) for normal onboarding. This page explains maintainer verification of first setup and repeated runs; it adds no user installation or configuration steps.

All default local configuration/state lives in root `.cache/`, covered by validation snapshots. Preview preserves legacy files without creating directories. Writes migrate connection settings, creation receipts, bridge mappings/logs and intake progress without changing task identities. Active legacy operations, configuration conflicts, dual state directories, concurrent edits or links stop migration; clearing mappings/recreating Issues is not a migration strategy. Explicit cleancache covers both configuration locations while retaining receipts and recovery backups.

## Automatic guidance regression (14 stages per language)

[Onboarding guidance regression](../../.github/workflows/onboarding-guidance.yml) runs automatically for PRs / pushes changing the unified entry, `scripts/**`, `templates/**` or that workflow, and also supports manual dispatch. Ubuntu and macOS each download official CLI 0.14.0 with pinned SHA-256 validation, run the formal unittest suite, fault injection and complete replay in both output languages, then upload sanitized `onboarding-guidance-<runner>` JSON. Download, checksum, stage or test failures fail the job; native replay cannot be skipped.

With an existing native CLI >=0.14.0, run locally:

```sh
python -B -m unittest discover -s scripts/tests -v
python -B scripts/tests/verify_guidance.py --cli-path '<NATIVE_CLI>' --output '<TEMP_DIR>/onboarding-guidance.json'
```

unittest discovers the CLI on PATH and also checks the standard desktop installation on Windows. Set the dedicated `MULTICA_GUIDANCE_CLI` environment variable to select a native executable. Missing automatic discovery produces a clear local skip; an invalid explicit path, rejected authentication or insufficient version fails. The standalone runner always requires actual replay. On POSIX, omit `--cli-path` to download checksum-validated 0.14.0, or select `--cli-version 0.14.1`. Windows requires `--cli-path`.

Each output language, `chs/en`, independently follows the same chain; output language does not change template language:

| Stage | Check |
| --- | --- |
| 01 | Cold preview exits 2, writes nothing and prints an executable run command |
| 02 | Follow the actual stage-01 hint, interactively install both Squads and record initial prompt order |
| 03 | Cached preview exits 0 without prompts or writes |
| 04 | Missing shared workspace selection exits 2; recovery retains `--bridge` |
| 05 | Explicit team preview includes the interface plan without writes |
| 06 | Follow the actual stage-04 hint, ask only for team selection, reuse config / both Squads and create the interface |
| 07 | Cached bridge preview has no prompts or writes |
| 07b | Actual local status returns stopped without writes |
| 08 | Follow the stage-06 startup hint; intercept daemon / bridge and execute real read-only bridge preflight |
| 09 | Preview the task from the hint without assignment, label or status changes |
| 10 | Follow the stage-06 status hint with controlled running feedback and no writes |
| 11 | Follow the stage-06 opt-in hint; only create a label, assign the member with no-start and associate the label, retaining todo |
| 12 | Repeat the same opt-in command without prompts or new writes |
| 13 | Actual bridge dry-run finds the eligible source and plans one private mirror Issue (no child tasks) without writes |

The replay extracts next commands from actual output instead of constructing substitutes. Fault injection removing hints or losing `--bridge` must fail with a language / stage diagnostic. Full snapshots include copied source files, product files, local config, API identities / bindings, tasks and labels, catching preview or repeat side effects beyond exit-code checks.

Replay uses temporary source copies and product directories, isolated HOME / Windows profiles, fixed fictional identities and an ephemeral loopback API. Service guards cover Windows / POSIX paths and reject unknown start / stop paths; real daemon or background bridge services never start. Evidence retains only stages, digests, counts and fixed identifiers, excluding raw output, Tokens and local absolute paths. No model / product command or live workspace is used. Actual task isolation, model authorization, public result delivery and independent G0/G4 acceptance remain separate. The existing real-terminal macOS acceptance below remains separately dispatched.

## Automated macOS acceptance

The [macOS onboarding acceptance](../../.github/workflows/macos-onboarding.yml) workflow runs only when manually dispatched, not on every push. Select Run workflow in GitHub Actions, or use:

```sh
gh workflow run macos-onboarding.yml --ref main
```

The job requires the actual system to be Darwin, then runs both setup and bridge regression suites on a macOS runner with Python 3.13. It downloads official Multica CLI 0.14.0 for the host architecture, verifies a pinned SHA-256, and runs the [terminal acceptance harness](../../scripts/tests/verify_onboarding.py).

The harness uses fresh temporary repos, Unicode paths with spaces, isolated HOME / CLI profiles, fictional identities and an ephemeral loopback API. Both regular development and optional bridging are checked:

1. Cold preview exits `2` without prompts, file writes or API calls.
2. A real POSIX pseudo-terminal executes `python multica-setup.py --mode run`, answering product path, only required facts still unresolved after discovery, masked Token and workspace / runtime prompts; bridging adds `--bridge`.
3. Known projects have required metadata STATIC_OK; unknown projects may stay PENDING but must remain context-BLOCKED without invented unit commands or inferred N/A. Both initialize the expected local config and Squads; optional gaps are reported honestly.
4. Remove the API URL and CLI path environment overrides used for first discovery, then run only `--mode run` with no input and reuse all saved settings.
5. Compare config/context byte digests, remote identities and skill bindings before and after the repeat; verify that a subsequent preview performs zero remote writes.

Host-preflight regressions must cover exact identities, completed/empty/unsupported/timed-out inventories, member boundaries and skill gaps. Daily Codex configuration, skill switches and existing Agent arguments must stay unchanged. Preview creates no inventory request; user-level inventory cannot substitute for actual-task coverage, and initialization/preflight never signs off G0/G4 (runtime G0/G4 auto-passes only under workflow rules when objectively confirmed with no real high risk, escalating to humans on high risk or uncertainty).

Validate local-skills request IDs separately from workspace/runtime entity IDs. The live API returns compact 32-hex UUIDs; canonical 36-character UUIDs also remain supported. Preserve the exact server-returned string in the polling URL instead of formatting it into another UUID representation. Accept only these two nonzero UUID forms; reject empty values, URNs, braces, paths, queries, fragments and encoded separators. Every poll must still match the original request and target runtime; malformed responses must not become successful empty inventories.

Live revalidation on 2026-12-05: unified --mode run exited 0 and the persisted inventory reported COMPLETED with eight observed skills. Arguments of the eleven observed Codex Agents, product MULTICA.md and local Codex configuration stayed unchanged. Actual-task evidence remains UNOBSERVED: this verifies requesting/polling/parsing and host inventory observation, without approving G0/G4 or proving task isolation.

The masked Token must never appear in terminal output. Temporary API servers and subprocesses close on success or failure, and temporary files are removed. Successful jobs upload `macos-onboarding-evidence`, containing only actual platform, Python / CLI versions, verified revision, counts and file digests. It excludes credentials, real identities and local absolute paths.

## Evidence and scope

### 2026-12-05: current QUICK-START replay

This run tested the current uncommitted worktree using native CLI 0.14.1, temporary repos/profiles and a loopback API. No production team task or daily configuration was changed.

| Check | Observed result |
| --- | --- |
| First initialization | Regular/bridge and known/pending POSIX terminal cases passed; two Squads, honest unknowns and write-free preview |
| Cached repeat | Complete context required no input and preserved config/context bytes, identities and bindings; unresolved required facts still prompted |
| Printed commands | Fourteen native-CLI stages passed in each output language, extracting actual commands; that runner intercepts daemon/bridge startup for preflight |
| Native daemon prerequisite | An isolated profile with environment credentials but no saved native login failed startup with exit 1; QUICK-START and hints now explain this prerequisite |
| Dedicated service case | Actual daemon and bridge processes started, reused their processes on repeat, reported status and stopped in a disposable profile; saved login/provider availability were fixtures, and model operations were refused |
| Task entry | Actual bridge lifecycle and native Issue creation/Squad-assignment requests passed; opt-in made exactly three required writes, repeated with zero writes and preserved todo status |

These isolated results do not establish real model authentication, workspace monitoring, model/business execution, experimental Agent guidance or human G0/G4. All temporary services stopped, with real settings and daily Codex configuration fingerprints unchanged. Native daemon saved login and setup API credentials are separate prerequisites; an existing usable runtime only requires bridge startup.

The macOS record below describes the flow at revision `1715013`. New pending-project acceptance for recommendation-based setup must be judged from a run of that implementation.

On 2026-12-04, [this run](https://github.com/raptoravis/multica-best-practices/actions/runs/47343224882) passed on a real GitHub macOS runner at code revision `1715013`. Its `macos-onboarding-evidence` artifact contains the results.

| Check | Observed result |
| --- | --- |
| Environment | macOS 26.7.2 / ARM64, Python 3.13.17, official CLI 0.14.0 darwin/arm64 |
| Regression suites | 100 setup and 164 bridge tests passed, with no skips |
| Regular mode | Cold setup passed; repeat needed zero prompts and preserved all 3 config/context files byte for byte |
| Bridge mode | Cold setup passed; repeat needed zero prompts and preserved all 4 config/context files byte for byte |
| Context and identities | Both modes reported `STATIC_OK` and zero optional gaps; Agent/Squad identities and skill bindings stayed unchanged |
| Preview and connections | Zero remote preview writes; no external connection attempts observed |

This run exposed and fixed false context-helper containment failures through `/var` and `/private/var` aliases. Regression coverage now checks detection, completion, inspection and repeats through ancestor aliases while continuing to reject root/descendant links and traversal. Windows and Ubuntu previously passed 100 setup and 164 bridge tests each for the Python migration.

This checks actual macOS processes, terminal and filesystem behavior, plus the native CLI against an isolated API. It uses no live team account, executes no product build/test commands and starts no model or daemon. It does not establish model authentication, actual per-role host isolation, platform connectivity or independent G0/G4 acceptance. This run covers ARM64; Intel Macs were not tested. Python 3.9 minimum-version compatibility still has syntax checks only.

Maintainers can also run the same program on an existing macOS or Linux host; it downloads and verifies the native CLI by default:

```sh
python -B scripts/tests/verify_onboarding.py --require-system Darwin --output '/tmp/macos-onboarding.local.json'
```

Use `--require-system Linux` on Linux. An existing CLI >=0.14.0 can be supplied with `--cli-path '<NATIVE_CLI>'`. The system guard rejects mismatched actual hosts; a Linux result cannot serve as macOS evidence.

Production onboarding and bridge use a numeric >=0.14.0 floor with no version whitelist. Acceptance downloads are checksum-pinned: default `0.14.0` or `--cli-version 0.14.1` selects tested assets, not a production restriction. Use `--output-lang chs/en` for independent per-run output (Chinese by default). Auth cases also cover masked initial-rejection recovery, write-free cancellation, headless failures, validated URL/Token pair persistence and stable repeats; credentials cannot change after identity selection while keeping stale preflight results.
