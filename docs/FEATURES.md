# Autonomous Material Discovery - Feature Documentation

## Overview

Autonomous Material Discovery is an agentic AI platform that accelerates materials R&D by autonomously discovering, screening, and optimizing material candidates. It integrates ML prediction, physics simulation, toxicity screening, and literature analysis into a single API-driven system.

## Architecture

```
src/
├── api/                    # FastAPI REST API
│   ├── main.py             # Application entry point
│   ├── routes/             # Endpoint definitions
│   │   ├── health.py       # GET  /api/v1/health
│   │   ├── formulations.py # GET  /api/v1/formulations
│   │   ├── ingredients.py  # GET  /api/v1/ingredients
│   │   ├── sessions.py     # POST /api/v1/sessions/*
│   │   └── ingestion.py    # POST /api/v1/formulations/ingest
│   ├── schemas/            # Pydantic request/response models
│   └── middleware/         # RBAC + audit logging
├── agents/                 # Agentic pipelines (LangChain-based)
│   ├── optimizer.py        # Formulation optimization agent
│   ├── substitutor.py      # Ingredient substitution agent
│   ├── discoverer.py       # Novel material discovery agent
│   ├── responder.py        # Customer response agent
│   └── tools/              # Agent tool registry (8 tools)
├── models/                 # SQLAlchemy ORM models (12 entities)
├── services/               # Business logic
│   ├── search.py           # pgvector hybrid search
│   ├── pareto.py           # NSGA-II multi-objective optimization
│   ├── ranking.py          # Weighted candidate scoring
│   ├── design_space.py     # Composition space exploration
│   ├── validation_plan.py  # Test method planning (ISO/ASTM)
│   └── ...                 # 11 services total
├── ml/                     # Machine learning
│   ├── embeddings.py       # 512-dim composition embeddings
│   ├── prediction.py       # XGBoost ensemble prediction
│   └── training.py         # Bootstrap model training
├── physics/                # Physics simulation worker
├── screening/              # Toxicity & regulatory checks
│   ├── toxicity.py         # ECHA/EPA integration
│   └── regulatory.py       # Per-jurisdiction status
├── literature/             # Literature search & extraction
├── ingestion/              # Data import (LIMS, CSV, PDF, OCR)
├── cache/                  # Redis caching with graceful degradation
└── lib/                    # Configuration (Pydantic Settings)
```

## Features

### 1. Formulation Optimization (US1)

**Endpoint**: `POST /api/v1/sessions/optimize`

Autonomously optimize existing formulations for target material properties using multi-objective Pareto optimization.

**How it works**:
1. Searches similar formulations via pgvector hybrid search (vector + keyword)
2. Predicts properties using XGBoost ensemble with uncertainty quantification
3. Optionally runs physics simulations for validation
4. Screens candidates for toxicity (ECHA/EPA) and regulatory compliance
5. Enriches with literature references
6. Applies NSGA-II Pareto optimization across all objectives
7. Returns ranked candidates with confidence intervals

**Key capabilities**:
- Multi-property optimization (tensile strength, viscosity, thermal stability, etc.)
- Directional targets: minimize, maximize, or range
- Priority weighting across objectives
- Confidence intervals on all predictions
- Pareto-optimal candidate set

### 2. Ingredient Substitution (US2)

**Endpoint**: `POST /api/v1/sessions/substitute`

Find safe, compliant replacements for specific ingredients across all formulations.

**How it works**:
1. Identifies formulations containing the target ingredient
2. Generates candidate replacement combinations (single + multi-ingredient blends)
3. Screens all candidates for toxicity and regulatory status
4. Predicts property preservation with the new ingredients
5. Returns ranked substitution options

**Key capabilities**:
- Category-based ingredient similarity matching
- Multi-ingredient blend generation (2-3 component replacements)
- SVHC (Substance of Very High Concern) flagging
- Jurisdiction-specific regulatory checks (EU REACH, US EPA, etc.)
- Property impact prediction

### 3. Novel Material Discovery (US3)

**Endpoint**: `POST /api/v1/sessions/discover`

Explore uncharted material compositions to discover novel candidates with specific target properties.

**How it works**:
1. Seeds design space from existing high-performing formulations
2. Explores composition space via interpolation, perturbation, and random generation
3. Predicts properties and filters by target criteria
4. Screens for safety and regulatory compliance
5. Ranks by confidence and novelty
6. Generates ISO/ASTM validation plans with cost estimates

**Key capabilities**:
- Composition space exploration (interpolation + perturbation)
- Novelty scoring (how different from existing formulations)
- Automated validation plan generation
- Test method recommendations (ISO, ASTM standards)
- Cost estimation for validation experiments

### 4. Customer Response Generation (US4)

**Endpoint**: `POST /api/v1/sessions/respond`

Translate natural-language customer requests into technical recommendations.

**How it works**:
1. Extracts property requirements from natural language (NLP parsing)
2. Searches existing products for matches
3. Falls back to discovery pipeline if no match found
4. Packages response with technical data sheets and recommendations

**Key capabilities**:
- Regex-based property extraction ("tensile strength above 50 MPa")
- Existing product matching with weighted scoring
- Automatic fallback to discovery agent
- Customer-ready response packages

### 5. Data Ingestion Pipeline

**Endpoint**: `POST /api/v1/formulations/ingest`

Import formulation data from multiple sources: LIMS databases, CSV files, PDFs, and scanned lab notebooks.

**Supported formats**:
- **Structured**: LIMS system connectors, CSV/Excel files
- **Unstructured**: PDF extraction (pdfplumber), OCR for scanned documents (pytesseract)
- **Normalization**: Canonical property vocabulary, unit conversion, ingredient name resolution

### 6. Toxicity & Regulatory Screening

Integrated safety screening against external databases with graceful degradation.

**Data sources**:
- ECHA (European Chemicals Agency) toxicity data
- EPA ToxCast (US Environmental Protection Agency)

**Graceful degradation (FR-015)**:
- Cache responses with configurable TTL (default: 24h)
- Mark data as stale after threshold (default: 48h)
- Serve stale data when services unavailable
- Flag staleness to users via warnings

### 7. ML Property Prediction

XGBoost-based ensemble prediction with uncertainty quantification.

**Capabilities**:
- Bootstrap ensemble training (10 models)
- Uncertainty via prediction variance
- Confidence levels: high / medium / low / very_low
- Supports: tensile_strength_mpa, viscosity_pa_s, thermal_stability_c, density_g_cm3, hardness_shore_a

### 8. Physics Simulation

Async physics simulation worker for validating ML predictions.

**Features**:
- Async job queue with configurable timeout (default: 30 min)
- Background processing
- Graceful timeout handling with partial results

### 9. Role-Based Access Control (RBAC)

Three user roles with different data visibility:

| Role | Access |
|------|--------|
| rd_engineer | Full access to all data |
| supply_chain | No cost data, no detailed compositions |
| customer_facing | Only approved formulations, no internal data |

### 10. Audit Logging (FR-009)

Every API request is logged with:
- Unique request ID (X-Request-ID header)
- User identity
- Method, path, query parameters
- Response status and duration

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /api/v1/health | Health check |
| GET | /api/v1/formulations | List formulations (paginated, filterable) |
| GET | /api/v1/formulations/{id} | Get formulation detail |
| GET | /api/v1/ingredients | List ingredients (filterable) |
| POST | /api/v1/formulations/ingest | Ingest formulation data |
| POST | /api/v1/sessions/optimize | Start optimization session |
| POST | /api/v1/sessions/substitute | Start substitution session |
| POST | /api/v1/sessions/discover | Start discovery session |
| POST | /api/v1/sessions/respond | Start customer response session |
| GET | /api/v1/sessions/{id} | Get session status & results |
| POST | /api/v1/sessions/{id}/feedback | Submit feedback on results |

## Data Model

12 entities across 4 domains:

**Materials**: MaterialFormulation, Ingredient, FormulationIngredient, MeasuredProperty
**Safety**: ToxicityProfile, RegulatoryStatus
**Discovery**: DiscoverySession, PropertyTarget, DiscoverySessionCandidate, CandidatePrediction, LiteratureReference
**Access**: User, Role

## Configuration

All configuration via environment variables (see `.env.example`):

| Variable | Description | Default |
|----------|-------------|---------|
| DATABASE_URL | PostgreSQL async connection string | postgresql+asyncpg://localhost:5432/material_discovery |
| REDIS_URL | Redis connection string | redis://localhost:6379 |
| ECHA_API_KEY | ECHA toxicity database API key | (optional) |
| EPA_API_KEY | EPA ToxCast API key | (optional) |
| CACHE_TTL_HOURS | Cache time-to-live | 24 |
| CACHE_STALE_HOURS | Stale data threshold | 48 |
| ML_MODEL_DIR | Trained model storage path | ./models |
| PHYSICS_WORKER_TIMEOUT | Simulation timeout (seconds) | 1800 |
| SECRET_KEY | Token signing key | change-me-in-production |

## Tech Stack

- **API**: FastAPI + Uvicorn
- **ORM**: SQLAlchemy 2.0 (async) + Alembic migrations
- **Database**: PostgreSQL 16+ with pgvector extension
- **Cache**: Redis 7+ with TTL/staleness tracking
- **ML**: XGBoost, scikit-learn, PyTorch
- **Agents**: LangChain-core tool registry
- **Document extraction**: pdfplumber + pytesseract (OCR)
- **Optimization**: NSGA-II (non-dominated sorting)
- **Embeddings**: 512-dimensional hash-based composition vectors
