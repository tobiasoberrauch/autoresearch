# Research: Autonomous Material Discovery

**Branch**: `001-material-discovery` | **Date**: 2026-03-14

## R1: Data Ingestion Strategy (multi-format)

**Decision**: Three-tier ingestion pipeline — structured connectors (LIMS/ELN via SQL/API), tabular parsers (CSV/Excel via pandas), and unstructured extractors (PDF/OCR via pdfplumber + pytesseract + LLM-assisted extraction).

**Rationale**: Each data source type requires fundamentally different extraction logic. Structured data is reliable and schema-mapped. Tabular data needs column mapping and validation. Unstructured documents (lab notebooks, legacy PDFs) require OCR and NLP to extract formulation compositions, which is the hardest problem — LLM-assisted extraction (using the project's existing LLM infrastructure) can handle the variability of lab notebook formats.

**Alternatives considered**:
- Single universal parser (rejected: too brittle for the variety of formats)
- Manual data entry for unstructured (rejected: doesn't scale for 500K formulations)
- Commercial document AI services (rejected: violates FR-010 data sovereignty unless on-premise)

## R2: Formulation Similarity Search at Scale

**Decision**: Vector embeddings of formulation compositions stored in pgvector, with hybrid search combining vector similarity and structured property filters.

**Rationale**: At 500K formulations, brute-force property matching is too slow. Embedding formulations as vectors (composition + property fingerprints) enables sub-second approximate nearest neighbor search. pgvector integrates natively with PostgreSQL, avoiding a separate vector DB deployment. Hybrid search (vector similarity + SQL property range filters) satisfies both "find similar" and "find matching" use cases.

**Alternatives considered**:
- Dedicated vector DB (Pinecone, Weaviate) — rejected: adds infrastructure complexity and potential data sovereignty risk
- Pure SQL with materialized views — rejected: doesn't handle compositional similarity well
- Elasticsearch — rejected: overkill for this use case, pgvector is simpler

## R3: ML Property Prediction Architecture

**Decision**: Ensemble of gradient-boosted models (XGBoost/LightGBM) for tabular property prediction, with PyTorch neural networks for composition-to-property mappings where training data is sufficient (>10K samples per property).

**Rationale**: Materials property prediction from composition is fundamentally a tabular regression problem. Gradient-boosted trees are state-of-the-art for tabular data with moderate feature counts. Neural networks add value for high-dimensional composition spaces and when cross-property correlations matter. The ensemble approach provides both accuracy and uncertainty quantification (via model disagreement).

**Alternatives considered**:
- Pure neural networks (rejected: underperform on tabular data with <50K samples per property)
- Gaussian processes (rejected: don't scale to 500K formulations)
- Foundation models for materials (rejected: not mature enough for production property prediction)

## R4: Physics-Based Simulation Integration

**Decision**: Wrap external simulation tools (molecular dynamics, FEA) as async task workers behind a common interface. Simulations run on-premise compute, results are cached and stored alongside ML predictions.

**Rationale**: Physics simulations are computationally expensive (minutes to hours per formulation). They must run asynchronously and not block the main pipeline. A common interface allows swapping simulation backends without changing the orchestration logic. Caching prevents redundant re-simulation of known compositions.

**Alternatives considered**:
- Inline synchronous simulation (rejected: would exceed the 4-hour target for optimization pipelines)
- Cloud simulation services (rejected: data sovereignty constraint FR-010)
- Skip physics, ML-only (rejected: ML alone can't provide the confidence levels required by SC-002)

## R5: Toxicity Screening & Regulatory Compliance

**Decision**: Query ECHA (EU) and EPA ToxCast (US) databases via their public APIs for toxicity data. Cache results in PostgreSQL with cache age tracking. Regulatory status checked per-jurisdiction (REACH, TSCA, etc.) at query time.

**Rationale**: Toxicity screening is a lookup problem, not a prediction problem. Public databases are authoritative. Caching satisfies FR-015 (graceful degradation) — if APIs are down, last-known-good data is used with staleness warnings. Per-jurisdiction checking is needed for the substitution workflow (User Story 2, acceptance scenario 3).

**Alternatives considered**:
- In-house toxicity prediction models (rejected: regulatory compliance requires authoritative data, not predictions)
- Commercial toxicity databases (viable but adds cost; public APIs cover the primary use cases)

## R6: Agent Orchestration Pattern

**Decision**: LangChain-based agentic pipelines with tool-use pattern. Each workflow (optimize, substitute, discover, respond) is an agent that orchestrates sub-tools (search, predict, screen, rank). Agents share a common tool registry and memory.

**Rationale**: The four user stories map naturally to four agent types, each combining the same underlying capabilities (search, ML predict, physics simulate, toxicity screen, literature scrub) in different sequences and with different stopping criteria. LangChain provides the orchestration primitives (tool calling, chain composition, memory) without building from scratch.

**Alternatives considered**:
- Custom orchestration framework (rejected: unnecessary complexity when LangChain handles the pattern well)
- Single monolithic pipeline with mode flags (rejected: the workflows are different enough to warrant separate agents)
- Crew AI / AutoGen (rejected: adds multi-agent coordination overhead not needed here — each workflow is single-agent with tools)

## R7: Role-Based Access Control

**Decision**: Middleware-level RBAC in FastAPI. Three roles: `rd_engineer` (full access), `supply_chain` (filtered — no exact compositions), `customer_facing` (filtered — no IP details, sees candidate names + predicted properties only). Role derived from organization's existing auth system (SSO/LDAP integration assumed).

**Rationale**: FR-014 requires filtering at the response level, not the data level. All users query the same pipelines, but response serialization applies role-specific field masks. This is simpler than maintaining separate data views and ensures consistency.

**Alternatives considered**:
- Database-level row security (rejected: too coarse — the filtering is field-level, not row-level)
- Separate API endpoints per role (rejected: duplicates logic, harder to maintain)

## R8: Literature Scrubbing Strategy

**Decision**: Semantic search over a pre-indexed corpus of materials science literature. Index built from open-access sources (arXiv, PubMed Central, MaterialsProject). LLM-assisted extraction of property data, synthesis methods, and material references from retrieved papers.

**Rationale**: FR-005 requires identifying related materials and known property data from literature. A pre-indexed corpus enables fast semantic search. LLM extraction handles the variety of paper formats and reporting styles. Open-access sources avoid licensing issues while covering the majority of materials science literature.

**Alternatives considered**:
- Real-time web scraping (rejected: slow, unreliable, potential legal issues)
- Commercial literature APIs (Elsevier, Springer) — viable addition but not required for MVP
- Manual literature curation (rejected: doesn't scale)

## R9: Multi-Objective Optimization

**Decision**: NSGA-II (Non-dominated Sorting Genetic Algorithm II) for Pareto-optimal solution generation when targets conflict (FR-008). Solutions presented as a Pareto front with interactive trade-off exploration.

**Rationale**: NSGA-II is the standard algorithm for multi-objective optimization in materials science. It efficiently finds diverse Pareto-optimal solutions without requiring target weights from the user. The Pareto front visualization gives engineers an intuitive understanding of trade-offs.

**Alternatives considered**:
- Weighted sum scalarization (rejected: requires users to specify weights, which they often can't)
- Bayesian multi-objective optimization (viable but computationally expensive for >3 objectives)
- Random search with filtering (rejected: misses Pareto-optimal solutions in sparse regions)
