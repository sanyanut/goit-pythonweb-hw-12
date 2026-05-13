"""
Unit tests for the UserRepository module.

Tests all data access methods using a mocked AsyncSession.
"""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.repository.users import UserRepository
from src.database.models import User, Role
from src.schemas.users import UserModel


@pytest.fixture
def user():
    """Create a mock user for tests."""
    return User(
        id=1,
        username="testuser",
        email="test@example.com",
        hashed_password="hashedpassword",
        confirmed=True,
        avatar="https://example.com/avatar.png",
        role=Role.user,
        created_at=datetime.now(),
    )


class TestGetUserByEmail:
    """Tests for UserRepository.get_user_by_email."""

    @pytest.mark.asyncio
    async def test_get_user_found(self, mock_session, user):
        """Should return the user when found by email."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = user
        mock_session.execute = AsyncMock(return_value=mock_result)

        repo = UserRepository(mock_session)
        result = await repo.get_user_by_email("test@example.com")

        assert result is not None
        assert result.email == "test@example.com"

    @pytest.mark.asyncio
    async def test_get_user_not_found(self, mock_session):
        """Should return None when user doesn't exist."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_result)

        repo = UserRepository(mock_session)
        result = await repo.get_user_by_email("unknown@example.com")

        assert result is None


class TestCreateUser:
    """Tests for UserRepository.create_user."""

    @pytest.mark.asyncio
    async def test_create_user(self, mock_session):
        """Should create a user with hashed password and avatar."""
        body = UserModel(
            username="newuser",
            email="new@example.com",
            password="hashedpassword123"
        )

        repo = UserRepository(mock_session)
        result = await repo.create_user(body, avatar="https://gravatar.com/avatar")

        mock_session.add.assert_called_once()
        mock_session.commit.assert_awaited_once()
        mock_session.refresh.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_create_user_without_avatar(self, mock_session):
        """Should create a user without avatar."""
        body = UserModel(
            username="newuser2",
            email="new2@example.com",
            password="hashedpassword123"
        )

        repo = UserRepository(mock_session)
        result = await repo.create_user(body)

        mock_session.add.assert_called_once()


class TestConfirmedEmail:
    """Tests for UserRepository.confirmed_email."""

    @pytest.mark.asyncio
    async def test_confirm_email(self, mock_session, user):
        """Should set confirmed=True for the user."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = user
        mock_session.execute = AsyncMock(return_value=mock_result)

        repo = UserRepository(mock_session)
        await repo.confirmed_email("test@example.com")

        assert user.confirmed is True
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_confirm_email_user_not_found(self, mock_session):
        """Should do nothing when user doesn't exist."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_result)

        repo = UserRepository(mock_session)
        await repo.confirmed_email("unknown@example.com")

        mock_session.commit.assert_not_awaited()


class TestUpdateAvatar:
    """Tests for UserRepository.update_avatar."""

    @pytest.mark.asyncio
    async def test_update_avatar(self, mock_session, user):
        """Should update the avatar URL."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = user
        mock_session.execute = AsyncMock(return_value=mock_result)

        repo = UserRepository(mock_session)
        result = await repo.update_avatar("test@example.com", "https://new-avatar.com/img.png")

        assert result.avatar == "https://new-avatar.com/img.png"
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_update_avatar_user_not_found(self, mock_session):
        """Should return None when user doesn't exist."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_result)

        repo = UserRepository(mock_session)
        result = await repo.update_avatar("unknown@example.com", "https://img.png")

        assert result is None


class TestUpdateToken:
    """Tests for UserRepository.update_token."""

    @pytest.mark.asyncio
    async def test_update_token(self, mock_session, user):
        """Should update the refresh token."""
        repo = UserRepository(mock_session)
        await repo.update_token(user, "new_refresh_token")

        assert user.refresh_token == "new_refresh_token"
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_clear_token(self, mock_session, user):
        """Should clear the refresh token."""
        repo = UserRepository(mock_session)
        await repo.update_token(user, None)

        assert user.refresh_token is None
        mock_session.commit.assert_awaited_once()


class TestUpdatePassword:
    """Tests for UserRepository.update_password."""

    @pytest.mark.asyncio
    async def test_update_password(self, mock_session, user):
        """Should update the hashed password."""
        repo = UserRepository(mock_session)
        await repo.update_password(user, "new_hashed_password")

        assert user.hashed_password == "new_hashed_password"
        mock_session.commit.assert_awaited_once()
