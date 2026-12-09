# T1 collection orchestration guide

Platform reads/writes belong to `multica-platform-jira`, `multica-platform-confluence` and `multica-platform-figma`. This guide covers T1 **`fetch_all.py` orchestration** and credential ownership.

## Overview

Jira Issue → Confluence requirement → Figma design → materials for case generation.

## 1. Authentication

Credential names, precedence and connection settings are maintained **only by the relevant `multica-platform-*` skill**:

- Jira/Confluence: respective platform skills; local debugging may use `config.local.env.example` → `config.local.env`, never committed
- Figma: `multica-platform-figma`
- Optional Step 0.5b knowledge base: `multica-platform-knowledge-base` / `kb_ask.py`

## 2. Input formats

### Jira Issue URL

```text
https://your-domain.atlassian.net/browse/PROJ-123
https://your-domain.atlassian.net/browse/PROJ-123?atlOrigin=...
```

The description should contain at least a Confluence requirement link or Figma UI-design link for extraction.

### Confluence URL

```text
https://your-domain.atlassian.net/wiki/spaces/SPACE/pages/123456/Page+Title
https://your-domain.atlassian.net/wiki/spaces/SPACE/pages/123456
# Space overview requires a page title to resolve a specific page
https://your-domain.atlassian.net/wiki/spaces/SPACE/overview
```

Extract title/version, Markdown body, structured tables and optional child pages (`--include-children`).

### Figma URL

```text
https://www.figma.com/design/ABC123def/Page-Name
https://www.figma.com/file/ABC123def/Page-Name
https://www.figma.com/file/ABC123def/Page-Name?node-id=0-1
https://www.figma.com/proto/ABC123def/Page-Name
```

Extract Canvas → Frame → element hierarchy, COMPONENT/COMPONENT_SET definitions, color/text styles, text content, interactions and element dimensions/positions.

## 3. Data flow

```text
Jira Issue → Confluence URL → requirement Markdown ┐
           → Figma URL → design JSON              ├→ combined summary JSON
           → Issue data                           ┘
```

### Collect everything

From the mounted T1 package:

```bash
python scripts/fetch_all.py --jira-url "https://your-domain.atlassian.net/browse/PROJ-123" --output-dir ./data
```

### Collect individually (platform CLIs)

Run each command inside the named mounted platform package, keeping output paths consistent:

```bash
# multica-platform-jira
python scripts/get_issue.py --url "https://your-domain.atlassian.net/browse/PROJ-123" --output ./data/jira_issue.json
# multica-platform-confluence
python scripts/fetch_page_by_url.py --url "https://your-domain.atlassian.net/wiki/spaces/SP/pages/123" --output ./data/requirements.md --json ./data/requirements.json
# multica-platform-figma
python scripts/fetch_file.py --url "https://www.figma.com/design/ABC123/Page-Name" --output ./data/figma.json --summary ./data/figma_summary.txt
```

## 4. Permissions

- Jira: **Browse Projects**, including access to Issue descriptions/custom fields
- Confluence: **View** on target space/pages and child pages
- Figma: **View** access shared with the token owner and a Personal Access Token

## 5. Notes

1. Never commit API tokens; use environment variables or ignored local credential files.
2. Ensure access to Atlassian/Figma endpoints; corporate deployments may require VPN.
3. Respect instance-specific rate limits; handle throttling rather than assuming fixed quotas.
4. Large Figma files take longer; collection requests use configured timeouts (commonly 60 seconds).
5. Figma images require separate image API calls; use the platform script's supported export functions.
