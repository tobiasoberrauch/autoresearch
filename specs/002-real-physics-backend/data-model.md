# Data Model: Real Physics Simulation Backend

**Feature**: 002-real-physics-backend
**Date**: 2026-03-14

## Entity Relationship Diagram

```
DiscoverySession 1──N SimulationJob N──1 SimulationBackend
       │                    │
       │                    ├──1 SimulationResult
       │                    │        ├──1 ExplainabilityReport
       │                    │        └──1 RegulatoryProfile
       │                    │
       │                    └──1 CandidateProvenance
       │
       └──N GenerationRequest 1──N GeneratedCandidate
                                        │
                                        └──1 SimulationJob
```

## New Entities

### SimulationJob

Tracks a single simulation run through its lifecycle.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| session_id | UUID | FK → discovery_sessions.id, nullable | Links to discovery session if triggered by agent |
| composition_hash | String(64) | NOT NULL, INDEX | SHA-256 of normalized composition for deduplication |
| composition | JSONB | NOT NULL | `{"ingredient_name": percentage, ...}` |
| material_domain | Enum | NOT NULL | `polymer`, `inorganic`, `alloy`, `ceramic` |
| requested_properties | JSONB | NOT NULL | `["density", "tg", "elastic_modulus", ...]` |
| tier | Enum | NOT NULL | `pinns`, `group_contribution`, `detailed` |
| detailed_method | Enum | nullable | `lammps`, `dft`, `calphad`, `empirical` (only for tier=detailed) |
| status | Enum | NOT NULL, default=queued | `queued`, `running`, `completed`, `failed`, `timeout` |
| priority | Integer | NOT NULL, default=0 | Higher = more urgent |
| timeout_seconds | Integer | NOT NULL, default=1800 | Per-job timeout |
| started_at | DateTime(tz) | nullable | |
| completed_at | DateTime(tz) | nullable | |
| runtime_ms | Integer | nullable | Wall-clock time in milliseconds |
| error_message | Text | nullable | Populated on failure |
| created_at | DateTime(tz) | NOT NULL, server_default=now() | |
| updated_at | DateTime(tz) | NOT NULL, server_default=now() | |

**State transitions**: `queued → running → completed|failed|timeout`

**Deduplication**: Jobs with identical `composition_hash` + `tier` + `requested_properties` are deduplicated. Second requestor gets reference to existing job.

### SimulationBackend

Configuration for a simulation engine.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| name | String(255) | NOT NULL, UNIQUE | e.g., "polymer_gc", "polymer_lammps" |
| material_domain | Enum | NOT NULL | `polymer`, `inorganic`, `alloy`, `ceramic` |
| tier | Enum | NOT NULL | `pinns`, `group_contribution`, `detailed` |
| simulation_type | Enum | NOT NULL | `pinns`, `van_krevelen`, `bicerano`, `lammps`, `dft_pyscf`, `dft_gpaw`, `calphad`, `empirical_oxide`, `thermochemical` |
| supported_properties | JSONB | NOT NULL | `["density", "tg", "elastic_modulus", ...]` |
| accuracy_level | Enum | NOT NULL, default=standard | `screening`, `standard`, `high` |
| max_timeout_seconds | Integer | NOT NULL, default=1800 | |
| max_concurrent_jobs | Integer | NOT NULL, default=5 | |
| is_enabled | Boolean | NOT NULL, default=true | |
| config | JSONB | nullable | Backend-specific configuration (force fields, basis sets, etc.) |
| created_at | DateTime(tz) | NOT NULL, server_default=now() | |
| updated_at | DateTime(tz) | NOT NULL, server_default=now() | |

**Unique constraint**: `(material_domain, tier, simulation_type)`

### SimulationResult

Output of a completed simulation.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| job_id | UUID | FK → simulation_jobs.id, UNIQUE | One result per job |
| property_values | JSONB | NOT NULL | `{"density": {"value": 1.23, "unit": "g/cm3", "uncertainty": 0.05}, ...}` |
| method_metadata | JSONB | NOT NULL | Solver version, parameters used, convergence info |
| tier_used | Enum | NOT NULL | `pinns`, `group_contribution`, `detailed` |
| is_partial | Boolean | NOT NULL, default=false | True if timeout returned partial results |
| created_at | DateTime(tz) | NOT NULL, server_default=now() | |

### ExplainabilityReport

XAI metadata attached to a simulation result.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| result_id | UUID | FK → simulation_results.id, UNIQUE | |
| report_type | Enum | NOT NULL | `shap_lime`, `equation_trace`, `convergence_analysis` |
| feature_importances | JSONB | nullable | SHAP/LIME values per feature (PINNs tier) |
| equation_chain | JSONB | nullable | Input→output traceability (GC tier) |
| convergence_data | JSONB | nullable | Energy/force convergence curves (detailed tier) |
| compliance_summary | Text | nullable | Human-readable XAI summary for EU AI Act |
| created_at | DateTime(tz) | NOT NULL, server_default=now() | |

### RegulatoryProfile

Compliance assessment per simulation result.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| result_id | UUID | FK → simulation_results.id, UNIQUE | |
| reach_flags | JSONB | NOT NULL | `{"ingredient_name": {"svhc": bool, "restricted": bool, "annex": "XVII"}, ...}` |
| cbam_co2e_per_kg | Numeric(12,4) | nullable | CBAM carbon footprint estimate |
| dpp_readiness_score | Integer | nullable | Digital Product Passport readiness (0-100) |
| overall_compliance | Enum | NOT NULL | `compliant`, `flagged`, `non_compliant` |
| flagged_reasons | JSONB | nullable | List of specific regulatory concerns |
| checked_at | DateTime(tz) | NOT NULL | Timestamp of regulatory data version used |
| created_at | DateTime(tz) | NOT NULL, server_default=now() | |

### SimulationCache

Cached results for deduplication.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| composition_hash | String(64) | NOT NULL, INDEX | SHA-256 of normalized composition |
| tier | Enum | NOT NULL | `pinns`, `group_contribution`, `detailed` |
| result_id | UUID | FK → simulation_results.id | |
| hit_count | Integer | NOT NULL, default=0 | Cache utilization metric |
| expires_at | DateTime(tz) | nullable | TTL-based expiration |
| created_at | DateTime(tz) | NOT NULL, server_default=now() | |

**Unique constraint**: `(composition_hash, tier)`

### GenerativeEngine (configuration, not per-request)

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| name | String(255) | NOT NULL, UNIQUE | e.g., "wgan_gp_polymer", "mattergen_inorganic" |
| engine_type | Enum | NOT NULL | `gan`, `diffusion` |
| material_domain | Enum | NOT NULL | `polymer`, `inorganic`, `alloy`, `ceramic` |
| model_path | String(512) | nullable | Path to trained model weights |
| config | JSONB | nullable | Hyperparameters, architecture config |
| throughput_target | Integer | nullable | Target candidates per minute |
| is_enabled | Boolean | NOT NULL, default=true | |
| created_at | DateTime(tz) | NOT NULL, server_default=now() | |
| updated_at | DateTime(tz) | NOT NULL, server_default=now() | |

### GenerationRequest

A request to generate candidate compositions.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| session_id | UUID | FK → discovery_sessions.id | |
| engine_id | UUID | FK → generative_engines.id | |
| target_properties | JSONB | NOT NULL | `{"tensile_strength": {"min": 20, "unit": "MPa"}, ...}` |
| constraints | JSONB | nullable | `{"max_ingredients": 8, "excluded": ["Pb", "Cd"]}` |
| num_candidates | Integer | NOT NULL, default=100 | |
| status | Enum | NOT NULL, default=queued | `queued`, `running`, `completed`, `failed` |
| started_at | DateTime(tz) | nullable | |
| completed_at | DateTime(tz) | nullable | |
| created_at | DateTime(tz) | NOT NULL, server_default=now() | |

### GeneratedCandidate

A candidate composition produced by a generative engine.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| request_id | UUID | FK → generation_requests.id | |
| composition | JSONB | NOT NULL | `{"ingredient": percentage, ...}` |
| generation_score | Numeric(10,6) | nullable | Model confidence/energy score |
| provenance | Enum | NOT NULL | `gan_generated`, `diffusion_refined`, `human_proposed` |
| simulation_job_id | UUID | FK → simulation_jobs.id, nullable | Links to validation simulation |
| created_at | DateTime(tz) | NOT NULL, server_default=now() | |

### SimulationAgent

MAS agent registration and state.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| agent_type | Enum | NOT NULL | `orchestrator`, `scientist`, `engineer`, `analyst`, `executor` |
| name | String(255) | NOT NULL | |
| status | Enum | NOT NULL, default=idle | `idle`, `busy`, `offline`, `error` |
| capabilities | JSONB | NOT NULL | List of supported operations |
| a2a_endpoint | String(512) | NOT NULL | Agent Card endpoint URL |
| current_task_id | UUID | nullable | Currently executing task |
| last_heartbeat | DateTime(tz) | nullable | |
| config | JSONB | nullable | Agent-specific settings |
| created_at | DateTime(tz) | NOT NULL, server_default=now() | |
| updated_at | DateTime(tz) | NOT NULL, server_default=now() | |

### AgentMessage

A2A protocol message log.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| from_agent_id | UUID | FK → simulation_agents.id | |
| to_agent_id | UUID | FK → simulation_agents.id | |
| message_type | Enum | NOT NULL | `task_assign`, `task_result`, `status_update`, `handoff` |
| payload | JSONB | NOT NULL | Structured message content |
| correlation_id | UUID | NOT NULL | Groups related messages in a workflow |
| created_at | DateTime(tz) | NOT NULL, server_default=now() | |

## Existing Entities Modified

### CandidatePrediction (existing)

Add column:
| Field | Type | Notes |
|-------|------|-------|
| simulation_result_id | UUID, FK → simulation_results.id, nullable | Links ML prediction to its simulation validation |
| deviation_percent | Numeric(8,4), nullable | ML vs simulation deviation |
| deviation_flagged | Boolean, default=false | True if deviation > threshold (default 20%) |

### DiscoverySessionCandidate (existing)

Add column:
| Field | Type | Notes |
|-------|------|-------|
| provenance | Enum, default=human_proposed | `human_proposed`, `gan_generated`, `diffusion_refined` |
| generation_request_id | UUID, FK → generation_requests.id, nullable | |

## Enums

```
MaterialDomain: polymer, inorganic, alloy, ceramic
SimulationTier: pinns, group_contribution, detailed
DetailedMethod: lammps, dft_pyscf, dft_gpaw, calphad, empirical_oxide, thermochemical
SimulationType: pinns, van_krevelen, bicerano, lammps, dft_pyscf, dft_gpaw, calphad, empirical_oxide, thermochemical
JobStatus: queued, running, completed, failed, timeout
AccuracyLevel: screening, standard, high
EngineType: gan, diffusion
CandidateProvenance: human_proposed, gan_generated, diffusion_refined
AgentType: orchestrator, scientist, engineer, analyst, executor
AgentStatus: idle, busy, offline, error
MessageType: task_assign, task_result, status_update, handoff
ExplainabilityType: shap_lime, equation_trace, convergence_analysis
ComplianceStatus: compliant, flagged, non_compliant
```
