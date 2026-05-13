"""
Role-based access control module.

Provides the :class:`RoleChecker` dependency for FastAPI routes
that restricts access based on user roles.
"""

from fastapi import Depends, HTTPException, status

from src.database.models import User, Role
from src.services.auth import get_current_user


class RoleChecker:
    """
    FastAPI dependency that checks if the current user has one
    of the allowed roles.

    Usage::

        admin_only = RoleChecker([Role.admin])

        @router.patch("/avatar")
        async def update_avatar(user: User = Depends(admin_only)):
            ...

    :param allowed_roles: List of :class:`Role` values that are permitted.
    """
    def __init__(self, allowed_roles: list[Role]):
        self.allowed_roles = allowed_roles

    async def __call__(self, current_user: User = Depends(get_current_user)) -> User:
        """
        Validate that the current user's role is in the allowed list.

        :param current_user: The authenticated user (injected by FastAPI).
        :returns: The current user if authorized.
        :raises HTTPException: 403 if the user's role is not allowed.
        """
        if current_user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action"
            )
        return current_user
