# multica-platform-jenkins guide

Jenkins platform shell for builds, deployments and promotions. URLs and credentials are placeholders; supply your Jenkins instance in `.env`.

## 1. Environment

```bash
cp .env.example .env
# Edit .env:
#   JENKINS_URL=http://your-jenkins.example.com:8080
#   JENKINS_USER=<your-user>
#   JENKINS_PASSWORD=<your-pass>
```

`config.yaml` also supports `jenkins.base_url`, authentication mode (`api-token` / `basic`) and `curl_resolve` for instance-specific address resolution.

## 2. Dependencies

```bash
pip install -r scripts/requirements.txt
```

## 3. Scripts

| Script | Purpose | Example |
| --- | --- | --- |
| `trigger_env.py` | Trigger dev/sit builds for services and a branch | `python scripts/trigger_env.py --env sit --service <service1>,<service2> --branch release/<ISSUE_KEY>-xxx --json` |
| `build_sit.py` | Trigger sit builds | `python scripts/build_sit.py --service <service> --branch <deploy-branch>` |
| `promote_prod.py` | Promote configured projects to prod | `python scripts/promote_prod.py --project <project> --version <version>` |
| `list_jobs.py` | List catalog jobs | `python scripts/list_jobs.py` |
| `validate.py` | Validate platform configuration | `python scripts/validate.py` |

Populate `jobs-catalog.yaml` with logical service → Jenkins full job-name mappings.

## 4. Notes

- Replace placeholder URLs/IPs/job names locally; **never commit real values**.
- Production promotion requires independent two-person approval; scripts do not supply or bypass that approval.
