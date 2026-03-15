# Research: GAN Training Pipeline & Data Acquisition

**Feature**: 003-gan-training-pipeline
**Date**: 2026-03-15

## Technology Decisions

### TD-001: Reuse Existing DB Models vs. New Models

**Decision**: Reuse existing `Ingredient`, `MaterialFormulation`, `FormulationIngredient` models as-is. Add one new model: `TrainingRun`.

**Rationale**: The existing models already have all required fields:
- `Ingredient` has `name`, `category`, `cas_number` — exactly what the spec needs
- `MaterialFormulation` has `name`, `source_type` (supports `csv_import`), `application_domain`
- `FormulationIngredient` has `percentage` with 0-100 constraint and FK relationships

**Alternatives considered**:
- Create separate "training data" tables — rejected because it duplicates existing structure and prevents using existing DB formulations as training data (per clarification Q5)

### TD-002: CSV Parsing Library

**Decision**: Use `pandas.read_csv()` for wide-format CSV parsing.

**Rationale**: Already in dependencies. Handles wide-format naturally (columns = ingredients, values = percentages). Robust missing value handling. Auto-detects separators.

**Alternatives considered**:
- Python `csv` stdlib — too manual for wide-format with varying column counts
- `polars` — not in dependencies, marginal benefit for this use case

### TD-003: CLI Framework

**Decision**: Extend existing `cli.py` with `argparse` subcommands.

**Rationale**: `cli.py` already uses argparse with subcommands (simulate, backends, etc.). Consistent pattern. No new dependencies.

**Alternatives considered**:
- `click` or `typer` — would add dependencies, existing pattern works fine

### TD-004: Training Checkpoint Format

**Decision**: Save as PyTorch `.pt` files using `torch.save()` / `torch.load()`. Store path in `TrainingRun` DB record.

**Rationale**: Standard PyTorch pattern. The existing `GANTrainer` already has `save(path)` and `load(path)` methods. Weights stored in `models/gan/` directory.

**Alternatives considered**:
- Store weights as BLOB in DB — too large, complicates backup
- ONNX export — unnecessary for training resume

### TD-005: Async DB Access from CLI

**Decision**: Use `asyncio.run()` wrapper in CLI commands to call async DB operations.

**Rationale**: All existing DB access uses async SQLAlchemy. CLI commands are synchronous entry points. Same pattern already used by `cmd_simulate` in existing `cli.py`.

**Alternatives considered**:
- Synchronous SQLAlchemy engine for CLI — would require maintaining two engine configs

### TD-006: Training Data Loader

**Decision**: Load all formulations into memory as a single `torch.Tensor` before training. Use existing `GANTrainer.prepare_data()` method.

**Rationale**: For datasets up to 10,000 formulations with ~500 ingredients max, the tensor size is ~20MB — fits easily in memory. No need for disk-backed DataLoader.

**Alternatives considered**:
- PyTorch DataLoader with Dataset class — overkill for datasets this small
- Streaming from DB during training — unnecessary complexity

### TD-007: Ingredient Auto-Add Strategy

**Decision**: During CSV import, unknown column names are auto-added to the `ingredients` table with `category="unknown"`. A summary of auto-added ingredients is printed after import.

**Rationale**: Per clarification Q4. Prevents data loss. Researcher can later update categories via `cli.py ingredients update`.

**Alternatives considered**:
- Strict validation (reject unknowns) — user chose lenient approach
- Interactive confirmation — too slow for batch import
