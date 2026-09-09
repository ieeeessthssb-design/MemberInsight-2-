# MemberInsight

Community management platform for an IEEE-style student tech club. The project tracks members, skills, certifications, events, travel grants, and engagement scores through a FastAPI backend with a React (Vite) frontend, backed by PostgreSQL.

## Repository layout

```
src/
  api/                             FastAPI backend (see src/api/README.md)
  frontend/                        React + Vite frontend
    models/  schemas/  crud/  routes/
    alembic/                       database migrations
    seed.py                        CSV → PostgreSQL seeder
  datascience_partie/
    fake_data/                     data generation scripts + CSV datasets
      generation.py                generates the fake-data CSVs
      generate_report.py           data-quality report generator
tests/                             pytest suite (unit + API + data QA)
docs/                              project documentation (charter, gantt, reports)
```

The canonical CSV dataset lives in `src/datascience_partie/fake_data/`; `src/api/seed.py`, the data-QA tests, and the Docker setup all read from there. Run `python src/datascience_partie/fake_data/generation.py` to regenerate the CSVs.

## Quick start

### Full stack with Docker

```bash
docker compose up --build
```

This starts PostgreSQL, the API (http://localhost:8000/docs), and runs the seeder once.

### Backend (without Docker)

```bash
pip install -r src/api/requirements.txt
cp .env.example .env        # then set DATABASE_URL
python -m src.api.seed      # load fake data into the database
uvicorn src.api.main:app --reload --port 8000
```

### Frontend

```bash
cd src/frontend
npm install
npm run dev
```

The Vite dev server proxies `/api/*` requests to `http://localhost:8000` (see `src/frontend/vite.config.js`), so the UI talks to the backend without extra CORS setup. The Members view loads live data from the API and falls back to mock data when the backend is unreachable.

### Tests

```bash
pip install -r requirements-test.txt
pytest
```

## Documentation

- `src/api/README.md` — API reference, endpoints, migrations, testing guide
- `BACKEND_PLAN.md` — backend design and roadmap
- `docs/` — project charter and planning documents
