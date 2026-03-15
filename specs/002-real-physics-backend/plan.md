# Implementation Plan: Real Physics Simulation Backend

**Branch**: `002-real-physics-backend` | **Date**: 2026-03-14 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/002-real-physics-backend/spec.md`

## Summary

Replace the placeholder physics simulation worker with a full AMD 2035-aligned simulation backend featuring: 3-tier simulation (PINNs → Group Contribution → LAMMPS/DFT/CALPHAD), dual generative candidate engine (GANs + Diffusion), XAI explainability (SHAP/Captum + equation traceability), regulatory compliance signals (REACH 2.0, CBAM, DPP), and a Multi-Agent System with 5 agent types communicating via A2A protocols. Covers 4 material domains: polymers, inorganics, alloys, ceramics.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI, SQLAlchemy[asyncio], DeepXDE (PINNs), RDKit (GC), lammps, ASE+PySCF+GPAW (DFT), pycalphad, PyTorch (GANs), SHAP+Captum (XAI), FastA2A (A2A protocols)
**Storage**: PostgreSQL 16 (pgvector) + Redis 7 (cache/queues)
**Testing**: pytest + pytest-asyncio + httpx
**Target Platform**: Linux server (Docker), macOS dev
**Project Type**: Web service (FastAPI backend)
**Performance Goals**: PINNs <265ms p99, GC <10s p99, LAMMPS <30min p95, GANs 4000 candidates/2min
**Constraints**: CPU-only simulation (no GPU requirement), single-machine deployment, open-source tools only
**Scale/Scope**: 10 concurrent simulation jobs, 4 material domains, 5 MAS agent types

## Constitution Check

*No constitution file found. Proceeding without gate checks.*

## Project Structure

### Documentation (this feature)

```text
specs/002-real-physics-backend/
├── plan.md              # This file
├── spec.md              # Feature specification
├── research.md          # Technology decisions (Phase 0)
├── data-model.md        # Entity definitions (Phase 1)
├── quickstart.md        # Verification scenarios (Phase 1)
├── contracts/
│   └── simulation-api.md  # API contracts (Phase 1)
├── checklists/
│   └── requirements.md    # Spec quality checklist
└── tasks.md             # Task list (Phase 2 - /speckit.tasks)
```

### Source Code (repository root)

```text
src/
├── physics/                    # Simulation engine (REPLACE existing placeholder)
│   ├── __init__.py
│   ├── worker.py              # SimulationWorker (refactored, real backends)
│   ├── dispatcher.py          # Tier selection & auto-cascade logic
│   ├── cache.py               # SimulationCache (composition hash dedup)
│   ├── tiers/
│   │   ├── __init__.py
│   │   ├── base.py            # BaseSimulationTier (abstract interface)
│   │   ├── pinns.py           # PINNs tier (DeepXDE, <265ms)
│   │   ├── group_contribution/
│   │   │   ├── __init__.py
│   │   │   ├── base.py        # GC base with property tables
│   │   │   ├── van_krevelen.py # Van Krevelen method (polymers)
│   │   │   ├── bicerano.py    # Bicerano method (polymers)
│   │   │   ├── mixing_rules.py # Alloy mixing rules
│   │   │   └── empirical.py   # Empirical models (ceramics, inorganics)
│   │   └── detailed/
│   │       ├── __init__.py
│   │       ├── lammps_runner.py   # LAMMPS MD (polymers)
│   │       ├── dft_runner.py      # DFT via ASE+PySCF/GPAW (inorganics)
│   │       ├── calphad_runner.py  # pycalphad (alloys)
│   │       └── thermochem.py      # Thermochemical DB (ceramics)
│   └── explainability/
│       ├── __init__.py
│       ├── shap_explainer.py  # SHAP/Captum for PINNs
│       ├── equation_tracer.py # GC equation traceability
│       └── convergence.py     # Detailed tier convergence analysis
├── generative/                 # Candidate generation engine (NEW)
│   ├── __init__.py
│   ├── engine.py              # GenerativeEngine orchestrator
│   ├── gan/
│   │   ├── __init__.py
│   │   ├── model.py           # WGAN-GP architecture (PyTorch)
│   │   ├── trainer.py         # GAN training loop
│   │   └── generator.py       # Batch candidate generation
│   └── diffusion/
│       ├── __init__.py
│       ├── client.py          # MatterGen container client
│       └── refiner.py         # Candidate refinement pipeline
├── regulatory/                 # Regulatory compliance (NEW)
│   ├── __init__.py
│   ├── reach.py               # REACH 2.0 SVHC checker
│   ├── cbam.py                # CBAM carbon footprint estimator
│   ├── dpp.py                 # Digital Product Passport scorer
│   └── knowledge_base.py     # Regulatory data management
├── mas/                        # Multi-Agent System (NEW)
│   ├── __init__.py
│   ├── registry.py            # Agent registration & discovery
│   ├── a2a.py                 # A2A protocol implementation (FastA2A)
│   ├── orchestrator.py        # Orchestrator agent
│   ├── scientist.py           # Scientist agent (method selection, RAG)
│   ├── engineer.py            # Engineer agent (simulation execution)
│   ├── analyst.py             # Analyst agent (validation, Bayesian opt)
│   └── executor.py            # Executor agent (lab interface stub)
├── models/                     # Database models (EXTEND existing)
│   ├── simulation.py          # SimulationJob, SimulationResult, SimulationBackend, etc.
│   ├── generative.py          # GenerativeEngine, GenerationRequest, GeneratedCandidate
│   ├── regulatory.py          # RegulatoryProfile (NEW - distinct from screening/)
│   └── agent.py               # SimulationAgent, AgentMessage
├── api/routes/                 # API endpoints (EXTEND existing)
│   ├── simulations.py         # /api/v1/simulations/* endpoints
│   ├── generation.py          # /api/v1/generation/* endpoints
│   └── agents.py              # /api/v1/agents/* endpoints
├── api/schemas/                # Pydantic schemas (EXTEND existing)
│   ├── simulation.py          # Simulation request/response schemas
│   ├── generation.py          # Generation request/response schemas
│   └── agent.py               # Agent schemas
└── [existing code unchanged]

tests/
├── unit/
│   ├── test_pinns.py
│   ├── test_group_contribution.py
│   ├── test_dispatcher.py
│   ├── test_cache.py
│   ├── test_gan.py
│   ├── test_regulatory.py
│   └── test_explainability.py
├── integration/
│   ├── test_simulation_pipeline.py
│   ├── test_generation_pipeline.py
│   ├── test_mas_coordination.py
│   └── test_api_simulations.py
└── contract/
    └── test_simulation_api.py
```

**Structure Decision**: Extends the existing `src/` single-project structure. New top-level modules: `physics/tiers/`, `generative/`, `regulatory/`, `mas/`. Existing `physics/worker.py` is refactored (not replaced) to delegate to the new tier system. MatterGen runs in an isolated Docker container accessed via HTTP client.

## Dependency Additions

```toml
# pyproject.toml additions
# --- Physics Simulation ---
"deepxde>=1.13.0",           # PINNs framework (PyTorch backend)
"rdkit>=2024.3.1",           # Substructure matching for GC methods
"lammps>=2024.8.29",         # LAMMPS molecular dynamics
"pylammpsmpi>=0.2.0",        # Parallel LAMMPS control
"ase>=3.27.0",               # Atomic Simulation Environment
"pyscf>=2.12.0",             # Molecular DFT
"pycalphad>=0.11.0",         # CALPHAD thermodynamics
# --- XAI ---
"shap>=0.51.0",              # SHAP feature importance
"captum>=0.8.0",             # PyTorch-native interpretability
# --- A2A Agents ---
"fasta2a>=0.6.0",            # A2A protocol (Pydantic/Starlette)
```

Note: GPAW (`gpaw>=25.7.0`) requires system-level libxc — install separately or via conda. MatterGen runs in isolated container (not in main venv).

## Complexity Tracking

| Aspect | Decision | Rationale |
|--------|----------|-----------|
| MatterGen isolation | Separate Docker container | Pins torch==2.2.1, numpy<2.0 — incompatible with main stack |
| 5 MAS agents | FastA2A microservices | A2A protocol requires independent endpoints per agent |
| 4 material domains × 3 tiers | Strategy pattern per domain | Each domain has unique physics; no shared abstraction possible |
