---
name: multica-pm-artifact-publish
description: ProductManager PRD publication orchestration for Confluence and JIRA Story creation/updates, stable links and optional DingTalk; supports revisions after review.
metadata:
  orchestrates:
    - multica-platform-confluence
    - multica-platform-jira
  origin:
    - multica-pm-artifact-publish
  credentials:
    priority:
      - JIRA_USERNAME / JIRA_PASSWORD
version: 2.0.0
---

# PM artifact publication (orchestration)

## Purpose

PRD-specific orchestration invokes platform skills to **create/update** Confluence pages and JIRA Stories and returns stable links. Do not duplicate REST scripts. `multica-pm-requirement-spec` owns content; this skill owns where to publish and how to revise.

## Platform collaboration

| Skill | Use |
| --- | --- |
| `multica-platform-confluence` | Create/update/read PRD pages |
| `multica-platform-jira` | Create/update Stories, append descriptions, transitions and DingTalk |

Credentials: JIRA_USERNAME / JIRA_PASSWORD; consult platform skills for resolution.
Copyable [Agent instructions](references/agent-instructions.md) and [publication workflow](references/publish-workflow.md).

## ProductManager flow

```text
1. multica-pm-requirement-spec → structured PRD + revision history
2. multica-pm-artifact-publish → Confluence + JIRA + optional DingTalk
```

## Workflow A: first publication (create)

1. In the mounted `multica-platform-confluence` package, create a page under the PRD parent using HTML/Markdown from the spec:

```bash
bash scripts/confluence.sh create-page "<title>" "<parent_id>" "<html>" "<space>"
```

2. In `multica-platform-jira`, create a Story whose description contains the Confluence link:

```bash
bash scripts/jira.sh create-story --project <KEY> --summary "<title>" --description "<body and Confluence link>"
```

3. Optional DingTalk: Jira platform notify-story. Alternatively use this package's orchestration script:

```bash
export MULTICA_SKILLS_ROOT="<SKILLS_ROOT>"
bash scripts/publish-prd.sh --project PROJ --summary "Title" --html-file prd.html -- --need-user <user> --background "..."
```

4. Return Confluence URL, JIRA Key, creation time and revision version to Leader.

## Workflow B: update after review

Never repeat create-story for the same requirement.

1. Update/upsert the **same** Confluence page, preserving pageId and recording revisions in the body.
2. Update/append the **same** Story summary/description with revision vN and Confluence link; never create a replacement Story.
3. Return updated links/version for ProductReviewer re-review through Leader.

## Workflows C–E

Transitions, scheduling and Wiki-blocked fallback use the named platform skills. Workflow E places the full PRD in the JIRA description with an explicit degradation note; add the Confluence page/link after recovery.

## Configuration

- PRD parent/space: `multica-platform-confluence/config.yaml`
- JIRA fields/project: `multica-platform-jira/config.yaml`
- This package's config.yaml: PRD defaults/notification mapping for compatibility, never platform credentials

## Role usage

Structure with multica-pm-requirement-spec → publish here → on Review FAIL revise the spec and update via Workflow B, without creating another Story.

## Why it works

Shared platform skills centralize capabilities. Separate create/update flows prevent duplicate Stories during review. Resolve by skill name and MULTICA_SKILLS_ROOT rather than hardcoded paths.
