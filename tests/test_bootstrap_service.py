from app.core.auth import AuthenticatedUser
from app.services.bootstrap_service import BootstrapService


class DummyRegistryClient:
    async def get_active_features(self, environment: str):
        return [
            {
                "featureKey": "orders",
                "displayName": "Orders",
                "route": "/orders",
                "version": "1.4.2",
                "frontend": {"entryUrl": "https://cdn/orders.js"},
                "backend": {"apiBaseUrl": "https://orders-api"},
                "authorization": {
                    "requiredPermissions": ["orders.view"],
                    "requiredFlags": ["orders.enabled"],
                },
            }
        ]


class DummyFlagService:
    async def resolve_flags(self, flag_names):
        return {"orders.enabled": True}


class DummyPermissionService:
    def get_permissions(self, user):
        return ["orders.view"]


class DummyCache:
    async def get_or_set(self, key, ttl_seconds, factory):
        return await factory()


async def test_build_bootstrap():
    service = BootstrapService(
        registry_client=DummyRegistryClient(),
        flag_service=DummyFlagService(),
        permission_service=DummyPermissionService(),
        cache=DummyCache(),
        cache_ttl_seconds=30,
        include_flag_prefixes=["orders."],
        app_env="test",
    )

    user = AuthenticatedUser(
        id="u1",
        display_name="Test User",
        email="test@example.com",
        roles=["orders.view"],
        claims={},
    )

    payload = await service.build_bootstrap(user)
    assert payload.environment == "test"
    assert len(payload.features) == 1
    assert payload.flags["orders.enabled"] is True
