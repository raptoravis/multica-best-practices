# multica-platform-confluence guide

Confluence platform shell for publishing designs/PRDs into configured spaces/pages. All connection values are placeholders; configure your instance in `.env`.

> Space/project/pageId/field IDs are examples, not verified team settings. Replace and verify them for the target instance before use. Platform configuration is authoritative; legacy orchestration settings are not substitutes.

## 1. Environment

```bash
cp .env.example .env
# Edit .env:
#   CONFLUENCE_URL=http://your-confluence.example.com:8090
#   CONFLUENCE_USER=<your-user>
#   CONFLUENCE_PASS=<your-pass>
#   CONFLUENCE_AUTH_MODE=basic
#   JIRA_USERNAME=<your-domain-user>      # Optional, takes precedence
#   JIRA_PASSWORD=<your-domain-pass>
```

Python entry points read process environment variables directly. Shell entry points load `.env`; do not assume Python does so.

Populate the sanitized `spaces.json` skeleton with the target instance's `key` / `name` values.

## 2. Dependencies

```bash
pip install -r scripts/requirements.txt
```

## 3. Scripts

| Script | Purpose | Example |
| --- | --- | --- |
| `publish_design.py` | Publish Markdown designs as Confluence pages | `python scripts/publish_design.py <ISSUE-KEY> docs/design/<ISSUE-KEY>/design.md --json` |
| `fetch_page.py` | Fetch pages as editable Markdown | `python scripts/fetch_page.py <CONFLUENCE_PAGE_ID> --output-dir data/` |
| `confluence.sh` | Bash creation/update/attachment wrapper | `bash scripts/confluence.sh --help` |

Page templates live in `scripts/templates/`, including `design-template.md` and `prd-template.md`.

## 4. Validation

```bash
bash scripts/validate.sh   # Check credentials and space configuration
```

## 5. Notes

- Replace `<CONFLUENCE_PARENT_PAGE_ID>` and space `key` placeholders in `config.yaml`.
- Never commit real page IDs, space keys or tokens.
