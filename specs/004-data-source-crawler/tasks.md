# Tasks: Data Source Crawler

**Input**: Design documents from `/specs/004-data-source-crawler/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/cli-commands.md, quickstart.md

**Tests**: Not explicitly requested — test tasks omitted.

**Organization**: Tasks grouped by user story. US1+US2 are both P1 but separated into distinct implementation blocks within Phase 3.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add new dependency, create crawler module directory structure, configure download directory

- [x] T001 Add `beautifulsoup4` dependency to pyproject.toml and run `uv sync`
- [x] T002 Create src/crawler/ directory structure with __init__.py files: src/crawler/__init__.py, src/crawler/adapters/__init__.py
- [x] T003 [P] Create data/downloads/ directory with .gitkeep and add `data/downloads/` to .gitignore

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Database models and migration that ALL user stories depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T004 [P] Create DataSource model in src/models/data_source.py (UUID PK, name, url UNIQUE, description, platform, domain, relevance_score, data_format, estimated_records, status with default "discovered", discovered_at, last_crawled_at, timestamps)
- [x] T005 [P] Create DataFile model in src/models/data_file.py (UUID PK, data_source_id FK CASCADE, name, url, format, size_bytes, row_count, column_count, column_names JSONB, local_path, compatibility_score, downloaded_at, timestamps)
- [x] T006 [P] Create SearchQuery model and search_query_sources join table in src/models/search_query.py (UUID PK, keywords, domain, platforms JSONB, result_count, expires_at, created_at; join table with search_query_id + data_source_id FKs)
- [x] T007 Register DataSource, DataFile, SearchQuery in src/models/__init__.py
- [x] T008 Create Alembic migration for data_sources, data_files, search_queries, and search_query_sources tables in alembic/versions/

**Checkpoint**: Foundation ready — all models exist, migration created, user story implementation can begin

---

## Phase 3: User Story 1 — Search for Relevant Data Sources (Priority: P1) 🎯 MVP

**Goal**: Researcher can search public data repositories by keywords and domain, receiving a ranked list of data sources

**Independent Test**: Run `uv run cli.py crawl search "rubber formulation" --domain polymer` and verify ranked results with titles, URLs, and relevance scores

### Implementation for User Story 1

- [x] T009 [P] [US1] Implement Kaggle search adapter in src/crawler/adapters/kaggle.py (search Kaggle datasets API, return list of DataSource-compatible dicts with name, url, description, relevance_score)
- [x] T010 [P] [US1] Implement HuggingFace search adapter in src/crawler/adapters/huggingface.py (query https://huggingface.co/api/datasets?search=<query>, no auth needed)
- [x] T011 [P] [US1] Implement Zenodo search adapter in src/crawler/adapters/zenodo.py (query https://zenodo.org/api/records?q=<query>, no auth needed)
- [x] T012 [P] [US1] Implement web search fallback adapter in src/crawler/adapters/web.py (general web search for dataset discovery)
- [x] T013 [US1] Implement SearchService in src/crawler/search.py (orchestrate adapters, merge/deduplicate results, rate limit with asyncio.Semaphore at 1 req/sec per domain, cache results in SearchQuery table with 24h TTL)
- [x] T014 [US1] Add `crawl search` CLI subcommand in cli.py (positional keywords, --domain, --platform, --limit flags; async wrapper; tabular output with score, name, format, records, URL)

**Checkpoint**: `crawl search` returns ranked results from multiple platforms

---

## Phase 4: User Story 2 — Discover Downloadable Files (Priority: P1)

**Goal**: Researcher can inspect a data source URL and see all available data files with metadata

**Independent Test**: Run `uv run cli.py crawl inspect "<url>"` and verify file listing with names, sizes, and formats

### Implementation for User Story 2

- [x] T015 [US2] Implement PageInspector in src/crawler/inspector.py (crawl data source URL, follow links up to depth 2, discover data files by extension — CSV/TSV/Excel/JSON, extract file metadata using HEAD requests, respect robots.txt, use beautifulsoup4 for HTML parsing)
- [x] T016 [US2] Add `crawl inspect` CLI subcommand in cli.py (positional url, --depth flag default 2 max 3; async wrapper; tabular output with name, format, size, rows, cols; persist discovered DataFile records)

**Checkpoint**: `crawl inspect` lists data files from a given URL with metadata

---

## Phase 5: User Story 3 — Download and Preview Data Files (Priority: P2)

**Goal**: Researcher can download files locally, preview contents, and assess formulation compatibility

**Independent Test**: Run `uv run cli.py crawl download "<url>" --file formulations.csv` and verify file saved with preview and compatibility score

### Implementation for User Story 3

- [x] T017 [P] [US3] Implement FileDownloader in src/crawler/downloader.py (download file via httpx with progress, save to data/downloads/, warn if >100MB, update DataFile.local_path and downloaded_at, update DataSource status to "downloaded")
- [x] T018 [P] [US3] Implement CompatibilityChecker in src/crawler/compatibility.py (load CSV/Excel with pandas, auto-detect delimiter, check column names against known ingredient patterns, check numeric values in 0-100 range, check row sums ≈ 100%, return score 0-100 with explanation)
- [x] T019 [US3] Add `crawl download` CLI subcommand in cli.py (positional url, --file, --all, --output flags; async wrapper; show download progress, auto-run preview + compatibility after download)
- [x] T020 [US3] Add `crawl preview` CLI subcommand in cli.py (positional file_path; load with pandas, show first 5 rows, column names, row/col counts; run CompatibilityChecker; suggest import command)

**Checkpoint**: Files download locally with preview and compatibility scoring

---

## Phase 6: User Story 4 — Catalog and Track Data Sources (Priority: P2)

**Goal**: Researcher can list, search, and track status of all discovered data sources persistently

**Independent Test**: Run searches, then `uv run cli.py crawl catalog list` to see all sources with status

### Implementation for User Story 4

- [x] T021 [US4] Implement CatalogService in src/crawler/catalog.py (list_sources with domain/status filters, search_sources by keyword, get_status_summary with counts by status, update_status for marking imported/unavailable)
- [x] T022 [US4] Add `crawl catalog` CLI subcommand group in cli.py (list with --domain and --status filters, search with positional keywords, status for summary counts; all async with tabular output)

**Checkpoint**: Catalog commands show persistent source tracking across sessions

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Help text, validation, cross-cutting improvements

- [x] T023 Add RawDescriptionHelpFormatter with usage examples for all crawl subcommands in cli.py
- [x] T024 Validate rate limiting (1 req/sec per domain) and robots.txt checking across all HTTP operations
- [x] T025 Run quickstart.md verification scenarios V1-V6 end-to-end

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 (beautifulsoup4 installed) — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Phase 2 — No dependencies on other stories
- **US2 (Phase 4)**: Depends on Phase 2 — Independent of US1 but naturally follows search
- **US3 (Phase 5)**: Depends on Phase 2 — Uses DataFile records from US2 but can be implemented independently
- **US4 (Phase 6)**: Depends on Phase 2 — Uses DataSource records from US1 but can be implemented independently
- **Polish (Phase 7)**: Depends on all user story phases being complete

### User Story Dependencies

- **US1 (P1)**: Can start after Phase 2 — No dependencies on other stories
- **US2 (P1)**: Can start after Phase 2 — No dependencies on other stories (uses DataFile model from Phase 2)
- **US3 (P2)**: Can start after Phase 2 — Integrates with US2 PageInspector output but independently testable with direct URLs
- **US4 (P2)**: Can start after Phase 2 — Reads DataSource records but independently testable

### Within Each User Story

- Models before services (Phase 2 handles all models)
- Services before CLI commands
- Core implementation before integration
- Story complete before moving to next priority

### Parallel Opportunities

- T002 and T003 can run in parallel (different directories)
- T004, T005, T006 can run in parallel (different model files)
- T009, T010, T011, T012 can run in parallel (different adapter files)
- T017 and T018 can run in parallel (different service files)
- All four user stories can start in parallel after Phase 2 (if team capacity allows)

---

## Parallel Example: User Story 1

```bash
# Launch all search adapters together:
Task: "Implement Kaggle adapter in src/crawler/adapters/kaggle.py"
Task: "Implement HuggingFace adapter in src/crawler/adapters/huggingface.py"
Task: "Implement Zenodo adapter in src/crawler/adapters/zenodo.py"
Task: "Implement web search adapter in src/crawler/adapters/web.py"

# Then sequentially:
Task: "Implement SearchService in src/crawler/search.py (depends on adapters)"
Task: "Add crawl search CLI command in cli.py (depends on SearchService)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (add beautifulsoup4, create directories)
2. Complete Phase 2: Foundational (models + migration)
3. Complete Phase 3: User Story 1 (search adapters + SearchService + CLI)
4. **STOP and VALIDATE**: Test `crawl search` with real queries
5. Demo search capability

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. Add US1 (search) → Test independently → Demo (MVP!)
3. Add US2 (inspect) → Test independently → Demo
4. Add US3 (download + preview) → Test independently → Demo
5. Add US4 (catalog) → Test independently → Demo
6. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. Once Phase 2 is done:
   - Developer A: US1 (search) + US2 (inspect)
   - Developer B: US3 (download/preview) + US4 (catalog)
3. Stories complete and integrate independently

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story is independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- All HTTP operations must respect 1 req/sec rate limit per domain
- Total tasks: 25
