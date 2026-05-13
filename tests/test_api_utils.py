"""
Integration tests for the Utils API routes.

Tests the healthchecker endpoint.
"""

import pytest
from httpx import AsyncClient


class TestHealthchecker:
    """Tests for GET /api/healthchecker."""

    @pytest.mark.asyncio
    async def test_healthchecker(self, client: AsyncClient):
        """Should return a welcome message when DB is healthy."""
        response = await client.get("/api/healthchecker")
        assert response.status_code == 200
        assert response.json()["message"] == "Welcome to FastAPI!"
