from __future__ import annotations

import json
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Core platform ---
    bootstrap_mode: str = "mock"
    app_env: str = "local"

    registry_base_url: str = ""
    app_configuration_endpoint: str = ""
    app_configuration_label: str = ""

    # --- Cache ---
    cache_backend: str = "memory"
    cache_ttl_seconds: int = 30

    # --- Flags ---
    include_flag_prefixes_csv: str = "shell.,orders.,catalog."

    # --- Mock features ---
    mock_features_json: str = "[]"

    # --- CORS ---
    cors_allow_origins_csv: str = (
        "http://localhost:3000,"
        "http://localhost:3200,"
        "http://localhost:3300,"
        "http://localhost:5173"
    )

    # --- JWT / Auth ---
    auth_mode: str = "local"
    require_auth: bool = True

    local_jwt_secret: str = "local-dev-secret"
    local_jwt_algorithm: str = "HS256"

    auth_issuer: str = ""
    auth_audience: str = ""
    auth_allowed_algs_csv: str = "HS256"
    auth_roles_claim: str = "roles"
    auth_groups_claim: str = "groups"
    auth_scope_claim: str = "scp"
    auth_wids_claim: str = "wids"
    auth_user_id_claim: str = "sub"
    auth_user_name_claim: str = "name"
    auth_email_claim: str = "email"
    auth_jwks_url: str = ""

    # --- Claim -> role mapping ---
    group_role_map_json: str = "{}"
    scope_role_map_json: str = """
    {
      "access_as_user": ["developer"],
      "orders.read": ["orders.view"],
      "catalog.read": ["catalog.view"]
    }
    """
    wid_role_map_json: str = "{}"
    direct_role_allow_list_csv: str = (
        "developer,"
        "reader,"
        "operator,"
        "admin,"
        "orders.view,"
        "catalog.view"
    )

    # --- Role -> permission mapping ---
    role_permission_map_json: str = """
    {
      "admin": ["*"],
      "developer": ["orders.view", "catalog.view"],
      "reader": ["orders.view", "catalog.view"],
      "operator": ["orders.operate", "catalog.operate"],
      "orders.view": ["orders.view"],
      "catalog.view": ["catalog.view"],
      "orders.operate": ["orders.operate"],
      "catalog.operate": ["catalog.operate"]
    }
    """
    default_permissions_csv: str = ""

    @property
    def is_local_auth(self) -> bool:
        return self.auth_mode.lower().strip() == "local"

    @property
    def is_entra_auth(self) -> bool:
        return self.auth_mode.lower().strip() == "entra"

    @property
    def include_flag_prefixes(self) -> list[str]:
        return [
            item.strip()
            for item in self.include_flag_prefixes_csv.split(",")
            if item.strip()
        ]

    @property
    def bootstrap_include_flag_prefix_list(self) -> list[str]:
        return self.include_flag_prefixes

    @property
    def mock_features(self) -> list[dict]:
        if not self.mock_features_json.strip():
            return []
        return json.loads(self.mock_features_json)

    @property
    def auth_allowed_algs(self) -> list[str]:
        return [
            item.strip()
            for item in self.auth_allowed_algs_csv.split(",")
            if item.strip()
        ]

    @property
    def cors_allow_origins(self) -> list[str]:
        return [
            item.strip()
            for item in self.cors_allow_origins_csv.split(",")
            if item.strip()
        ]

    @property
    def group_role_map(self) -> dict[str, list[str]]:
        raw = self.group_role_map_json.strip()
        if not raw:
            return {}
        parsed = json.loads(raw)
        return {
            str(group): [str(role) for role in roles]
            for group, roles in parsed.items()
        }

    @property
    def scope_role_map(self) -> dict[str, list[str]]:
        raw = self.scope_role_map_json.strip()
        if not raw:
            return {}
        parsed = json.loads(raw)
        return {
            str(scope): [str(role) for role in roles]
            for scope, roles in parsed.items()
        }

    @property
    def wid_role_map(self) -> dict[str, list[str]]:
        raw = self.wid_role_map_json.strip()
        if not raw:
            return {}
        parsed = json.loads(raw)
        return {
            str(wid): [str(role) for role in roles]
            for wid, roles in parsed.items()
        }

    @property
    def direct_role_allow_list(self) -> list[str]:
        return [
            item.strip()
            for item in self.direct_role_allow_list_csv.split(",")
            if item.strip()
        ]

    @property
    def role_permission_map(self) -> dict[str, list[str]]:
        raw = self.role_permission_map_json.strip()
        if not raw:
            return {}
        parsed = json.loads(raw)
        return {
            str(role): [str(permission) for permission in permissions]
            for role, permissions in parsed.items()
        }

    @property
    def default_permissions(self) -> list[str]:
        return [
            item.strip()
            for item in self.default_permissions_csv.split(",")
            if item.strip()
        ]

    def validate_auth_config(self) -> None:
        auth_mode = self.auth_mode.lower().strip()

        if auth_mode not in {"local", "entra"}:
            raise ValueError("AUTH_MODE must be either local or entra")

        if auth_mode == "local":
            if self.local_jwt_algorithm != "HS256":
                raise ValueError("Local auth must use HS256")

            if not self.local_jwt_secret:
                raise ValueError("LOCAL_JWT_SECRET is required for local auth")

            return

        missing = [
            name
            for name, value in {
                "AUTH_ISSUER": self.auth_issuer,
                "AUTH_AUDIENCE": self.auth_audience,
                "AUTH_JWKS_URL": self.auth_jwks_url,
            }.items()
            if not value
        ]

        if missing:
            raise ValueError(
                "Missing required Entra auth settings: " + ", ".join(missing)
            )

        if self.auth_allowed_algs != ["RS256"]:
            raise ValueError("Entra auth must use RS256 only")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.validate_auth_config()
    return settings