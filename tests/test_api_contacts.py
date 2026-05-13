"""
Integration tests for the Contacts API routes.

Tests CRUD operations and search/birthday endpoints
for authenticated users.
"""

from unittest.mock import patch, AsyncMock

import pytest
from httpx import AsyncClient


@pytest.fixture
async def auth_headers(client: AsyncClient):
    """Create a confirmed user and return auth headers."""
    with patch("src.api.auth.send_email", new_callable=AsyncMock):
        await client.post(
            "/api/auth/signup",
            json={
                "username": "contactsuser",
                "email": "contacts@example.com",
                "password": "contactspass123",
            },
        )

    from src.services.auth import create_email_token

    token = await create_email_token({"sub": "contacts@example.com"})
    await client.get(f"/api/auth/confirmed_email/{token}")

    response = await client.post(
        "/api/auth/login",
        data={"username": "contacts@example.com", "password": "contactspass123"},
    )
    access_token = response.json()["access_token"]
    return {"Authorization": f"Bearer {access_token}"}


CONTACT_PAYLOAD = {
    "first_name": "Alice",
    "last_name": "Wonder",
    "email": "alice@example.com",
    "phone": "+380501112233",
    "birth_date": "1995-06-15",
    "additional_data": "Friend",
}


class TestCreateContact:
    """Tests for POST /api/contacts/."""

    @pytest.mark.asyncio
    async def test_create_contact(self, client: AsyncClient, auth_headers):
        """Should create a contact and return 201."""
        response = await client.post(
            "/api/contacts/",
            json=CONTACT_PAYLOAD,
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["first_name"] == "Alice"
        assert data["email"] == "alice@example.com"
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_contact_unauthenticated(self, client: AsyncClient):
        """Should return 401 without authentication."""
        response = await client.post("/api/contacts/", json=CONTACT_PAYLOAD)
        assert response.status_code in (401, 403)


class TestGetContacts:
    """Tests for GET /api/contacts/."""

    @pytest.mark.asyncio
    async def test_get_contacts(self, client: AsyncClient, auth_headers):
        """Should return the list of contacts."""
        # Create a contact first
        await client.post("/api/contacts/", json=CONTACT_PAYLOAD, headers=auth_headers)

        response = await client.get("/api/contacts/", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1

    @pytest.mark.asyncio
    async def test_get_contacts_with_search(self, client: AsyncClient, auth_headers):
        """Should filter contacts by first name."""
        await client.post("/api/contacts/", json=CONTACT_PAYLOAD, headers=auth_headers)

        response = await client.get(
            "/api/contacts/?first_name=Alice", headers=auth_headers
        )
        assert response.status_code == 200


class TestGetContact:
    """Tests for GET /api/contacts/{contact_id}."""

    @pytest.mark.asyncio
    async def test_get_contact_by_id(self, client: AsyncClient, auth_headers):
        """Should return a specific contact."""
        # Create first
        create_resp = await client.post(
            "/api/contacts/",
            json={
                **CONTACT_PAYLOAD,
                "email": "byid@example.com",
                "phone": "+380509999999",
            },
            headers=auth_headers,
        )
        contact_id = create_resp.json()["id"]

        response = await client.get(f"/api/contacts/{contact_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["id"] == contact_id

    @pytest.mark.asyncio
    async def test_get_contact_not_found(self, client: AsyncClient, auth_headers):
        """Should return 404 for nonexistent contact."""
        response = await client.get("/api/contacts/99999", headers=auth_headers)
        assert response.status_code == 404


class TestUpdateContact:
    """Tests for PUT /api/contacts/{contact_id}."""

    @pytest.mark.asyncio
    async def test_update_contact(self, client: AsyncClient, auth_headers):
        """Should update contact fields."""
        create_resp = await client.post(
            "/api/contacts/",
            json={
                **CONTACT_PAYLOAD,
                "email": "update@example.com",
                "phone": "+380508888888",
            },
            headers=auth_headers,
        )
        contact_id = create_resp.json()["id"]

        response = await client.put(
            f"/api/contacts/{contact_id}",
            json={"first_name": "UpdatedAlice"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["first_name"] == "UpdatedAlice"

    @pytest.mark.asyncio
    async def test_update_contact_not_found(self, client: AsyncClient, auth_headers):
        """Should return 404 for nonexistent contact."""
        response = await client.put(
            "/api/contacts/99999",
            json={"first_name": "Ghost"},
            headers=auth_headers,
        )
        assert response.status_code == 404


class TestDeleteContact:
    """Tests for DELETE /api/contacts/{contact_id}."""

    @pytest.mark.asyncio
    async def test_delete_contact(self, client: AsyncClient, auth_headers):
        """Should delete and return the contact."""
        create_resp = await client.post(
            "/api/contacts/",
            json={
                **CONTACT_PAYLOAD,
                "email": "delete@example.com",
                "phone": "+380507777777",
            },
            headers=auth_headers,
        )
        contact_id = create_resp.json()["id"]

        response = await client.delete(f"/api/contacts/{contact_id}", headers=auth_headers)
        assert response.status_code == 200

        # Verify it's gone
        get_resp = await client.get(f"/api/contacts/{contact_id}", headers=auth_headers)
        assert get_resp.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_contact_not_found(self, client: AsyncClient, auth_headers):
        """Should return 404 for nonexistent contact."""
        response = await client.delete("/api/contacts/99999", headers=auth_headers)
        assert response.status_code == 404


class TestBirthdays:
    """Tests for GET /api/contacts/birthdays."""

    @pytest.mark.asyncio
    @pytest.mark.xfail(
        reason="to_char() is PostgreSQL-specific, not available in SQLite test backend",
        raises=Exception,
    )
    async def test_get_upcoming_birthdays(self, client: AsyncClient, auth_headers):
        """Should return contacts with upcoming birthdays.

        Note: The birthday query uses PostgreSQL's to_char() which is not
        available in SQLite. This test is expected to fail (xfail) in the
        test environment.
        """
        response = await client.get("/api/contacts/birthdays", headers=auth_headers)
        assert response.status_code == 200
        assert isinstance(response.json(), list)
