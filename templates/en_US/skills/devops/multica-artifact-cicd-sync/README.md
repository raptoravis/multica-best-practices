# multica-artifact-cicd-sync guide

CI/CD orchestration converts code-review decisions into Jenkins trigger parameters and invokes **`multica-platform-jenkins`** for builds/deployments.

## 1. Dependencies

- Mount `multica-platform-jenkins`, which owns the Jenkins URL and credentials.
- Replace placeholder `issue_service_map` entries in this package's `config.yaml` with team Issue-prefix → service mappings.

## 2. Configuration

```bash
cp .env.example .env
# Usually no additional variables; Jenkins credentials belong to the platform skill's .env
```

## 3. Dependencies

```bash
pip install -r scripts/requirements.txt   # PyYAML; install platform dependencies separately
```

## 4. Scripts

| Script | Purpose | Example |
| --- | --- | --- |
| `trigger_cicd.py` | Trigger service CI/CD from review outcomes | `python scripts/trigger_cicd.py --issue <ISSUE-KEY> --env sit --service <service> --branch release/<ISSUE-KEY>-<slug> --discover-only --json` |
| `resolve_skills.py` | Resolve flat/grouped platform package paths | Internal module, no standalone CLI |
| `validate.py` | Validate input/configuration | `python scripts/validate.py` |

## 5. Notes

- Replace `<ISSUE_PREFIX_A>` and other mapping placeholders with team conventions.
- Real Jenkins URLs/job names belong only to `multica-platform-jenkins`; this orchestration package owns no infrastructure connection settings.
