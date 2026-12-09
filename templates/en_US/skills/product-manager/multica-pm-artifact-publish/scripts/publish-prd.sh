#!/bin/bash
# PRD 编排：Confluence 页面 + JIRA Story + 可选钉钉
# 依赖 multica-platform-confluence / multica-platform-jira（MULTICA_SKILLS_ROOT 或同级目录）
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
if command -v cygpath >/dev/null 2>&1; then SCRIPT_DIR="$(cygpath -m "$SCRIPT_DIR")"; fi
SKILL_DIR="$(dirname "$SCRIPT_DIR")"
# shellcheck source=resolve_skills.sh
source "$SCRIPT_DIR/resolve_skills.sh"
CONFLUENCE_SKILL="$(resolve_skill_dir multica-platform-confluence "$SKILL_DIR")"
JIRA_SKILL="$(resolve_skill_dir multica-platform-jira "$SKILL_DIR")"

usage() {
  echo "Usage: $0 --project KEY --summary TITLE --html-file FILE [jira options passed to create-story]"
  exit 1
}

PROJECT="" SUMMARY="" HTML_FILE=""
JIRA_ARGS=()

while [ $# -gt 0 ]; do
  case "$1" in
    --project) PROJECT="$2"; shift 2 ;;
    --summary) SUMMARY="$2"; shift 2 ;;
    --html-file) HTML_FILE="$2"; shift 2 ;;
    --) shift; JIRA_ARGS+=("$@"); break ;;
    *) JIRA_ARGS+=("$1"); shift ;;
  esac
done

[ -n "$PROJECT" ] && [ -n "$SUMMARY" ] && [ -f "$HTML_FILE" ] || usage

PARENT=$(python3 - "$CONFLUENCE_SKILL/config.yaml" <<'PY'
import sys, yaml
with open(sys.argv[1], encoding="utf-8") as f:
    c = yaml.safe_load(f) or {}
print((c.get("confluence") or {}).get("default_parent_page_id", ""))
PY
)
SPACE=$(python3 - "$CONFLUENCE_SKILL/config.yaml" <<'PY'
import sys, yaml
with open(sys.argv[1], encoding="utf-8") as f:
    c = yaml.safe_load(f) or {}
print((c.get("confluence") or {}).get("default_space", ""))
PY
)

[ -n "$PARENT" ] && [ -n "$SPACE" ] || {
  echo "ERROR: confluence.default_parent_page_id or confluence.default_space missing in $CONFLUENCE_SKILL/config.yaml" >&2
  exit 1
}

PAGE_JSON=$(bash "$CONFLUENCE_SKILL/scripts/confluence.sh" create-page --json --content-file "$HTML_FILE" "$SUMMARY" "$PARENT" "" "$SPACE")
PAGE_ID=$(printf '%s' "$PAGE_JSON" | python3 -c "import sys, json; print(json.load(sys.stdin).get('id', ''))")
PAGE_URL=$(printf '%s' "$PAGE_JSON" | python3 -c 'import json, sys
d = json.load(sys.stdin)
url = d.get("url") or ""
if not url:
    links = d.get("_links") or {}
    base = (links.get("base") or "").rstrip("/")
    web = links.get("webui") or ""
    url = base + web if web else ""
print(url)
'
)

if [ -z "$PAGE_ID" ] || [ -z "$PAGE_URL" ]; then
  echo "ERROR: failed to parse Confluence page id/url from create-page output" >&2
  exit 1
fi

printf -v DESC 'h1. Requirement Document\n\nConfluence: %s\n' "$PAGE_URL"
JIRA_OUT=$(bash "$JIRA_SKILL/scripts/jira.sh" create-story --project "$PROJECT" --summary "$SUMMARY" --description "$DESC" ${JIRA_ARGS[@]+"${JIRA_ARGS[@]}"})
echo "$JIRA_OUT"
echo "Confluence: $PAGE_URL"
echo "PageId: $PAGE_ID"
