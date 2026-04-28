from __future__ import annotations

from typing import Any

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


def _extract_string_list(value: Any) -> list[str]:
    if value is None:
        return []

    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]

    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]

    return []


def _extract_space_delimited(value: Any) -> list[str]:
    if value is None:
        return []

    if isinstance(value, str):
        return [item.strip() for item in value.split(" ") if item.strip()]

    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]

    return []


def roles_from_claims(payload: dict[str, Any], settings: Settings) -> list[str]:
    derived_roles: list[str] = []

    # 1. Direct roles claim
    direct_roles = _extract_string_list(payload.get(settings.auth_roles_claim))
    for role in direct_roles:
        if role in settings.direct_role_allow_list:
            derived_roles.append(role)

    # 2. Groups claim -> roles
    groups = _extract_string_list(payload.get(settings.auth_groups_claim))
    for group in groups:
        derived_roles.extend(settings.group_role_map.get(group, []))

    # 3. Scope claim -> roles
    scopes = _extract_space_delimited(payload.get(settings.auth_scope_claim))
    for scope in scopes:
        derived_roles.extend(settings.scope_role_map.get(scope, []))

    # 4. WIDs claim -> roles
    wids = _extract_string_list(payload.get(settings.auth_wids_claim))
    for wid in wids:
        derived_roles.extend(settings.wid_role_map.get(wid, []))

    return _dedupe_keep_order(derived_roles)