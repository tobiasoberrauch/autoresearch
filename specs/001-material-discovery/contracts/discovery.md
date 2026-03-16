# API Contract: Discovery Sessions

**Branch**: `001-material-discovery` | **Date**: 2026-03-14

## Endpoints

### POST /api/v1/sessions/optimize

Start a formulation optimization session.

**Request**:

```json
{
  "formulation_id": "uuid",
  "targets": [
    {
      "property_type": "thermal_stability_c",
      "direction": "maximize",
      "target_value": 250,
      "tolerance_low": 230,
      "tolerance_high": null,
      "priority_weight": 1.0
    },
    {
      "property_type": "cost_per_kg",
      "direction": "minimize",
      "target_value": 5.0,
      "tolerance_low": null,
      "tolerance_high": 8.0,
      "priority_weight": 0.7
    }
  ],
  "constraints": {
    "exclude_ingredients": ["uuid1", "uuid2"],
    "max_candidates": 10
  }
}
```

**Response 202**:

```json
{
  "session_id": "uuid",
  "session_type": "optimization",
  "status": "pending",
  "started_at": "2026-03-14T10:00:00Z"
}
```

### POST /api/v1/sessions/substitute

Start an ingredient substitution session.

**Request**:

```json
{
  "formulation_id": "uuid",
  "ingredient_to_replace_id": "uuid",
  "reason": "regulatory_ban",
  "performance_envelope": {
    "maintain_properties": ["tensile_strength_mpa", "elongation_percent"],
    "tolerance_percent": 10
  },
  "regulatory_requirements": ["EU_REACH", "US_TSCA"],
  "max_candidates": 10
}
```

**Response 202**: Same schema as optimize response with `session_type: "substitution"`.

### POST /api/v1/sessions/discover

Start a novel material discovery session.

**Request**:

```json
{
  "description": "Biodegradable sealant with temperature resistance up to 200C",
  "targets": [
    {
      "property_type": "thermal_stability_c",
      "direction": "minimize",
      "target_value": 200,
      "tolerance_low": 180,
      "tolerance_high": null,
      "priority_weight": 1.0
    },
    {
      "property_type": "biodegradability_percent",
      "direction": "maximize",
      "target_value": 90,
      "tolerance_low": 70,
      "tolerance_high": null,
      "priority_weight": 0.8
    }
  ],
  "constraints": {
    "exclude_ingredients": [],
    "max_candidates": 10
  }
}
```

**Response 202**: Same schema as optimize response with `session_type: "discovery"`.

### POST /api/v1/sessions/respond

Start a customer request response session.

**Request**:

```json
{
  "customer_requirement": "We need a sealing compound compatible with hydrogen gas at 350 bar",
  "customer_context": {
    "industry": "energy",
    "application": "hydrogen storage"
  },
  "max_candidates": 5
}
```

**Response 202**: Same schema as optimize response with `session_type: "customer_response"`.

### GET /api/v1/sessions/{id}

Get session status and results.

**Response 200 (running)**:

```json
{
  "session_id": "uuid",
  "session_type": "optimization",
  "status": "running",
  "progress": {
    "phase": "ml_prediction",
    "candidates_evaluated": 45,
    "estimated_completion": "2026-03-14T11:30:00Z"
  }
}
```

**Response 200 (completed)**:

```json
{
  "session_id": "uuid",
  "session_type": "optimization",
  "status": "completed",
  "started_at": "2026-03-14T10:00:00Z",
  "completed_at": "2026-03-14T10:45:00Z",
  "candidates": [
    {
      "candidate_id": "uuid",
      "rank": 1,
      "overall_score": 0.94,
      "proposed_composition": [
        {"ingredient_name": "Polymer A", "percentage": 60.0},
        {"ingredient_name": "Filler B", "percentage": 25.0},
        {"ingredient_name": "Additive C", "percentage": 15.0}
      ],
      "predictions": [
        {
          "property_type": "thermal_stability_c",
          "predicted_value": 255,
          "confidence_low": 240,
          "confidence_high": 270,
          "prediction_method": "hybrid",
          "unit": "°C"
        }
      ],
      "toxicity_status": "clear",
      "pareto_front": true,
      "literature_references": [
        {
          "title": "Novel heat-resistant polymer blends",
          "doi": "10.1234/example",
          "relevance_score": 0.87
        }
      ]
    }
  ],
  "warnings": [
    {
      "type": "stale_cache",
      "service": "ECHA",
      "message": "Toxicity data last updated 48h ago",
      "cache_age_hours": 48
    }
  ]
}
```

**RBAC filtering**: `supply_chain` sees `proposed_composition` without percentages. `customer_facing` sees ingredient names only (no percentages, no ingredient IDs).

### POST /api/v1/sessions/{id}/candidates/{candidate_id}/feedback

Submit feedback on a candidate.

**Request**:

```json
{
  "feedback": "accepted",
  "notes": "Proceed to lab validation"
}
```

**Response 200**:

```json
{
  "candidate_id": "uuid",
  "user_feedback": "accepted",
  "feedback_notes": "Proceed to lab validation",
  "recorded_at": "2026-03-14T11:00:00Z"
}
```

**Authorization**: Only `rd_engineer` role can submit feedback.
