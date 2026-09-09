# ── Stage 1: Build the React frontend ────────────────────────────
FROM node:20-slim AS frontend_build

WORKDIR /build
COPY src/frontend/package.json src/frontend/vite.config.js ./
COPY src/frontend/postcss.config.js src/frontend/tailwind.config.js ./
COPY src/frontend/index.html ./
COPY src/frontend/src ./src
COPY src/frontend/public ./public
RUN npm install --no-audit --no-fund

# API base URL is a relative /api/v1 — the backend is the same origin.
RUN npm run build

# ── Stage 2: Python runtime ─────────────────────────────────────
FROM python:3.11-slim AS runtime

WORKDIR /app

# asyncpg needs libpq5 at runtime
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 curl \
    && rm -rf /var/lib/apt/lists/*

COPY src/api/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Application code + built frontend
COPY src/ ./src/
COPY --from=frontend_build /build/dist ./src/frontend/dist

# Non-root user for security
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000

# Render (and Docker) health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -fsS http://localhost:${PORT:-8000}/api/v1/health || exit 1

# Bootstrap schema + super admin, then serve API + SPA on $PORT
CMD ["sh", "-c", "python -m src.api.init_db && exec uvicorn src.api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
