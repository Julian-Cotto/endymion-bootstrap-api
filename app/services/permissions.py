from __future__ import annotations

from app.core.auth import AuthenticatedUser
from app.core.config import Settings
from app.services.permission_mapper import permissions_from_user


class PermissionService:
    def __init__(self, settings: Settings):
        self.settings = settings

    def get_permissions(self, user: AuthenticatedUser) -> list[str]:
        return permissions_from_user(user, self.settings)

