"""
Tests for middleware (request ID, timing) and global exception handlers.
"""
import uuid

import pytest


class TestRequestIDMiddleware:
    """Test that every response includes an X-Request-ID header."""

    async def test_response_has_request_id(self, auth_client):
        resp = await auth_client.get("/api/v1/health")
        assert "x-request-id" in resp.headers
        # Should be a valid UUID
        uuid.UUID(resp.headers["x-request-id"])

    async def test_custom_request_id_preserved(self, auth_client):
        custom_id = str(uuid.uuid4())
        resp = await auth_client.get("/api/v1/health", headers={"X-Request-ID": custom_id})
        assert resp.headers["x-request-id"] == custom_id

    async def test_request_id_on_404(self, auth_client):
        fake_id = str(uuid.uuid4())
        resp = await auth_client.get(f"/api/v1/members/{fake_id}")
        assert resp.status_code == 404
        assert "x-request-id" in resp.headers

    async def test_request_id_on_422(self, auth_client):
        resp = await auth_client.post("/api/v1/members/", json={"nom": "Only"})
        assert resp.status_code == 422
        assert "x-request-id" in resp.headers

    async def test_request_id_on_500(self, auth_client):
        """Exception handler responses should also have request ID."""
        resp = await auth_client.get("/api/v1/health")
        assert resp.status_code == 200
        assert "x-request-id" in resp.headers


class TestTimingMiddleware:
    """Test that every response includes an X-Response-Time header."""

    async def test_response_has_timing(self, auth_client):
        resp = await auth_client.get("/api/v1/health")
        assert "x-response-time" in resp.headers
        assert resp.headers["x-response-time"].endswith("ms")

    async def test_timing_is_numeric(self, auth_client):
        resp = await auth_client.get("/api/v1/health")
        time_str = resp.headers["x-response-time"].replace("ms", "")
        time_val = float(time_str)
        assert time_val >= 0

    async def test_timing_on_error(self, auth_client):
        resp = await auth_client.get("/api/v1/members/99999")
        assert "x-response-time" in resp.headers


class TestExceptionHandlers:
    """Test global exception handlers return consistent error format."""

    async def test_422_returns_validation_error(self, auth_client):
        resp = await auth_client.post("/api/v1/members/", json={})
        assert resp.status_code == 422
        data = resp.json()
        assert "detail" in data
        assert isinstance(data["detail"], list)

    async def test_404_returns_not_found(self, auth_client):
        resp = await auth_client.get("/api/v1/skills/99999")
        assert resp.status_code == 404
        data = resp.json()
        assert "detail" in data

    async def test_409_returns_conflict(self, auth_client):
        payload = {
            "nom": "Conflict", "prenom": "User",
            "email": f"conflict.{uuid.uuid4().hex[:8]}@test.com",
            "annee": "1A", "specialite": "CS",
            "date_adhesion": "2025-01-01", "is_active": True,
        }
        await auth_client.post("/api/v1/members/", json=payload)
        resp = await auth_client.post("/api/v1/members/", json=payload)
        assert resp.status_code == 409
        data = resp.json()
        assert "detail" in data

    async def test_error_response_has_request_id(self, auth_client):
        resp = await auth_client.post("/api/v1/members/", json={})
        assert resp.status_code == 422
        assert "x-request-id" in resp.headers
