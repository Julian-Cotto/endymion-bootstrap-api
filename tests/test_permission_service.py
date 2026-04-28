from app.core.auth import AuthenticatedUser
from app.services.permissions import PermissionService


class FakeSettings:
    role_permission_map = {
        "developer": ["orders.view", "catalog.view"],
        "orders.view": ["orders.view"],
        "catalog.view": ["catalog.view"],
        "admin": ["*"],
    }
    default_permissions = []


def test_orders_view_role_maps_correctly():
    user = AuthenticatedUser(
        id="u1",
        display_name="Test",
        email="test@example.com",
        roles=["orders.view"],
        claims={},
    )

    svc = PermissionService(FakeSettings())

    assert svc.get_permissions(user) == ["orders.view"]


def test_developer_maps_to_multiple_permissions():
    user = AuthenticatedUser(
        id="u1",
        display_name="Test",
        email="test@example.com",
        roles=["developer"],
        claims={},
    )

    svc = PermissionService(FakeSettings())

    assert svc.get_permissions(user) == ["orders.view", "catalog.view"]


def test_admin_maps_to_wildcard():
    user = AuthenticatedUser(
        id="u1",
        display_name="Test",
        email="test@example.com",
        roles=["admin"],
        claims={},
    )

    svc = PermissionService(FakeSettings())

    assert svc.get_permissions(user) == ["*"]