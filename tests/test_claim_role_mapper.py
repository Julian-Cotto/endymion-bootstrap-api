from app.services.claim_role_mapper import roles_from_claims


class FakeSettings:
    auth_roles_claim = "roles"
    auth_groups_claim = "groups"
    auth_scope_claim = "scp"
    auth_wids_claim = "wids"

    direct_role_allow_list = [
        "developer",
        "admin",
        "orders.view",
        "catalog.view",
    ]

    group_role_map = {
        "group-orders": ["orders.view"],
        "group-catalog": ["catalog.view"],
        "group-devs": ["developer"],
    }

    scope_role_map = {
        "orders.read": ["orders.view"],
        "catalog.read": ["catalog.view"],
    }

    wid_role_map = {
        "wid-admin": ["admin"],
    }


def test_roles_from_direct_roles_claim():
    payload = {
        "roles": ["developer", "orders.view"],
    }

    result = roles_from_claims(payload, FakeSettings())

    assert result == ["developer", "orders.view"]


def test_roles_from_groups_claim():
    payload = {
        "groups": ["group-orders", "group-devs"],
    }

    result = roles_from_claims(payload, FakeSettings())

    assert result == ["orders.view", "developer"]


def test_roles_from_scope_claim():
    payload = {
        "scp": "orders.read catalog.read",
    }

    result = roles_from_claims(payload, FakeSettings())

    assert result == ["orders.view", "catalog.view"]


def test_roles_from_wids_claim():
    payload = {
        "wids": ["wid-admin"],
    }

    result = roles_from_claims(payload, FakeSettings())

    assert result == ["admin"]


def test_roles_from_mixed_claims_are_deduped():
    payload = {
        "roles": ["developer"],
        "groups": ["group-devs"],
        "scp": "orders.read",
        "wids": ["wid-admin"],
    }

    result = roles_from_claims(payload, FakeSettings())

    assert result == ["developer", "orders.view", "admin"]


def test_roles_from_claims_ignores_unknown_values():
    payload = {
        "roles": ["unknown-role"],
        "groups": ["unknown-group"],
        "scp": "unknown.scope",
        "wids": ["unknown-wid"],
    }

    result = roles_from_claims(payload, FakeSettings())

    assert result == []