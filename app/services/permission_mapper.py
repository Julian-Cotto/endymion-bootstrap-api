from __future__ import annotations

from app.core.auth import AuthenticatedUser
from app.core.config import Settings


def _dedupe_keep_order(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []

    for value in values:
        normalized = value.strip()
        if not normalized:
            continue
        if normalized in seen:
            continue
        seen.add(normalized)
        result.append(normalized)

    return result


def permissions_from_user(
    user: AuthenticatedUser,
    settings: Settings,
) -> list[str]:
    if "admin" in user.roles:
        return ["*"]

    mapped_permissions: list[str] = []

    for role in user.roles:
        perms = settings.role_permission_map.get(role, [])
        perms = [p for p in perms if p != "*"]
        mapped_permissions.extend(perms)

    mapped_permissions.extend(getattr(settings, "default_permissions", []))

    return _dedupe_keep_order(mapped_permissions)