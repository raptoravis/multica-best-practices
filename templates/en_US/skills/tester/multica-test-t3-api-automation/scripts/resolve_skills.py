"""Locate named skill packages in flat installations or grouped source trees.

Kept inside each calling skill so importing/copying a package is self-contained.
"""
import os
from pathlib import Path
import re


def resolve_skill_dir(skill_name, caller_skill_dir):
    if not re.fullmatch(r"multica-[a-z0-9]+(?:-[a-z0-9]+)*", skill_name):
        raise ValueError("Invalid skill name: " + skill_name)
    caller = Path(caller_skill_dir).resolve()
    explicit = os.environ.get("MULTICA_SKILLS_ROOT")
    roots = [Path(explicit).expanduser()] if explicit else [caller.parent, caller.parent.parent]
    for root in roots:
        candidates = {p.resolve() for p in [root / skill_name, *root.glob("*/" + skill_name)]
                      if (p / "SKILL.md").is_file()}
        if len(candidates) > 1:
            raise ValueError("Ambiguous skill name: " + skill_name)
        if candidates:
            return candidates.pop()
    raise FileNotFoundError("Cannot locate " + skill_name + "; set MULTICA_SKILLS_ROOT to its package root")
