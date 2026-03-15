# Quickstart: Real Physics Simulation Backend

**Feature**: 002-real-physics-backend

## Prerequisites

- Docker running (PostgreSQL + Redis from existing docker-compose.yml)
- `uv sync` completed
- Database migrated (`make db-migrate`)
- Seed data loaded (`make seed`)

## Quick Verification Scenarios

### 1. Submit a PINNs simulation (< 265ms)

```bash
curl -X POST http://localhost:8000/api/v1/simulations/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "composition": {"Natural Rubber": 45, "Carbon Black N330": 30, "ZnO": 5, "Sulfur": 2, "Silica": 18},
    "material_domain": "polymer",
    "requested_properties": ["density", "glass_transition_temperature"],
    "tier": "pinns"
  }'
```

**Expected**: 201 response with `status: "completed"` (synchronous), `tier: "pinns"`, property values with units, and explainability data (SHAP feature importances).

### 2. Submit a Group Contribution simulation (< 10s)

```bash
curl -X POST http://localhost:8000/api/v1/simulations/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "composition": {"Natural Rubber": 45, "Carbon Black N330": 30, "ZnO": 5, "Sulfur": 2, "Silica": 18},
    "material_domain": "polymer",
    "requested_properties": ["density", "glass_transition_temperature", "elastic_modulus"],
    "tier": "group_contribution"
  }'
```

**Expected**: 201 response with `status: "completed"`, property values with equation traceability showing group contributions.

### 3. Submit an async LAMMPS simulation

```bash
# Submit
curl -X POST http://localhost:8000/api/v1/simulations/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "composition": {"Natural Rubber": 45, "Carbon Black N330": 30, "ZnO": 5},
    "material_domain": "polymer",
    "requested_properties": ["density"],
    "tier": "detailed"
  }'

# Poll status
curl http://localhost:8000/api/v1/simulations/jobs/{job_id}
```

**Expected**: 201 with `status: "queued"`, then polling shows `running` → `completed` with convergence analysis in explainability.

### 4. Auto-cascade (PINNs → GC → LAMMPS)

```bash
curl -X POST http://localhost:8000/api/v1/simulations/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "composition": {"Natural Rubber": 45, "Carbon Black N330": 30, "ZnO": 5},
    "material_domain": "polymer",
    "requested_properties": ["density"],
    "tier": "auto",
    "accuracy_level": "high"
  }'
```

**Expected**: System runs PINNs first (immediate), then auto-cascades to GC, then LAMMPS based on `accuracy_level: "high"`.

### 5. ML vs Simulation comparison

```bash
curl -X POST http://localhost:8000/api/v1/simulations/compare \
  -H "Content-Type: application/json" \
  -d '{
    "candidate_id": "{candidate_uuid}",
    "composition": {"Natural Rubber": 45, "Carbon Black N330": 30},
    "ml_predictions": {"density": {"value": 1.12, "unit": "g/cm3", "confidence_low": 1.05, "confidence_high": 1.19}},
    "simulation_result_id": "{result_uuid}"
  }'
```

**Expected**: Comparison with deviation percentages, flagged properties (>20% deviation).

### 6. Generate candidates via GAN

```bash
curl -X POST http://localhost:8000/api/v1/generation/requests \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "{session_uuid}",
    "engine_type": "gan",
    "material_domain": "polymer",
    "target_properties": {"tensile_strength": {"min": 20, "unit": "MPa"}},
    "constraints": {"max_ingredients": 8},
    "auto_simulate": true
  }'
```

**Expected**: 201 with generation request, polling shows candidates with provenance `gan_generated` and simulation results.

### 7. Check regulatory compliance

After any simulation completes, the result includes:
```json
{
  "regulatory": {
    "overall_compliance": "compliant|flagged|non_compliant",
    "reach_flags": {"ingredient": {"svhc": false}},
    "cbam_co2e_per_kg": 2.45,
    "dpp_readiness_score": 78
  }
}
```

### 8. List MAS agents

```bash
curl http://localhost:8000/api/v1/agents
```

**Expected**: 5 agent types (orchestrator, scientist, engineer, analyst, executor) with status and A2A endpoints.

## Smoke Test Script

```bash
#!/bin/bash
BASE=http://localhost:8000/api/v1

echo "=== Health ==="
curl -s $BASE/../health | jq .

echo "=== Submit PINNs job ==="
JOB=$(curl -s -X POST $BASE/simulations/jobs \
  -H "Content-Type: application/json" \
  -d '{"composition":{"NR":45,"CB":30,"ZnO":5},"material_domain":"polymer","requested_properties":["density"],"tier":"pinns"}')
echo $JOB | jq .
JOB_ID=$(echo $JOB | jq -r .job_id)

echo "=== Check result ==="
curl -s $BASE/simulations/jobs/$JOB_ID | jq .

echo "=== List backends ==="
curl -s $BASE/simulations/backends | jq .

echo "=== List agents ==="
curl -s $BASE/agents | jq .

echo "=== Done ==="
```
