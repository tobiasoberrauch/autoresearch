# Tasks: Real Physics Simulation Backend

**Input**: Design documents from `/specs/002-real-physics-backend/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add new dependencies and create directory structure for simulation backend

- [ ] T001 Add simulation dependencies to pyproject.toml: deepxde, rdkit, lammps, pylammpsmpi, ase, pyscf, pycalphad, shap, captum, fasta2a
- [ ] T002 Create directory structure: src/physics/tiers/, src/physics/tiers/group_contribution/, src/physics/tiers/detailed/, src/physics/explainability/, src/generative/gan/, src/generative/diffusion/, src/regulatory/, src/mas/
- [ ] T003 [P] Create MatterGen Dockerfile and docker-compose service in docker-compose.yml for isolated MatterGen container (pinned torch==2.2.1, numpy<2.0)
- [ ] T004 [P] Download and store ECHA SVHC Candidate List CSV and CBAM emission factor defaults in src/regulatory/data/

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T005 Create simulation enums (MaterialDomain, SimulationTier, DetailedMethod, JobStatus, AccuracyLevel, etc.) in src/physics/enums.py
- [ ] T006 [P] Create SimulationJob SQLAlchemy model with all fields from data-model.md in src/models/simulation.py
- [ ] T007 [P] Create SimulationBackend SQLAlchemy model in src/models/simulation.py
- [ ] T008 [P] Create SimulationResult SQLAlchemy model in src/models/simulation.py
- [ ] T009 [P] Create SimulationCache SQLAlchemy model in src/models/simulation.py
- [ ] T010 [P] Create ExplainabilityReport SQLAlchemy model in src/models/simulation.py
- [ ] T011 [P] Create RegulatoryProfile SQLAlchemy model in src/models/regulatory.py
- [ ] T012 [P] Create GenerativeEngine, GenerationRequest, GeneratedCandidate SQLAlchemy models in src/models/generative.py
- [ ] T013 [P] Create SimulationAgent and AgentMessage SQLAlchemy models in src/models/agent.py
- [ ] T014 Generate Alembic migration for all new models: alembic revision --autogenerate -m "add simulation backend models"
- [ ] T015 Create BaseSimulationTier abstract class (async interface: validate, simulate, explain) in src/physics/tiers/base.py
- [ ] T016 [P] Create Pydantic schemas for simulation requests/responses in src/api/schemas/simulation.py
- [ ] T017 [P] Create Pydantic schemas for generation requests/responses in src/api/schemas/generation.py
- [ ] T018 [P] Create Pydantic schemas for agent endpoints in src/api/schemas/agent.py
- [ ] T019 Create SimulationDispatcher (tier selection, auto-cascade logic, composition hashing) in src/physics/dispatcher.py
- [ ] T020 Create SimulationCacheManager (get_or_compute, hash-based dedup, TTL) in src/physics/cache.py

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Run Material Property Simulations (Priority: P1) 🎯 MVP

**Goal**: Replace placeholder physics worker with real 3-tier simulation (PINNs → GC → LAMMPS/DFT/CALPHAD) across 4 material domains

**Independent Test**: Submit a polymer composition and receive physically computed density, Tg, elastic modulus within configured timeout via POST /api/v1/simulations/jobs

### Implementation for User Story 1

- [ ] T021 [P] [US1] Implement PINNs simulation tier using DeepXDE (PyTorch backend) with polymer PDE embeddings in src/physics/tiers/pinns.py — must complete <265ms, return property predictions with uncertainty
- [ ] T022 [P] [US1] Implement Van Krevelen group contribution method with published property tables and RDKit substructure matching in src/physics/tiers/group_contribution/van_krevelen.py
- [ ] T023 [P] [US1] Implement Bicerano group contribution method in src/physics/tiers/group_contribution/bicerano.py
- [ ] T024 [P] [US1] Implement alloy mixing rules (rule of mixtures, Vegard's law) in src/physics/tiers/group_contribution/mixing_rules.py
- [ ] T025 [P] [US1] Implement empirical oxide models for ceramics and inorganic correlations in src/physics/tiers/group_contribution/empirical.py
- [ ] T026 [P] [US1] Implement LAMMPS MD runner (job submission, input script generation, result parsing, async execution) in src/physics/tiers/detailed/lammps_runner.py
- [ ] T027 [P] [US1] Implement DFT runner using ASE + PySCF/GPAW calculators for inorganic property simulation in src/physics/tiers/detailed/dft_runner.py
- [ ] T028 [P] [US1] Implement CALPHAD runner using pycalphad (TDB file loading, equilibrium calculation, phase diagram) in src/physics/tiers/detailed/calphad_runner.py
- [ ] T029 [P] [US1] Implement thermochemical database runner for ceramics in src/physics/tiers/detailed/thermochem.py
- [ ] T030 [US1] Refactor existing src/physics/worker.py — replace placeholder _run_simulation with call to SimulationDispatcher, keep submit/get_status/wait_for_result interface, add tier parameter support
- [ ] T031 [US1] Implement auto-cascade logic in SimulationDispatcher: tier="auto" cascades PINNs → GC → detailed based on accuracy_level config in src/physics/dispatcher.py
- [ ] T032 [US1] Wire SimulationCacheManager into dispatcher — check cache before running, store results after completion, handle deduplication of concurrent identical requests in src/physics/cache.py
- [ ] T033 [US1] Implement simulation job lifecycle management (queued → running → completed/failed/timeout) with configurable per-job timeout and partial result return in src/physics/worker.py
- [ ] T034 [US1] Implement ML fallback — when simulation fails/unavailable, return ML-only predictions from existing PropertyPredictor with warning flag in src/physics/worker.py
- [ ] T035 [US1] Implement input validation (positive percentages, total ≈ 100%, recognized ingredients, valid material_domain) in src/physics/dispatcher.py
- [ ] T036 [US1] Create POST /api/v1/simulations/jobs endpoint per contracts/simulation-api.md in src/api/routes/simulations.py
- [ ] T037 [US1] Create GET /api/v1/simulations/jobs/{job_id} endpoint with full result, explainability, regulatory data in src/api/routes/simulations.py
- [ ] T038 [US1] Create GET /api/v1/simulations/jobs/{job_id}/cascade endpoint to trigger auto-cascade in src/api/routes/simulations.py
- [ ] T039 [US1] Register simulation routes in src/api/main.py and add simulation router prefix /api/v1/simulations
- [ ] T040 [US1] Add simulation runtime, resource usage, and outcome logging per FR-011 in src/physics/worker.py

**Checkpoint**: PINNs + GC + detailed simulation working for all 4 domains. Submit composition → get real physics results. This is the MVP.

---

## Phase 4: User Story 2 - Validate ML Predictions Against Simulations (Priority: P2)

**Goal**: Automatically compare ML predictions with simulation results per property, flag deviations >20%

**Independent Test**: Run both ML prediction and simulation for the same composition and receive comparison report showing deviation per property

### Implementation for User Story 2

- [ ] T041 [P] [US2] Add simulation_result_id, deviation_percent, deviation_flagged columns to existing CandidatePrediction model in src/models/session.py
- [ ] T042 [US2] Generate Alembic migration for CandidatePrediction schema changes
- [ ] T043 [US2] Implement comparison service (compute per-property deviation, flag threshold >20%, aggregate agreement score) in src/services/simulation_comparison.py
- [ ] T044 [US2] Create POST /api/v1/simulations/compare endpoint per contracts/simulation-api.md in src/api/routes/simulations.py
- [ ] T045 [US2] Wire comparison into discovery agent pipeline — after simulation completes, auto-compare with ML predictions and attach deviation metrics to candidates in src/agents/discoverer.py
- [ ] T046 [US2] Wire comparison into optimizer agent pipeline in src/agents/optimizer.py

**Checkpoint**: Every candidate shows both ML and simulation values with deviation metric. Deviations >20% flagged.

---

## Phase 5: User Story 4 - Generate Candidate Compositions via Generative AI (Priority: P2)

**Goal**: GAN engine generates 4000 candidates/2min, Diffusion model refines top candidates, all auto-validated through simulation pipeline

**Independent Test**: Request candidate generation with target property profile → receive generated compositions with simulation validation results and provenance tracking

### Implementation for User Story 4

- [ ] T047 [P] [US4] Implement WGAN-GP model architecture (generator + critic networks) for compositional data in src/generative/gan/model.py
- [ ] T048 [P] [US4] Implement GAN training loop with gradient penalty, training data from existing formulations in src/generative/gan/trainer.py
- [ ] T049 [US4] Implement batch candidate generator (generate N candidates from trained GAN, validate compositions, target 4000/2min throughput) in src/generative/gan/generator.py
- [ ] T050 [US4] Implement MatterGen HTTP client (send refinement requests to isolated container, parse results) in src/generative/diffusion/client.py
- [ ] T051 [US4] Implement Diffusion refinement pipeline (select top GAN candidates, submit to MatterGen, map back to composition format) in src/generative/diffusion/refiner.py
- [ ] T052 [US4] Implement GenerativeEngine orchestrator (dispatch to GAN or Diffusion, auto-route results to simulation pipeline, track provenance) in src/generative/engine.py
- [ ] T053 [US4] Add provenance column (human_proposed/gan_generated/diffusion_refined) and generation_request_id FK to DiscoverySessionCandidate model in src/models/session.py
- [ ] T054 [US4] Generate Alembic migration for DiscoverySessionCandidate provenance changes
- [ ] T055 [US4] Create POST /api/v1/generation/requests endpoint per contracts/simulation-api.md in src/api/routes/generation.py
- [ ] T056 [US4] Create GET /api/v1/generation/requests/{request_id} endpoint with candidates and status in src/api/routes/generation.py
- [ ] T057 [US4] Create POST /api/v1/generation/refine endpoint for Diffusion refinement in src/api/routes/generation.py
- [ ] T058 [US4] Register generation routes in src/api/main.py with prefix /api/v1/generation

**Checkpoint**: Generate candidates via GAN, refine via Diffusion, auto-validate through simulation. Each candidate tracked with provenance.

---

## Phase 6: User Story 3 - Configure Simulation Parameters (Priority: P3)

**Goal**: Admins configure simulation backends (solver type, accuracy level, resource limits) per property type or domain

**Independent Test**: Change backend config via API → observe subsequent simulation jobs use updated parameters

### Implementation for User Story 3

- [ ] T059 [US3] Implement simulation backend configuration service (CRUD for SimulationBackend, validate configs, default seeding for all 4 domains × 3 tiers) in src/services/simulation_config.py
- [ ] T060 [US3] Seed default SimulationBackend configurations (12 backends: 4 domains × 3 tiers) with sensible defaults in src/services/simulation_config.py
- [ ] T061 [US3] Create GET /api/v1/simulations/backends endpoint to list configured backends in src/api/routes/simulations.py
- [ ] T062 [US3] Create PUT /api/v1/simulations/backends/{backend_id} endpoint to update backend config in src/api/routes/simulations.py
- [ ] T063 [US3] Wire SimulationDispatcher to read live backend configs from DB (accuracy_level, timeout, concurrent limits) instead of hardcoded values in src/physics/dispatcher.py

**Checkpoint**: Admins can view and update simulation backend configurations. Changes take effect on next simulation job.

---

## Phase 7: XAI Explainability (Cross-Cutting)

**Purpose**: Full XAI across all tiers per FR-012

- [ ] T064 [P] Implement SHAP/Captum explainer for PINNs tier (IntegratedGradients for PyTorch model, feature importance per input) in src/physics/explainability/shap_explainer.py
- [ ] T065 [P] Implement equation traceability for GC tier (map structural group contributions → property value chain, log formula used) in src/physics/explainability/equation_tracer.py
- [ ] T066 [P] Implement convergence analysis for detailed tier (energy/force convergence curves, iteration count, final accuracy) in src/physics/explainability/convergence.py
- [ ] T067 Wire explainability into each tier's simulate() method — PINNs calls shap_explainer, GC calls equation_tracer, detailed calls convergence analyzer in src/physics/tiers/base.py
- [ ] T068 Include explainability data in SimulationResult and API response per contracts/simulation-api.md in src/api/routes/simulations.py

---

## Phase 8: Regulatory Compliance (Cross-Cutting)

**Purpose**: REACH 2.0, CBAM, DPP signals embedded in every simulation result per FR-015/FR-016

- [ ] T069 [P] Implement REACH 2.0 SVHC checker (load ECHA CSV, lookup ingredients by CAS number, flag SVHC/restricted/Annex XVII) in src/regulatory/reach.py
- [ ] T070 [P] Implement CBAM carbon footprint estimator (load emission factors, compute kg CO2e per kg material from composition) in src/regulatory/cbam.py
- [ ] T071 [P] Implement Digital Product Passport readiness scorer (score 0-100 based on data completeness, traceability, regulatory coverage) in src/regulatory/dpp.py
- [ ] T072 Implement regulatory knowledge base manager (load/update SVHC lists and emission factors independently of simulation engine) in src/regulatory/knowledge_base.py
- [ ] T073 Wire regulatory profile generation into simulation result pipeline — after simulation completes, auto-compute REACH+CBAM+DPP and attach to result in src/physics/worker.py
- [ ] T074 Include regulatory data in simulation API response per contracts/simulation-api.md in src/api/routes/simulations.py

---

## Phase 9: Multi-Agent System (Cross-Cutting)

**Purpose**: 5 autonomous agent types with A2A protocols per FR-017/FR-018

- [ ] T075 [P] Implement A2A protocol base using FastA2A (Agent Card generation, structured message passing, SSE streaming) in src/mas/a2a.py
- [ ] T076 [P] Implement agent registry (register/discover/heartbeat for all 5 agent types) in src/mas/registry.py
- [ ] T077 [P] Implement Orchestrator agent (task decomposition, assign to specialist agents, manage workflow) in src/mas/orchestrator.py
- [ ] T078 [P] Implement Scientist agent (select simulation method based on domain/accuracy, steer generative models, retrieve literature via RAG) in src/mas/scientist.py
- [ ] T079 [P] Implement Engineer agent (execute simulations via dispatcher, manage tier selection, report results) in src/mas/engineer.py
- [ ] T080 [P] Implement Analyst agent (validate results, run Bayesian optimization on candidates, perform cross-tier comparison) in src/mas/analyst.py
- [ ] T081 [P] Implement Executor agent (stub interface for self-driving lab integration, accept/report physical test results) in src/mas/executor.py
- [ ] T082 Create GET /api/v1/agents endpoint to list registered MAS agents in src/api/routes/agents.py
- [ ] T083 Create GET /api/v1/agents/{agent_id}/card endpoint returning A2A Agent Card in src/api/routes/agents.py
- [ ] T084 Register agent routes in src/api/main.py with prefix /api/v1/agents
- [ ] T085 Wire Orchestrator agent as entry point for simulation requests — receive job, decompose to Scientist → Engineer → Analyst flow in src/mas/orchestrator.py

**Checkpoint**: 5 MAS agents registered, discoverable via A2A Agent Cards, orchestrating simulation pipeline.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Final integration, validation, and hardening

- [ ] T086 Seed initial PINNs model weights (pre-trained on polymer property data) in src/physics/tiers/pinns.py
- [ ] T087 [P] Wire GAN training into make target: `make train-gan` using existing formulation data in Makefile
- [ ] T088 [P] Add simulation health check endpoint (check all backends available) in src/api/routes/health.py
- [ ] T089 Run quickstart.md smoke test scenarios and fix any failures
- [ ] T090 Add concurrent job limiting (max 10 per SC-003) and queue management in src/physics/worker.py
- [ ] T091 Performance validation: verify PINNs <265ms p99, GC <10s p99, GAN 4000/2min throughput

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational - this is the MVP
- **US2 (Phase 4)**: Depends on Foundational + US1 (needs simulation results to compare against ML)
- **US4 (Phase 5)**: Depends on Foundational + US1 (needs simulation pipeline for candidate validation)
- **US3 (Phase 6)**: Depends on Foundational + US1 (needs backends to exist before configuring)
- **XAI (Phase 7)**: Depends on US1 (needs working tiers to add explainability)
- **Regulatory (Phase 8)**: Depends on Foundational (needs models) - can parallel with US1
- **MAS (Phase 9)**: Depends on US1 (needs working simulation pipeline for agents to orchestrate)
- **Polish (Phase 10)**: Depends on all previous phases

### User Story Dependencies

- **US1 (P1)**: Can start after Foundational - No dependencies on other stories - **MVP**
- **US2 (P2)**: Depends on US1 (needs simulation results to compare)
- **US4 (P2)**: Depends on US1 (needs simulation pipeline for validation)
- **US3 (P3)**: Depends on US1 (needs backends to exist)

### Within Each User Story

- Models before services
- Services before endpoints
- Core implementation before integration
- Tier implementations (T021-T029) can all run in parallel

### Parallel Opportunities

- All T006-T013 (DB models) can run in parallel
- All T016-T018 (Pydantic schemas) can run in parallel
- All T021-T029 (tier implementations) can run in parallel — each is a separate file with no cross-dependencies
- T047-T048 (GAN model + trainer) can run in parallel
- T064-T066 (XAI explainers) can run in parallel
- T069-T071 (regulatory checkers) can run in parallel
- T075-T081 (MAS agents) can run in parallel
- US2 and US4 can run in parallel after US1 completes

---

## Parallel Example: User Story 1

```bash
# Launch all tier implementations together (9 parallel tasks):
Task: "Implement PINNs tier in src/physics/tiers/pinns.py"
Task: "Implement Van Krevelen GC in src/physics/tiers/group_contribution/van_krevelen.py"
Task: "Implement Bicerano GC in src/physics/tiers/group_contribution/bicerano.py"
Task: "Implement mixing rules in src/physics/tiers/group_contribution/mixing_rules.py"
Task: "Implement empirical models in src/physics/tiers/group_contribution/empirical.py"
Task: "Implement LAMMPS runner in src/physics/tiers/detailed/lammps_runner.py"
Task: "Implement DFT runner in src/physics/tiers/detailed/dft_runner.py"
Task: "Implement CALPHAD runner in src/physics/tiers/detailed/calphad_runner.py"
Task: "Implement thermochem runner in src/physics/tiers/detailed/thermochem.py"

# Then sequential integration:
Task: "Refactor worker.py to use dispatcher"
Task: "Wire cache into dispatcher"
Task: "Create API endpoints"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T004)
2. Complete Phase 2: Foundational (T005-T020)
3. Complete Phase 3: User Story 1 (T021-T040)
4. **STOP and VALIDATE**: Submit a polymer composition → get real PINNs + GC + LAMMPS results
5. Deploy/demo if ready

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. Add US1 → Real simulations working → **MVP!**
3. Add US2 → ML vs simulation comparison → Trust building
4. Add US4 → Generative candidates → Autonomous discovery
5. Add US3 → Admin configuration → Operational control
6. Add XAI + Regulatory + MAS → Full AMD 2035 alignment
7. Polish → Production readiness

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- MatterGen container must be built and running before US4 Diffusion tasks
- GPAW may require conda for system-level libxc dependency
