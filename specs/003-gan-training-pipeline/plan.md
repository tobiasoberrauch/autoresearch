# Implementation Plan: GAN Training Pipeline & Data Acquisition

**Branch**: `003-gan-training-pipeline` | **Date**: 2026-03-15 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/003-gan-training-pipeline/spec.md`

## Summary

Build a CLI-driven workflow for ingredient management, formulation data import, WGAN-GP training, and trained-model candidate generation. Leverages existing PostgreSQL models (Ingredient, MaterialFormulation, FormulationIngredient) and the existing WGAN-GP architecture. New code: CLI commands, CSV import service, training orchestrator, model weight management.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: torch (WGAN-GP), pandas (CSV parsing), SQLAlchemy[asyncio]+asyncpg (DB), argparse (CLI)
**Storage**: PostgreSQL (existing `material_discovery` database via asyncpg)
**Testing**: pytest + pytest-asyncio
**Target Platform**: macOS (dev), Linux (prod)
**Project Type**: CLI tool extending existing backend
**Performance Goals**: GAN training on 500 formulations < 10 min (single GPU), generation 4000 candidates/2min
**Constraints**: No new dependencies beyond what's in pyproject.toml. Reuse existing models.
**Scale/Scope**: Up to 10,000 formulations, ingredient lists up to 500 items

## Constitution Check

*No constitution file found. Proceeding without gate checks.*

## Project Structure

### Documentation (this feature)

```text
specs/003-gan-training-pipeline/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   └── cli-commands.md  # CLI contract
└── tasks.md             # Phase 2 output (/speckit.tasks)
```

### Source Code (repository root)

```text
cli.py                          # Extend with: ingredients, data, train subcommands
src/
├── services/
│   ├── ingredient_service.py   # NEW: CRUD for ingredients via DB
│   ├── formulation_import.py   # NEW: CSV import + validation
│   └── training_service.py     # NEW: Training orchestration + checkpoints
├── generative/
│   ├── gan/
│   │   ├── model.py            # EXISTING: WGAN_GP (no changes)
│   │   ├── trainer.py          # EXISTING: GANTrainer (minor updates)
│   │   └── generator.py        # EXISTING: CandidateGenerator (minor updates)
│   └── engine.py               # EXISTING: update to load weights from DB path
├── models/
│   ├── ingredient.py           # EXISTING: Ingredient model (no changes)
│   │   ├── formulation.py      # EXISTING: MaterialFormulation (no changes)
│   │   ├── formulation_ingredient.py  # EXISTING: linking table (no changes)
│   │   └── training_run.py     # NEW: TrainingRun model
│   └── ...
└── ...

models/                         # NEW: directory for saved GAN weights
└── gan/
    └── .gitkeep

tests/
├── unit/
│   ├── test_ingredient_service.py
│   ├── test_formulation_import.py
│   └── test_training_service.py
└── integration/
    └── test_cli_workflow.py
```

**Structure Decision**: Extend existing `cli.py` with new subcommands. New service layer files handle business logic. Existing models are reused without modification. One new model (TrainingRun) tracks training history.

## Dependency Additions

None. All required packages already in pyproject.toml:
- `torch` (WGAN-GP training)
- `pandas` (CSV parsing)
- `sqlalchemy[asyncio]` + `asyncpg` (DB access)
- `pytest` + `pytest-asyncio` (testing)

## Complexity Tracking

No violations. Single-project structure, reuses existing models and GAN architecture.
