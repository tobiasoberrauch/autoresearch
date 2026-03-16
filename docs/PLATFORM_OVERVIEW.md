# Autoresearch Platform — Comprehensive Overview

## What Is Autoresearch?

Autoresearch is an **AI-powered material science platform** that automates the entire materials R&D pipeline — from discovering raw data sources, through physics-informed simulation, to generating novel material formulations with regulatory compliance. It combines generative AI, multi-tier physics simulation, and agentic workflows into a single CLI-and-API-driven system.

---

## Platform Capabilities at a Glance

| Capability | Status | Description |
|------------|--------|-------------|
| Data Source Crawler | Implemented | Search Kaggle, HuggingFace, Zenodo for material datasets |
| Ingredient & Formulation Management | Implemented | Import, catalog, and manage ingredients and formulations |
| GAN-Based Formulation Generation | Implemented | WGAN-GP generates novel material compositions |
| 3-Tier Physics Simulation | Implemented | PINNs → Group Contribution → Detailed (LAMMPS/DFT/CALPHAD) |
| Regulatory Compliance | Implemented | REACH 2.0, CBAM, Digital Product Passport checks |
| ML Property Prediction | Implemented | XGBoost ensemble with uncertainty quantification |
| Multi-Agent System (MAS) | Implemented | A2A protocol for agent orchestration |
| FastAPI REST API | Implemented | 20+ endpoints for all platform services |
| CLI Interface | Implemented | 18+ commands covering every workflow |
| Agentic Pipelines | Implemented | Optimization, substitution, discovery, customer response |

---

## The Automated Material Design Workflow

### End-to-End Pipeline

```
 1. DATA ACQUISITION          2. FORMULATION CATALOG        3. GENERATIVE AI
 ┌──────────────────┐         ┌──────────────────┐         ┌──────────────────┐
 │  Crawl public    │         │  Import CSV/PDF  │         │  WGAN-GP trains  │
 │  repositories    │────────▶│  Build ingredient│────────▶│  on existing     │
 │  (Kaggle, HF,   │         │  catalog & DB    │         │  formulations    │
 │  Zenodo)         │         │  Compatibility   │         │  Generates novel │
 │                  │         │  scoring         │         │  candidates      │
 └──────────────────┘         └──────────────────┘         └──────────────────┘
                                                                   │
                                                                   ▼
 6. DELIVERY                  5. COMPLIANCE                4. PHYSICS VALIDATION
 ┌──────────────────┐         ┌──────────────────┐         ┌──────────────────┐
 │  Ranked results  │         │  REACH 2.0 SVHC  │         │  Tier 1: PINNs   │
 │  with confidence │◀────────│  CBAM carbon     │◀────────│  Tier 2: Group   │
 │  intervals       │         │  DPP readiness   │         │    Contribution  │
 │  Validation plan │         │  Toxicity screen │         │  Tier 3: LAMMPS/ │
 │  (ISO/ASTM)      │         │                  │         │    DFT/CALPHAD   │
 └──────────────────┘         └──────────────────┘         └──────────────────┘
```

### What This Means in Practice

**Scenario: "Find a rubber compound with thermal stability above 200°C that is REACH-compliant"**

1. **Search** external data repositories for rubber formulation datasets
2. **Import** discovered data into the platform's ingredient/formulation catalog
3. **Generate** novel rubber compositions using the trained WGAN-GP model
4. **Simulate** thermal stability using PINNs (fast screening) → Group Contribution → LAMMPS (high fidelity)
5. **Screen** all candidates against REACH 2.0 SVHC list and CBAM carbon footprint
6. **Rank** candidates by predicted properties, confidence, and compliance status
7. **Output** ranked list with validation plan (ISO test methods + cost estimates)

The entire pipeline can run autonomously — no human intervention required between steps.

---

## Module Deep Dives

### 1. Data Source Crawler (Feature 004)

Automatically discovers and catalogs material science datasets from public repositories.

**Supported Platforms:**

| Platform | Auth Required | Features |
|----------|---------------|----------|
| Kaggle | Optional (HTTP Basic) | Dataset search API, relevance scoring |
| HuggingFace | No | `api/datasets` endpoint, tag-based format detection |
| Zenodo | No | Scientific data records, DOI-based URLs |
| Web Fallback | No | Curated repository URL construction |

**CLI Commands:**

```bash
# Search for datasets across all platforms
uv run cli.py crawl search "rubber formulation" --domain polymer --limit 20

# Inspect a dataset URL for downloadable files
uv run cli.py crawl inspect "https://kaggle.com/datasets/user/rubber" --depth 2

# Download a specific file with auto-compatibility check
uv run cli.py crawl download "https://example.com/data" --file formulations.csv

# Preview a local file and score formulation compatibility
uv run cli.py crawl preview data/downloads/formulations.csv

# List all discovered data sources
uv run cli.py crawl catalog list --domain polymer --status discovered

# View catalog status summary
uv run cli.py crawl catalog status
```

**Compatibility Scoring:**
The compatibility checker analyzes downloaded files to determine if they contain material formulation data:
- Column name matching against 37 ingredient patterns (+40 points max)
- Numeric values in 0-100% range (+25 points max)
- Row sums approximately 100% (+25 points max)
- Minimum numeric column bonus (+10 points)
- Text-heavy column penalty (-10 per column)

Score 0-100 indicates how likely the dataset contains usable formulation data.

---

### 2. Ingredient & Formulation Management (Feature 003)

**Ingredients:**

```bash
# Import ingredient catalog from CSV
uv run cli.py ingredients create --file ingredients.csv

# Add single ingredient
uv run cli.py ingredients add "Carbon Black N330" --category filler --cas 1333-86-4

# List by category
uv run cli.py ingredients list --category polymer

# Remove ingredient
uv run cli.py ingredients remove "Carbon Black N330"
```

**Formulation Data Import:**

```bash
# Import formulations from wide-format CSV
uv run cli.py data import --file formulations.csv --domain polymer

# Check existing DB formulations
uv run cli.py data use-db --domain polymer

# View training data statistics
uv run cli.py data stats
```

Wide-format CSV means each column is an ingredient, each row is a formulation, and cell values are weight percentages. The importer:
- Auto-detects delimiters (comma, semicolon, tab, pipe)
- Validates row sums within tolerance
- Auto-creates unknown ingredients
- Stores formulations with ingredient relationships

---

### 3. WGAN-GP Formulation Generation (Feature 003)

Generates novel material compositions using a Wasserstein GAN with Gradient Penalty.

```bash
# Train a GAN model on existing formulation data
uv run cli.py train --epochs 200 --batch-size 64 --lr 0.0001 --domain polymer

# Resume training from checkpoint
uv run cli.py train --epochs 100 --resume --domain polymer

# Generate candidates
uv run cli.py generate --domain polymer --engine gan --count 10

# Generate with physics simulation and export
uv run cli.py generate --domain polymer --engine gan \
  --target '{"thermal_stability_c": {"direction": "maximize", "value": 200}}' \
  --simulate --export candidates.csv

# Exclude/require specific ingredients
uv run cli.py generate --domain polymer --engine gan \
  --exclude "Lead Oxide" --require "Carbon Black"
```

**Architecture:**
- Latent dimension: 64
- Hidden layers: 128 neurons
- Output: Ingredient composition vectors (0-100%, normalized to sum ~100%)
- Training requires minimum 50 formulations in the database
- Checkpoint/resume support
- Optional diffusion refinement post-processing

---

### 4. Three-Tier Physics Simulation (Feature 002)

The physics simulation system validates AI-generated formulations using real physics models, with automatic cascade fallback.

```bash
# Run simulation on a composition
uv run cli.py simulate \
  --composition '{"Polyethylene":60,"Polypropylene":40}' \
  --domain polymer \
  --accuracy screening

# Specify exact tier
uv run cli.py simulate \
  --composition '{"Fe":70,"Cr":20,"Ni":10}' \
  --domain alloy \
  --tier detailed

# List available backends
uv run cli.py backends
```

**Tier Architecture:**

| Tier | Method | Speed | Accuracy | Use Case |
|------|--------|-------|----------|----------|
| 1 | PINNs (Physics-Informed Neural Networks) | Fast (seconds) | Screening | Initial candidate filtering |
| 2 | Group Contribution (Van Krevelen, Bicerano, Mixing Rules) | Medium (minutes) | Standard | Design space exploration |
| 3 | Detailed (LAMMPS, DFT, CALPHAD) | Slow (hours) | High | Final validation |

**Auto-Cascade Logic:**
1. User specifies accuracy level: `screening`, `standard`, or `high`
2. System maps to appropriate tier
3. If tier fails → automatic fallback to next tier
4. If all physics tiers fail → ML prediction fallback
5. Results cached by composition hash (avoids redundant computation)

**Supported Material Domains:**
- Polymer (rubber, plastics, composites)
- Inorganic (ceramics, oxides)
- Alloy (metals, intermetallics)
- Ceramic (structural, functional)

**Predictable Properties:**
- Density, glass transition temperature, elastic modulus
- Thermal stability, thermal conductivity
- Tensile strength, hardness
- Chemical resistance, weatherability

**Explainability:**
Every simulation result includes:
- Feature importance rankings (which ingredients matter most)
- Equation chain (derivation trace through physics models)
- Convergence analysis (how confident is the result)
- Method metadata (which specific model was used)

---

### 5. Regulatory Compliance (Feature 002)

```bash
# Check a composition against all regulations
uv run cli.py regulatory --composition '{"Polyethylene":60,"Lead Oxide":5,"Carbon Black":35}'
```

**REACH 2.0 (EU Registration, Evaluation, Authorization, Restriction of Chemicals):**
- SVHC Candidate List screening (Substances of Very High Concern)
- Annex XVII restricted substances check
- Per-ingredient analysis with CAS number lookup
- Returns: substance name, CAS, SVHC status, restriction details

**CBAM (Carbon Border Adjustment Mechanism):**
- Carbon footprint estimation per composition
- EU trade policy compliance assessment
- Per-ingredient carbon intensity mapping

**DPP (Digital Product Passport):**
- EU Digital Product Passport readiness scoring
- Data completeness assessment
- Regulatory metadata generation

**Graceful Degradation:**
All regulatory data is cached with configurable TTL. When external services are unavailable:
- Cached data served with freshness indicator
- Stale data marked with warnings (never silently wrong)
- Full operation resumes when services return

---

### 6. ML Property Prediction

XGBoost-based ensemble with uncertainty quantification for rapid property estimation.

**How It Works:**
1. Bootstrap ensemble of 10 models trained on formulation data
2. Composition → 512-dimensional embedding → property predictions
3. Prediction variance across ensemble → confidence level
4. Confidence levels: high / medium / low / very_low

**Supported Properties:**
- `tensile_strength_mpa` — Tensile strength in MPa
- `viscosity_pa_s` — Viscosity in Pa·s
- `thermal_stability_c` — Thermal stability in °C
- `density_g_cm3` — Density in g/cm³
- `hardness_shore_a` — Hardness on Shore A scale

```bash
# Train prediction models
make train-models

# Train with synthetic demo data (no DB needed)
make train-demo
```

---

### 7. Agentic Workflows (Feature 001)

Four autonomous agent pipelines for different R&D use cases.

**Formulation Optimization:**
```bash
curl -X POST http://localhost:8000/api/v1/sessions/optimize \
  -d '{
    "formulation_id": "<uuid>",
    "targets": [{"property_type": "tensile_strength_mpa", "direction": "maximize", "target_value": 60}],
    "constraints": {"max_candidates": 5}
  }'
```
Autonomously optimizes an existing formulation using Pareto multi-objective optimization (NSGA-II). Returns ranked candidates with predicted properties and confidence intervals.

**Ingredient Substitution:**
```bash
curl -X POST http://localhost:8000/api/v1/sessions/substitute \
  -d '{
    "ingredient_id": "<uuid>",
    "reason": "regulatory_compliance",
    "jurisdictions": ["EU", "US"],
    "max_candidates": 10
  }'
```
Finds safe, compliant replacements for restricted ingredients. Generates single and multi-ingredient blend substitutions.

**Novel Material Discovery:**
```bash
curl -X POST http://localhost:8000/api/v1/sessions/discover \
  -d '{
    "targets": [{"property_type": "thermal_stability_c", "direction": "maximize", "target_value": 300}],
    "constraints": {"max_candidates": 10}
  }'
```
Explores uncharted composition space via interpolation and perturbation. Includes novelty scoring and ISO/ASTM validation plan generation.

**Customer Response:**
```bash
curl -X POST http://localhost:8000/api/v1/sessions/respond \
  -d '{
    "customer_request": "We need a material with tensile strength above 50 MPa for automotive applications",
    "customer_id": "ACME-Corp"
  }'
```
Translates natural language into property targets, matches against existing products, and falls back to discovery when no match exists.

---

### 8. Multi-Agent System (MAS)

The platform includes an A2A (Agent-to-Agent) protocol framework for coordinating specialized agents.

**Agent Types:**
| Agent | Role |
|-------|------|
| Orchestrator | Task decomposition and workflow management |
| Scientist | Method selection (simulation tier, accuracy level) |
| Engineer | Simulation execution and result validation |
| Analyst | Performance analysis and trade-off assessment |
| Executor | Candidate generation and screening |

**Protocol:**
- Card exchange for capability discovery
- Correlation IDs for request/response tracking
- Message types: task_assign, task_result, status_update, handoff
- Agent registry with heartbeat monitoring

---

### 9. System Health & Monitoring

```bash
# CLI health check
uv run cli.py health

# Make target
make health

# API endpoint
curl http://localhost:8000/api/v1/health
```

Reports status of:
- Physics simulation dispatcher
- Regulatory compliance services
- Generative AI engines
- Multi-agent system
- Database connectivity
- Cache availability

---

## API Reference

### Core Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/health` | System health check |
| GET | `/api/v1/ingredients` | List ingredients (filterable) |
| POST | `/api/v1/ingredients` | Create ingredient |
| POST | `/api/v1/ingredients/batch` | Batch import from CSV |
| GET | `/api/v1/formulations` | List formulations (paginated) |
| POST | `/api/v1/formulations` | Create formulation |
| GET | `/api/v1/formulations/{id}` | Get with properties |
| GET | `/api/v1/formulations/search` | Semantic search |
| POST | `/api/v1/formulations/{id}/clone` | Create variant |

### Simulation Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/simulations/submit` | Submit simulation job |
| GET | `/api/v1/simulations/{job_id}` | Poll job status |
| GET | `/api/v1/simulations/{job_id}/result` | Fetch completed result |
| GET | `/api/v1/simulations/backends` | List available backends |

### Generation Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/generation/request` | Submit generation request |
| GET | `/api/v1/generation/request/{id}` | Poll generation progress |
| GET | `/api/v1/generation/candidates/{id}` | Fetch generated candidates |

### Session Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/sessions` | Start discovery session |
| GET | `/api/v1/sessions/{id}` | Get session state |
| POST | `/api/v1/sessions/{id}/optimize` | Run optimization |
| POST | `/api/v1/sessions/{id}/substitute` | Run substitution |
| POST | `/api/v1/sessions/{id}/discover` | Run discovery |
| POST | `/api/v1/sessions/{id}/feedback` | Submit result feedback |

### Ingestion Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/ingest/csv` | Import formulations from CSV |
| POST | `/api/v1/ingest/pdf` | Extract from PDF |
| GET | `/api/v1/ingest/status/{task_id}` | Monitor ingestion task |

### Agent Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/agents` | List registered agents |
| GET | `/api/v1/agents/{id}/card` | Get A2A capability card |
| POST | `/api/v1/agents/{id}/task` | Assign task to agent |

---

## CLI Command Reference

### Simulation & Physics

```bash
uv run cli.py simulate --composition '{"..."}' --domain polymer [--tier] [--accuracy] [--properties] [--timeout]
uv run cli.py backends
uv run cli.py regulatory --composition '{"..."}'
uv run cli.py health
```

### Generative AI

```bash
uv run cli.py generate --domain polymer --engine gan [--target] [--count] [--model] [--simulate] [--export] [--exclude] [--require]
uv run cli.py train --epochs 200 [--batch-size] [--lr] [--domain] [--resume] [--output]
```

### Ingredient & Data Management

```bash
uv run cli.py ingredients create --file ingredients.csv
uv run cli.py ingredients add "Name" --category polymer [--cas 12345-67-8]
uv run cli.py ingredients list [--category polymer]
uv run cli.py ingredients remove "Name"
uv run cli.py data import --file formulations.csv --domain polymer
uv run cli.py data use-db --domain polymer
uv run cli.py data stats
```

### Data Source Crawler

```bash
uv run cli.py crawl search "keywords" [--domain] [--platform] [--limit]
uv run cli.py crawl inspect "url" [--depth 2]
uv run cli.py crawl download "url" [--file name.csv] [--all] [--output dir]
uv run cli.py crawl preview path/to/file.csv
uv run cli.py crawl catalog list [--domain] [--status]
uv run cli.py crawl catalog search "keywords"
uv run cli.py crawl catalog status
```

---

## Infrastructure

### Tech Stack

| Layer | Technology |
|-------|------------|
| Language | Python 3.11+ |
| API Framework | FastAPI + Uvicorn |
| ORM | SQLAlchemy 2.0 (async) + Alembic |
| Database | PostgreSQL 16 + pgvector |
| Cache | Redis 7 |
| ML | PyTorch, XGBoost, scikit-learn |
| Physics | DeepXDE (PINNs), RDKit, LAMMPS, ASE/PySCF/GPAW (DFT), pycalphad |
| Agents | LangChain-core, FastA2A |
| Document Extraction | pdfplumber, pytesseract |
| Web Crawling | httpx, beautifulsoup4 |
| CLI | argparse |

### Quick Start

```bash
# 1. Start infrastructure
make docker-up        # PostgreSQL + Redis

# 2. Setup project
make setup            # Install deps, create DB, run migrations

# 3. Seed data
make seed             # Import ingredient catalog

# 4. Start all services
make run-all          # API + physics worker + cache scheduler
```

### Makefile Targets

| Target | Description |
|--------|-------------|
| `make setup` | Full project setup (install + env + db) |
| `make run-all` | Start all services (API + worker + scheduler) |
| `make run-api` | Start FastAPI on :8000 |
| `make run-worker` | Start physics simulation worker |
| `make run-scheduler` | Start cache refresh scheduler |
| `make db-migrate` | Run Alembic migrations |
| `make db-reset` | Drop and recreate database |
| `make seed` | Seed ingredient catalog |
| `make train-models` | Train ML prediction models |
| `make train-demo` | Train with synthetic data (no DB) |
| `make test` | Run all tests |
| `make lint` | Run ruff linter |
| `make health` | Check API health |
| `make docker-up` | Start PostgreSQL + Redis |
| `make docker-down` | Stop docker services |

---

## Current Implementation Status

### Feature Tracker

| # | Feature | Status | CLI | API | DB |
|---|---------|--------|-----|-----|----|
| 001 | Material Discovery (Agentic Workflows) | Implemented | - | 8 endpoints | 12 models |
| 002 | Real Physics Backend (3-Tier Simulation) | Implemented | 4 commands | 4 endpoints | 3 models |
| 003 | GAN Training Pipeline | Implemented | 6 commands | 2 endpoints | 1 model |
| 004 | Data Source Crawler | Implemented | 7 commands | - | 3 models |

### Database Models (20+)

**Materials Domain:** Ingredient, MaterialFormulation, FormulationIngredient, MeasuredProperty
**Simulation Domain:** SimulationJob, SimulationResult, SimulationBackend, SimulationCache, ExplainabilityReport
**Discovery Domain:** DiscoverySession, PropertyTarget, DiscoverySessionCandidate, CandidatePrediction, LiteratureReference
**Generative Domain:** TrainingRun
**Crawler Domain:** DataSource, DataFile, SearchQuery (+ search_query_sources join table)
**Access Domain:** User

### Services (15+)

IngredientService, FormulationImportService, TrainingService, DesignSpaceService, RankingService, RefinementService, ValidationPlanService, ResponsePackageService, IngredientMatchingService, ProductMatchingService, ParetoCombinationService, SimulationConfigService, NLPExtractionService, CombinationService, SearchService, CatalogService

---

## Automated Material Design — The Vision

Autoresearch enables a fully autonomous material design loop:

```
┌─────────────────────────────────────────────────────────────────┐
│                    AUTONOMOUS DESIGN LOOP                       │
│                                                                 │
│  ┌─────────┐    ┌─────────┐    ┌──────────┐    ┌──────────┐   │
│  │ DISCOVER │───▶│ GENERATE│───▶│ SIMULATE │───▶│ VALIDATE │   │
│  │ Data     │    │ GAN     │    │ Physics  │    │ Regulatory│   │
│  └─────────┘    └─────────┘    └──────────┘    └──────────┘   │
│       ▲                                              │         │
│       │              FEEDBACK LOOP                   │         │
│       └──────────────────────────────────────────────┘         │
│                                                                 │
│  Each iteration:                                                │
│  1. Crawl public repos for new formulation data                │
│  2. Train/retrain GAN on expanded dataset                      │
│  3. Generate novel candidates constrained by targets           │
│  4. Validate with multi-tier physics (PINNs → GC → LAMMPS)    │
│  5. Screen against REACH/CBAM/DPP regulations                  │
│  6. Rank by predicted properties + confidence + compliance     │
│  7. Output validation plan with ISO/ASTM test methods          │
│  8. Feed validated results back to improve next generation     │
└─────────────────────────────────────────────────────────────────┘
```

**What makes this unique:**
- **Physics-informed**: Not just ML predictions — real physics simulation validates every candidate
- **Regulation-aware**: Every candidate is screened against EU REACH, CBAM, and DPP before being recommended
- **Self-improving**: The crawler continuously discovers new data, and the GAN retrains on the expanded dataset
- **Multi-domain**: Works across polymers, alloys, ceramics, and inorganic materials
- **Explainable**: Every prediction includes feature importances, equation traces, and confidence intervals
- **Autonomous**: Runs end-to-end without human intervention — only validated candidates are surfaced

**Target Scale:**
- 50,000 - 500,000 formulations in catalog
- 5,000+ ingredients with CAS numbers
- 4 material domains
- 3 physics accuracy tiers
- 3 regulatory frameworks (REACH, CBAM, DPP)
- Autonomous optimization with Pareto multi-objective ranking

---

## Role-Based Access

| Role | Capabilities | Restrictions |
|------|-------------|-------------|
| R&D Engineer | Full access to all data, simulations, and generation | None |
| Supply Chain | Ingredient availability, formulation search | No cost data, no detailed compositions |
| Customer-Facing | Product matching, response generation | Only approved formulations |

---

## Glossary

| Term | Definition |
|------|------------|
| **val_bpb** | Validation bits-per-byte — primary metric for autoresearch training experiments |
| **PINNs** | Physics-Informed Neural Networks — Tier 1 simulation, fast screening |
| **WGAN-GP** | Wasserstein GAN with Gradient Penalty — generative model for formulations |
| **SVHC** | Substance of Very High Concern — REACH regulatory classification |
| **CBAM** | Carbon Border Adjustment Mechanism — EU carbon trade policy |
| **DPP** | Digital Product Passport — EU product traceability requirement |
| **NSGA-II** | Non-dominated Sorting Genetic Algorithm II — Pareto optimization |
| **phr** | Parts per hundred rubber — standard rubber formulation unit |
| **A2A** | Agent-to-Agent — protocol for multi-agent coordination |
| **Group Contribution** | Property prediction from molecular group contributions (Van Krevelen, Bicerano) |
