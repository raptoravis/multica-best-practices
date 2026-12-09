# Jenkins CI/CD reference (CI/CD space · dev / sit)

Full job catalog: `jobs-catalog.yaml`, mapping logical `service` to `<jenkins-job-dev-pattern>` / `<jenkins-job-sit-pattern>` / `<jenkins-job-crm-dev-pattern>`.

## Environments

| Environment | Job naming | Example |
| --- | --- | --- |
| dev | `<jenkins-job-dev-service>` / `<jenkins-job-crm-dev-service>` | `<jenkins-job-dev-example>` |
| sit | `<jenkins-job-sit-service>` | `<jenkins-job-sit-example>` |

Base URL: `http://<JENKINS_URL>`.

## Commands

```bash
# List all triggerable sit services
python scripts/list_jobs.py --env sit
# Resolve one service's job
python scripts/list_jobs.py --env dev --service <service>
# Build a deploy branch, not a feature branch
python scripts/trigger_env.py --env dev --service <service> --branch release/<ISSUE_KEY>-xxx
python scripts/trigger_env.py --env sit --service <service1>,<service2> --branch release/<ISSUE_KEY>-xxx --json
```

## Orchestration (Multica DevOps)

Invoke `multica-artifact-cicd-sync` by its mounted skill name:

```bash
python scripts/trigger_cicd.py --issue <ISSUE_KEY> --env dev --service <service> --branch release/<ISSUE_KEY>-xxx --json
```

Once team mappings replace `<ISSUE_PREFIX_A>` / `<ISSUE_PREFIX_B>` / `<ISSUE_PREFIX_C>` / `<ISSUE_PREFIX_D>` in `issue_service_map`, `--issue` can infer `--service`.

## Naming exceptions recorded in the catalog

| service | dev | sit |
| --- | --- | --- |
| apisix-v3 | <jenkins-job-dev-example-1> | <jenkins-job-sit-example-1> |
| <service-gw-jurisdiction> | <jenkins-job-dev-example>_gw_jurisdiction_service | <jenkins-job-sit-example-2> |
| pmm-report-generator | <jenkins-job-dev-example-3> | <jenkins-job-sit-example-3> |
| modelService | <jenkins-job-dev-example-4> | <jenkins-job-sit-example-4> |

## Build displayName patterns

- dev: `{build}_{module}_{branch}_dev_{version}`
- sit: `{build}_{module}_{branch}_sit_{version}` or `deployVersion_sit_{version}`

## Parameters

By default, copy every parameter from the job's latest **SUCCESS** build and override only branch parameters (`branchName` / `branch` / `gitBranch`…) with `--branch`. `--param` overrides any field; `--no-last-success` disables seeding.

```bash
# Discover last_success and resolved values
python scripts/trigger_env.py --env sit --service <service> --branch release/<ISSUE_KEY>-xxx --discover-only --json
# Trigger; retain deployVersion/env from latest SUCCESS
python scripts/trigger_env.py --env sit --service <service> --branch release/<ISSUE_KEY>-xxx --json
# Explicit parameter override
python scripts/trigger_env.py --env sit --service <service> --branch release/<ISSUE_KEY>-xxx --param deployVersion=1.75.0_795 --json
```

## Cross-platform

Python 3 commands work on Windows/Linux. JIRA write-back still requires Bash.
