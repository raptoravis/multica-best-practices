"""Pure Starter names and rosters shared by setup, bootstrap and bridge (Python 3.9+)."""

DEFAULT_SQUAD_NAME = "DevSquad"
STARTER_NAMES = {
    "software-development": DEFAULT_SQUAD_NAME,
    "software-development-reviewed": "DevReviewSquad",
    "bug-fix": "BugfixSquad",
}

DEVELOPMENT_STEMS = (
    "leader", "product-manager", "architect", "designer", "frontend-developer",
    "backend-developer", "tester", "devops", "reviewer",
)
STARTER_STEMS = {
    "software-development": DEVELOPMENT_STEMS,
    "software-development-reviewed": DEVELOPMENT_STEMS + (
        "product-reviewer", "arch-reviewer", "design-reviewer",
        "frontend-reviewer", "backend-reviewer", "test-reviewer",
    ),
    "bug-fix": ("leader", "frontend-developer", "backend-developer", "tester", "reviewer"),
}


def squad_name(base_name=None, starter=None):
    """Preserve plain configured names and existing Starter display names."""
    base_name = base_name or DEFAULT_SQUAD_NAME
    if starter is None:
        return base_name
    display_name = STARTER_NAMES[starter] if base_name == DEFAULT_SQUAD_NAME else base_name
    return "%s [%s]" % (display_name, starter)
