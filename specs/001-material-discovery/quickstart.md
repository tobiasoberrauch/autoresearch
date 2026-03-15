# Quickstart: Autonomous Material Discovery

**Branch**: `001-material-discovery` | **Date**: 2026-03-14

## Prerequisites

- Python 3.11+
- PostgreSQL 16+ with pgvector extension
- Redis 7+
- Tesseract OCR (for PDF/lab notebook extraction)
- GPU with CUDA support (for ML model training; inference works on CPU)

## Setup

```bash
# Clone and enter project
git checkout 001-material-discovery
cd autoresearch

# Install dependencies
uv sync

# Set up environment
cp .env.example .env
# Edit .env: DATABASE_URL, REDIS_URL, ECHA_API_KEY, EPA_API_KEY

# Initialize database
uv run alembic upgrade head

# Seed ingredient catalog (optional, loads common chemicals)
uv run python -m src.ingestion.seed

# Build literature index (takes ~30 min on first run)
uv run python -m src.literature.index --source arxiv,pubmed

# Train initial ML models (requires formulation data in DB)
uv run python -m src.ml.training --initial
```

## Run

```bash
# Start API server
uv run uvicorn src.api.main:app --host 0.0.0.0 --port 8000

# Start physics simulation worker (separate terminal)
uv run python -m src.physics.worker

# Start background jobs (cache refresh, index updates)
uv run python -m src.cache.scheduler
```

## Verify

```bash
# Health check
curl http://localhost:8000/api/v1/health

# List ingredients
curl http://localhost:8000/api/v1/ingredients?page_size=5

# Start a test optimization session
curl -X POST http://localhost:8000/api/v1/sessions/optimize \
  -H "Content-Type: application/json" \
  -d '{
    "formulation_id": "<existing-formulation-uuid>",
    "targets": [{
      "property_type": "tensile_strength_mpa",
      "direction": "maximize",
      "target_value": 60,
      "tolerance_low": 50,
      "tolerance_high": null,
      "priority_weight": 1.0
    }],
    "constraints": {"max_candidates": 5}
  }'

# Check session results
curl http://localhost:8000/api/v1/sessions/<session-uuid>
```

## Test

```bash
# Run all tests
uv run pytest

# Run specific test suites
uv run pytest tests/unit/
uv run pytest tests/integration/
uv run pytest tests/contract/
```

## Key Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| DATABASE_URL | PostgreSQL connection string | required |
| REDIS_URL | Redis connection string | redis://localhost:6379 |
| ECHA_API_KEY | ECHA toxicity database API key | optional (degrades gracefully) |
| EPA_API_KEY | EPA ToxCast API key | optional (degrades gracefully) |
| CACHE_TTL_HOURS | External service cache TTL | 24 |
| CACHE_STALE_HOURS | Mark cache stale after | 48 |
| ML_MODEL_DIR | Directory for trained ML models | ./models/ |
| PHYSICS_WORKER_TIMEOUT | Simulation timeout (seconds) | 1800 |
