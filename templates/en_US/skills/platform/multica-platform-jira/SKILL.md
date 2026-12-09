---
name: multica-platform-jira
description: JIRA reads/writes including Issue queries, Confluence links, Story creation, transitions, scheduling, description write-back and DingTalk. Platform skill decoupled from Confluence; prefer cross-platform jira_cli.py.
metadata:
  credentials:
    priority:
      - JIRA_USERNAME / JIRA_PASSWORD
      - JIRA_USER / JIRA_PASS
---

# Platform · JIRA

## Platform collaboration

Artifact and T1 skills invoke this **platform-layer** capability by name. Reads: get_issue.py / get-confluence-url. Writes: Story / append / transition. Instance URLs, projects and credentials stay in platform configuration, never role prompts.

## Purpose

Query Issues, resolve the **Confluence requirement page (Issue Hub)**, create Stories, transition/schedule, append descriptions and notify DingTalk.
Prefer `python scripts/jira_cli.py` on Windows/macOS/Linux. Optional `jira.sh` supplies the full Unix wrapper and is not required by artifact flows.

## Issue Hub

The **first Confluence pageId** in the JIRA description/remote links is the current requirement's PRD/Hub.

- Subsequent design artifacts become children of that page, resolved by `multica-platform-confluence` / publish_design.py.
- Leader/downstream: resolve link here, then fetch full text with Confluence fetch_page.py.
- `get_issue.py` returns linked_issues; mandatory upstream reading is specified in [`references/upstream-read.md`](references/upstream-read.md) and the [multi-repo guide](../../../../../docs/en_US/multi-repo-and-issue-links.md).

## Files

```text
multica-platform-jira/
├── SKILL.md
├── config.yaml
├── .env.example
└── scripts/
    ├── jira_cli.py          # Recommended cross-platform entry
    ├── get_issue.py         # Issue JSON for Tester fetch_all
    ├── jira.sh              # Optional Unix wrapper
    ├── lib/jira_client.py
    └── requirements.txt
```

## Read

```bash
pip install -r scripts/requirements.txt
# Full JSON: Confluence/Figma links, attachments, linked_issues
python scripts/jira_cli.py get-issue --url "https://jira.example.com/browse/PROJ-123" --output data/jira.json
python scripts/get_issue.py --url "https://jira.example.com/browse/PROJ-123" --output data/jira.json
# Include one level of linked Issue descriptions/links
python scripts/get_issue.py --url "https://jira.example.com/browse/PROJ-123" --with-linked -o data/jira-full.json
python scripts/jira_cli.py get-confluence-url <ISSUE-KEY> --json
python scripts/jira_cli.py resolve-parent-page-id <ISSUE-KEY>
```

Optional Unix calls: `bash scripts/jira.sh get-issue <ISSUE-KEY>` or `search`.

## Write artifact links

```bash
python scripts/jira_cli.py append-description <ISSUE-KEY> "<wiki block>"
python scripts/jira_cli.py append-artifact-link <ISSUE-KEY> --section "Design Document" --title "Example [AI]" --url "https://confluence.example.com/pages/viewpage.action?pageId=<PAGE_ID>" --source design.md
```

`publish_design.py --append-jira` invokes equivalent write-back after successful publication.

## Artifact/phase relationships

| Caller | Calls |
| --- | --- |
| `multica-pm-artifact-publish` | create-story / transition / scheduling / notifications |
| `multica-artifact-architect` | get-confluence-url / append-artifact-link; Confluence publishes |
| `multica-artifact-backend` / `-frontend` | append-artifact-link |
| `multica-test-t1-design` | get_issue.py / get-issue; team-provided tracker importer is intentionally not shipped |

Full [platform matrix](../../../../../docs/en_US/platform-collaboration.md).

## Adapt to a new team

Edit `config.yaml`: `jira.url`, `projects.*.fields` and notification mappings. Export credentials before Python CLI calls; shell entry points load `.env`.

## Why it works

The Issue already carries its JIRA identity and PRD link, so roles need no hardcoded parent pages. The Python CLI avoids a Bash dependency on Windows.
