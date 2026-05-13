"""
User schemas module.

Defines Pydantic models for user-related request/response
serialization, including authentication tokens, password reset,
and user profile data.
"""

from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class UserModel(BaseModel):
    """
    Schema for user registration request.

    :param username: Desired username (3–50 characters).
    :param email: Valid email address.
    :param password: Password (6–50 characters).
    """
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=6, max_length=50)


class UserResponse(BaseModel):
    """
    Schema for user profile response.

    :param id: User's unique identifier.
    :param username: Username.
    :param email: Email address.
    :param avatar: URL to avatar image, if set.
    :param role: User's role (``user`` or ``admin``).
    :param created_at: Registration timestamp.
    """
    id: int
    username: str
    email: EmailStr
    avatar: str | None
    role: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class TokenModel(BaseModel):
    """
    Schema for login response containing an access token.

    :param access_token: JWT access token.
    :param token_type: Token type (always ``bearer``).
    """
    access_token: str
    token_type: str = "bearer"


class RefreshTokenModel(BaseModel):
    """
    Schema for refresh token response.

    :param access_token: New JWT access token.
    :param refresh_token: New JWT refresh token.
    :param token_type: Token type (always ``bearer``).
    """
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RequestEmail(BaseModel):
    """
    Schema for email-based requests (e.g., resend confirmation).

    :param email: The email address.
    """
    email: EmailStr


class PasswordResetRequest(BaseModel):
    """
    Schema for requesting a password reset.

    :param email: Email address of the account to reset.
    """
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    """
    Schema for confirming a password reset with a new password.

    :param new_password: The new password (6–50 characters).
    """
    new_password: str = Field(min_length=6, max_length=50)
