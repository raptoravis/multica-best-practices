# Multimodal content (HTML + images)

Consolidated from `test-case-generator-squad`. Platform skills collect data; Agents still follow these reading rules.

## Goal

Preserve tables, lists, flowcharts, UI screenshots and data dictionaries in requirement sources.

## HTML / ADF

Extract from Jira ADF / Confluence Storage Format:

- **Tables**: row/column relationships and header meanings
- **Lists**: ordering and hierarchy
- **Formatting**: bold/highlighted keywords
- **Code blocks/macros**: API examples and configuration

Never strip tags into disconnected table text. `fetch_all` summary JSON includes `rich_content` and `confluence_details`; stderr warns about tables/images.

### Required summary fields

File: `summary_{timestamp}.json`.

| Field | Meaning |
| --- | --- |
| `jira.key` / `jira.summary` | Issue Key/title |
| `jira.description_text` / `description_html` | Description text/HTML |
| `jira.image_attachments[]` | Image attachments from platform `get_issue.py` |
| `confluence_pages[]` | Linked-page summaries |
| `confluence_details[]` | Per-page `url`, `title`, `has_rich_content`, `image_count`, `has_tables`, `has_lists`, `has_images` |
| `figma_files[]` | Figma collection results |
| `rich_content.has_rich_content` | Whether multimodal processing is required |
| `rich_content.total_images` | Confluence image reference count |
| `rich_content.has_jira_images` | Whether Jira has image attachments |

When stderr reports rich content or image counts exceed zero, visually read images and process tables/lists.

## Images

1. Detect Confluence `<ac:image>`, Jira ADF `media`, attachment lists and Markdown `![]()`.
2. Download with platform `fetch_page_by_url.py` / `--image-dir`; use Jira `image_attachments` from `get_issue.py`.
3. **Use a visual Read tool** on downloaded images.
4. Convert flows, UI elements, field definitions and state machines into requirement understanding.
5. Mark image-derived information in the coverage report.

## Combine sources

1. Collect Jira text + ADF/HTML + Confluence Markdown + images + Figma.
2. Cross-check text/images/tables.
3. Resolve conflicts: JIRA AC > current Confluence PRD > API > Figma > history/KB.
4. Split rules, screens, flows and constraints into testable points.
5. Map coverage to text/table/image/Figma sources.

## Remove Confluence wiki markers

Before generation, remove `{LQ}`, `{RQ}`, `{color}`, `{noformat}`, etc.; never copy them into case bodies.

## Blockers

Record undownloaded image references in blockers while processing available content. If an unreadable essential image affects AC, mark that acceptance scope blocked.
