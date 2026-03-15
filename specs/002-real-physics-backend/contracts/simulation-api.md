# API Contract: Simulation Endpoints

**Feature**: 002-real-physics-backend
**Base Path**: `/api/v1/simulations`

## POST /api/v1/simulations/jobs

Submit a simulation job for a material composition.

**Request**:
```json
{
  "composition": {"Natural Rubber": 45.0, "Carbon Black N330": 30.0, "ZnO": 5.0, "Sulfur": 2.0, "Silica": 18.0},
  "material_domain": "polymer",
  "requested_properties": ["density", "glass_transition_temperature", "elastic_modulus"],
  "tier": "auto",
  "accuracy_level": "standard",
  "session_id": "uuid-optional",
  "timeout_seconds": 1800
}
```

- `tier`: `"auto"` (system selects), `"pinns"`, `"group_contribution"`, `"detailed"`
- `accuracy_level`: `"screening"`, `"standard"`, `"high"`

**Response** (201 Created):
```json
{
  "job_id": "uuid",
  "status": "queued",
  "tier": "pinns",
  "composition_hash": "sha256-hex",
  "estimated_duration_ms": 200,
  "created_at": "2026-03-14T12:00:00Z"
}
```

**Deduplication**: If identical `composition_hash` + `tier` + `requested_properties` job exists and is running/completed, returns 200 with existing job instead of creating new.

## GET /api/v1/simulations/jobs/{job_id}

Get simulation job status and results.

**Response** (200 OK):
```json
{
  "job_id": "uuid",
  "status": "completed",
  "tier": "group_contribution",
  "detailed_method": null,
  "runtime_ms": 3200,
  "result": {
    "property_values": {
      "density": {"value": 1.15, "unit": "g/cm3", "uncertainty": 0.03},
      "glass_transition_temperature": {"value": -45.2, "unit": "°C", "uncertainty": 2.1},
      "elastic_modulus": {"value": 8.5, "unit": "MPa", "uncertainty": 0.8}
    },
    "is_partial": false
  },
  "explainability": {
    "report_type": "equation_trace",
    "equation_chain": {
      "density": {"groups": [{"name": "isoprene", "contribution": 0.68}, {"name": "carbon_filler", "contribution": 0.32}], "formula": "Σ(Vi·wi)/Σ(Mi·wi)"}
    }
  },
  "regulatory": {
    "overall_compliance": "compliant",
    "reach_flags": {"ZnO": {"svhc": false, "restricted": false}},
    "cbam_co2e_per_kg": 2.45,
    "dpp_readiness_score": 78
  },
  "created_at": "2026-03-14T12:00:00Z",
  "completed_at": "2026-03-14T12:00:03Z"
}
```

## GET /api/v1/simulations/jobs/{job_id}/cascade

Trigger auto-cascade to next tier for an existing job.

**Response** (201 Created):
```json
{
  "cascade_job_id": "uuid",
  "parent_job_id": "uuid",
  "from_tier": "pinns",
  "to_tier": "group_contribution",
  "status": "queued"
}
```

## POST /api/v1/simulations/compare

Compare ML predictions vs simulation results.

**Request**:
```json
{
  "candidate_id": "uuid",
  "composition": {"Natural Rubber": 45.0, "Carbon Black N330": 30.0},
  "ml_predictions": {
    "density": {"value": 1.12, "unit": "g/cm3", "confidence_low": 1.05, "confidence_high": 1.19}
  },
  "simulation_result_id": "uuid"
}
```

**Response** (200 OK):
```json
{
  "comparisons": {
    "density": {
      "ml_value": 1.12,
      "sim_value": 1.15,
      "deviation_percent": 2.6,
      "flagged": false,
      "threshold": 20.0
    }
  },
  "overall_agreement": "good",
  "flagged_properties": []
}
```

## GET /api/v1/simulations/backends

List configured simulation backends.

**Response** (200 OK):
```json
{
  "backends": [
    {
      "id": "uuid",
      "name": "polymer_pinns",
      "material_domain": "polymer",
      "tier": "pinns",
      "simulation_type": "pinns",
      "supported_properties": ["density", "tg", "elastic_modulus"],
      "accuracy_level": "screening",
      "is_enabled": true
    }
  ]
}
```

## PUT /api/v1/simulations/backends/{backend_id}

Update simulation backend configuration.

**Request**:
```json
{
  "accuracy_level": "high",
  "max_timeout_seconds": 3600,
  "max_concurrent_jobs": 3,
  "is_enabled": true,
  "config": {"force_field": "OPLS-AA", "ensemble": "NPT"}
}
```

---

# API Contract: Generation Endpoints

**Base Path**: `/api/v1/generation`

## POST /api/v1/generation/requests

Submit a candidate generation request.

**Request**:
```json
{
  "session_id": "uuid",
  "engine_type": "gan",
  "material_domain": "polymer",
  "target_properties": {
    "tensile_strength": {"min": 20, "max": 35, "unit": "MPa"},
    "shore_hardness": {"min": 60, "max": 70, "unit": "Shore A"}
  },
  "constraints": {
    "max_ingredients": 8,
    "excluded_ingredients": ["Lead", "Cadmium"],
    "max_candidates": 500
  },
  "auto_simulate": true
}
```

**Response** (201 Created):
```json
{
  "request_id": "uuid",
  "engine_type": "gan",
  "status": "queued",
  "estimated_candidates": 500,
  "auto_simulate": true
}
```

## GET /api/v1/generation/requests/{request_id}

Get generation status and candidates.

**Response** (200 OK):
```json
{
  "request_id": "uuid",
  "status": "completed",
  "candidates_generated": 487,
  "candidates_simulated": 487,
  "candidates_compliant": 412,
  "top_candidates": [
    {
      "id": "uuid",
      "composition": {"NR": 42.0, "SBR": 15.0, "Carbon Black": 28.0, "Silica": 10.0, "ZnO": 5.0},
      "provenance": "gan_generated",
      "generation_score": 0.89,
      "simulation_tier": "pinns",
      "properties": {"tensile_strength": {"value": 24.5, "unit": "MPa"}},
      "regulatory": {"overall_compliance": "compliant"}
    }
  ]
}
```

## POST /api/v1/generation/refine

Refine selected candidates with Diffusion model.

**Request**:
```json
{
  "candidate_ids": ["uuid1", "uuid2", "uuid3"],
  "refinement_target": "energy_minimum",
  "auto_simulate": true
}
```

**Response** (201 Created):
```json
{
  "request_id": "uuid",
  "engine_type": "diffusion",
  "status": "queued",
  "source_candidates": 3
}
```

---

# API Contract: Agent Endpoints

**Base Path**: `/api/v1/agents`

## GET /api/v1/agents

List registered MAS agents.

**Response** (200 OK):
```json
{
  "agents": [
    {
      "id": "uuid",
      "agent_type": "orchestrator",
      "name": "Orchestrator-1",
      "status": "idle",
      "capabilities": ["task_decomposition", "a2a_routing", "workflow_management"],
      "a2a_endpoint": "http://localhost:8001/.well-known/agent.json",
      "last_heartbeat": "2026-03-14T12:00:00Z"
    }
  ]
}
```

## GET /api/v1/agents/{agent_id}/card

Get A2A Agent Card (per protocol spec).

**Response** (200 OK):
```json
{
  "name": "Engineer-Agent-1",
  "description": "Executes physics simulations across all tiers and material domains",
  "url": "http://localhost:8003",
  "version": "1.0.0",
  "capabilities": {
    "streaming": true,
    "pushNotifications": false
  },
  "skills": [
    {"id": "run_pinns", "name": "Run PINNs Simulation"},
    {"id": "run_gc", "name": "Run Group Contribution"},
    {"id": "run_lammps", "name": "Run LAMMPS MD"}
  ],
  "authentication": {"schemes": ["bearer"]}
}
```
