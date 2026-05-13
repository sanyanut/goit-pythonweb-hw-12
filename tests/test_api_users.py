"""
Integration tests for the Users API routes.

Tests user profile endpoint and admin-only avatar update.
"""

from unittest.mock import patch, AsyncMock

import pytest
from httpx import AsyncClient


@pytest.fixture
async def user_headers(client: AsyncClient):
    """Create a confirmed regular user and return auth headers."""
    with patch("src.api.auth.send_email", new_callable=AsyncMock):
        await client.post(
            "/api/auth/signup",
            json={
                "username": "profileuser",
                "email": "profile@example.com",
                "password": "profilepass123",
            },
        )

    from src.services.auth import create_email_token

    token = await create_email_token({"sub": "profile@example.com"})
    await client.get(f"/api/auth/confirmed_email/{token}")

    response = await client.post(
        "/api/auth/login",
        data={"username": "profile@example.com", "password": "profilepass123"},
    )
    access_token = response.json()["access_token"]
    return {"Authorization": f"Bearer {access_token}"}


class TestReadUsersMe:
    """Tests for GET /api/users/me."""

    @pytest.mark.asyncio
    async def test_get_profile(self, client: AsyncClient, user_headers):
        """Should return the current user's profile."""
        response = await client.get("/api/users/me", headers=user_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "profile@example.com"
        assert data["username"] == "profileuser"
        assert "role" in data

    @pytest.mark.asyncio
    async def test_get_profile_unauthenticated(self, client: AsyncClient):
        """Should return 401/403 without authentication."""
        response = await client.get("/api/users/me")
        assert response.status_code in (401, 403)


class TestUpdateAvatar:
    """Tests for PATCH /api/users/avatar."""

    @pytest.mark.asyncio
    async def test_avatar_forbidden_for_regular_user(self, client: AsyncClient, user_headers):
        """Regular users should get 403 when trying to update avatar."""
        # Create a dummy file for upload
        response = await client.patch(
            "/api/users/avatar",
            files={"file": ("avatar.png", b"fake image data", "image/png")},
            headers=user_headers,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_avatar_unauthenticated(self, client: AsyncClient):
        """Should return 401/403 without authentication."""
        response = await client.patch(
            "/api/users/avatar",
            files={"file": ("avatar.png", b"fake image data", "image/png")},
        )
        assert response.status_code in (401, 403)
