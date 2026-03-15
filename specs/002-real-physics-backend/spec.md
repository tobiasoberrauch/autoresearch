# Feature Specification: Real Physics Simulation Backend

**Feature Branch**: `002-real-physics-backend`
**Created**: 2026-03-14
**Status**: Draft
**Input**: User description: "bitte echtes backend erstellen, konfigurieren und anbinden"

## Clarifications

### Session 2026-03-14

- Q: Simulation fidelity level? → A: Hybrid — Group Contribution methods (Van Krevelen, Bicerano) as fast screening tier (seconds), with optional LAMMPS molecular dynamics upgrade for top candidates (minutes). Both tiers available, system auto-selects based on configuration.
- Q: Agent pipeline integration model? → A: Hybrid — Group Contribution tier runs synchronously within the agent pipeline (seconds), LAMMPS tier runs asynchronously in the background. Agent delivers immediate GC-based results; LAMMPS results enrich the session when complete.
- Q: Material domain scope? → A: All domains — Polymers/elastomers, inorganics, alloys, and ceramics. Each domain requires its own simulation backend: Group Contribution + LAMMPS for polymers, DFT for inorganics, CALPHAD for alloys, empirical models for ceramics.
- Q: Should PINNs be a simulation tier? → A: Yes — 3-tier architecture: PINNs (<265ms, physics-constrained ML) as ultra-fast pre-screening, Group Contribution (seconds) as standard analytical screening, LAMMPS/DFT/CALPHAD (minutes) as detailed validation. System auto-cascades by accuracy need.
- Q: Should simulation results include XAI explainability? → A: Yes, full XAI across all tiers — SHAP/LIME feature importance for PINNs predictions, equation traceability (input→output chain) for Group Contribution, trajectory/convergence analysis for LAMMPS/DFT/CALPHAD. Aligned with AMD 2035 Governance layer and EU AI Act compliance.
- Q: Should this feature include generative candidate engine hooks? → A: Yes, include the generative engine — GANs (4000 candidates/2min, speed-optimized) + Diffusion models like MatterGen (15x closer to energy minimum, precision-optimized) as candidate source. Simulation pipeline validates generated candidates. Dual system: GANs for broad exploration, Diffusion for targeted refinement.
- Q: Should simulation results include regulatory compliance signals? → A: Yes, embed directly — each simulation result includes REACH 2.0 substance restriction flags, CBAM carbon footprint estimate, and Digital Product Passport readiness score. Shift-Left compliance: catch regulatory risks before physical testing.
- Q: Should this feature adopt MAS (Multi-Agent System) architecture? → A: Yes, full MAS — 5 autonomous agent types: Orchestrator (task decomposition, A2A protocols), Scientist (RAG, literature, GAN steering), Engineer (DFT, simulation execution, digital twins), Analyst (Bayesian optimization, result validation), Executor (lab integration, robotics interface). Agents coordinate via A2A protocols per AMD 2035 Hyper-Agentic Core.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run Material Property Simulations (Priority: P1)

As an R&D engineer, I want the system to run real physics-based simulations for candidate material compositions, so that I get physically grounded property predictions beyond ML-only estimates.

The current physics simulation worker returns placeholder values. Without real simulations, the system relies entirely on ML predictions which lack physical grounding — especially for novel compositions outside the training data distribution.

**Why this priority**: Core value proposition — without real simulations, the "physics simulation" feature is non-functional. This is the foundational capability everything else builds on.

**Independent Test**: Can be tested by submitting a composition to the simulation endpoint and receiving physically computed property values (density, glass transition temperature, elastic modulus) within the configured timeout.

**Acceptance Scenarios**:

1. **Given** a material composition with known ingredient ratios, **When** I submit a simulation job, **Then** the system first returns Group Contribution results (within seconds) and optionally upgrades to LAMMPS molecular dynamics for higher fidelity.
2. **Given** a simulation job is running, **When** I query its status, **Then** I see real-time progress (queued, running, completed, or failed with reason) and which tier (fast/detailed) is active.
3. **Given** a simulation exceeds the timeout, **When** the timeout is reached, **Then** the system returns any partial results and the agent pipeline falls back to ML-only predictions with a warning.

---

### User Story 2 - Validate ML Predictions Against Simulations (Priority: P2)

As an R&D engineer, I want the system to automatically compare ML predictions with simulation results for the same composition, so that I can assess prediction confidence and identify where the ML model needs retraining.

**Why this priority**: Cross-validation between ML and physics builds trust in the system's recommendations and identifies model drift or extrapolation errors.

**Independent Test**: Can be tested by running both ML prediction and simulation for the same composition and receiving a comparison report showing agreement/disagreement per property.

**Acceptance Scenarios**:

1. **Given** a composition with both ML predictions and simulation results, **When** the discovery agent completes, **Then** each candidate shows both values with a deviation metric.
2. **Given** ML and simulation results disagree by more than 20%, **When** results are presented, **Then** the candidate is flagged with a confidence warning.

---

### User Story 3 - Configure Simulation Parameters (Priority: P3)

As a system administrator, I want to configure simulation backends (solver type, accuracy level, resource limits) per property type or application domain, so that the system balances accuracy against computation time.

**Why this priority**: Different properties require different simulation approaches (molecular dynamics for thermal properties, continuum methods for mechanical properties). Configurability prevents one-size-fits-all bottlenecks.

**Independent Test**: Can be tested by changing simulation configuration and observing that subsequent jobs use the updated parameters.

**Acceptance Scenarios**:

1. **Given** simulation configuration specifies accuracy level "high" for thermal properties, **When** a thermal simulation runs, **Then** the system runs LAMMPS molecular dynamics instead of Group Contribution alone.
2. **Given** configuration limits simulation resources to a maximum wall-clock time, **When** a simulation would exceed that limit, **Then** the job terminates gracefully and returns best available results.

---

### User Story 4 - Generate Candidate Compositions via Generative AI (Priority: P2)

As an R&D engineer, I want the system to generate novel candidate material compositions using generative AI (GANs for breadth, Diffusion models for precision), so that the simulation pipeline validates physically plausible candidates beyond human intuition.

**Why this priority**: The AMD 2035 Blueprint's Hyper-Agentic Core relies on generative models to explore vast composition spaces. Without generative candidates, the system only validates human-proposed compositions, missing the autonomous discovery value.

**Independent Test**: Can be tested by requesting candidate generation for a target property profile and receiving generated compositions with their simulation validation results.

**Acceptance Scenarios**:

1. **Given** a target property profile (e.g., tensile strength >20 MPa, shore hardness 60-70A), **When** I request candidate generation, **Then** the GAN engine produces candidate compositions (up to 4000/2min) that are automatically fed into the simulation pipeline for validation.
2. **Given** top candidates from GAN screening, **When** precision refinement is requested, **Then** the Diffusion model (MatterGen-style) refines selected candidates toward energy-minimum stable compositions.
3. **Given** generated candidates with simulation results, **When** results are presented, **Then** each candidate shows its generation source (GAN/Diffusion), simulation tier used, and property predictions with explainability.

---

### Edge Cases

- What happens when a simulation backend is unavailable or crashes mid-run? System falls back to ML-only predictions with a warning.
- How does the system handle compositions with ingredients not in the simulation parameter library? Group Contribution methods use generic structural group estimates; LAMMPS tier fails gracefully with a descriptive error listing unsupported ingredients; ML fallback activates.
- What happens when two simulation jobs for the same composition are submitted concurrently? The system deduplicates and returns the same result to both requestors.
- What happens when a composition violates physical constraints (negative percentages, >100% total)? Input validation rejects the job before simulation starts.
- How does the system behave when simulation output disk space is exhausted? Job fails with resource error; cached results remain available.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST execute physics-based property simulations for submitted material compositions and return numerical results with units. The PINNs tier and Group Contribution tier MUST run synchronously within the agent pipeline; the detailed tier (LAMMPS/DFT/CALPHAD) MUST run asynchronously and enrich session results upon completion.
- **FR-002**: System MUST provide a three-tier simulation architecture per material domain: (Tier 1) PINNs — physics-informed neural networks embedding domain PDEs for ultra-fast pre-screening (<265ms), (Tier 2) analytical methods completing in seconds, (Tier 3) detailed simulation completing in minutes. Supported domains and their backends: (1) Polymers/Elastomers: PINNs + Group Contribution (Van Krevelen/Bicerano) + LAMMPS molecular dynamics, (2) Inorganics: PINNs + empirical correlations + DFT, (3) Alloys: PINNs + mixing rules + CALPHAD thermodynamic modeling, (4) Ceramics: PINNs + empirical oxide models + thermochemical databases. The system auto-cascades from Tier 1 → Tier 2 → Tier 3 based on configured accuracy requirements.
- **FR-003**: System MUST track simulation job lifecycle with states: queued, running, completed, failed, and timeout.
- **FR-004**: System MUST enforce a configurable per-job timeout (default: 30 minutes) and return partial results when timeout is reached.
- **FR-005**: System MUST fall back gracefully to ML-only predictions when simulation fails or is unavailable, with a clear warning to the user.
- **FR-006**: System MUST deduplicate concurrent simulation requests for identical compositions, returning the same result to all requestors.
- **FR-007**: System MUST cache simulation results for previously computed compositions to avoid redundant computation.
- **FR-008**: System MUST validate input compositions before simulation (positive percentages, total within tolerance of 100%, recognized ingredients).
- **FR-009**: System MUST provide a comparison between ML-predicted and simulated values for each property, flagging deviations above a configurable threshold (default: 20%).
- **FR-010**: System MUST allow configuration of simulation parameters (solver type, accuracy level, resource limits) per property type.
- **FR-011**: System MUST log simulation runtime, resource usage, and outcomes for monitoring and capacity planning.
- **FR-012**: System MUST provide explainability metadata for every simulation result: SHAP/LIME feature importance for PINNs predictions, equation traceability (structural group contributions → property value chain) for Group Contribution, and convergence/trajectory analysis for detailed-tier simulations (LAMMPS/DFT/CALPHAD). Explainability output MUST be sufficient for EU AI Act compliance reporting.
- **FR-013**: System MUST provide a dual generative candidate engine: GANs for high-throughput exploration (target: 4000 candidates per 2 minutes) and Diffusion models (MatterGen-style) for precision refinement of top candidates (targeting compositions 15x closer to energy minimum). Generated candidates MUST be automatically routed to the simulation pipeline for validation.
- **FR-014**: System MUST track the provenance of each candidate — whether human-proposed, GAN-generated, or Diffusion-refined — and carry this metadata through the simulation and comparison pipeline.
- **FR-015**: System MUST enrich every simulation result with regulatory compliance signals: (1) REACH 2.0 substance restriction flags per ingredient, (2) CBAM carbon footprint estimate for the composition, (3) Digital Product Passport readiness score. Non-compliant candidates MUST be flagged before physical testing is recommended.
- **FR-016**: System MUST maintain a regulatory knowledge base (REACH 2.0 SVHC list, CBAM emission factors) that can be updated independently of the simulation engine.
- **FR-017**: System MUST implement a Multi-Agent System (MAS) with 5 specialized agent types coordinating the simulation pipeline: (1) Orchestrator-Agent — decomposes simulation requests, assigns to specialist agents, manages A2A protocols; (2) Scientist-Agent — selects simulation methods, steers generative models, retrieves literature context via RAG; (3) Engineer-Agent — executes simulations (PINNs/GC/LAMMPS/DFT/CALPHAD), manages digital twin interfaces; (4) Analyst-Agent — validates results, runs Bayesian optimization, performs cross-tier comparison; (5) Executor-Agent — interfaces with self-driving labs and robotics for physical validation (initially as integration point, actual lab control out of scope).
- **FR-018**: Agents MUST communicate via Agent-to-Agent (A2A) protocols with structured message passing, enabling parallel execution and task handoff between specialist agents.

### Key Entities

- **SimulationJob**: Represents a single simulation run — tracks composition input, requested properties, current status, simulation tier (fast/detailed), results, runtime metrics, and the simulation method used.
- **SimulationBackend**: A configured simulation engine with its material domain (polymer, inorganic, alloy, ceramic), simulation type (group_contribution, molecular_dynamics, dft, calphad, empirical), supported property types, accuracy settings, and resource limits.
- **SimulationResult**: The output of a completed simulation — property values with units, confidence metrics, simulation tier, method metadata, and explainability data (SHAP/LIME importance scores for PINNs, equation traceability for GC, convergence analysis for detailed tier).
- **SimulationCache**: Stores results keyed by composition hash to enable deduplication and avoid redundant computation.
- **GenerativeEngine**: A candidate generation system with dual modes — GAN (high-throughput exploration) and Diffusion (precision refinement). Tracks generation parameters, candidate provenance, and throughput metrics.
- **CandidateProvenance**: Metadata tracking the origin of each candidate (human-proposed, GAN-generated, Diffusion-refined) and its journey through the simulation pipeline.
- **RegulatoryProfile**: Compliance assessment per candidate — REACH 2.0 substance flags (per ingredient SVHC status), CBAM carbon footprint estimate (kg CO2e per kg material), and Digital Product Passport readiness score (0-100).
- **SimulationAgent**: A specialized autonomous agent in the MAS — one of 5 types (Orchestrator, Scientist, Engineer, Analyst, Executor) with defined capabilities, A2A communication protocols, and task responsibilities within the simulation pipeline.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: PINNs tier completes within 265ms for 99% of requests. Analytical tier (Group Contribution) completes within 10 seconds for 99% of requests. Detailed tier (LAMMPS/DFT/CALPHAD) completes within 30 minutes for 95% of requests.
- **SC-002**: Simulated property values for well-characterized materials fall within 15% of published experimental data.
- **SC-003**: The system handles at least 10 concurrent simulation jobs without degradation.
- **SC-004**: When simulations are unavailable, the system continues to return ML-based results within 5 seconds with no user-visible errors.
- **SC-005**: Duplicate simulation requests for identical compositions are detected and deduplicated, reducing redundant computation by at least 80%.
- **SC-006**: R&D engineers can see simulation vs. ML comparison for every candidate, improving decision confidence.
- **SC-007**: GAN engine generates at least 4000 candidate compositions within 2 minutes for a given target property profile.
- **SC-008**: Every simulation result includes explainability metadata sufficient for regulatory audit (EU AI Act compliance).
- **SC-009**: Every candidate includes regulatory compliance signals (REACH 2.0, CBAM, DPP readiness) before physical testing is recommended. Non-compliant candidates are flagged within the simulation result.
- **SC-010**: The MAS orchestrates simulation workflows across 5 agent types with A2A protocols, enabling parallel agent execution and reducing end-to-end pipeline latency by at least 30% compared to sequential processing.

## Assumptions

- The simulation backends will run on the same machine or network as the API server (no cross-datacenter latency).
- Open-source simulation tools are acceptable; no commercial solver licenses are required.
- Force field parameters (polymers), pseudopotentials (DFT/inorganics), and thermodynamic databases (CALPHAD/alloys) for common ingredients are available from public sources.
- Simulation accuracy is "engineering grade" — suitable for screening candidates, not for replacing final laboratory testing.
- The system does not need GPU-accelerated simulation at this stage; CPU-based simulation is sufficient for the screening use case.

## Scope Boundaries

**In scope**:

- Three-tier simulation across 4 material domains: Polymers (PINNs + GC + LAMMPS), Inorganics (PINNs + empirical + DFT), Alloys (PINNs + mixing rules + CALPHAD), Ceramics (PINNs + empirical + thermochemical)
- Dual generative candidate engine (GANs for exploration + Diffusion for precision refinement)
- Job lifecycle management (submit, monitor, cancel, timeout)
- Result caching and deduplication
- ML vs. simulation comparison
- XAI explainability per tier (SHAP/LIME, equation traceability, convergence analysis)
- Candidate provenance tracking (human, GAN, Diffusion)
- Regulatory compliance signals (REACH 2.0, CBAM, Digital Product Passport) embedded in results
- Multi-Agent System (MAS) with 5 agent types (Orchestrator/Scientist/Engineer/Analyst/Executor) and A2A protocols
- Configuration of simulation parameters per property type

**Out of scope**:

- Training or improving ML models based on simulation data (separate feature)
- GPU-accelerated or distributed simulation clusters
- Commercial solver integration (ANSYS, COMSOL, etc.)
- Visualization of simulation results (3D meshes, trajectories)
- Finite Element Analysis (CalculiX/OpenFOAM) for component-level simulation
- Actual self-driving lab control / robotics hardware integration (Executor-Agent provides the interface only)
- Blockchain-based IP protection (AMD blueprint Governance layer — separate feature)
