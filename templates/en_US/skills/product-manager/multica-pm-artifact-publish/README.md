# multica-pm-artifact-publish

PRD publication orchestration using **`multica-platform-confluence`** and **`multica-platform-jira`**, without duplicated REST scripts.

## Quick start

1. Copy this package and both platform skills into Multica Skills, or set `MULTICA_SKILLS_ROOT` to the installation root or grouped `templates/<lang>/skills/` directory.
2. Configure credentials; workspace domain credentials take precedence:

```bash
cp ../multica-platform-confluence/.env.example ../multica-platform-confluence/.env
cp ../multica-platform-jira/.env.example ../multica-platform-jira/.env
```

For role-grouped installations, locate packages by skill name rather than assuming sibling directories.

3. Configure team destinations:

- Confluence PRD parent: `multica-platform-confluence/config.yaml`
- JIRA fields/projects: `multica-platform-jira/config.yaml`

## Orchestration script

```bash
export MULTICA_SKILLS_ROOT="<SKILLS_ROOT>"
bash scripts/publish-prd.sh --project PROJ --summary "Title" --html-file prd.html   -- --need-user user --background "..."
```

## Documentation

Read `SKILL.md`. Platform commands are documented in the named `multica-platform-confluence` and `multica-platform-jira` packages; do not hardcode installation paths.
