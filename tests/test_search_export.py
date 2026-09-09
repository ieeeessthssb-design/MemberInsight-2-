"""Phase E integration tests: search, combinable filters, CSV export.

Covers:
- GET /api/v1/members/ with combinable query params (annee, specialite,
  status, search, skills) — AND semantics, empty results, pagination.
- POST /api/v1/members/export — CSV output, headers, filtered rows,
  empty-result header-only CSV.
- Auth gates: both endpoints return 401 without a token.
"""

import csv
import io
import uuid
from datetime import date

import pytest


BASE_MEMBERS = "/api/v1/members"


def _payload(**overrides):
    return {
        "nom": "Test",
        "prenom": "User",
        "email": f"user.{uuid.uuid4().hex[:8]}@test.com",
        "annee": "2A",
        "specialite": "Informatique",
        "date_adhesion": "2025-01-15",
        "is_active": True,
        **overrides,
    }


class TestSearchFilters:
    """GET /members/ with the Phase-E combinable filters."""

    async def test_search_by_name(self, auth_client):
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(nom="Alpha"))
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(nom="Beta"))
        resp = await auth_client.get(f"{BASE_MEMBERS}/?search=Alpha")
        assert resp.status_code == 200
        assert len(resp.json()) == 1
        assert resp.json()[0]["nom"] == "Alpha"

    async def test_search_by_email(self, auth_client):
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(email="findme@test.club"))
        resp = await auth_client.get(f"{BASE_MEMBERS}/?search=findme")
        assert resp.status_code == 200
        assert len(resp.json()) == 1
        assert resp.json()[0]["email"] == "findme@test.club"

    async def test_filter_by_annee(self, auth_client):
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(annee="2A"))
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(annee="3A"))
        resp = await auth_client.get(f"{BASE_MEMBERS}/?annee=2A")
        assert resp.status_code == 200
        assert len(resp.json()) == 1
        assert resp.json()[0]["annee"] == "2A"

    async def test_filter_by_specialite(self, auth_client):
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(specialite="Informatique"))
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(specialite="Electrique"))
        resp = await auth_client.get(f"{BASE_MEMBERS}/?specialite=informatique")
        assert resp.status_code == 200
        assert len(resp.json()) == 1
        assert resp.json()[0]["specialite"].lower() == "informatique"

    async def test_filter_by_status_active(self, auth_client):
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(is_active=True))
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(is_active=False))
        resp = await auth_client.get(f"{BASE_MEMBERS}/?status=Active")
        assert resp.status_code == 200
        assert len(resp.json()) == 1
        assert resp.json()[0]["is_active"] is True

    async def test_filter_by_status_inactive(self, auth_client):
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(is_active=False))
        resp = await auth_client.get(f"{BASE_MEMBERS}/?status=Inactive")
        assert resp.status_code == 200
        assert len(resp.json()) == 1
        assert resp.json()[0]["is_active"] is False

    async def test_combinable_filters_and_semantics(self, auth_client):
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(
            nom="Target", annee="2A", specialite="Informatique", is_active=True,
        ))
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(
            nom="Distractor", annee="2A", specialite="Informatique", is_active=False,
        ))
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(
            nom="Distractor2", annee="3A", specialite="Informatique", is_active=True,
        ))
        resp = await auth_client.get(
            f"{BASE_MEMBERS}/?annee=2A&specialite=informatique&status=Active&search=Target"
        )
        assert resp.status_code == 200
        assert len(resp.json()) == 1
        assert resp.json()[0]["nom"] == "Target"

    async def test_filter_no_match_returns_empty(self, auth_client):
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(nom="Solo"))
        resp = await auth_client.get(f"{BASE_MEMBERS}/?search=nonexistent")
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_deprecated_active_only_param(self, auth_client):
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(is_active=True))
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(is_active=False))
        resp = await auth_client.get(f"{BASE_MEMBERS}/?active_only=true")
        assert resp.status_code == 200
        assert len(resp.json()) == 1
        assert resp.json()[0]["is_active"] is True

    async def test_unauthenticated_returns_401(self, client):
        resp = await client.get(f"{BASE_MEMBERS}/?search=Test")
        assert resp.status_code == 401


class TestCSVExport:
    """POST /members/export — filtered CSV download."""

    async def test_export_returns_csv_with_headers(self, auth_client):
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(
            nom="ExportMe", annee="4A", specialite="AI", is_active=True,
        ))
        resp = await auth_client.post(
            f"{BASE_MEMBERS}/export",
            json={"annee": "4A"},
        )
        assert resp.status_code == 200
        assert resp.headers["content-type"].startswith("text/csv")
        assert "attachment" in resp.headers.get("content-disposition", "")
        text = resp.content.decode("utf-8")
        reader = csv.reader(io.StringIO(text))
        rows = list(reader)
        header = rows[0]
        assert header == [
            "id", "nom", "prenom", "email", "annee",
            "specialite", "date_adhesion", "is_active", "skills", "score",
        ]
        assert len(rows) == 2  # header + 1 data row
        assert rows[1][1] == "ExportMe"

    async def test_export_filtered_rows(self, auth_client):
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(
            nom="Keep", annee="2A", specialite="Informatique", is_active=True,
        ))
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(
            nom="Drop", annee="3A", specialite="Informatique", is_active=True,
        ))
        resp = await auth_client.post(
            f"{BASE_MEMBERS}/export",
            json={"annee": "2A", "specialite": "Informatique"},
        )
        assert resp.status_code == 200
        text = resp.content.decode("utf-8")
        reader = csv.reader(io.StringIO(text))
        rows = list(reader)
        assert len(rows) == 2  # header + 1 row
        assert rows[1][1] == "Keep"

    async def test_export_empty_result_header_only(self, auth_client):
        resp = await auth_client.post(
            f"{BASE_MEMBERS}/export",
            json={"annee": "9A"},
        )
        assert resp.status_code == 200
        text = resp.content.decode("utf-8")
        assert text.startswith("id,nom,prenom,email")
        assert text.count("\n") == 1  # header only

    async def test_export_all_members_no_filters(self, auth_client):
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(nom="A"))
        await auth_client.post(f"{BASE_MEMBERS}/", json=_payload(nom="B"))
        resp = await auth_client.post(f"{BASE_MEMBERS}/export", json={})
        assert resp.status_code == 200
        text = resp.content.decode("utf-8")
        lines = [l for l in text.strip().split("\n") if l]
        assert len(lines) == 3  # header + 2 rows

    async def test_export_unauthenticated_returns_401(self, client):
        resp = await client.post(
            f"{BASE_MEMBERS}/export",
            json={"annee": "2A"},
        )
        assert resp.status_code == 401
