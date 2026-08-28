# MemberInsight — Backend Implementation Plan

## Project Overview

**MemberInsight** is a community management platform for an IEEE-style student tech club.
It tracks members, skills, certifications, event participation, travel grants, and engagement scores.

## Domain Model (8 entities)

| Entity | Key Fields | Relationships |
|---|---|---|
| **Member** | UUID, nom, prenom, email, annee, specialite, date_adhesion, is_active | Has many: skills, certs, participations, grants, scores |
| **Skill** | id, nom | Many-to-many with Member |
| **MemberSkill** | member_id, skill_id | Junction table |
| **Certification** | id, member_id, nom, date_obtention, validee | Belongs to Member |
| **Event** | id, titre, date, type | Has many participations |
| **EventParticipation** | member_id, event_id, role, date | Junction: Member ↔ Event |
| **TravelGrantApplication** | id, member_id, date_soumission, statut | Belongs to Member |
| **EngagementScore** | member_id, score, date_calcul, details (JSON) | Belongs to Member |

## Tech Stack

| Layer | Choice | Rationale |
|---|---|---|
| Framework | **FastAPI** | Async, auto-docs (Swagger), type-safe, modern Python |
| ORM | **SQLAlchemy 2.0** (async) | Industry standard, works great with FastAPI |
| DB | **PostgreSQL** | Relational model fits perfectly, UUID support |
| Migrations | **Alembic** | Standard companion to SQLAlchemy |
| Validation | **Pydantic v2** | Already required by FastAPI |
| Testing | **pytest + httpx** | Already in requirements.txt |

## Implementation Phases

### Phase 1 — Project Scaffolding
1. `src/api/` package structure
2. `src/api/main.py` — FastAPI app factory
3. `src/api/config.py` — Settings via Pydantic BaseSettings (DB URL, env)
4. `src/api/database.py` — Async SQLAlchemy engine + session factory
5. `src/api/dependencies.py` — `get_db` dependency
6. `.env.example` — template for DB credentials

### Phase 2 — SQLAlchemy Models
7. `src/api/models/__init__.py`
8. `src/api/models/member.py`
9. `src/api/models/skill.py`
10. `src/api/models/certification.py`
11. `src/api/models/event.py`
12. `src/api/models/participation.py`
13. `src/api/models/travel_grant.py`
14. `src/api/models/engagement.py`

### Phase 3 — Pydantic Schemas
15. `src/api/schemas/__init__.py`
16. `src/api/schemas/member.py`
17. `src/api/schemas/skill.py`
18. `src/api/schemas/certification.py`
19. `src/api/schemas/event.py`
20. `src/api/schemas/participation.py`
21. `src/api/schemas/travel_grant.py`
22. `src/api/schemas/engagement.py`

### Phase 4 — CRUD Layer
23. `src/api/crud/base.py`
24. `src/api/crud/member.py`
25. `src/api/crud/skill.py`
26. `src/api/crud/certification.py`
27. `src/api/crud/event.py`
28. `src/api/crud/participation.py`
29. `src/api/crud/travel_grant.py`
30. `src/api/crud/engagement.py`

### Phase 5 — API Routes
31. `src/api/routes/__init__.py`
32. `src/api/routes/members.py`
33. `src/api/routes/skills.py`
34. `src/api/routes/certifications.py`
35. `src/api/routes/events.py`
36. `src/api/routes/participations.py`
37. `src/api/routes/travel_grants.py`
38. `src/api/routes/engagement.py`

### Phase 6 — Alembic Migrations
39. Initialize Alembic
40. Generate initial migration
41. Test migration up/down

### Phase 7 — Testing
42. `tests/conftest.py` — Test DB fixture
43-49. Endpoint tests for each entity

### Phase 8 — Integration & Polish
50. Register all routers in main.py
51. CORS middleware
52. Health check endpoint
53. Update requirements.txt
54. Update CI pipeline
55. Update README

## API Endpoints

```
GET/POST        /api/v1/members
GET/PUT/DELETE   /api/v1/members/{id}
GET              /api/v1/members/{id}/skills
GET              /api/v1/members/{id}/certifications
GET              /api/v1/members/{id}/scores

GET/POST        /api/v1/skills
GET/PUT/DELETE   /api/v1/skills/{id}

GET/POST        /api/v1/events
GET/PUT/DELETE   /api/v1/events/{id}
GET              /api/v1/events/{id}/participants

GET/POST        /api/v1/certifications
GET/PUT/DELETE   /api/v1/certifications/{id}

GET/POST        /api/v1/participations
DELETE           /api/v1/participations/{id}

GET/POST        /api/v1/travel-grants
PUT              /api/v1/travel-grants/{id}/status

GET/POST        /api/v1/engagement-scores
POST             /api/v1/engagement-scores/recalculate/{member_id}

GET              /api/v1/health
```
