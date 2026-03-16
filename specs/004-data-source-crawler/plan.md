# Implementation Plan: Data Source Crawler

**Branch**: `004-data-source-crawler` | **Date**: 2026-03-16 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/004-data-source-crawler/spec.md`

## Summary

Build a CLI-driven data source crawler that searches public data repositories (Kaggle, HuggingFace, Zenodo) for material formulation datasets, discovers downloadable files via page crawling, downloads and previews them with formulation compatibility scoring, and maintains a persistent catalog in PostgreSQL. Integrates with the existing `cli.py data import` pipeline.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: httpx (async HTTP), beautifulsoup4 (HTML parsing, NEW), pandas (CSV preview), SQLAlchemy[asyncio]+asyncpg (DB), argparse (CLI)
**Storage**: PostgreSQL (existing `material_discovery` database via asyncpg)
**Testing**: pytest + pytest-asyncio
**Target Platform**: macOS (dev), Linux (prod)
**Project Type**: CLI tool extending existing backend
**Performance Goals**: Search results within 30 seconds, compatibility assessment within 5 seconds per file
**Constraints**: Rate limit 1 req/sec per domain, respect robots.txt, max 100 MB file download warning
**Scale/Scope**: Catalog up to 1,000 data sources, 10,000 files

## Constitution Check

*No constitution file found. Proceeding without gate checks.*

## Project Structure

### Documentation (this feature)

```text
specs/004-data-source-crawler/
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
cli.py                              # Extend with: crawl subcommand group
src/
├── crawler/                        # NEW: crawler module
│   ├── __init__.py
│   ├── search.py                   # SearchService — multi-platform search
│   ├── adapters/                   # Platform-specific search adapters
│   │   ├── __init__.py
│   │   ├── kaggle.py               # Kaggle dataset search
│   │   ├── huggingface.py          # HuggingFace datasets API
│   │   ├── zenodo.py               # Zenodo records API
│   │   └── web.py                  # General web search fallback
│   ├── inspector.py                # PageInspector — crawl pages, discover files
│   ├── downloader.py               # FileDownloader — download + preview
│   ├── compatibility.py            # CompatibilityChecker — formulation scoring
│   └── catalog.py                  # CatalogService — persistent catalog CRUD
├── models/
│   ├── data_source.py              # NEW: DataSource model
│   ├── data_file.py                # NEW: DataFile model
│   └── search_query.py             # NEW: SearchQuery model + join table
└── ...

data/
└── downloads/                      # Default download directory (.gitignored)
```

**Structure Decision**: New `src/crawler/` module with adapter pattern for platform search. Models follow existing SQLAlchemy patterns. CLI extends existing `cli.py`. Downloads stored in `data/downloads/` (gitignored).

## Dependency Additions

One new dependency:
- `beautifulsoup4` — HTML parsing for page crawling and file link discovery

All other required packages already in pyproject.toml:
- `httpx` (async HTTP client)
- `pandas` (CSV preview/analysis)
- `sqlalchemy[asyncio]` + `asyncpg` (DB access)

## Complexity Tracking

No violations. Single-project structure, adapter pattern for search platforms is standard.
