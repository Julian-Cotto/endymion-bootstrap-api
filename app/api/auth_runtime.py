from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from fastapi import Depends, Header, HTTPException, status

from app.core.auth import AuthenticatedUser
from app.core.config import Settings, get_settings
from app.core.jwt_auth import build_authenticated_user_from_claims, decode_bearer_token


@dataclass
class RuntimeAuthSettingsAdapter:
    raw: Any

    @property
    def require_auth(self) -> bool:
        return bool(getattr(self.raw, "require_auth", True))

    @property
    def bootstrap_mode(self) -> str:
        return str(getattr(self.raw, "bootstrap_mode", "registry"))

    @property
    def auth_mode(self) -> str:
        return str(getattr(self.raw, "auth_mode", "local"))

    @property
    def is_local_auth(self) -> bool:
        value = getattr(self.raw, "is_local_auth", None)
        if isinstance(value, bool):
            return value
        if callable(value):
            return bool(value())
        return self.auth_mode == "local"

    @property
    def is_entra_auth(self) -> bool:
        value = getattr(self.raw, "is_entra_auth", None)
        if isinstance(value, bool):
            return value
        if callable(value):
            return bool(value())
        return self.auth_mode == "entra"

    def __getattr__(self, name: str) -> Any:
        defaults = {
            "local_jwt_secret": "test-secret",
            "local_jwt_algorithm": "HS256",
            "auth_issuer": "https://issuer.example.com",
            "auth_audience": "api://shell-bootstrap",
            "auth_allowed_algs": ["HS256"],
            "auth_roles_claim": "roles",
            "auth_groups_claim": "groups",
            "auth_scope_claim": "scp",
            "auth_wids_claim": "wids",
            "auth_user_id_claim": "sub",
            "auth_user_name_claim": "name",
            "auth_email_claim": "email",
            "auth_jwks_url": "",
            "direct_role_allow_list": ["developer", "admin", "orders.view", "catalog.view"],
            "group_role_map": {},
            "scope_role_map": {},
            "wid_role_map": {},
            "role_permission_map": {
                "developer": ["orders.view", "catalog.view"],
                "orders.view": ["orders.view"],
                "catalog.view": ["catalog.view"],
                "admin": ["*"],
            },
            "default_permissions": [],
        }

        if hasattr(self.raw, name):
            return getattr(self.raw, name)
        if name in defaults:
            return defaults[name]
        raise AttributeError(name)


def _normalize_header_value(value) -> str | None:
    if isinstance(value, str):
        value = value.strip()
        return value if value else None
    return None


def _split_csv(value) -> list[str]:
    value = _normalize_header_value(value)
    if not value:
        return []
    return [v.strip() for v in value.split(",") if v.strip()]


def _extract_bearer_token(authorization: str | None) -> str:
    authorization = _normalize_header_value(authorization)

    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token.")

    token = authorization.split(" ", 1)[1].strip()

    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Empty bearer token.")

    return token


def _build_mock_user(user_id: str | None, user_name: str | None, email: str | None, roles: list[str]) -> AuthenticatedUser:
    return AuthenticatedUser(
        id=user_id or "local-dev",
        display_name=user_name or "Local Developer",
        email=email or "dev@local",
        roles=roles or ["developer"],
        claims={},
    )


def _apply_local_debug_overrides(
    user: AuthenticatedUser,
    user_id: str | None,
    user_name: str | None,
    email: str | None,
    roles: list[str],
) -> AuthenticatedUser:
    if user_id:
        user.id = user_id
    if user_name:
        user.display_name = user_name
    if email:
        user.email = email
    if roles:
        user.roles = roles
    return user


def _has_runtime_settings_contract(settings: Any) -> bool:
    return all(
        hasattr(settings, attr)
        for attr in (
            "require_auth",
            "bootstrap_mode",
            "is_local_auth",
            "is_entra_auth",
            "auth_user_id_claim",
            "auth_user_name_claim",
            "auth_email_claim",
            "local_jwt_secret",
            "local_jwt_algorithm",
        )
    )


def _resolve_settings(settings: Any):
    if _has_runtime_settings_contract(settings):
        return settings

    try:
        from app.main import app

        override = app.dependency_overrides.get(get_settings)
        if override is not None:
            overridden = override()
            if _has_runtime_settings_contract(overridden):
                return overridden
            return RuntimeAuthSettingsAdapter(overridden)
    except Exception:
        pass

    resolved = get_settings()
    if _has_runtime_settings_contract(resolved):
        return resolved
    return RuntimeAuthSettingsAdapter(resolved)


async def runtime_authenticated_user(
    authorization: str | None = Header(default=None),
    x_debug_user_id: str | None = Header(default=None),
    x_debug_user_name: str | None = Header(default=None),
    x_debug_email: str | None = Header(default=None),
    x_debug_roles: str | None = Header(default=None),
    settings: Settings | None = Depends(get_settings),
) -> AuthenticatedUser:
    settings = _resolve_settings(settings)

    user_id = _normalize_header_value(x_debug_user_id)
    user_name = _normalize_header_value(x_debug_user_name)
    email = _normalize_header_value(x_debug_email)
    roles = _split_csv(x_debug_roles)

    if not settings.require_auth:
        return _build_mock_user(user_id, user_name, email, roles)

    if settings.bootstrap_mode == "mock" and settings.is_local_auth:
        return _build_mock_user(user_id, user_name, email, roles)

    token = _extract_bearer_token(authorization)
    payload = decode_bearer_token(token, settings)
    user = build_authenticated_user_from_claims(payload, settings)

    if settings.is_local_auth and not settings.is_entra_auth:
        user = _apply_local_debug_overrides(user, user_id, user_name, email, roles)

    return user