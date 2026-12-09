---
name: multica-artifact-frontend
description: "Thin orchestration for frontend artifacts: defines the frontend implementation spec and lands it via multica-platform-confluence + multica-platform-jira. Used by @FrontendDev to publish page/interaction specs."
metadata:
  orchestrates:
    - multica-platform-confluence
    - multica-platform-jira
  local_draft: "docs/frontend/<ISSUE-KEY>/impl-spec.md"
---

# Artifact · Frontend (Thin Orchestration)

## Purpose

**Defines only what the frontend implementation spec contains and how to self-check before publishing.** Confluence publishing and JIRA write-back are encapsulated in platform skills. Implementation code lives in the product repository; this document gives reviewers, testers, and the Leader a structured reference.

> This skill contains **no scripts**; coding and UX conventions live in `multica-frontend-impl`.

## Platform Collaboration

| Platform skill | Purpose in this skill |
| --- | --- |
| `multica-platform-jira` | Read Issue / write back the impl-spec link |
| `multica-platform-confluence` | Publish `impl-spec.md` as an Issue Hub child page |
| `multica-platform-figma` | Read design links (supplied upstream by Designer / Issue) |

Look up credentials and CLI details **only in platform skills**.

## Standard @FrontendDev Flow

```text
1. multica-frontend-impl       — Read upstream inputs (PRD / architecture / UI / API)
2. Write docs/frontend/<ISSUE-KEY>/impl-spec.md (before coding or updated during impl)
3. Self-check (table below)
4. multica-platform-confluence — publish_design.py --append-jira
5. Implement pages/components + tests
6. Return Confluence link + code evidence to Leader
```

## Parent Page (Issue Hub)

The **Confluence requirement page** linked in the JIRA description is the parent page; the frontend implementation spec is published as its **child page** alongside architecture design and API contracts.

## Implementation Spec Checklist (Self-Check Before Publish)

Local draft: `docs/frontend/<ISSUE-KEY>/impl-spec.md`
Baseline template: `multica-platform-confluence/scripts/templates/frontend-impl-template.md`

| Section | Required | Content requirements |
| --- | --- | --- |
| **Document Header** | Yes | Author, date, version, status, JIRA, PRD, architecture, UI, and API links |
| **Pages & Routes** | Yes | Page · route · entry point · AC- mapping |
| **Interactions & States** | Yes | Actions/feedback; **empty / loading / error / unauthorized states** |
| **Component Mapping** | Yes | UI region · component · reuse vs. new |
| **API Integration** | When applicable | API-ID · call trigger · error UX |
| **Forms & Validation** | When applicable | Rules · validation copy · BR- mapping |
| **UX & Accessibility** | As needed | Responsive layout, keyboard nav, perceived performance |
| **Mock Strategy** | When backend unready | Mock location and switch-off criteria |
| **Verification Plan** | Yes | Component / manual / E2E checks · AC- mapping |
| **Revision History** | Yes | Incrementing versions |

If self-check FAILS -> complete the document first; do not invoke platform skills.

## Landing (Platform Skill)

```bash
pip install -r multica-platform-confluence/scripts/requirements.txt
python multica-platform-confluence/scripts/publish_design.py \
  <ISSUE-KEY> docs/frontend/<ISSUE-KEY>/impl-spec.md \
  --append-jira --json
```

JIRA append block: `h3. Frontend Implementation`.

## Role Usage

```text
Write impl-spec.md per multica-artifact-frontend,
self-check, publish to Confluence via platform skill, and return the stable link.
```

## Why It Works

Extracts interactions and state handling from code into a reviewable document under the requirement tree, sharing the same Issue Hub as backend contracts and architecture design so downstream roles never lose context.
