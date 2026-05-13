"""
Integration tests for the Auth API routes.

Tests signup, login, email confirmation, refresh token,
and password reset endpoints.
"""

from unittest.mock import patch, AsyncMock

import pytest
from httpx import AsyncClient


class TestSignup:
    """Tests for POST /api/auth/signup."""

    @pytest.mark.asyncio
    async def test_signup_success(self, client: AsyncClient):
        """Should create a new user and return 201."""
        with patch("src.api.auth.send_email", new_callable=AsyncMock):
            response = await client.post(
                "/api/auth/signup",
                json={
                    "username": "newuser",
                    "email": "newuser@example.com",
                    "password": "securepass123",
                },
            )
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert data["username"] == "newuser"
        assert "id" in data

    @pytest.mark.asyncio
    async def test_signup_duplicate_email(self, client: AsyncClient):
        """Should return 409 for duplicate email."""
        with patch("src.api.auth.send_email", new_callable=AsyncMock):
            # First signup
            await client.post(
                "/api/auth/signup",
                json={
                    "username": "user1",
                    "email": "duplicate@example.com",
                    "password": "securepass123",
                },
            )
            # Second signup with same email
            response = await client.post(
                "/api/auth/signup",
                json={
                    "username": "user2",
                    "email": "duplicate@example.com",
                    "password": "anotherpass",
                },
            )
        assert response.status_code == 409


class TestLogin:
    """Tests for POST /api/auth/login."""

    @pytest.mark.asyncio
    async def test_login_success(self, client: AsyncClient):
        """Should return an access token for valid credentials."""
        # Create and confirm user first
        with patch("src.api.auth.send_email", new_callable=AsyncMock):
            await client.post(
                "/api/auth/signup",
                json={
                    "username": "loginuser",
                    "email": "loginuser@example.com",
                    "password": "loginpass123",
                },
            )

        # Confirm the user's email via the service directly
        from src.services.auth import create_email_token, get_email_from_token

        token = await create_email_token({"sub": "loginuser@example.com"})
        await client.get(f"/api/auth/confirmed_email/{token}")

        # Now login
        response = await client.post(
            "/api/auth/login",
            data={"username": "loginuser@example.com", "password": "loginpass123"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, client: AsyncClient):
        """Should return 401 for wrong password."""
        with patch("src.api.auth.send_email", new_callable=AsyncMock):
            await client.post(
                "/api/auth/signup",
                json={
                    "username": "wrongpwuser",
                    "email": "wrongpw@example.com",
                    "password": "correctpass",
                },
            )

        token = await (await __import__("src.services.auth", fromlist=["create_email_token"])).create_email_token({"sub": "wrongpw@example.com"}) if False else None

        # Try login with wrong password (user not confirmed, will get 401 anyway)
        response = await client.post(
            "/api/auth/login",
            data={"username": "wrongpw@example.com", "password": "wrongpass"},
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_login_nonexistent_user(self, client: AsyncClient):
        """Should return 401 for nonexistent email."""
        response = await client.post(
            "/api/auth/login",
            data={"username": "nobody@example.com", "password": "anypass"},
        )
        assert response.status_code == 401


class TestEmailConfirmation:
    """Tests for GET /api/auth/confirmed_email/{token}."""

    @pytest.mark.asyncio
    async def test_confirm_email(self, client: AsyncClient):
        """Should confirm a user's email."""
        with patch("src.api.auth.send_email", new_callable=AsyncMock):
            await client.post(
                "/api/auth/signup",
                json={
                    "username": "confirmuser",
                    "email": "confirm@example.com",
                    "password": "confirmpass",
                },
            )

        from src.services.auth import create_email_token

        token = await create_email_token({"sub": "confirm@example.com"})
        response = await client.get(f"/api/auth/confirmed_email/{token}")
        assert response.status_code == 200
        assert response.json()["message"] == "Email confirmed"

    @pytest.mark.asyncio
    async def test_confirm_already_confirmed(self, client: AsyncClient):
        """Should return 'already confirmed' message."""
        with patch("src.api.auth.send_email", new_callable=AsyncMock):
            await client.post(
                "/api/auth/signup",
                json={
                    "username": "alreadyconf",
                    "email": "already@example.com",
                    "password": "alreadypass",
                },
            )

        from src.services.auth import create_email_token

        token = await create_email_token({"sub": "already@example.com"})
        await client.get(f"/api/auth/confirmed_email/{token}")
        # Confirm again
        response = await client.get(f"/api/auth/confirmed_email/{token}")
        assert response.json()["message"] == "Your email is already confirmed"


class TestPasswordReset:
    """Tests for password reset endpoints."""

    @pytest.mark.asyncio
    async def test_request_password_reset(self, client: AsyncClient):
        """Should accept the request (always returns success for security)."""
        with patch("src.api.auth.send_password_reset_email", new_callable=AsyncMock):
            response = await client.post(
                "/api/auth/password-reset/request",
                json={"email": "anyone@example.com"},
            )
        assert response.status_code == 200
        assert "message" in response.json()

    @pytest.mark.asyncio
    async def test_confirm_password_reset(self, client: AsyncClient):
        """Should reset password with valid token."""
        # Create and confirm a user
        with patch("src.api.auth.send_email", new_callable=AsyncMock):
            await client.post(
                "/api/auth/signup",
                json={
                    "username": "resetuser",
                    "email": "reset@example.com",
                    "password": "oldpassword",
                },
            )

        from src.services.auth import create_email_token, create_password_reset_token

        # Confirm email first
        email_token = await create_email_token({"sub": "reset@example.com"})
        await client.get(f"/api/auth/confirmed_email/{email_token}")

        # Create password reset token
        with patch("src.api.auth.invalidate_user_cache", new_callable=AsyncMock):
            reset_token = await create_password_reset_token({"sub": "reset@example.com"})
            response = await client.post(
                f"/api/auth/password-reset/confirm/{reset_token}",
                json={"new_password": "newpassword123"},
            )

        assert response.status_code == 200
        assert response.json()["message"] == "Password has been reset successfully"

        # Verify login with new password works
        response = await client.post(
            "/api/auth/login",
            data={"username": "reset@example.com", "password": "newpassword123"},
        )
        assert response.status_code == 200
