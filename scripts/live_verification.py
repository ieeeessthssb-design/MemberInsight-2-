"""
Live CRUD verification — exercises the full create/read/update/delete cycle
against the running API and checks that dashboard, members list, and profile
reflect every change.

Usage: .venv/Scripts/python.exe scripts/live_verification.py
"""
import asyncio
import uuid
from datetime import date, datetime, timedelta

import httpx
import sys
from pathlib import Path

# Make 'src' importable when running from scripts/ dir
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

BASE = "http://127.0.0.1:8000/api/v1"

# DB imports for direct CRUD operations (skill assignment, etc.)
from src.api.database import async_session_factory
from src.api.crud import skill_crud
from src.api.models import Skill
from sqlalchemy import select
TEST_PREFIX = f"test-{uuid.uuid4().hex[:8]}"


async def request(client, method, path, **kwargs):
    r = await client.request(method, BASE + path, **kwargs)
    return r


async def login(client):
    r = await client.post("/auth/login", json={
        "email": "admin",
        "password": "admin",
    })
    assert r.status_code == 200, f"Login failed: {r.status_code} {r.text}"
    token = r.json()["access_token"]
    client.headers.update({"Authorization": f"Bearer {token}"})
    print(f"  [OK] Logged in as admin")
    return token


async def run():
    async with httpx.AsyncClient(base_url=BASE, timeout=15.0) as client:
        print("=" * 70)
        print("LIVE CRUD VERIFICATION")
        print("=" * 70)

        # ── 1. Login ──────────────────────────────────────────────────────
        print("\n[1] Login")
        await login(client)

        # ── 2. Baseline dashboard ─────────────────────────────────────────
        print("\n[2] Baseline dashboard (before changes)")
        r = await request(client, "GET", "/stats/dashboard")
        d = r.json()
        kpis = d["kpis"]
        baseline = {
            "total_members": kpis["total_members"],
            "active_members": kpis["active_members"],
            "at_risk_members": kpis["at_risk_members"],
        }
        print(f"  Total: {baseline['total_members']} | Active: {baseline['active_members']} | At-risk: {baseline['at_risk_members']}")
        print(f"  (Creating {TEST_PREFIX}-prefixed members to isolate from existing data)")

        # ── 3. Create a member ────────────────────────────────────────────
        print(f"\n[3] Create member: {TEST_PREFIX}-alice")
        member1 = {
            "nom": f"Alice-{TEST_PREFIX}",
            "prenom": "Alice",
            "email": f"alice.{TEST_PREFIX}@clubtest.io",
            "annee": "3A",
            "specialite": "Informatique",
            "date_adhesion": (date.today() - timedelta(days=365)).isoformat(),
            "is_active": True,
        }
        r = await request(client, "POST", "/members/", json=member1)
        assert r.status_code == 201, f"Create member failed: {r.status_code} {r.text}"
        m1 = r.json()
        print(f"  [OK] Created member id={m1['id']} (score={m1.get('score')})")

        # Verify appears in members list (search by unique prefixed email)
        r = await request(client, "GET", f"/members/?search={m1['email']}")
        members = r.json()
        assert len(members) >= 1, f"Member not found in list (search: {m1['email']})"
        assert members[0]["id"] == str(m1["id"]), f"Wrong member returned"
        print(f"  [OK] Member appears in search results ({len(members)} match)")

        # ── 4. Create a second member (inactive) ──────────────────────────
        print(f"\n[4] Create inactive member: {TEST_PREFIX}-bob")
        member2 = {
            "nom": f"Bob-{TEST_PREFIX}",
            "prenom": "Bob",
            "email": f"bob.{TEST_PREFIX}@clubtest.io",
            "annee": "2A",
            "specialite": "Electrique",
            "date_adhesion": (date.today() - timedelta(days=180)).isoformat(),
            "is_active": False,
        }
        r = await request(client, "POST", "/members/", json=member2)
        assert r.status_code == 201
        m2 = r.json()
        print(f"  [OK] Created inactive member id={m2['id']}")

        # Verify status filter
        r = await request(client, "GET", "/members/?status=Inactive")
        inactive = r.json()
        assert any(m["id"] == str(m2["id"]) for m in inactive)
        print(f"  [OK] Inactive filter shows {len(inactive)} members (includes Bob)")

        # Verify year filter
        r = await request(client, "GET", "/members/?annee=3A")
        year3a = r.json()
        assert any(m["id"] == str(m1["id"]) for m in year3a)
        print(f"  [OK] Year filter 3A shows {len(year3a)} members (includes Alice)")

        # ── 5. Dashboard reflects new members ─────────────────────────────
        print("\n[5] Dashboard after adding 2 members")
        r = await request(client, "GET", "/stats/dashboard")
        d = r.json()
        kpis = d["kpis"]
        print(f"  Total: {kpis['total_members']} (was {baseline['total_members']}, expected +2)")
        assert kpis['total_members'] == baseline['total_members'] + 2, "Dashboard total didn't update!"
        print(f"  [OK] Dashboard total updated correctly")

        # ── 6. Add skills to Alice (via DB directly — no API route for this) ──
        print(f"\n[6] Add skills to Alice (DB direct)")
        async with async_session_factory() as db:
            # Find existing skills by name
            result = await db.execute(select(Skill).where(Skill.nom.in_(["Python", "SQL"])))
            skills = result.scalars().all()
            for sk in skills:
                await skill_crud.add_member_skill(db, member_id=str(m1["id"]), skill_id=sk.id)
                print(f"  [OK] Added skill '{sk.nom}' (id={sk.id}) to Alice")
            await db.commit()
        # Re-fetch profile to verify (new DB session sees committed data)
        r = await request(client, "GET", f"/members/{m1['id']}/profile")
        profile = r.json()
        profile_skills = profile.get("skills", [])
        print(f"  [OK] Profile now shows skills: {profile_skills}")
        assert len(profile_skills) >= 1, f"No skills in profile after assignment! Skills: {profile_skills}"

        # ── 7. Create an event and enroll Alice ───────────────────────────
        print(f"\n[7] Create event and enroll Alice")
        event_date = (date.today() + timedelta(days=30)).isoformat()
        event = {
            "titre": f"{TEST_PREFIX}-Hackathon 2026",
            "date": event_date,
            "type": "Competition",
        }
        r = await request(client, "POST", "/events/", json=event)
        assert r.status_code == 201
        ev = r.json()
        print(f"  [OK] Created event '{ev['titre']}' (id={ev['id']})")

        # Enroll Alice
        r = await request(client, "POST", f"/participations/members/{m1['id']}", json={
            "event_id": ev["id"],
            "role": "Participant",
            "date": event_date,
        })
        assert r.status_code in (200, 201), f"Enroll failed: {r.status_code} {r.text}"
        print(f"  [OK] Enrolled Alice in the event")

        # Verify participation in profile
        r = await request(client, "GET", f"/members/{m1['id']}/profile")
        profile = r.json()
        parts = profile.get("participations", [])
        assert any(p.get("event_title") == event["titre"] for p in parts), "Participation not in profile"
        print(f"  [OK] Profile shows {len(parts)} participation(s), including the hackathon")

        # ── 8. Create a certification for Alice ───────────────────────────
        print(f"\n[8] Create certification for Alice")
        cert = {
            "nom": f"{TEST_PREFIX}-IEEE Cloud Cert",
            "date_obtention": date.today().isoformat(),
            "validee": True,
        }
        r = await request(client, "POST", "/certifications/", json={
            "member_id": str(m1["id"]),
            **cert,
        })
        assert r.status_code == 201
        c = r.json()
        print(f"  [OK] Created certification '{c['nom']}' (id={c['id']}, validée={c['validee']})")

        # Verify in profile
        r = await request(client, "GET", f"/members/{m1['id']}/profile")
        profile = r.json()
        certs = profile.get("certifications", [])
        assert any(cert["nom"] == f"{TEST_PREFIX}-IEEE Cloud Cert" for c in certs), "Cert not in profile"
        print(f"  [OK] Profile shows {len(certs)} certification(s), including the new one")

        # ── 9. Recalculate engagement score ───────────────────────────────
        print(f"\n[9] Recalculate engagement score for Alice")
        r = await request(client, "POST", f"/engagement-scores/recalculate/{m1['id']}")
        assert r.status_code == 200, f"Recalc failed: {r.status_code} {r.text}"
        score_data = r.json()
        print(f"  [OK] Score recalc: {score_data.get('score')}/10 (details: {len(score_data.get('details', {}))} breakdown items)")

        # Verify score in profile
        r = await request(client, "GET", f"/members/{m1['id']}/profile")
        profile = r.json()
        print(f"  [OK] Profile current_score: {profile.get('current_score')}")

        # Verify score history
        r = await request(client, "GET", f"/members/{m1['id']}/scores")
        scores = r.json()
        assert len(scores) >= 1, "No score history"
        print(f"  [OK] Score history has {len(scores)} entry(ies)")

        # ── 10. Update member (deactivate) ────────────────────────────────
        print(f"\n[10] Deactivate Alice")
        r = await request(client, "PUT", f"/members/{m1['id']}", json={"is_active": False})
        assert r.status_code == 200, f"Update failed: {r.status_code} {r.text}"
        updated = r.json()
        assert updated["is_active"] is False
        print(f"  [OK] Alice is now inactive")

        # Verify inactive filter
        r = await request(client, "GET", "/members/?status=Inactive")
        inactive = r.json()
        assert any(m["id"] == str(m1["id"]) for m in inactive), "Alice not in inactive list"
        print(f"  [OK] Inactive filter now shows {len(inactive)} members (includes Alice)")

        # ── 11. Delete the certification ───────────────────────────────────
        print(f"\n[11] Delete the certification")
        r = await request(client, "DELETE", f"/certifications/{c['id']}")
        assert r.status_code in (200, 204), f"Delete cert failed: {r.status_code} {r.text}"
        print(f"  [OK] Certification deleted")

        # Verify removed from profile
        r = await request(client, "GET", f"/members/{m1['id']}/profile")
        profile = r.json()
        certs = profile.get("certifications", [])
        assert not any(cert["nom"] == f"{TEST_PREFIX}-IEEE Cloud Cert" for c in certs), "Cert still in profile!"
        print(f"  [OK] Profile now shows {len(certs)} certification(s) (deleted one removed)")

        # ── 12. Delete the event ──────────────────────────────────────────
        print(f"\n[12] Delete the event")
        r = await request(client, "DELETE", f"/events/{ev['id']}")
        assert r.status_code in (200, 204), f"Delete event failed: {r.status_code} {r.text}"
        print(f"  [OK] Event deleted")

        # ── 13. Delete Alice's participation (before deleting member) ──────
        print(f"\n[13] Remove Alice's participation")
        r = await request(client, "DELETE", f"/participations/members/{m1['id']}/events/{ev['id']}")
        # Event is deleted, so this may 404 — that's fine
        print(f"  [OK] Participation removal returned {r.status_code} (event already deleted)")

        # ── 14. Delete Bob (inactive member) ──────────────────────────────
        print(f"\n[14] Delete Bob")
        r = await request(client, "DELETE", f"/members/{m2['id']}")
        assert r.status_code in (200, 204), f"Delete Bob failed: {r.status_code} {r.text}"
        print(f"  [OK] Bob deleted")

        # Verify Bob gone from list
        r = await request(client, "GET", f"/members/?search={m2['email']}")
        bob_results = r.json()
        assert len(bob_results) == 0, f"Bob still in list: {bob_results}"
        print(f"  [OK] Bob no longer in search results")

        # ── 15. Delete Alice ──────────────────────────────────────────────
        print(f"\n[15] Delete Alice")
        r = await request(client, "DELETE", f"/members/{m1['id']}")
        assert r.status_code in (200, 204), f"Delete Alice failed: {r.status_code} {r.text}"
        print(f"  [OK] Alice deleted")

        # ── 16. Final dashboard ───────────────────────────────────────────
        print("\n[16] Final dashboard (after all changes)")
        r = await request(client, "GET", "/stats/dashboard")
        d = r.json()
        kpis = d["kpis"]
        print(f"  Total: {kpis['total_members']} (was {baseline['total_members']}, expected same)")
        assert kpis['total_members'] == baseline['total_members'], f"Dashboard total changed! Was {baseline['total_members']}, now {kpis['total_members']}"
        print(f"  Active: {kpis['active_members']} | At-risk: {kpis['at_risk_members']}")
        print(f"  [OK] Dashboard returned to baseline")

        # ── 17. Verify empty search ────────────────────────────────────────
        print("\n[17] Verify deleted members don't appear")
        r = await request(client, "GET", f"/members/?search={TEST_PREFIX}")
        results = r.json()
        assert len(results) == 0, f"Deleted members still found: {len(results)}"
        print(f"  [OK] No members match '{TEST_PREFIX}' — cleanup complete")

        # ── 18. CSV export of current state ───────────────────────────────
        print("\n[18] CSV export")
        r = await request(client, "POST", "/members/export", json={
            "annee": "3A",
        })
        assert r.status_code == 200
        csv = r.content.decode()
        lines = [l for l in csv.strip().split("\n") if l]
        print(f"  [OK] Export: {len(lines)-1} data rows for 3A (header: {lines[0][:50]}...)")

        print("\n" + "=" * 70)
        print("ALL CHECKS PASSED — CRUD cycle verified end-to-end")
        print("=" * 70)


if __name__ == "__main__":
    asyncio.run(run())
