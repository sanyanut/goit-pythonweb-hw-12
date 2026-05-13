"""
User profile API routes module.

Provides endpoints for viewing user profile and updating avatar.
Avatar updates are restricted to administrators only.
"""

from fastapi import APIRouter, Depends, status, UploadFile, File, Request
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.db import get_db
from src.database.models import User, Role
from src.schemas.users import UserResponse
from src.services.auth import get_current_user
from src.services.upload_avatar import UploadService
from src.services.users import UserService
from src.services.roles import RoleChecker
from src.services.cache import invalidate_user_cache
from src.conf.limiter import limiter

router = APIRouter(prefix="/users", tags=["users"])
admin_only = RoleChecker([Role.admin])


@router.get("/me", response_model=UserResponse)
@limiter.limit("5/minute")
async def read_users_me(request: Request, current_user: User = Depends(get_current_user)):
    """
    Get the profile of the currently authenticated user.

    Rate-limited to 5 requests per minute.

    :param request: The incoming HTTP request.
    :param current_user: The authenticated user (injected).
    :returns: User profile data.
    """
    return current_user


@router.patch("/avatar", response_model=UserResponse)
async def update_avatar_user(
    file: UploadFile = File(),
    current_user: User = Depends(admin_only),
    db: AsyncSession = Depends(get_db)
):
    """
    Update the current user's avatar image.

    **Restricted to administrators only.**

    :param file: The new avatar image file.
    :param current_user: The authenticated admin user (injected via RoleChecker).
    :param db: Async database session.
    :returns: Updated user profile.
    """
    public_id = f"ContactsApp/{current_user.email}"
    r = UploadService.upload_image(file.file, public_id)
    user_service = UserService(db)
    user = await user_service.update_avatar(current_user.email, r)
    await invalidate_user_cache(current_user.email)
    return user
