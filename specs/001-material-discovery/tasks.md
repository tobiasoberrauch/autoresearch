# Tasks: Autonomous Material Discovery

**Input**: Design documents from `/specs/001-material-discovery/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/

**Tests**: Not explicitly requested — test tasks omitted. Add with `/speckit.checklist` if needed.

**Organization**: Tasks grouped by user story for independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Exact file paths included in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [ ] T001 Create project directory structure: src/{api/routes,api/schemas,api/middleware,agents/tools,ingestion,models,ml,physics,screening,literature,services,cache,lib} and tests/{contract,integration,unit}
- [ ] T002 Initialize Python project with FastAPI, SQLAlchemy, alembic, pgvector, LangChain, PyTorch, scikit-learn, XGBoost, pdfplumber, pytesseract, redis, httpx dependencies in pyproject.toml
- [ ] T003 [P] Create environment configuration with .env.example and settings loader in src/lib/config.py (DATABASE_URL, REDIS_URL, ECHA_API_KEY, EPA_API_KEY, CACHE_TTL_HOURS, ML_MODEL_DIR, PHYSICS_WORKER_TIMEOUT)
- [ ] T004 [P] Configure pytest with pytest-asyncio and httpx test client in conftest.py
- [ ] T005 [P] Create Alembic configuration and initial migration setup in alembic/ and alembic.ini

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**CRITICAL**: No user story work can begin until this phase is complete

### Database Models

- [ ] T006 Create SQLAlchemy base, database session factory, and pgvector extension setup in src/models/base.py
- [ ] T007 [P] Create MaterialFormulation model with vector(512) embedding field in src/models/formulation.py
- [ ] T008 [P] Create Ingredient model with CAS number unique constraint in src/models/ingredient.py
- [ ] T009 [P] Create FormulationIngredient junction model with percentage validation (sum=100 per formulation) in src/models/formulation_ingredient.py
- [ ] T010 [P] Create MeasuredProperty model with canonical property_type vocabulary in src/models/measured_property.py
- [ ] T011 [P] Create ToxicityProfile model (1:1 Ingredient) and RegulatoryStatus model (unique on ingredient_id+jurisdiction) in src/models/screening.py
- [ ] T012 [P] Create DiscoverySession, PropertyTarget, DiscoverySessionCandidate, and CandidatePrediction models with state transitions in src/models/session.py
- [ ] T013 [P] Create LiteratureReference model with DOI unique constraint in src/models/literature.py
- [ ] T014 [P] Create User model (SSO external_id) and Role model (rd_engineer, supply_chain, customer_facing with field-level permissions) in src/models/user.py
- [ ] T015 Generate Alembic migration for all models including pgvector extension in alembic/versions/

### API Foundation

- [ ] T016 Create FastAPI application with CORS, lifespan, and route mounting in src/api/main.py
- [ ] T017 [P] Implement RBAC middleware: extract role from auth header, apply field-level filtering per Role.visible_fields on response serialization in src/api/middleware/rbac.py
- [ ] T018 [P] Create base API schemas: PaginatedResponse, ErrorResponse, WarningResponse, PropertyTargetSchema in src/api/schemas/base.py

### Core Infrastructure

- [ ] T019 [P] Implement AgentTool base class, ToolResult, SessionContext, and tool registry pattern in src/agents/tools/base.py
- [ ] T020 [P] Implement cache manager with TTL (24h), staleness tracking (48h), and graceful fallback (serve stale indefinitely when source unavailable) using Redis in src/cache/manager.py

### Data Ingestion

- [ ] T021 [P] Implement structured data connector: LIMS/ELN database reader and CSV/Excel parser via pandas with column mapping in src/ingestion/structured.py
- [ ] T022 [P] Implement unstructured document extractor: PDF text extraction via pdfplumber, OCR via pytesseract, LLM-assisted formulation data extraction in src/ingestion/unstructured.py
- [ ] T023 Implement data normalizer: map extracted data to MaterialFormulation + FormulationIngredient + MeasuredProperty unified representation in src/ingestion/normalizer.py
- [ ] T024 Implement ingestion API endpoint (POST /api/v1/formulations/ingest) with multipart file upload and async processing in src/api/routes/ingestion.py

**Checkpoint**: Foundation ready — user story implementation can now begin in parallel

---

## Phase 3: User Story 1 — Optimize Existing Product Line (Priority: P1) MVP

**Goal**: R&D engineer submits a formulation + optimization targets, system returns ranked candidates with predictions, toxicity status, and Pareto trade-offs

**Independent Test**: Submit one existing formulation with a single optimization target → verify system returns at least 3 ranked candidates with simulation-backed scores and toxicity clearance

### Shared Agent Tools (built here, reused by US2-US4)

- [ ] T025 [P] [US1] Implement composition embedding model (composition vector fingerprint → vector(512)) in src/ml/embeddings.py
- [ ] T026 [P] [US1] Implement formulation search tool: hybrid pgvector similarity + SQL property filters, returning ranked formulation list in src/services/search.py
- [ ] T027 [P] [US1] Implement ML property prediction tool: XGBoost/LightGBM ensemble with uncertainty quantification via model disagreement in src/ml/prediction.py
- [ ] T028 [P] [US1] Implement ML model training pipeline: train ensemble on proprietary data, save/load models, retrain on feedback in src/ml/training.py
- [ ] T029 [P] [US1] Implement physics simulation worker interface: async job submission, timeout handling (30min), fallback to ML-only predictions in src/physics/worker.py
- [ ] T030 [P] [US1] Implement toxicity screening client: ECHA + EPA ToxCast API integration, cache with staleness tracking, fallback per FR-015 in src/screening/toxicity.py
- [ ] T031 [P] [US1] Implement regulatory status checker: per-jurisdiction lookup (REACH, TSCA, IECSC), cached with staleness in src/screening/regulatory.py
- [ ] T032 [P] [US1] Implement literature search tool: semantic search over pre-indexed corpus, LLM-assisted property/method extraction in src/literature/search.py
- [ ] T033 [US1] Implement Pareto multi-objective optimization using NSGA-II: generate Pareto front from candidates + conflicting targets in src/services/pareto.py
- [ ] T034 [US1] Implement candidate ranking service: composite scoring from ML predictions, physics simulations, toxicity status, and literature support in src/services/ranking.py

### Tool Registration & Agent

- [ ] T035 [US1] Register all agent tools (formulation_search, property_predict, physics_simulate, toxicity_screen, regulatory_check, literature_search, pareto_optimize, composition_embed) in src/agents/tools/registry.py
- [ ] T036 [US1] Implement optimizer agent pipeline using LangChain: orchestrate search → predict → simulate → screen → rank → pareto flow with tool-use pattern in src/agents/optimizer.py

### API Endpoints

- [ ] T037 [P] [US1] Create optimization request/response schemas (OptimizationRequest with targets + constraints, SessionResponse, CandidateResponse with predictions + toxicity + warnings) in src/api/schemas/optimization.py
- [ ] T038 [P] [US1] Create formulation API schemas (FormulationListResponse, FormulationDetailResponse, IngredientListResponse) with RBAC field masks in src/api/schemas/formulation.py
- [ ] T039 [US1] Implement POST /api/v1/sessions/optimize endpoint: validate request, create DiscoverySession, launch optimizer agent async in src/api/routes/sessions.py
- [ ] T040 [US1] Implement GET /api/v1/sessions/{id} endpoint: return session status, progress, candidates with predictions and warnings in src/api/routes/sessions.py
- [ ] T041 [P] [US1] Implement GET /api/v1/formulations and GET /api/v1/formulations/{id} endpoints with RBAC filtering in src/api/routes/formulations.py
- [ ] T042 [P] [US1] Implement GET /api/v1/ingredients endpoint with toxicity summary and regulatory status in src/api/routes/ingredients.py
- [ ] T043 [US1] Implement POST /api/v1/sessions/{id}/candidates/{candidate_id}/feedback endpoint (rd_engineer only) in src/api/routes/sessions.py

**Checkpoint**: User Story 1 fully functional — optimization pipeline works end-to-end, returning ranked candidates with predictions, toxicity screening, literature references, and Pareto trade-offs

---

## Phase 4: User Story 2 — Ingredient Substitution (Priority: P2)

**Goal**: Supply chain manager/engineer specifies an ingredient to replace with performance constraints → system returns substitute ingredients ranked by performance similarity with regulatory status

**Independent Test**: Specify one ingredient to replace with performance bounds and regulatory requirements → verify system returns viable substitutes with performance predictions and jurisdiction-specific regulatory status

### Implementation

- [ ] T044 [P] [US2] Create substitution request/response schemas (SubstitutionRequest with ingredient_to_replace, performance_envelope, regulatory_requirements) in src/api/schemas/substitution.py
- [ ] T045 [US2] Implement ingredient similarity matching service: find ingredients with similar functional properties, rank by performance similarity in src/services/ingredient_matching.py
- [ ] T046 [US2] Implement multi-ingredient combination generator: when no 1:1 substitute exists, propose multi-ingredient blends that match the performance envelope in src/services/combinations.py
- [ ] T047 [US2] Implement substitutor agent pipeline using LangChain: orchestrate ingredient search → predict impact → screen toxicity → check regulatory status → rank alternatives in src/agents/substitutor.py
- [ ] T048 [US2] Implement POST /api/v1/sessions/substitute endpoint: validate request, create session, launch substitutor agent async in src/api/routes/sessions.py
- [ ] T049 [US2] Add per-jurisdiction regulatory status (EU REACH, US TSCA, etc.) to substitution candidate results in src/agents/substitutor.py

**Checkpoint**: User Stories 1 AND 2 both work independently — substitution pipeline handles single-ingredient and multi-ingredient replacements with regulatory compliance

---

## Phase 5: User Story 4 — Customer Request Response (Priority: P2)

**Goal**: Customer-facing engineer enters a customer requirement in natural language → system extracts property targets, matches existing formulations, proposes new candidates, generates response package

**Independent Test**: Enter a customer requirement description → verify system returns a response package with matching existing formulations (if any) and new candidates with predicted performance

### Implementation

- [ ] T050 [P] [US4] Create customer response request/response schemas (CustomerResponseRequest with requirement text + context, ResponsePackage with existing matches + new candidates) in src/api/schemas/customer_response.py
- [ ] T051 [US4] Implement NLP requirement extraction: parse natural language customer requirement into structured PropertyTarget list using LLM in src/services/nlp_extraction.py
- [ ] T052 [US4] Implement existing product matching service: search formulations against extracted targets, highlight exact matches with full performance data in src/services/product_matching.py
- [ ] T053 [US4] Implement response package generator: combine existing matches + new candidates + predicted performance into customer-ready format in src/services/response_package.py
- [ ] T054 [US4] Implement responder agent pipeline using LangChain: orchestrate NLP extraction → existing match → discovery fallback → package generation in src/agents/responder.py
- [ ] T055 [US4] Implement POST /api/v1/sessions/respond endpoint: validate request, create session, launch responder agent async in src/api/routes/sessions.py

**Checkpoint**: User Stories 1, 2, AND 4 work independently — customer requests get data-backed response packages

---

## Phase 6: User Story 3 — Novel Material Discovery (Priority: P3)

**Goal**: Product development team defines target application properties → system explores design space using ML, physics, literature, and toxicity screening to propose entirely new material candidates

**Independent Test**: Define a novel application profile with 3-5 desired properties → verify system returns candidate compositions with predicted property values, confidence levels, and synthesis feasibility

### Implementation

- [ ] T056 [P] [US3] Create discovery request/response schemas (DiscoveryRequest with description + targets, DiscoveryCandidateResponse with confidence intervals + validation plan + literature refs) in src/api/schemas/discovery.py
- [ ] T057 [US3] Implement design space exploration service: generate novel compositions by interpolating/extrapolating from known formulations using ML-guided search in src/services/design_space.py
- [ ] T058 [US3] Implement experimental validation plan generator: for each candidate, recommend key properties to test, test methods, and expected resource requirements in src/services/validation_plan.py
- [ ] T059 [US3] Implement iterative refinement service: when user selects a candidate, run additional simulations and literature analysis to narrow confidence intervals in src/services/refinement.py
- [ ] T060 [US3] Implement discoverer agent pipeline using LangChain: orchestrate design space exploration → predict → simulate → screen → literature scrub → rank → generate validation plan in src/agents/discoverer.py
- [ ] T061 [US3] Implement POST /api/v1/sessions/discover endpoint: validate request, create session, launch discoverer agent async in src/api/routes/sessions.py
- [ ] T062 [US3] Implement POST /api/v1/sessions/{id}/candidates/{candidate_id}/refine endpoint: trigger iterative refinement for selected candidate in src/api/routes/sessions.py

**Checkpoint**: All 4 user stories work independently — full material discovery platform operational

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [ ] T063 [P] Implement health check endpoint (GET /api/v1/health) with DB, Redis, and external service status in src/api/routes/health.py
- [ ] T064 [P] Add request logging and audit trail middleware: log all session operations for FR-009 reproducibility in src/api/middleware/logging.py
- [ ] T065 [P] Implement background cache refresh scheduler: periodic ECHA/EPA data refresh, literature index rebuild in src/cache/scheduler.py
- [ ] T066 Add database indexes for common query patterns: formulation embedding (HNSW), ingredient CAS number, session user_id+status, property_type+value ranges
- [ ] T067 Security hardening: validate all API inputs, sanitize outputs, enforce data sovereignty checks (FR-010), verify no proprietary data in external requests
- [ ] T068 Run quickstart.md validation end-to-end: verify setup, ingestion, optimization, substitution, discovery, and customer response flows

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion — BLOCKS all user stories
- **User Stories (Phase 3-6)**: All depend on Foundational phase completion
  - User stories can proceed in parallel (if staffed)
  - Or sequentially in priority order (P1 → P2 → P2 → P3)
- **Polish (Phase 7)**: Depends on all desired user stories being complete

### User Story Dependencies

- **US1 — Optimize (P1)**: Can start after Phase 2. No dependencies on other stories. Builds shared agent tools used by US2-US4.
- **US2 — Substitute (P2)**: Can start after Phase 2. Reuses tools from US1 (search, predict, screen). Independently testable.
- **US4 — Customer Response (P2)**: Can start after Phase 2. Reuses tools from US1 (search, predict). May cascade into discovery (US3 tools) for novel requests. Independently testable.
- **US3 — Discover (P3)**: Can start after Phase 2. Reuses tools from US1 (predict, simulate, screen, literature). Independently testable.

### Within Each User Story

- Schemas before endpoints
- Services before agents
- Agents before API endpoints
- All [P] tasks within a phase can run in parallel

### Parallel Opportunities

- T003, T004, T005 (Setup) — all parallel
- T007-T014 (DB models) — all parallel
- T017, T018, T019, T020 (API/infra foundation) — all parallel
- T021, T022 (ingestion connectors) — parallel
- T025-T032 (shared agent tools in US1) — all parallel
- T037, T038 (API schemas in US1) — parallel with T041, T042
- US2, US4, US3 can proceed in parallel once US1 tools are available
- T063, T064, T065 (Polish) — all parallel

---

## Parallel Example: User Story 1

```bash
# Launch all shared tools in parallel (T025-T032):
Task: "Implement composition embedding model in src/ml/embeddings.py"
Task: "Implement formulation search with pgvector similarity in src/services/search.py"
Task: "Implement ML property prediction in src/ml/prediction.py"
Task: "Implement ML model training pipeline in src/ml/training.py"
Task: "Implement physics simulation worker interface in src/physics/worker.py"
Task: "Implement toxicity screening client in src/screening/toxicity.py"
Task: "Implement regulatory status checker in src/screening/regulatory.py"
Task: "Implement literature search in src/literature/search.py"

# Then sequential: T033 → T034 → T035 → T036 (depends on tools)
# Then parallel: T037, T038, T041, T042 (API schemas + endpoints)
# Then sequential: T039 → T040 → T043 (session endpoints)
```

## Parallel Example: User Stories 2 + 4 (same priority, can run concurrently)

```bash
# Developer A — US2:
Task: "Create substitution schemas in src/api/schemas/substitution.py"
Task: "Implement ingredient matching in src/services/ingredient_matching.py"
Task: "Implement combinations generator in src/services/combinations.py"
Task: "Implement substitutor agent in src/agents/substitutor.py"

# Developer B — US4 (simultaneously):
Task: "Create customer response schemas in src/api/schemas/customer_response.py"
Task: "Implement NLP extraction in src/services/nlp_extraction.py"
Task: "Implement product matching in src/services/product_matching.py"
Task: "Implement responder agent in src/agents/responder.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1 — Optimize Existing Product Line
4. **STOP and VALIDATE**: Submit a test formulation with optimization targets → verify ranked candidates with predictions, toxicity status, and Pareto trade-offs
5. Deploy/demo if ready — this alone delivers SC-001 (4-hour requirement-to-candidates) and SC-002 (70% prediction accuracy)

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. Add US1 (Optimize) → Test independently → Deploy/Demo (**MVP!**)
3. Add US2 (Substitute) → Test independently → Deploy/Demo (adds SC-003)
4. Add US4 (Customer Response) → Test independently → Deploy/Demo (adds SC-005)
5. Add US3 (Novel Discovery) → Test independently → Deploy/Demo (adds SC-004)
6. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. Developer A: US1 (Optimize) — builds shared tools
3. Once US1 tools available:
   - Developer A: US3 (Novel Discovery)
   - Developer B: US2 (Ingredient Substitution)
   - Developer C: US4 (Customer Response)
4. Stories complete and integrate independently

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps task to specific user story for traceability
- Each user story is independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- US1 builds shared agent tools reused by US2-US4 — implement US1 first for efficiency
- No test tasks generated — add with explicit request if TDD approach desired
