# Implementation Plan: Autonomous Material Discovery

**Branch**: `001-material-discovery` | **Date**: 2026-03-14 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-material-discovery/spec.md`

## Summary

Build an agentic material discovery platform that enables R&D engineers to optimize existing formulations, find ingredient substitutions, discover novel materials, and respond to customer requests — all backed by proprietary data (50K-500K formulations), physics-based modeling, toxicity screening, ML property prediction, and literature scrubbing. The system ingests data from structured databases, spreadsheets, and unstructured documents, enforces role-based access control, and degrades gracefully when external services are unavailable.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI (API layer), PyTorch (ML property prediction models), LangChain (agent orchestration, NLP pipelines), pandas/numpy (data processing), scikit-learn (similarity scoring, ranking), pdfplumber + pytesseract (document extraction from PDFs/lab notebooks)
**Storage**: PostgreSQL (formulation catalog, session tracking, audit logs), pgvector (similarity search over formulation embeddings), Redis (3rd-party service cache, session state)
**Testing**: pytest, pytest-asyncio, httpx (contract tests)
**Target Platform**: Linux server, on-premise deployment (data sovereignty requirement FR-010)
**Project Type**: Web service (agentic backend with REST API)
**Performance Goals**: Formulation similarity search < 30s for 500K formulations; full optimization pipeline < 4 hours (SC-001); substitution pipeline < 2 hours (SC-003)
**Constraints**: All proprietary data stays on-premise (FR-010); role-based access filtering (FR-014); graceful degradation with caching for external services (FR-015)
**Scale/Scope**: 50,000-500,000 formulations, 5,000+ ingredients, multi-user concurrent access

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

No constitution configured (`.specify/memory/constitution.md` not found). Gate passes by default.

**Post-Phase 1 re-check**: Pass — no constitution violations possible.

## Project Structure

### Documentation (this feature)

```text
specs/001-material-discovery/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── formulations.md
│   ├── discovery.md
│   └── agents.md
└── tasks.md             # Phase 2 output (/speckit.tasks)
```

### Source Code (repository root)

```text
src/
├── api/                 # FastAPI routes, request/response schemas
│   ├── routes/
│   ├── schemas/
│   └── middleware/       # Auth, RBAC, request logging
├── agents/              # Agentic pipelines (optimization, substitution, discovery, customer response)
│   ├── optimizer.py
│   ├── substitutor.py
│   ├── discoverer.py
│   └── responder.py
├── ingestion/           # Data ingestion from LIMS, CSV, PDFs
│   ├── structured.py    # Database/CSV connectors
│   ├── unstructured.py  # PDF/OCR extraction
│   └── normalizer.py    # Unified internal representation
├── models/              # Domain models, DB schemas
├── ml/                  # ML training, property prediction
│   ├── training.py
│   ├── prediction.py
│   └── embeddings.py    # Formulation vector embeddings
├── physics/             # Physics-based simulation interfaces
├── screening/           # Toxicity & regulatory screening
│   ├── toxicity.py
│   └── regulatory.py
├── literature/          # Literature scrubbing & extraction
├── services/            # Business logic, ranking, Pareto optimization
├── cache/               # 3rd-party service caching & fallback
└── lib/                 # Shared utilities

tests/
├── contract/            # API contract tests
├── integration/         # Pipeline integration tests
└── unit/                # Unit tests per module
```

**Structure Decision**: Single-project web service. The agentic pipelines (optimizer, substitutor, discoverer, responder) are internal modules orchestrated by FastAPI endpoints. No frontend in this phase — API-first design; UI is a separate concern.

## Complexity Tracking

No constitution violations to justify.
