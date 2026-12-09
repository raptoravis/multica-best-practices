---
name: multica-platform-jenkins
description: Jenkins reads/writes including parameterized builds, polling and console logs. Platform skill with domain-credential priority; Python implementation for Windows/Linux.
metadata:
  credentials:
    priority:
      - ATLASSIAN_USER / ATLASSIAN_PASS
      - JIRA_USERNAME / JIRA_PASSWORD
      - JENKINS_USER / JENKINS_PASSWORD
  runtime:
    python: ">=3.10"
    deps: scripts/requirements.txt
---

# Platform · Jenkins

## Purpose

Trigger Jobs, poll builds, fetch consoleText and return build URLs. Python commands work across Windows/Linux. Job parameters are discovered from Jenkins API; never hardcode them.
Base URL: config jenkins.base_url / JENKINS_URL, with placeholder `http://<JENKINS_URL>` until configured.

## Required Agent flow

```text
1. Resolve service (jobs-catalog / issue_service_map) and Issue deploy branch, not feature branch.
2. Discover live parameters, seeding from lastSuccessfulBuild and overriding deploy branch:
   python scripts/trigger_env.py --env sit --service <service> --branch release/<ISSUE-KEY>-<slug> --discover-only --json
3. ready=false → provide missing --param values or BLOCKED with essential question.
4. Trigger through multica-artifact-cicd-sync → trigger_cicd.py --json.
```

Priority: --param > branch hint (branchName, etc.) > latest SUCCESS parameters > Jenkins defaults.

## Files

```text
multica-platform-jenkins/
├── SKILL.md
├── config.yaml
├── jobs-catalog.yaml     # dev/sit service → job mappings
├── reference.md
├── .env.example
└── scripts/
    ├── trigger_env.py
    ├── list_jobs.py
    ├── jenkins_cli.py
    ├── build_sit.py      # Compatibility alias for trigger_env --env sit
    └── lib/
```

## Dependencies

```bash
pip install -r scripts/requirements.txt
```

## List jobs

```bash
python scripts/list_jobs.py --env dev
python scripts/list_jobs.py --env sit --service <service>
```

## Discover parameters

```bash
python scripts/jenkins_cli.py discover-params --env sit --service <service> --branch release/<ISSUE-KEY>-<slug> --json
```

Example excerpt:

```json
{
  "ready":true,
  "last_success":{
    "number":795,
    "url":"http://<JENKINS_URL>/job/<JENKINS_JOB_NAME>/<BUILD_ID>/",
    "params":{"env":"sit","deployVersion":"1.75.0_795","branchName":"release/20260826"}
  },
  "parameters":[
    {"name":"branchName","last_success_value":"release/20260826","resolved":"release/<ISSUE-KEY>-<slug>","source":"hint:branch"},
    {"name":"deployVersion","last_success_value":"1.75.0_795","resolved":"1.75.0_795","source":"last_success"}
  ]
}
```

## Trigger (automatic parameter discovery)

```bash
python scripts/trigger_env.py --env sit --service <service> --branch release/<ISSUE-KEY>-<slug> --json
python scripts/trigger_env.py --env sit --service <service> --branch release/<ISSUE-KEY>-<slug> --param deployVersion=1.75.0_795 --json
```

## Credentials

| Variable | Meaning |
| --- | --- |
| ATLASSIAN_USER / ATLASSIAN_PASS | Preferred domain credentials |
| JIRA_USERNAME / JIRA_PASSWORD | Secondary domain-credential aliases |
| JENKINS_USER / JENKINS_PASSWORD | Skill .env fallback |
| JENKINS_CURL_RESOLVE | host:port:ip DNS override; see reference.md |

## Success

Exit code 0, every build result=SUCCESS, and build URL list returned.

## Orchestration relationship

`multica-artifact-cicd-sync` / trigger_cicd.py calls this package's Python scripts.

## Why it works

Discover-before-trigger accommodates per-project parameter names. Job mappings stay in jobs-catalog.yaml, keeping infrastructure details out of role prompts.
