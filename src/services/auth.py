"""
Authentication service module.

Provides password hashing, JWT token creation and verification,
and the ``get_current_user`` dependency with Redis caching.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, HTTPException, status
import bcrypt
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from jose import JWTError, jwt

from src.database.db import get_db
from src.database.models import User, Role
from src.conf.config import settings
from src.services.cache import get_user_from_cache, set_user_to_cache


class Hash:
    """Utility class for password hashing and verification using bcrypt."""

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """
        Verify a plain-text password against a bcrypt hash.

        :param plain_password: The password to check.
        :param hashed_password: The stored bcrypt hash.
        :returns: ``True`` if the password matches, ``False`` otherwise.
        """
        return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

    def get_password_hash(self, password: str) -> str:
        """
        Hash a password using bcrypt.

        :param password: The plain-text password.
        :returns: The bcrypt hash as a string.
        """
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

async def create_access_token(data: dict, expires_delta: Optional[float] = None):
    """
    Create a JWT access token.

    :param data: Payload data (must include ``sub`` key with user email).
    :param expires_delta: Optional custom expiration in seconds.
    :returns: Encoded JWT access token string.
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + timedelta(seconds=expires_delta)
    else:
        expire = datetime.now(timezone.utc) + timedelta(seconds=settings.JWT_EXPIRATION_TIME)
    to_encode.update({"iat": datetime.now(timezone.utc), "exp": expire, "scope": "access_token"})
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt

async def create_refresh_token(data: dict, expires_delta: Optional[float] = None):
    """
    Create a JWT refresh token with a 7-day default expiry.

    :param data: Payload data (must include ``sub`` key with user email).
    :param expires_delta: Optional custom expiration in seconds.
    :returns: Encoded JWT refresh token string.
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + timedelta(seconds=expires_delta)
    else:
        expire = datetime.now(timezone.utc) + timedelta(days=7)
    to_encode.update({"iat": datetime.now(timezone.utc), "exp": expire, "scope": "refresh_token"})
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt

async def decode_refresh_token(refresh_token: str):
    """
    Decode and validate a JWT refresh token.

    :param refresh_token: The refresh token string.
    :returns: The email address from the token payload.
    :raises HTTPException: 401 if the token is invalid or has wrong scope.
    """
    try:
        payload = jwt.decode(refresh_token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        if payload['scope'] == 'refresh_token':
            email = payload['sub']
            return email
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid scope for token')
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Could not validate credentials')

async def create_email_token(data: dict):
    """
    Create a JWT token for email verification (7-day expiry).

    :param data: Payload data (must include ``sub`` key with user email).
    :returns: Encoded JWT token string.
    """
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=7)
    to_encode.update({"iat": datetime.now(timezone.utc), "exp": expire})
    token = jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return token

async def create_password_reset_token(data: dict):
    """
    Create a JWT token for password reset (1-hour expiry).

    :param data: Payload data (must include ``sub`` key with user email).
    :returns: Encoded JWT token string with ``password_reset`` scope.
    """
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(hours=1)
    to_encode.update({"iat": datetime.now(timezone.utc), "exp": expire, "scope": "password_reset"})
    token = jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return token

async def get_email_from_password_reset_token(token: str):
    """
    Decode and validate a password reset token.

    :param token: The password reset JWT token.
    :returns: The email address from the token payload.
    :raises HTTPException: 422 if the token is invalid or has wrong scope.
    """
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        if payload.get("scope") != "password_reset":
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Invalid token scope"
            )
        email = payload["sub"]
        return email
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid password reset token"
        )

async def get_email_from_token(token: str):
    """
    Decode and extract the email from an email verification token.

    :param token: The email verification JWT token.
    :returns: The email address from the token payload.
    :raises HTTPException: 422 if the token is invalid.
    """
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        email = payload["sub"]
        return email
    except JWTError as e:
        print(e)
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid token for email verification")


async def get_current_user(token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)):
    """
    FastAPI dependency that returns the currently authenticated user.

    First checks Redis cache for the user data. On cache miss,
    queries the database and caches the result.

    :param token: JWT access token from the Authorization header.
    :param db: Async database session.
    :returns: The authenticated ``User`` object.
    :raises HTTPException: 401 if the token is invalid or user not found.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        if payload.get("scope") != "access_token":
            raise credentials_exception
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    # Try Redis cache first
    cached_user = await get_user_from_cache(email)
    if cached_user:
        user = User(
            id=cached_user["id"],
            username=cached_user["username"],
            email=cached_user["email"],
            avatar=cached_user.get("avatar"),
            confirmed=cached_user.get("confirmed", False),
            role=Role(cached_user.get("role", "user")),
            hashed_password=cached_user.get("hashed_password", ""),
            created_at=datetime.fromisoformat(cached_user["created_at"]) if cached_user.get("created_at") else None,
        )
        return user

    # Cache miss — query DB
    from src.services.users import UserService
    user_service = UserService(db)
    user = await user_service.get_user_by_email(email)
    if user is None:
        raise credentials_exception

    # Cache the user for next time
    await set_user_to_cache(user)
    return user
