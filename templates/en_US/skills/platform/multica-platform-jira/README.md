# multica-platform-jira guide

JIRA platform shell for Issues, comments, status transitions and DingTalk notifications. URLs and credentials are placeholders; supply your instance through `.env`.

> Spaces, projects, pageId and field IDs are examples, not working team settings. Verify and replace them before first use. Platform configuration is authoritative; legacy orchestration configuration does not replace it.

## 1. Environment

```bash
cp .env.example .env
# Edit .env:
#   JIRA_URL=http://your-jira.example.com:8080
#   JIRA_USER=<your-user>
#   JIRA_PASS=<your-pass>
#   JIRA_USERNAME=<your-domain-user>      # Optional, takes precedence
#   JIRA_PASSWORD=<your-domain-pass>
#   DINGTALK_WEBHOOK=<webhook-token>       # Optional notifications
```

`JIRA_USERNAME` / `JIRA_PASSWORD` take precedence over `JIRA_USER` / `JIRA_PASS`. Shell entry points load this platform's `.env`; Python entry points read process variables directly and do not automatically load `.env`.

## 2. Entry points

Prefer cross-platform `scripts/jira_cli.py` / `scripts/get_issue.py`; Unix can use `scripts/jira.sh`. Install `scripts/requirements.txt` and export credentials before Python calls.

```bash
bash scripts/jira.sh --help
python scripts/get_issue.py --url "https://jira.example.com/browse/<ISSUE-KEY>" --output data/jira.json
bash scripts/jira.sh get-issue <ISSUE-KEY>
bash scripts/jira.sh search "project = <PROJECT-KEY>" 20
```

Replace field placeholders such as `<JIRA_CUSTOM_FIELD_XXX>` in `config.yaml` with your instance's real customId.

## 3. Validation

```bash
bash scripts/validate.sh   # Check credentials and required fields
```

## 4. Notes

- Populate `customId`, `pageId` and project `id` placeholders for the target instance.
- Never commit real tokens/passwords in `.env` or `config.yaml`.
