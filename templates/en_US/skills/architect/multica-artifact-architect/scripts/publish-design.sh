#!/bin/bash
# 设计文档编排：Confluence publish + JIRA append-description
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
if command -v cygpath >/dev/null 2>&1; then SCRIPT_DIR="$(cygpath -m "$SCRIPT_DIR")"; fi
SKILL_DIR="$(dirname "$SCRIPT_DIR")"
# shellcheck source=resolve_skills.sh
source "$SCRIPT_DIR/resolve_skills.sh"
CONFLUENCE_SKILL="$(resolve_skill_dir multica-platform-confluence "$SKILL_DIR")"
JIRA_SKILL="$(resolve_skill_dir multica-platform-jira "$SKILL_DIR")"

ISSUE_KEY="${1:-}"
MD_FILE="${2:-}"
[ -n "$ISSUE_KEY" ] && [ -f "$MD_FILE" ] || {
  echo "Usage: $0 <ISSUE-KEY> <path-to-design.md>"
  exit 1
}

if command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON_BIN="python"
else
  echo "ERROR: python3 or python is required" >&2
  exit 1
fi

RESULT=$("$PYTHON_BIN" "$CONFLUENCE_SKILL/scripts/publish_design.py" "$ISSUE_KEY" "$MD_FILE" --json)
URL=$(printf '%s' "$RESULT" | "$PYTHON_BIN" -c "import sys,json; print(json.load(sys.stdin)['url'])")
TITLE=$(printf '%s' "$RESULT" | "$PYTHON_BIN" -c "import sys,json; print(json.load(sys.stdin)['title'])")

WIKI=$'h3. 设计文档 (Design Document)\n* ['"$TITLE"$'|'"$URL"$']\n* _Auto-published from: '"$(basename "$MD_FILE")"$'_\n'
bash "$JIRA_SKILL/scripts/jira.sh" append-description "$ISSUE_KEY" "$WIKI"

echo "Confluence: $URL"
echo "JIRA: $ISSUE_KEY updated"
