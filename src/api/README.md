# MemberInsight API

REST API for the MemberInsight community management platform. Tracks members, skills, certifications, events, travel grants, and engagement scores for an IEEE-style student tech club.

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 14+ (via pgAdmin4 or Docker)
- `.env` file (see `.env.example`)

### Setup

```bash
# Install dependencies
pip install -r src/api/requirements.txt

# Create database (if not exists)
python -c "import asyncio; from src.api.database import engine; asyncio.run(engine.execute('SELECT 1'))"

# Create all tables
python -c "
import asyncio
from src.api.database import Base, engine
asyncio.run(Base.metadata.create_all(engine))
"

# Seed with fake data
python -m src.api.seed

# Start the server
uvicorn src.api.main:app --reload --port 8000
```

Open **http://localhost:8000/docs** for interactive Swagger UI.

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `postgresql+asyncpg://postgres:postgres@localhost:5432/memberinsight` | PostgreSQL connection string |
| `DATABASE_ECHO` | `false` | Log all SQL statements |
| `DEBUG` | `false` | Enable debug logging |
| `CORS_ORIGINS` | `["*"]` | Allowed CORS origins |

## API Endpoints

### Health

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/health` | Health check |

### Members

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/members/` | List all members (supports `?skip=0&limit=100&active_only=false`) |
| `POST` | `/api/v1/members/` | Create a new member |
| `GET` | `/api/v1/members/{id}` | Get member by ID |
| `PUT` | `/api/v1/members/{id}` | Update a member |
| `DELETE` | `/api/v1/members/{id}` | Delete a member |
| `GET` | `/api/v1/members/{id}/skills` | Get member's skills |
| `GET` | `/api/v1/members/{id}/certifications` | Get member's certifications |
| `GET` | `/api/v1/members/{id}/scores` | Get member's engagement scores |

### Skills

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/skills/` | List all skills |
| `POST` | `/api/v1/skills/` | Create a new skill |
| `GET` | `/api/v1/skills/{id}` | Get skill by ID |
| `PUT` | `/api/v1/skills/{id}` | Update a skill |
| `DELETE` | `/api/v1/skills/{id}` | Delete a skill |

### Certifications

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/certifications/` | List all certifications |
| `POST` | `/api/v1/certifications/` | Create a certification |
| `GET` | `/api/v1/certifications/{id}` | Get certification by ID |
| `PUT` | `/api/v1/certifications/{id}` | Update a certification |
| `DELETE` | `/api/v1/certifications/{id}` | Delete a certification |

### Events

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/events/` | List events (supports `?event_type=Workshop`) |
| `POST` | `/api/v1/events/` | Create an event |
| `GET` | `/api/v1/events/{id}` | Get event by ID |
| `PUT` | `/api/v1/events/{id}` | Update an event |
| `DELETE` | `/api/v1/events/{id}` | Delete an event |
| `GET` | `/api/v1/events/{id}/participants` | Get event participants |

### Participations

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/participations/` | List all participations |
| `POST` | `/api/v1/participations/members/{id}` | Create participation for a member |
| `GET` | `/api/v1/participations/members/{id}` | Get member's participations |
| `DELETE` | `/api/v1/participations/members/{m_id}/events/{e_id}` | Remove participation |

### Travel Grants

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/travel-grants/` | List grants (supports `?status=Pending`) |
| `POST` | `/api/v1/travel-grants/members/{id}` | Apply for travel grant |
| `GET` | `/api/v1/travel-grants/members/{id}` | Get member's grants |
| `PUT` | `/api/v1/travel-grants/{id}` | Update grant status |

### Engagement Scores

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/engagement-scores/` | List all scores |
| `POST` | `/api/v1/engagement-scores/members/{id}` | Create engagement score |
| `GET` | `/api/v1/engagement-scores/members/{id}` | Get member's latest score |
| `PUT` | `/api/v1/engagement-scores/members/{id}` | Update member's score |

### Dashboard / Stats

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/stats/dashboard` | Aggregated data for the dashboard: KPIs (totals, active/inactive, average engagement, at-risk count), member growth over 14 months, monthly activity trend over 12 months, score distribution in 5 bands (0-20 … 80-100), 12-week participation heatmap, and top-10 members by engagement score |

Note: `engagement_scores` keeps one row per member (member_id is the PK), so score-based metrics use each member's current score. Scores are on a 0-100 scale. Monthly activity and the heatmap come from participation dates. "At risk" = current score < 40.

## Response Headers

Every response includes:

| Header | Description |
|---|---|
| `X-Request-ID` | Unique UUID for request tracing (pass your own via `X-Request-ID` header) |
| `X-Response-Time` | Server-side response time in milliseconds |

## Error Responses

| Status | Meaning | Format |
|---|---|---|
| `404` | Resource not found | `{"detail": "Resource not found"}` |
| `409` | Conflict (duplicate email/skill) | `{"detail": "Email already registered"}` |
| `422` | Validation error | `{"detail": [{...}]}` |
| `500` | Server error | `{"error": "Internal Server Error", "detail": "..."}` |

## Testing

```bash
# Run all tests (240 tests, 97.6% coverage)
pytest --ignore=tests/test_data_generation.py

# Run with coverage
pytest --cov=src/api --cov-config=.coveragerc --cov-report=term-missing

# Run specific test file
pytest tests/test_api.py -v
```

## Database Migrations (Alembic)

```bash
# Generate a migration after model changes
alembic -c src/api/alembic.ini revision --autogenerate -m "description"

# Apply migrations
alembic -c src/api/alembic.ini upgrade head

# Rollback one step
alembic -c src/api/alembic.ini downgrade -1

# Check current state
alembic -c src/api/alembic.ini history
```

## Project Structure

```
src/api/
  main.py              # FastAPI app factory
  config.py            # Settings (Pydantic BaseSettings)
  database.py          # Async SQLAlchemy engine + session
  dependencies.py      # Dependency injection (get_db)
  middleware.py         # Request ID + timing middleware
  exceptions.py        # Global error handlers
  logging_config.py    # Structured logging setup
  seed.py              # CSV → PostgreSQL data seeder
  alembic.ini          # Alembic configuration
  alembic/             # Migration scripts
  models/              # SQLAlchemy ORM models (8)
  schemas/             # Pydantic request/response schemas (21)
  crud/                # Data access layer (8)
  routes/              # API route handlers (7 routers, 36 endpoints)
```
