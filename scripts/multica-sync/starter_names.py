"""Pure Starter names, user-host prefixes and rosters shared by setup and bootstrap (Python 3.9+)."""
import socket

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


def normalize_name_prefix(prefix):
    """Validate and normalize an explicit or cached bot/Squad name prefix."""
    if not isinstance(prefix, str):
        raise ValueError("Name prefix must be a nonempty printable string.")
    cleaned = prefix.strip().rstrip("-")
    if not cleaned or any(not c.isprintable() for c in cleaned):
        raise ValueError("Name prefix must be a nonempty printable string.")
    if len(cleaned) > 150:
        raise ValueError("Name prefix exceeds 150 characters.")
    return cleaned


def user_host_prefix(profile, host=None):
    """Derive `<username or name>[<hostname>]` from the current user profile and machine."""
    name = (profile.get("username") or profile.get("name")) if isinstance(profile, dict) else None
    if not isinstance(name, str) or not name.strip() or any(not c.isprintable() for c in name):
        raise ValueError("Current user has no usable username or name for the bot name prefix.")
    if host is None:
        try:
            host = socket.gethostname()
        except OSError:
            raise ValueError("Cannot resolve the local machine name for the bot name prefix.") from None
    if not isinstance(host, str) or not host.strip() or any(not c.isprintable() or c in "[]" for c in host):
        raise ValueError("No usable local machine name for the bot name prefix.")
    return normalize_name_prefix(f"{name.strip()}[{host.strip()}]")


def prefixed_name(base_name, prefix=None):
    """Attach `<prefix>-` to a bot or Squad name without double-prefixing."""
    if not prefix:
        return base_name
    cleaned = normalize_name_prefix(prefix)
    result = base_name if base_name.startswith(cleaned + "-") else f"{cleaned}-{base_name}"
    if len(result) > 200:
        raise ValueError("Prefixed name exceeds 200 characters.")
    return result


def squad_name(base_name=None, starter=None, prefix=None):
    """Select concise Starter names while preserving custom configured names."""
    base_name = base_name or DEFAULT_SQUAD_NAME
    if starter is None:
        name = base_name
    else:
        name = STARTER_NAMES[starter] if base_name == DEFAULT_SQUAD_NAME else base_name
    return prefixed_name(name, prefix)


def agent_name(spec, prefix=None):
    """Resolve an Agent display name with optional `<prefix>-`."""
    return prefixed_name(spec.get("name") or spec["stem"], prefix)


def apply_name_prefix(config, prefix):
    """Return a copy of bootstrap config with `<prefix>-` applied to Squad and all Agents."""
    if not prefix:
        return config
    cleaned = normalize_name_prefix(prefix)
    squad = dict(config.get("squad") or {})
    if squad.get("name"):
        squad["name"] = prefixed_name(squad["name"], cleaned)
    agents = [dict(spec, name=agent_name(spec, cleaned)) for spec in config.get("agents", [])]
    return {**config, "squad": squad, "agents": agents}
