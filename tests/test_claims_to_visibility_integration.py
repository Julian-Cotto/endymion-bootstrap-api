import jwt
import pytest

from app.api.auth_runtime import runtime_authenticated_user
from app.services.bootstrap_service import BootstrapService


def _make_token(payload: dict) -> str:
    return jwt.encode(payload, "test-secret", algorithm="HS256")


class DummyRegistryClient:
    async def get_active_features(self, environment: str):
        assert environment == "test"
        return [
            {
                "featureKey": "orders",
                "displayName": "Orders",
                "route": "/orders",
                "version": "1.0.0",
                "nav": {"label": "Orders", "icon": "package"},
                "frontend": {
                    "enabled": True,
                    "entryUrl": "http://localhost:3200/src/bootstrap-entry.tsx",
                    "mountFunction": "mount",
                },
                "backend": {
                    "enabled": True,
                    "apiBaseUrl": "http://localhost:8100/api/orders",
                    "healthEndpoint": "/health",
                },
                "authorization": {
                    "requiredPermissions": ["orders.view"],
                    "requiredFlags": ["orders.enabled"],
                },
                "auth": {
                    "required": True,
                    "mode": "mock",
                    "shellAuthRequired": True,
                    "tokenForwarding": False,
                },
            },
            {
                "featureKey": "catalog",
                "displayName": "Catalog",
                "route": "/catalog",
                "version": "1.0.0",
                "nav": {"label": "Catalog", "icon": "boxes"},
                "frontend": {
                    "enabled": True,
                    "entryUrl": "http://localhost:3300/src/bootstrap-entry.tsx",
                    "mountFunction": "mount",
                },
                "backend": {
                    "enabled": True,
                    "apiBaseUrl": "http://localhost:8200/api/catalog",
                    "healthEndpoint": "/health",
                },
                "authorization": {
                    "requiredPermissions": ["catalog.view"],
                    "requiredFlags": ["catalog.enabled"],
                },
                "auth": {
                    "required": True,
                    "mode": "mock",
                    "shellAuthRequired": True,
                    "tokenForwarding": False,
                },
            },
        ]


class DummyFlagService:
    async def resolve_flags(self, required_flags: list[str]):
        return {
            "orders.enabled": True,
            "catalog.enabled": True,
            "shell.debug": True,
        }


class DummyCache:
    async def get_or_set(self, key, ttl, factory):
        return await factory()


@pytest.mark.asyncio
async def test_orders_scope_claim_yields_orders_feature_only(monkeypatch):
    class FakeSettings:
        bootstrap_mode = "registry"
        auth_issuer = "https://issuer.example.com"
        auth_audience = "api://shell-bootstrap"
        auth_allowed_algs = ["HS256"]
        auth_roles_claim = "roles"
        auth_groups_claim = "groups"
        auth_scope_claim = "scp"
        auth_wids_claim = "wids"
        auth_user_id_claim = "sub"
        auth_user_name_claim = "name"
        auth_email_claim = "email"
        auth_jwks_url = ""

        direct_role_allow_list = [
            "developer",
            "admin",
            "orders.view",
            "catalog.view",
        ]
        group_role_map = {}
        scope_role_map = {
            "orders.read": ["orders.view"],
            "catalog.read": ["catalog.view"],
        }
        wid_role_map = {}
        role_permission_map = {
            "developer": ["orders.view", "catalog.view"],
            "orders.view": ["orders.view"],
            "catalog.view": ["catalog.view"],
            "admin": ["*"],
        }
        default_permissions = []

    monkeypatch.setattr(
        "app.api.auth_runtime.get_settings",
        lambda: FakeSettings(),
    )
    monkeypatch.setattr(
        "app.core.jwt_auth.get_settings",
        lambda: FakeSettings(),
        raising=False,
    )
    monkeypatch.setattr(
        "app.services.bootstrap_service.get_settings",
        lambda: FakeSettings(),
    )

    token = _make_token(
        {
            "sub": "u1",
            "name": "Boris",
            "email": "boris@example.com",
            "scp": "orders.read",
            "iss": "https://issuer.example.com",
            "aud": "api://shell-bootstrap",
        }
    )

    user = await runtime_authenticated_user(
        authorization=f"Bearer {token}",
    )

    from app.services.permissions import PermissionService

    permission_service = PermissionService(FakeSettings())

    service = BootstrapService(
        registry_client=DummyRegistryClient(),
        flag_service=DummyFlagService(),
        permission_service=permission_service,
        cache=DummyCache(),
        cache_ttl_seconds=30,
        include_flag_prefixes=["orders.", "catalog.", "shell."],
        app_env="test",
        settings=FakeSettings(),
    )

    bootstrap_payload = await service.build_bootstrap(user)
    runtime_payload = await service.build_runtime_features(user)

    assert user.roles == ["orders.view"]
    assert bootstrap_payload.permissions == ["orders.view"]
    assert runtime_payload.permissions == ["orders.view"]

    assert len(bootstrap_payload.features) == 1
    assert len(runtime_payload.features) == 1

    assert bootstrap_payload.features[0].featureKey == "orders"
    assert runtime_payload.features[0].featureKey == "orders"


@pytest.mark.asyncio
async def test_developer_role_yields_both_features_when_flags_allow(monkeypatch):
    class FakeSettings:
        bootstrap_mode = "registry"
        auth_issuer = "https://issuer.example.com"
        auth_audience = "api://shell-bootstrap"
        auth_allowed_algs = ["HS256"]
        auth_roles_claim = "roles"
        auth_groups_claim = "groups"
        auth_scope_claim = "scp"
        auth_wids_claim = "wids"
        auth_user_id_claim = "sub"
        auth_user_name_claim = "name"
        auth_email_claim = "email"
        auth_jwks_url = ""

        direct_role_allow_list = [
            "developer",
            "admin",
            "orders.view",
            "catalog.view",
        ]
        group_role_map = {}
        scope_role_map = {}
        wid_role_map = {}
        role_permission_map = {
            "developer": ["orders.view", "catalog.view"],
            "orders.view": ["orders.view"],
            "catalog.view": ["catalog.view"],
            "admin": ["*"],
        }
        default_permissions = []

    monkeypatch.setattr(
        "app.api.auth_runtime.get_settings",
        lambda: FakeSettings(),
    )
    monkeypatch.setattr(
        "app.services.bootstrap_service.get_settings",
        lambda: FakeSettings(),
    )

    token = _make_token(
        {
            "sub": "u1",
            "name": "Boris",
            "email": "boris@example.com",
            "roles": ["developer"],
            "iss": "https://issuer.example.com",
            "aud": "api://shell-bootstrap",
        }
    )

    user = await runtime_authenticated_user(
        authorization=f"Bearer {token}",
    )

    from app.services.permissions import PermissionService

    permission_service = PermissionService(FakeSettings())

    service = BootstrapService(
        registry_client=DummyRegistryClient(),
        flag_service=DummyFlagService(),
        permission_service=permission_service,
        cache=DummyCache(),
        cache_ttl_seconds=30,
        include_flag_prefixes=["orders.", "catalog.", "shell."],
        app_env="test",
        settings=FakeSettings(),
    )

    bootstrap_payload = await service.build_bootstrap(user)
    runtime_payload = await service.build_runtime_features(user)

    assert user.roles == ["developer"]
    assert bootstrap_payload.permissions == ["orders.view", "catalog.view"]
    assert runtime_payload.permissions == ["orders.view", "catalog.view"]

    assert len(bootstrap_payload.features) == 2
    assert len(runtime_payload.features) == 2

    assert bootstrap_payload.features[0].featureKey == "orders"
    assert bootstrap_payload.features[1].featureKey == "catalog"
    assert runtime_payload.features[0].featureKey == "orders"
    assert runtime_payload.features[1].featureKey == "catalog"


@pytest.mark.asyncio
async def test_catalog_feature_hidden_when_flag_disabled(monkeypatch):
    class FakeSettings:
        bootstrap_mode = "registry"
        auth_issuer = "https://issuer.example.com"
        auth_audience = "api://shell-bootstrap"
        auth_allowed_algs = ["HS256"]
        auth_roles_claim = "roles"
        auth_groups_claim = "groups"
        auth_scope_claim = "scp"
        auth_wids_claim = "wids"
        auth_user_id_claim = "sub"
        auth_user_name_claim = "name"
        auth_email_claim = "email"
        auth_jwks_url = ""

        direct_role_allow_list = [
            "developer",
            "admin",
            "orders.view",
            "catalog.view",
        ]
        group_role_map = {}
        scope_role_map = {}
        wid_role_map = {}
        role_permission_map = {
            "developer": ["orders.view", "catalog.view"],
            "orders.view": ["orders.view"],
            "catalog.view": ["catalog.view"],
            "admin": ["*"],
        }
        default_permissions = []

    class FlagServiceWithCatalogDisabled:
        async def resolve_flags(self, required_flags: list[str]):
            return {
                "orders.enabled": True,
                "catalog.enabled": False,
                "shell.debug": True,
            }

    monkeypatch.setattr(
        "app.api.auth_runtime.get_settings",
        lambda: FakeSettings(),
    )
    monkeypatch.setattr(
        "app.services.bootstrap_service.get_settings",
        lambda: FakeSettings(),
    )

    token = _make_token(
        {
            "sub": "u1",
            "name": "Boris",
            "email": "boris@example.com",
            "roles": ["developer"],
            "iss": "https://issuer.example.com",
            "aud": "api://shell-bootstrap",
        }
    )

    user = await runtime_authenticated_user(
        authorization=f"Bearer {token}",
    )

    from app.services.permissions import PermissionService

    permission_service = PermissionService(FakeSettings())

    service = BootstrapService(
        registry_client=DummyRegistryClient(),
        flag_service=FlagServiceWithCatalogDisabled(),
        permission_service=permission_service,
        cache=DummyCache(),
        cache_ttl_seconds=30,
        include_flag_prefixes=["orders.", "catalog.", "shell."],
        app_env="test",
        settings=FakeSettings(),
    )

    bootstrap_payload = await service.build_bootstrap(user)
    runtime_payload = await service.build_runtime_features(user)

    assert bootstrap_payload.permissions == ["orders.view", "catalog.view"]
    assert runtime_payload.permissions == ["orders.view", "catalog.view"]

    assert len(bootstrap_payload.features) == 1
    assert len(runtime_payload.features) == 1

    assert bootstrap_payload.features[0].featureKey == "orders"
    assert runtime_payload.features[0].featureKey == "orders"