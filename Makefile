# =============================================================================
# Autonomous Material Discovery - Makefile
# =============================================================================
# Usage: make <target>
#
# Prerequisites: Python 3.11+, uv, PostgreSQL 16+, Redis 7+
# Optional: Tesseract OCR (for PDF extraction)
# =============================================================================

.DEFAULT_GOAL := help
.PHONY: help setup install env db-create db-migrate db-reset seed index \
        run run-api run-worker run-scheduler run-all \
        test test-unit test-integration lint check \
        clean docs docker-up docker-down

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
PYTHON      := uv run python
UVICORN     := uv run uvicorn
PYTEST      := uv run pytest
API_HOST    := 0.0.0.0
API_PORT    := 8000
DB_NAME     := material_discovery
REDIS_URL   := redis://localhost:6379

# ---------------------------------------------------------------------------
# Help
# ---------------------------------------------------------------------------
help: ## Show this help
	@echo ""
	@echo "  Autonomous Material Discovery"
	@echo "  =============================="
	@echo ""
	@echo "  Setup:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; /Setup|Install/ {printf "    \033[36m%-20s\033[0m %s\n", $$1, $$2}'
	@echo ""
	@echo "  Database:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; /db-|seed|index/ {printf "    \033[36m%-20s\033[0m %s\n", $$1, $$2}'
	@echo ""
	@echo "  Run:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; /^run/ {printf "    \033[36m%-20s\033[0m %s\n", $$1, $$2}'
	@echo ""
	@echo "  Test & Quality:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; /test|lint|check/ {printf "    \033[36m%-20s\033[0m %s\n", $$1, $$2}'
	@echo ""
	@echo "  Other:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; !/Setup|Install|db-|seed|index|^run|test|lint|check/ {printf "    \033[36m%-20s\033[0m %s\n", $$1, $$2}'
	@echo ""

# ---------------------------------------------------------------------------
# Setup & Install
# ---------------------------------------------------------------------------
setup: install env db-create db-migrate ## Setup: full project setup (install + env + db)
	@echo "Setup complete. Edit .env, then run: make run-all"

install: ## Setup: install all Python dependencies via uv
	uv sync

env: ## Setup: create .env from template (if missing)
	@test -f .env || (cp .env.example .env && echo "Created .env — edit it with your credentials")
	@test -f .env && echo ".env already exists"

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
db-create: ## db: create PostgreSQL database + pgvector extension
	@echo "Creating database $(DB_NAME)..."
	-PGPASSWORD=postgres createdb -U postgres -h localhost $(DB_NAME) 2>/dev/null || echo "Database already exists"
	PGPASSWORD=postgres psql -U postgres -h localhost -d $(DB_NAME) -c "CREATE EXTENSION IF NOT EXISTS vector;" 2>/dev/null || true
	@echo "Database ready."

db-migrate: ## db: run all pending Alembic migrations
	uv run alembic upgrade head

db-revision: ## db: create a new migration (usage: make db-revision MSG="add users table")
	uv run alembic revision --autogenerate -m "$(MSG)"

db-downgrade: ## db: rollback last migration
	uv run alembic downgrade -1

db-reset: ## db: drop and recreate database (DESTRUCTIVE)
	PGPASSWORD=postgres dropdb -U postgres -h localhost --if-exists $(DB_NAME)
	$(MAKE) db-create db-migrate

seed: ## db: seed ingredient catalog with common chemicals
	$(PYTHON) -m src.ingestion.seed

index: ## db: build literature search index (arxiv + pubmed)
	$(PYTHON) -m src.literature.index --source arxiv,pubmed

# ---------------------------------------------------------------------------
# Run Services
# ---------------------------------------------------------------------------
run: run-api ## run: start API server (alias)

run-api: ## run: start FastAPI server on port $(API_PORT)
	$(UVICORN) src.api.main:app --host $(API_HOST) --port $(API_PORT) --reload

run-worker: ## run: start physics simulation worker
	$(PYTHON) -m src.physics.worker

run-scheduler: ## run: start background cache refresh scheduler
	$(PYTHON) -m src.cache.scheduler

run-all: ## run: start all services (API + worker + scheduler)
	@echo "Starting all services..."
	@echo "  API:       http://localhost:$(API_PORT)"
	@echo "  Docs:      http://localhost:$(API_PORT)/docs"
	@echo "  Worker:    physics simulation"
	@echo "  Scheduler: cache refresh"
	@echo ""
	@trap 'kill 0' EXIT; \
		$(UVICORN) src.api.main:app --host $(API_HOST) --port $(API_PORT) --reload & \
		$(PYTHON) -m src.physics.worker & \
		$(PYTHON) -m src.cache.scheduler & \
		wait

# ---------------------------------------------------------------------------
# Test & Quality
# ---------------------------------------------------------------------------
test: ## test: run all tests
	$(PYTEST) -v

test-unit: ## test: run unit tests only
	$(PYTEST) tests/unit/ -v

test-integration: ## test: run integration tests only
	$(PYTEST) tests/integration/ -v

test-contract: ## test: run contract tests only
	$(PYTEST) tests/contract/ -v

lint: ## check: run ruff linter
	uv run ruff check src/ tests/

check: lint test ## check: run linter + all tests

# ---------------------------------------------------------------------------
# ML Training
# ---------------------------------------------------------------------------
train-models: ## train ML models from database data
	$(PYTHON) -m src.ml --initial

train-demo: ## train ML models with synthetic demo data (no DB needed)
	$(PYTHON) -m src.ml --demo

train-autoresearch: ## run autoresearch training experiment (5 min)
	uv run train.py > run.log 2>&1
	@grep "^val_bpb:\|^peak_vram_mb:" run.log || true

# ---------------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------------
docs: ## open API docs in browser
	@echo "Opening http://localhost:$(API_PORT)/docs"
	@open "http://localhost:$(API_PORT)/docs" 2>/dev/null || \
		xdg-open "http://localhost:$(API_PORT)/docs" 2>/dev/null || \
		echo "Visit: http://localhost:$(API_PORT)/docs"

health: ## check API health
	@curl -s http://localhost:$(API_PORT)/api/v1/health | python3 -m json.tool 2>/dev/null || \
		echo "API is not running. Start with: make run-api"

clean: ## remove caches, compiled files, logs
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	rm -rf .pytest_cache .ruff_cache htmlcov .coverage
	rm -f run.log run_mps.log run_mps_b64.log run_mps_fast.log

# ---------------------------------------------------------------------------
# Docker (optional)
# ---------------------------------------------------------------------------
docker-up: ## start PostgreSQL + Redis via docker-compose
	docker compose up -d postgres redis

docker-down: ## stop docker services
	docker compose down
