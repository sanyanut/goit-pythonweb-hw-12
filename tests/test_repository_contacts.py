"""
Unit tests for the ContactRepository module.

Tests all data access methods using a mocked AsyncSession.
"""

from datetime import date, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.repository.contacts import ContactRepository
from src.database.models import Contact, User, Role
from src.schemas.contacts import ContactModel, ContactUpdate


@pytest.fixture
def user():
    """Create a mock user for tests."""
    return User(
        id=1,
        username="testuser",
        email="test@example.com",
        hashed_password="hashed",
        confirmed=True,
        role=Role.user,
        created_at=datetime.now(),
    )


@pytest.fixture
def contact_data():
    """Sample contact data."""
    return Contact(
        id=1,
        first_name="John",
        last_name="Doe",
        email="john@example.com",
        phone="+380501234567",
        birth_date=date(1990, 1, 15),
        additional_data="Some info",
        user_id=1,
        created_at=datetime.now(),
    )


class TestGetContacts:
    """Tests for ContactRepository.get_contacts."""

    @pytest.mark.asyncio
    async def test_get_contacts_returns_list(self, mock_session, user, contact_data):
        """Should return a list of contacts for the user."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [contact_data]
        mock_session.execute = AsyncMock(return_value=mock_result)

        repo = ContactRepository(mock_session)
        contacts = await repo.get_contacts(skip=0, limit=10, user=user)

        assert isinstance(contacts, list)
        assert len(contacts) == 1
        assert contacts[0].first_name == "John"

    @pytest.mark.asyncio
    async def test_get_contacts_empty(self, mock_session, user):
        """Should return empty list when no contacts exist."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute = AsyncMock(return_value=mock_result)

        repo = ContactRepository(mock_session)
        contacts = await repo.get_contacts(skip=0, limit=10, user=user)

        assert contacts == []

    @pytest.mark.asyncio
    async def test_get_contacts_with_filters(self, mock_session, user, contact_data):
        """Should apply name and email filters."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [contact_data]
        mock_session.execute = AsyncMock(return_value=mock_result)

        repo = ContactRepository(mock_session)
        contacts = await repo.get_contacts(
            skip=0, limit=10, user=user,
            first_name="John", last_name="Doe", email="john"
        )

        assert len(contacts) == 1


class TestGetContactById:
    """Tests for ContactRepository.get_contact_by_id."""

    @pytest.mark.asyncio
    async def test_get_contact_found(self, mock_session, user, contact_data):
        """Should return the contact when found."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = contact_data
        mock_session.execute = AsyncMock(return_value=mock_result)

        repo = ContactRepository(mock_session)
        contact = await repo.get_contact_by_id(1, user)

        assert contact is not None
        assert contact.id == 1

    @pytest.mark.asyncio
    async def test_get_contact_not_found(self, mock_session, user):
        """Should return None when contact doesn't exist."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_result)

        repo = ContactRepository(mock_session)
        contact = await repo.get_contact_by_id(999, user)

        assert contact is None


class TestGetContactByEmailOrPhone:
    """Tests for ContactRepository.get_contact_by_email_or_phone."""

    @pytest.mark.asyncio
    async def test_find_by_email(self, mock_session, user, contact_data):
        """Should find a contact by email."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = contact_data
        mock_session.execute = AsyncMock(return_value=mock_result)

        repo = ContactRepository(mock_session)
        contact = await repo.get_contact_by_email_or_phone("john@example.com", "+380501234567", user)

        assert contact is not None

    @pytest.mark.asyncio
    async def test_not_found(self, mock_session, user):
        """Should return None when no match."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_result)

        repo = ContactRepository(mock_session)
        contact = await repo.get_contact_by_email_or_phone("unknown@x.com", "+380000000000", user)

        assert contact is None


class TestCreateContact:
    """Tests for ContactRepository.create_contact."""

    @pytest.mark.asyncio
    async def test_create_contact(self, mock_session, user):
        """Should create a contact and commit."""
        body = ContactModel(
            first_name="Jane",
            last_name="Smith",
            email="jane@example.com",
            phone="+380509876543",
            birth_date=date(1992, 3, 20),
        )

        repo = ContactRepository(mock_session)
        result = await repo.create_contact(body, user)

        mock_session.add.assert_called_once()
        mock_session.commit.assert_awaited_once()
        mock_session.refresh.assert_awaited_once()


class TestUpdateContact:
    """Tests for ContactRepository.update_contact."""

    @pytest.mark.asyncio
    async def test_update_contact_found(self, mock_session, user, contact_data):
        """Should update contact fields and commit."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = contact_data
        mock_session.execute = AsyncMock(return_value=mock_result)

        body = ContactUpdate(first_name="Updated")

        repo = ContactRepository(mock_session)
        result = await repo.update_contact(1, body, user)

        assert result.first_name == "Updated"
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_update_contact_not_found(self, mock_session, user):
        """Should return None when contact doesn't exist."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_result)

        body = ContactUpdate(first_name="Updated")

        repo = ContactRepository(mock_session)
        result = await repo.update_contact(999, body, user)

        assert result is None


class TestDeleteContact:
    """Tests for ContactRepository.delete_contact."""

    @pytest.mark.asyncio
    async def test_delete_contact_found(self, mock_session, user, contact_data):
        """Should delete the contact and commit."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = contact_data
        mock_session.execute = AsyncMock(return_value=mock_result)

        repo = ContactRepository(mock_session)
        result = await repo.delete_contact(1, user)

        assert result is not None
        mock_session.delete.assert_awaited_once_with(contact_data)
        mock_session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_delete_contact_not_found(self, mock_session, user):
        """Should return None when contact doesn't exist."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_result)

        repo = ContactRepository(mock_session)
        result = await repo.delete_contact(999, user)

        assert result is None


class TestGetUpcomingBirthdays:
    """Tests for ContactRepository.get_upcoming_birthdays."""

    @pytest.mark.asyncio
    async def test_upcoming_birthdays(self, mock_session, user, contact_data):
        """Should return contacts with upcoming birthdays."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [contact_data]
        mock_session.execute = AsyncMock(return_value=mock_result)

        repo = ContactRepository(mock_session)
        contacts = await repo.get_upcoming_birthdays(user)

        assert isinstance(contacts, list)
        assert len(contacts) == 1
