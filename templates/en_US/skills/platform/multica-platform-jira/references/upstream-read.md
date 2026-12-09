# Upstream reading (JIRA + linked Issues + Confluence)

All **producer roles** (PM / Architect / Designer / Frontend / Backend / Tester) execute this before starting work.

## Mandatory order

| Step | Action | Tool |
| --- | --- | --- |
| 1 | Read **current Issue** JSON | `get_issue.py` or `jira_cli.py get-issue` |
| 2 | Read **`linked_issues`**; select required links from the Issue references or Leader G0 notes | Same tools; optional `--with-linked` |
| 3 | Resolve **Issue Hub**, the first Confluence pageId | `get-confluence-url` / `resolve-parent-page-id` |
| 4 | Read PRD / existing child pages (design, contracts, T1/T2) | `multica-platform-confluence` / `fetch_page.py` |
| 5 | Read linked **Figma** for Designer/Tester/Frontend | `multica-platform-figma` |
| 6 | Information remains insufficient | **BLOCKED** + open questions; **never guess** |

## Which linked Issues are required?

Read these by default unless the Issue or Leader explicitly excludes them:

- `Relates` / related links and `Clone` / cloned-from links
- The blocking side of `Blocks` relationships: what blocks the current Issue
- Keys explicitly named in the description or reference section

A distant Epic is optional unless PM supplied no separate PRD and Leader requests Epic tracing.

## `--with-linked`

```bash
python scripts/get_issue.py --url "<JIRA_URL>" --with-linked -o data/jira-full.json
```

Adds `linked_issues_detail[]` with `key`, `summary`, `description_text` and `links` (Confluence/Figma).

For required entries, fetch every `links.confluence[]` page and list each Key + link in the deliverable's upstream references.

## References in deliverables

| Artifact | Example |
| --- | --- |
| PRD | Related requirement PROJ-100: [link]; differences in this requirement: … |
| Architecture | Increment to PROJ-100 design §3; unchanged parts remain at the link |
| API contract | Inherit PROJ-100 API-ID x-y; add API-ID … |
| T1/T2 | Regress PROJ-100 CASE-xxx; add CASE-… |

## Knowledge base

`multica-platform-knowledge-base` provides **Step 0.5 background/terminology** and cannot replace linked JIRA/Confluence full text. Label its output “KB reference, not an AC source”.

## Common failures

| Failure | Correction |
| --- | --- |
| Code from the current title alone | Read Issue + linked Issues + Confluence first |
| Copy a linked Story's entire AC into this PRD | Distinguish inherited and new AC- |
| Treat empty linked_issues as no history | Still inspect Issue Hub child pages for manually supplied, unlinked URLs |
