# Research: Data Source Crawler

**Feature**: 004-data-source-crawler
**Date**: 2026-03-16

## Technology Decisions

### TD-001: HTTP Client Library

**Decision**: Use `httpx` (async mode) for all HTTP requests.

**Rationale**: Already in pyproject.toml (>=0.28.0). Supports async/await natively, connection pooling, timeouts, and redirects. Perfect fit for rate-limited crawling with `asyncio.Semaphore`.

**Alternatives considered**:
- `requests` — also available but blocking; would need threading for concurrency
- `aiohttp` — not in dependencies, httpx covers the same use cases
- `scrapy` — heavyweight framework, overkill for targeted data source discovery

### TD-002: HTML Parsing Library

**Decision**: Add `beautifulsoup4` as a new dependency for HTML parsing and link extraction.

**Rationale**: Industry standard for HTML parsing. Lightweight, well-documented, handles malformed HTML gracefully. Required for US2 (discovering files from web pages by following links and extracting file URLs).

**Alternatives considered**:
- `lxml` alone — faster but more complex API, less tolerant of malformed HTML
- `selectolax` — faster but less mature ecosystem
- Regex-based parsing — fragile and not maintainable for real-world HTML

### TD-003: Data Repository Search Strategy

**Decision**: Implement platform-specific search adapters for Kaggle, HuggingFace Datasets, and Zenodo, plus a general web search fallback.

**Rationale**: Each platform has a public API:
- **Kaggle**: `kaggle api datasets list -s <query>` (requires kaggle CLI/API key, but public datasets are searchable)
- **HuggingFace**: REST API at `https://huggingface.co/api/datasets?search=<query>` (no auth needed for public datasets)
- **Zenodo**: REST API at `https://zenodo.org/api/records?q=<query>` (no auth needed)
- **Web search**: Use httpx to query a search engine for broader discovery

Each adapter returns a common `DataSource` format. New adapters can be added without modifying core logic.

**Alternatives considered**:
- Single web-search-only approach — would miss structured dataset repositories
- Google Dataset Search API — no public API, would require scraping
- OpenAlex/Semantic Scholar — better for papers than datasets

### TD-004: Catalog Persistence

**Decision**: Use existing PostgreSQL database with new SQLAlchemy models (DataSource, DataFile, SearchQuery tables). Reuse existing `async_session` from `src/models/base.py`.

**Rationale**: The project already has PostgreSQL + SQLAlchemy[asyncio] infrastructure. Adding new tables is trivial. Provides full SQL query capability for catalog search and filtering. Consistent with the ingredient and formulation storage patterns from feature 003.

**Alternatives considered**:
- JSON file storage — simpler but no query capability, prone to corruption
- SQLite — would work but adds a second database; PostgreSQL is already running
- In-memory only — not persistent across sessions

### TD-005: Cache Implementation

**Decision**: Use the PostgreSQL CrawlResult table with a `expires_at` timestamp column. Query checks `expires_at > now()` before returning cached results.

**Rationale**: Simple, no additional infrastructure. Cache invalidation is automatic via timestamp comparison. Consistent with the existing DB-first approach. No need for Redis (already in project but adds operational complexity for a simple cache).

**Alternatives considered**:
- Redis cache — available in project but overkill for 24-hour TTL on search results
- File-based cache — harder to query and manage expiration
- In-memory TTL cache — not persistent across CLI invocations

### TD-006: Formulation Compatibility Detection

**Decision**: Heuristic-based scoring using column name analysis and value distribution checks.

**Rationale**: A simple heuristic can detect formulation-like data:
1. Check if column names match known ingredient patterns (chemical names, CAS numbers, material categories)
2. Check if cell values are numeric and in the 0-100 range
3. Check if row sums approximate 100%
4. Cross-reference column names against the existing ingredient database

Score ranges: 0-30 (unlikely), 31-70 (possible), 71-100 (likely formulation data).

**Alternatives considered**:
- ML classifier — requires training data for the classifier itself, circular dependency
- Manual inspection only — defeats the purpose of automation
- Strict pattern matching — too many false negatives

### TD-007: Rate Limiting Strategy

**Decision**: Use `asyncio.Semaphore` combined with per-domain request timestamps to enforce max 1 request/second per domain.

**Rationale**: Simple, no external dependency. The same pattern is used in the physics simulation worker for concurrency control. Respects robots.txt by checking it before crawling each new domain.

**Alternatives considered**:
- `ratelimit` library — adds a dependency for a simple task
- Token bucket algorithm — more complex than needed for 1 req/sec

### TD-008: CLI Integration

**Decision**: Extend existing `cli.py` with a `crawl` subcommand group (search, inspect, download, catalog).

**Rationale**: Consistent with the existing CLI pattern (ingredients, data, train, generate). Same argparse structure. All commands follow the async wrapper pattern (`asyncio.run()`).

**Alternatives considered**:
- Separate crawler CLI script — would fragment the user experience
- Interactive REPL — not needed for batch-oriented research workflows
