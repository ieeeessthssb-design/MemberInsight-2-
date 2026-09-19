# MemberInsight

An analytics and member-knowledge platform for an IEEE-style student branch
(IEEE ESSTHS). It centralises everything a student club needs to *know* about
its own community — members, skills, certifications, events, attendances,
travel grants — and turns that raw activity into a single, comparable
**engagement score** enriched by data-science analysis (multi-vector
profiling, segmentation, attrition risk, per-member recommendations).

- **Backend** — FastAPI + async SQLAlchemy 2 + PostgreSQL
- **Frontend** — React 18 + Vite + Tailwind (single-page app, hash routing)
- **Data science** — pandas / NumPy / scikit-learn pipeline + Jupyter notebooks
- **Deployed** — Render (app) + Neon Postgres, free tier → https://memberinsight.onrender.com

---

## Table of contents

- [What the platform does](#what-the-platform-does)
- [The engagement score](#the-engagement-score)
- [Architecture](#architecture)
- [Repository layout](#repository-layout)
- [Quick start](#quick-start)
  - [Full stack with Docker](#full-stack-with-docker)
  - [Backend without Docker](#backend-without-docker)
  - [Frontend](#frontend)
- [Configuration](#configuration)
- [API overview](#api-overview)
- [Authentication & roles](#authentication--roles)
- [Testing](#testing)
- [Data science notebooks](#data-science-notebooks)
- [Deployment](#deployment)
- [Documentation](#documentation)

---

## What the platform does

| Area | Capabilities |
|---|---|
| **Members** | Full CRUD, per-member profile page (`#/members/{slug}`), skills, certifications, photo, semester, specialty, active flag. Slug-based non-guessable URLs. |
| **Events** | Full CRUD with description and banner image, participant management (add / remove / check-in as a board), reverse-chronological listing. |
| **Attendances** | Per-event participation with roles (`Attendee` / `Organizer` / `Committee`), which feed directly into the score. |
| **Engagement** | Automated 0-10 score with full history, one-click recalculation, dashboards and trends. |
| **Analytics** | Dashboard KPIs (total / active / at-risk / average score), member growth, monthly trend, score distribution, activity heatmap, top members, composition by year / specialty / skill. |
| **Search & export** | Combinable filters (year, specialty, status, skill, score band), text search, CSV export of the filtered set. |
| **Recommendations** | Rule-based suggestions per member (certification to pursue, reactivation, event to organise). |
| **Data science** | Five-vector profiling, k-means segmentation, logistic-regression attrition risk, correlation and distribution analysis. |
| **Super-admin** | Self-service officer registration with a review/approval workflow, filtered audit trail (logins, logouts, mutations), editable reference data (skills, specialties). |
| **Security** | JWT (PyJWT) + PBKDF2-HMAC-SHA256 password hashing, RBAC on every member-data route, request ID + response-time middleware, global exception handling. |
| **UX** | Responsive down to phone width with an off-canvas drawer, themed loading skeletons, custom confirm dialogs, optimistic feedback. |

---

## The engagement score

The official **barème** (0-10, `src/datascience_partie/scoring.py`, cahier des
charges §4):

```
score = clamp(  1.0 × events_participated
              + 2.0 × events_organized
              + 1.5 × validated_certifications
              + 1.0 × travel_grant_applications
              + 0.5 × semesters_of_seniority
              − 1.0 × inactivity_penalty      (no activity in the last 90 days),
              0, 10 )
```

Only activities dated on or before the reference date count. Scores are
computed **offline from raw data** and cached in `engagement_scores` (a row per
recalculation, so the full history is preserved); the API reads this cache and
never recomputes on the fly (ADR-0002).

On top of the displayed score, `scoring_v2.py` derives **five normalised
vectors** — *activity, contribution, learning, consistency, tenure* — from
which the pipeline assigns a **segment** (k-means) and an **attrition risk**
(logistic regression). See [`docs/scoring_analysis.md`](docs/scoring_analysis.md)
for the full methodology and validation report.

---

## Architecture

```
┌──────────────────────┐     HTTPS (same origin)     ┌────────────────────────┐
│  React SPA (Vite)    │ ──────────────────────────► │  FastAPI (Uvicorn)     │
│  hash routing        │   /api/v1/*  (Bearer JWT)   │  async SQLAlchemy 2    │
└──────────────────────┘                             └───────────┬────────────┘
                                                                 │ asyncpg
                                      ┌──────────────────────────▼───────────┐
                                      │  PostgreSQL  (Neon in production)    │
                                      └──────────────────────────────────────┘
                                                                 ▲
                    offline pipeline (pandas / sklearn) ─────────┘
                    scoring.py · scoring_v2.py · notebooks
```

In production a **single Docker container** serves both the API and the built
SPA (no CORS needed): the multi-stage `Dockerfile` builds the frontend with Node,
then copies `dist/` into a Python image running
`python -m src.api.init_db && uvicorn src.api.main:app`.

---

## Repository layout

```
src/
  api/                             FastAPI backend  (see src/api/README.md)
    models/                        SQLAlchemy ORM models
    schemas/                       Pydantic request/response schemas
    crud/                          data-access layer
    routes/                        routers (members, events, stats, admin, …)
    services/                      scoring, images, slugs, recommendations, audit, vector cache
    alembic/                       database migrations
    init_db.py                     idempotent schema + super-admin bootstrap (runs on deploy)
    seed.py                        CSV → PostgreSQL seeder
  frontend/                        React + Vite single-page app
    src/App.jsx                    shell, routing, dashboard, views
    src/Pages.jsx                  member / event detail pages & forms
    src/AdminPages.jsx             super-admin pages (registrations, audit, reference data)
    src/Loading.jsx                themed loading UI + skeletons
    src/test/                      Vitest + React Testing Library suites
  datascience_partie/
    fake_data/                     data generator + canonical CSV datasets
    scoring.py                     0-10 barème engine
    scoring_v2.py                  five-vector profiling, segmentation, attrition
notebooks/                         4 deliverable notebooks (loading, scoring, EDA, engagement)
tests/                             pytest suite (unit + API + data QA + whitebox)
docs/                              charter, ADRs, glossary, deployment, scoring report, LaTeX rapport
scripts/                           notebook runners and metrics dumps
```

The canonical CSV dataset lives in `src/datascience_partie/fake_data/`;
`src/api/seed.py`, the data-QA tests and the Docker setup all read from there.
Regenerate it with `python src/datascience_partie/fake_data/generation.py`.

---

## Quick start

### Full stack with Docker

```bash
docker compose up --build
```

Starts PostgreSQL, the API on http://localhost:8000/docs, the SPA, and runs the
seeder once.

### Backend without Docker

```bash
pip install -r requirements.txt
cp .env.example .env                     # then set DATABASE_URL
python -m src.api.seed                   # schema + super-admin + fake data
python -m src.api.init_db                # (re)apply schema/sub-admin idempotently
uvicorn src.api.main:app --reload --port 8000
```

### Frontend

```bash
cd src/frontend
npm install
npm run dev
```

The Vite dev server proxies `/api/*` to `http://localhost:8000`
(see `src/frontend/vite.config.js`), so the UI talks to the backend with no
extra CORS setup. Production build: `npm run build` (output in
`src/frontend/dist/`, served by the API when present).

Default dev credentials after seeding: `OFFICER_EMAIL` / `OFFICER_PASSWORD`
(defaults `admin` / `admin` — override them in `.env` for anything real).

---

## Configuration

All settings are read from the environment (Pydantic `BaseSettings`, see
`.env.example`):

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `postgresql+asyncpg://postgres:postgres@localhost:5432/memberinsight` | Async PostgreSQL DSN (keep the `+asyncpg` prefix) |
| `DATABASE_ECHO` | `false` | Log all SQL statements |
| `APP_NAME` / `APP_VERSION` | `MemberInsight API` / `0.1.0` | Metadata |
| `DEBUG` | `false` | Verbose logging |
| `CORS_ORIGINS` | `["*"]` | Allowed origins (JSON array) |
| `SECRET_KEY` | dev value | JWT signing key — **change in production** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | Token lifetime |
| `OFFICER_EMAIL` / `OFFICER_PASSWORD` | `admin@memberinsight.local` / `admin1234` | Bootstrap super-admin |

---

## API overview

Base path `/api/v1`. Interactive docs at `/docs`.

| Router | Highlights |
|---|---|
| `/health` | Liveness probe (used by the Render health check) |
| `/auth` | `register` (public application), `register/status`, `login`, `me` |
| `/members` | CRUD + `/profile` aggregate + `/recommendations` |
| `/skills`, `/certifications` | Reference data CRUD |
| `/events` | CRUD + `/participants` |
| `/participations` | Attendance CRUD (roles feed the score) |
| `/travel-grants` | Applications + status updates |
| `/engagement-scores` | Read + `recalculate[/{id}]` |
| `/stats/dashboard` | All dashboard aggregates in one payload |
| `/vectors` | Five-vector profiles + `recompute` cache trigger |
| `/exports` | CSV export of a filtered member set |
| `/admin` | Registrations review, audit trail, specialties management (super-admin only) |

Member-data routes require `Authorization: Bearer <token>`; `/health` and
`/auth/*` are public. Full endpoint reference: [`src/api/README.md`](src/api/README.md).

Every response carries `X-Request-ID` and `X-Response-Time` headers.

---

## Authentication & roles

- Passwords are hashed with **PBKDF2-HMAC-SHA256**; tokens are **JWT** (PyJWT).
- **Super-admin** — the bootstrap account. Can review officer applications,
  accept/reject them, consult the filtered audit trail, and edit reference data.
- **Officer / Admin** — full access to member-data routes.
- **Public** — the registration form. A new officer submits their details, waits
  on a pending page, and is told the decision once the super-admin reviews it.

All logins, failed logins, logouts and privileged mutations are written to an
audit trail.

---

## Testing

```bash
# Backend — 521 tests
pip install -r requirements-test.txt
pytest                                   # add --cov for coverage
pytest --cov=src/api --cov-config=.coveragerc --cov-report=term-missing

# Frontend — 69 tests
cd src/frontend && npm test
```

The suite covers CRUD, error/validation paths, JWT RBAC, the scoring barème,
search & export, image shrinking, the super-admin workflow, the vector-cache
pipeline, and whitebox tests of schemas/models. Frontend tests use
Vitest + React Testing Library.

> Tip: if test workers ever crash with `Worker exited unexpectedly`, run
> `npx vitest run --no-file-parallelism`.

---

## Data science notebooks

Four runnable deliverables in `notebooks/` (validated headlessly by the scripts
in `scripts/`):

1. `01_chargement_et_nettoyage.ipynb` — loading & cleaning
2. `02_scoring.ipynb` — implementation of the 0-10 barème
3. `03_analyse_exploratoire.ipynb` — exploratory analysis
4. `04_engagement_analysis.ipynb` — deepened multi-vector engagement analysis

Results and methodology: [`docs/scoring_analysis.md`](docs/scoring_analysis.md).

---

## Deployment

Free-tier setup: **Render** (Docker web service) + **Neon** (PostgreSQL), with
`render.yaml` as the blueprint. `src/api/init_db.py` creates the schema and the
super-admin on every boot, idempotently.

Step-by-step guide, caveats (cold starts, connection limits) and a
troubleshooting table: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).
Performance methodology: [`docs/PERFORMANCE_TESTING.md`](docs/PERFORMANCE_TESTING.md).

---

## Documentation

- [`src/api/README.md`](src/api/README.md) — API reference, endpoints, migrations, testing
- [`BACKEND_PLAN.md`](BACKEND_PLAN.md) — backend design and roadmap
- [`docs/cahier_de_charge.md`](docs/cahier_de_charge.md) — full project requirements
- [`docs/scoring_analysis.md`](docs/scoring_analysis.md) — engagement-score analysis & validation
- [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) / [`docs/PERFORMANCE_TESTING.md`](docs/PERFORMANCE_TESTING.md) — operations
- [`docs/adr/`](docs/adr) — architecture decision records
- [`docs/glossary.md`](docs/glossary.md) — domain glossary
- [`docs/rapport/`](docs/rapport) — LaTeX PFE report (source + compiled PDF)
