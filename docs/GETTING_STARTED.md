# Getting Started - Autonomous Material Discovery

## Quick Start (5 minutes)

### 1. Install Prerequisites

```bash
# Python 3.11+ and uv (package manager)
curl -LsSf https://astral.sh/uv/install.sh | sh

# PostgreSQL 16+ with pgvector (via Docker — easiest)
# Redis 7+
make docker-up

# Or install natively:
# brew install postgresql@16 redis  (macOS)
# sudo apt install postgresql-16 redis-server  (Ubuntu)
```

### 2. Setup Project

```bash
# One command does everything:
make setup

# This runs:
#   uv sync           → install all Python dependencies
#   cp .env.example .env  → create config file
#   createdb + pgvector   → create database with vector extension
#   alembic upgrade head  → run all migrations
```

### 3. Edit Configuration

```bash
# Edit .env with your actual values:
vi .env

# Required: DATABASE_URL (set automatically if using Docker)
# Optional: ECHA_API_KEY, EPA_API_KEY (toxicity screening)
```

### 4. Start Everything

```bash
# Start all services (API + physics worker + cache scheduler):
make run-all

# Or individually:
make run-api        # FastAPI on http://localhost:8000
make run-worker     # Physics simulation background worker
make run-scheduler  # Cache refresh scheduler
```

### 5. Verify

```bash
# Health check
make health

# Or manually:
curl http://localhost:8000/api/v1/health

# Open interactive API docs
make docs
# → http://localhost:8000/docs
```

## First Steps

### Ingest Formulation Data

```bash
# Seed the ingredient catalog
make seed

# Upload a CSV file
curl -X POST http://localhost:8000/api/v1/formulations/ingest \
  -H "Content-Type: application/json" \
  -d '{"source_type": "csv", "file_path": "/path/to/formulations.csv"}'
```

### Run an Optimization Session

```bash
# Optimize a formulation for tensile strength
curl -X POST http://localhost:8000/api/v1/sessions/optimize \
  -H "Content-Type: application/json" \
  -d '{
    "formulation_id": "<formulation-uuid>",
    "targets": [{
      "property_type": "tensile_strength_mpa",
      "direction": "maximize",
      "target_value": 60,
      "tolerance_low": 50,
      "priority_weight": 1.0
    }],
    "constraints": {"max_candidates": 5}
  }'

# Check results
curl http://localhost:8000/api/v1/sessions/<session-uuid>
```

### Find Ingredient Substitutions

```bash
curl -X POST http://localhost:8000/api/v1/sessions/substitute \
  -H "Content-Type: application/json" \
  -d '{
    "ingredient_id": "<ingredient-uuid>",
    "reason": "regulatory_compliance",
    "jurisdictions": ["EU", "US"],
    "max_candidates": 10
  }'
```

### Discover Novel Materials

```bash
curl -X POST http://localhost:8000/api/v1/sessions/discover \
  -H "Content-Type: application/json" \
  -d '{
    "targets": [{
      "property_type": "thermal_stability_c",
      "direction": "maximize",
      "target_value": 300,
      "priority_weight": 1.0
    }],
    "constraints": {"max_candidates": 10}
  }'
```

### Handle Customer Request

```bash
curl -X POST http://localhost:8000/api/v1/sessions/respond \
  -H "Content-Type: application/json" \
  -d '{
    "customer_request": "We need a material with tensile strength above 50 MPa and thermal stability above 200°C for automotive applications",
    "customer_id": "ACME-Corp"
  }'
```

## Make Targets Reference

```
make help             Show all available commands
make setup            Full project setup (install + env + db)
make install          Install Python dependencies
make run-all          Start all services
make run-api          Start API server only
make run-worker       Start physics worker only
make run-scheduler    Start cache scheduler only
make test             Run all tests
make lint             Run linter
make check            Run lint + tests
make db-migrate       Run database migrations
make db-revision MSG="..." Create new migration
make seed             Seed ingredient catalog
make index            Build literature search index
make train-models     Train ML prediction models
make health           Check API health
make docs             Open API docs in browser
make clean            Remove caches and logs
make docker-up        Start PostgreSQL + Redis (Docker)
make docker-down      Stop Docker services
```

## Autonomous Operation

Once set up, the system operates autonomously:

1. **Cache Scheduler** refreshes external data (ECHA, EPA, literature) every 24 hours
2. **Physics Worker** processes simulation jobs asynchronously
3. **API Server** handles all requests with graceful degradation
4. **ML Models** provide predictions even when external services are unavailable

All external service failures are handled gracefully — the system serves cached/stale data with appropriate warnings rather than failing.

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `createdb: could not connect` | Start PostgreSQL: `make docker-up` or `brew services start postgresql@16` |
| `redis.ConnectionError` | Start Redis: `make docker-up` or `brew services start redis` |
| `ModuleNotFoundError` | Run `make install` |
| `alembic: Target database is not up to date` | Run `make db-migrate` |
| API returns 500 | Check `.env` configuration, ensure DB is running |
| Toxicity data missing | Set `ECHA_API_KEY` and `EPA_API_KEY` in `.env` (optional — system degrades gracefully) |
