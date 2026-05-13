"""
Redis caching service module.

Provides functions to cache and retrieve user data from Redis,
reducing database queries for authenticated user lookups.
"""

import json
import redis.asyncio as redis

from src.conf.config import settings


def get_redis_client():
    """
    Create and return an async Redis client.

    :returns: An ``redis.asyncio.Redis`` instance.
    """
    return redis.from_url(settings.REDIS_URL, encoding="utf-8", decode_responses=True)


async def get_user_from_cache(email: str) -> dict | None:
    """
    Retrieve a cached user dict from Redis by email.

    :param email: The user's email (used as cache key).
    :returns: A dictionary with user data, or ``None`` if not cached.
    """
    client = get_redis_client()
    try:
        data = await client.get(f"user:{email}")
        if data:
            return json.loads(data)
        return None
    finally:
        await client.aclose()


async def set_user_to_cache(user) -> None:
    """
    Store a user object in Redis cache with a 15-minute TTL.

    Serializes the user's key attributes to JSON.

    :param user: A ``User`` ORM instance to cache.
    """
    client = get_redis_client()
    try:
        user_data = {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "avatar": user.avatar,
            "confirmed": user.confirmed,
            "role": user.role.value if hasattr(user.role, 'value') else user.role,
            "hashed_password": user.hashed_password,
            "created_at": user.created_at.isoformat() if user.created_at else None,
        }
        await client.set(f"user:{user.email}", json.dumps(user_data), ex=900)
    finally:
        await client.aclose()


async def invalidate_user_cache(email: str) -> None:
    """
    Remove a user from the Redis cache.

    Should be called whenever user data is modified (password change,
    avatar update, etc.) to ensure cache consistency.

    :param email: The user's email (cache key).
    """
    client = get_redis_client()
    try:
        await client.delete(f"user:{email}")
    finally:
        await client.aclose()
