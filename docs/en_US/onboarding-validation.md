# Unified-entry validation

English | [中文](../zh_CN/onboarding-validation.md)

See the [quick start](../../quick-start.en.md) for normal onboarding. This page explains maintainer verification of first setup and repeated runs; it adds no user installation or configuration steps.

## Automated macOS acceptance

The [macOS onboarding acceptance](../../.github/workflows/macos-onboarding.yml) workflow runs only when manually dispatched, not on every push. Select Run workflow in GitHub Actions, or use:

```sh
gh workflow run macos-onboarding.yml --ref main
```

The job requires the actual system to be Darwin, then runs both setup and bridge regression suites on a macOS runner with Python 3.13. It downloads official Multica CLI 0.14.0 for the host architecture, verifies a pinned SHA-256, and runs the [terminal acceptance harness](../../scripts/tests/verify_onboarding.py).

The harness uses fresh temporary repos, Unicode paths with spaces, isolated HOME / CLI profiles, fictional identities and an ephemeral loopback API. Both regular development and optional bridging are checked:

1. Cold preview exits `2` without prompts, file writes or API calls.
2. A real POSIX pseudo-terminal executes `python multica-setup.py --mode run`, answering product path, adopting project recommendations, masked Token and workspace / runtime prompts; bridging adds `--bridge`.
3. Known projects have required metadata STATIC_OK; unknown projects may stay PENDING but must remain context-BLOCKED without invented unit commands or inferred N/A. Both initialize the expected local config and Squads; optional gaps are reported honestly.
4. Remove the API URL and CLI path environment overrides used for first discovery, then run only `--mode run` with no input and reuse all saved settings.
5. Compare config/context byte digests, remote identities and skill bindings before and after the repeat; verify that a subsequent preview performs zero remote writes.

The masked Token must never appear in terminal output. Temporary API servers and subprocesses close on success or failure, and temporary files are removed. Successful jobs upload `macos-onboarding-evidence`, containing only actual platform, Python / CLI versions, verified revision, counts and file digests. It excludes credentials, real identities and local absolute paths.

## Evidence and scope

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
