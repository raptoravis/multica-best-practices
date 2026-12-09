---
name: multica-artifact-architect
description: Thin Architect artifact orchestration validating design drafts and publishing through multica-platform-confluence and multica-platform-jira.
metadata:
  orchestrates:
    - multica-platform-confluence
    - multica-platform-jira
  local_draft: "docs/design/<ISSUE-KEY>/design.md"
---

# Artifact · Architect (thin orchestration)

## Purpose

Define artifact content and pre-publication checks. Platform skills own Confluence upload, parent resolution and JIRA write-back.
Optional Unix wrapper: `scripts/publish-design.sh` resolves dependencies and delegates. Prefer the Confluence Python CLI across Windows/macOS/Linux.

## Platform collaboration

| Platform | Use |
| --- | --- |
| `multica-platform-jira` | Resolve Issue Hub / Confluence requirement pageId |
| `multica-platform-confluence` | publish_design.py publishes design.md |

Consult only platform skills for credentials and CLI details.

## Architect workflow

```text
1. multica-technical-design → docs/design/<ISSUE-KEY>/design.md
2. Self-check below
3. multica-platform-confluence → publish_design.py; parent defaults to Issue's Confluence requirement page
4. multica-platform-jira → --append-jira performs write-back, or separately append-artifact-link
5. Return Confluence link to Leader
```

## Issue Hub parent rules

The Issue already has a JIRA Key; its linked Confluence requirement page is the document root.

| Rule | Meaning |
| --- | --- |
| Default parent | First pageId resolved by Jira get-confluence-url, the PRD/full requirement page |
| Children | Technical design and later Confluence artifacts are children of that page |
| Fallback | Confluence config design_parent_page_id only when JIRA has no requirement link |

Leader/downstream reads: Jira get-confluence-url → Confluence fetch-page.

## Required draft self-check

Draft: `docs/design/<ISSUE-KEY>/design.md`; baseline at `multica-platform-confluence/scripts/templates/design-template.md`.

| Section | Required | Content |
| --- | --- | --- |
| Document header | Yes | Author, creation time, version, status, JIRA, upstream PRD |
| Understanding | Yes | Align with PRD/Issue without scope expansion |
| Non-goals | Yes | Explicit exclusions |
| Proposed changes | Yes | Minimum viable solution |
| Affected components | Yes | Component/file/service, change type, explanation |
| Data/state | When applicable | Entities/fields/state changes |
| API/contract boundaries | When applicable | Frontend/backend/UI responsibilities |
| Implementation steps | Yes | Executable steps for FrontendDev/BackendDev |
| Verification plan | Yes | Check, method, AC- |
| Traceability | Yes | AC-/FR-/BR- → design decisions → implementation steps |
| Risks/boundaries | Yes | RISK-n, risk, mitigation |
| Review responses | Re-review | Respond to every ArchReviewer REV-n |
| Revision history | Yes | Date, version, author, change |

Failed self-check → revise draft before platform calls.

## Publish through platform

In the mounted `multica-platform-confluence` package, use the draft's actual path:

```bash
pip install -r scripts/requirements.txt
python scripts/publish_design.py <ISSUE-KEY> <PRODUCT_REPO>/docs/design/<ISSUE-KEY>/design.md --append-jira --json
```

Default parent derives from JIRA. `--no-parent-from-jira` disables resolution; `--parent <pageId>` explicitly overrides it. Separate link write-back uses Jira `jira_cli.py append-artifact-link`.
See the named platform skills for details. Optional local wrapper:

```bash
bash scripts/publish-design.sh <ISSUE-KEY> <path-to-design.md>
```

## Role usage

Write with multica-technical-design → validate with multica-artifact-architect → publish through platform skills → return link.

## Why it works

Artifact rules/orchestration stay thin; platforms own connection capabilities. Issue-derived PRD links naturally group related documents without global hardcoded page IDs.
