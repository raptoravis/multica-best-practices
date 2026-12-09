---
name: multica-platform-confluence
description: Confluence reads/writes including page retrieval, PRD HTML creation and Markdown design publishing. Platform skill decoupled from JIRA and called by artifact orchestration; prefer Python CLI across platforms.
metadata:
  credentials:
    priority:
      - JIRA_USERNAME / JIRA_PASSWORD
      - CONFLUENCE_USER / CONFLUENCE_PASS
  landing:
    prd_parent_page_id: config confluence.default_parent_page_id
    artifact_parent_from_jira: "Confluence requirement page (Issue Hub) in JIRA description"
    artifact_parent_fallback: config confluence.design_parent_page_id
    design_local_draft: docs/design/<ISSUE-KEY>/design.md
---

# Platform · Confluence

## Platform collaboration

Artifact/T1 skills invoke this **platform-layer** package by name. Read with fetch_page.py / fetch_page_by_url.py; write with publish_design.py / PRD HTML. Real URLs/credentials remain in local platform settings.

## Purpose

Fetch full existing pages and publish PRD/design artifacts with **stable page links**, decoupled from `multica-platform-jira`.
Prefer Python on Windows/macOS/Linux; confluence.sh is optional Unix convenience.

## Issue Hub parent-page model

The Issue carries its JIRA Key; the Confluence requirement page linked in JIRA is its PRD/document root.

| Artifact | Parent | Behavior |
| --- | --- | --- |
| PRD | Team default directory or existing requirement page | PM creates/updates |
| Technical design and later artifacts | **Confluence requirement page resolved from JIRA** | Upsert child page |
| Fallback | config confluence.design_parent_page_id | Only when JIRA has no Confluence link |

Resolve through `multica-platform-jira` / jira_cli.py get-confluence-url or resolve-parent-page-id.

## Files

```text
multica-platform-confluence/
├── SKILL.md
├── config.yaml
├── spaces.json
├── .env.example
└── scripts/
    ├── confluence.sh
    ├── fetch_page.py
    ├── fetch_page_by_url.py
    ├── publish_design.py
    ├── lib/md_to_confluence.py
    ├── lib/html_to_md.py
    ├── requirements.txt
    └── templates/
        ├── prd-template.md
        ├── design-template.md
        ├── backend-api-template.md
        ├── frontend-impl-template.md
        ├── test-t1-template.md
        └── test-t2-template.md
```

## Read

```bash
pip install -r scripts/requirements.txt
python scripts/fetch_page.py <page_id> --output-dir <output_dir> --jira-key <ISSUE-KEY>
# URL retrieval with rich JSON/images, used by Tester fetch_all
python scripts/fetch_page_by_url.py --url "<confluence-url>" --output out.md --json out.json --image-dir ./images
```

Optional Unix: `bash scripts/confluence.sh fetch-page <page_id> ...`.
Typical chain: JIRA Issue → Jira get-confluence-url → Confluence fetch_page.py reads PRD/design full text.

## Write technical design (Markdown → Confluence)

1. @Architect writes `docs/design/<ISSUE-KEY>/design.md` using scripts/templates/design-template.md.
2. Publish under the **JIRA requirement page by default**, with link write-back:

```bash
python scripts/publish_design.py <ISSUE-KEY> docs/design/<ISSUE-KEY>/design.md --append-jira --json
```

| Flag | Purpose |
| --- | --- |
| --append-jira | Append published design link to Issue through Jira platform |
| --parent <pageId> | Explicit parent overrides JIRA resolution |
| --no-parent-from-jira | Use configuration fallback without JIRA resolution |
| --space / --title | Override space/title |

Same space + title updates the existing page version. Title gets an `[AI]` suffix automatically.

## Write PRD HTML

Use `bash scripts/confluence.sh create-page ...`, normally through `multica-pm-artifact-publish`. JSON output is available with --json; --content-file avoids large inline HTML arguments.

## Artifact/phase relationships

| Caller | Calls |
| --- | --- |
| `multica-pm-artifact-publish` | PRD HTML create-page |
| `multica-artifact-architect` / `-backend` / `-frontend` | publish_design.py |
| `multica-test-t1-design` | fetch_page_by_url.py through fetch_all |

See the [platform matrix](../../../../../docs/en_US/platform-collaboration.md).

## Agent compatibility

- Use documented credential priority; never print passwords.
- Establish space, parent pageId and title before external writes.
- Prefer scripts over handwritten REST.
- Resolve `multica-platform-jira` via MULTICA_SKILLS_ROOT or mounted package directories; source groups live under templates/<lang>/skills/platform/.

## Adapt to a new team

1. Set config confluence.url/default_space/fallback design_parent_page_id.
2. Normal flow derives parent from the Issue's PRD link, without per-Issue page-ID edits.
3. Add projects.<JIRA-PREFIX>.confluence_space for new projects.

## Why it works

Issue-derived parents keep documents in one requirement tree. Cross-platform Python and shared platform capabilities keep artifact orchestration thin.
