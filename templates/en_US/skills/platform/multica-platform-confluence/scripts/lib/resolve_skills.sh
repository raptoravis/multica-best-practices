#!/bin/bash
# Resolve named packages without a shared runtime outside the copied skill.
resolve_skill_dir() {
  local skill_name="$1" caller_skill_dir="${2:-}" root candidate found
  local -a roots matches
  case "$skill_name" in
    multica-*) ;;
    *) echo "ERROR: invalid skill name: $skill_name" >&2; return 1 ;;
  esac
  case "$skill_name" in
    *[!a-z0-9-]*) echo "ERROR: invalid skill name: $skill_name" >&2; return 1 ;;
  esac
  if [ -n "${MULTICA_SKILLS_ROOT:-}" ]; then
    roots=("$MULTICA_SKILLS_ROOT")
  elif [ -n "$caller_skill_dir" ]; then
    roots=("$(dirname "$caller_skill_dir")" "$(dirname "$(dirname "$caller_skill_dir")")")
  else
    echo "ERROR: set MULTICA_SKILLS_ROOT or pass the calling skill directory" >&2
    return 1
  fi
  for root in "${roots[@]}"; do
    matches=()
    for candidate in "$root/$skill_name" "$root"/*/"$skill_name"; do
      [ -f "$candidate/SKILL.md" ] || continue
      found="$(cd "$candidate" && pwd -P)"
      if command -v cygpath >/dev/null 2>&1; then found="$(cygpath -m "$found")"; fi
      case " ${matches[*]:-} " in *" $found "*) continue ;; esac
      matches+=("$found")
    done
    if [ "${#matches[@]}" -gt 1 ]; then
      echo "ERROR: ambiguous skill name: $skill_name" >&2
      return 1
    fi
    if [ "${#matches[@]}" -eq 1 ]; then
      echo "${matches[0]}"
      return 0
    fi
  done
  echo "ERROR: cannot locate $skill_name; set MULTICA_SKILLS_ROOT to its package root" >&2
  return 1
}
