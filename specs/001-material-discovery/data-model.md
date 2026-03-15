# Data Model: Autonomous Material Discovery

**Branch**: `001-material-discovery` | **Date**: 2026-03-14

## Entity Relationship Overview

```
MaterialFormulation 1──* FormulationIngredient *──1 Ingredient
MaterialFormulation 1──* MeasuredProperty
MaterialFormulation 1──* DiscoverySessionCandidate *──1 DiscoverySession
Ingredient 1──1 ToxicityProfile
Ingredient 1──* RegulatoryStatus
DiscoverySession 1──* PropertyTarget
DiscoverySession 1──* DiscoverySessionCandidate
DiscoverySessionCandidate 1──* CandidatePrediction
DiscoverySessionCandidate *──* LiteratureReference
DiscoverySession *──1 User
User *──1 Role
```

## Entities

### MaterialFormulation

Represents a material composition with its ingredients, proportions, and known properties.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| name | string | unique, required | Human-readable formulation identifier |
| description | text | optional | Free-text description |
| application_domain | string | required | Target application (e.g., "sealing", "adhesive") |
| production_status | enum | required | draft, validated, production, deprecated |
| source_type | enum | required | lims, csv_import, pdf_extraction, manual |
| source_reference | string | optional | Original source identifier (LIMS ID, file path) |
| embedding | vector(512) | indexed | Composition embedding for similarity search |
| created_at | timestamp | required | |
| updated_at | timestamp | required | |

**State transitions**: draft → validated → production → deprecated

### Ingredient

A raw material or chemical substance used in formulations.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| name | string | required | Common name |
| cas_number | string | unique, optional | CAS Registry Number |
| chemical_formula | string | optional | |
| category | string | required | e.g., "polymer", "filler", "additive" |
| cost_per_kg | decimal | optional | Current cost |
| availability_status | enum | required | available, limited, discontinued, banned |
| supplier_info | jsonb | optional | Supplier names, lead times |
| created_at | timestamp | required | |
| updated_at | timestamp | required | |

### FormulationIngredient

Junction entity linking formulations to ingredients with proportions.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| formulation_id | UUID | FK → MaterialFormulation | |
| ingredient_id | UUID | FK → Ingredient | |
| percentage | decimal | required, 0-100 | Weight percentage in formulation |
| role | string | optional | Functional role (e.g., "base polymer", "crosslinker") |

**Validation**: Sum of percentages per formulation must equal 100 (±0.1 tolerance for rounding).

### MeasuredProperty

A measured material property for a specific formulation.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| formulation_id | UUID | FK → MaterialFormulation | |
| property_type | string | required | Canonical property name (e.g., "tensile_strength_mpa") |
| value | decimal | required | Measured value |
| unit | string | required | SI unit |
| measurement_method | string | optional | Test standard (e.g., "ISO 37") |
| temperature_c | decimal | optional | Test temperature if relevant |
| confidence | enum | optional | measured, interpolated, estimated |
| source | string | optional | Lab/report reference |
| measured_at | timestamp | optional | |

### ToxicityProfile

Safety and regulatory assessment of an ingredient.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| ingredient_id | UUID | FK → Ingredient, unique | |
| ghs_classifications | jsonb | optional | GHS hazard codes |
| ld50_oral | decimal | optional | mg/kg |
| ld50_dermal | decimal | optional | mg/kg |
| is_carcinogenic | boolean | optional | |
| is_mutagenic | boolean | optional | |
| is_reprotoxic | boolean | optional | |
| svhc_listed | boolean | required | REACH Substance of Very High Concern |
| exposure_limits | jsonb | optional | OEL values by jurisdiction |
| last_checked_at | timestamp | required | Source freshness tracking |
| source | string | required | e.g., "ECHA", "EPA_ToxCast" |
| cache_stale | boolean | default false | True if data may be outdated |

### RegulatoryStatus

Per-jurisdiction regulatory status for an ingredient.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| ingredient_id | UUID | FK → Ingredient | |
| jurisdiction | string | required | e.g., "EU_REACH", "US_TSCA", "CN_IECSC" |
| status | enum | required | approved, restricted, banned, under_review |
| restriction_details | text | optional | Specific use restrictions |
| effective_date | date | optional | |
| last_checked_at | timestamp | required | |
| cache_stale | boolean | default false | |

**Unique constraint**: (ingredient_id, jurisdiction)

### PropertyTarget

A desired material property within a discovery session.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| session_id | UUID | FK → DiscoverySession | |
| property_type | string | required | Must match MeasuredProperty.property_type vocabulary |
| target_value | decimal | required | |
| tolerance_low | decimal | required | Lower acceptable bound |
| tolerance_high | decimal | required | Upper acceptable bound |
| unit | string | required | |
| priority_weight | decimal | default 1.0 | Relative importance for multi-objective optimization |
| direction | enum | required | minimize, maximize, target |

### DiscoverySession

A single search/optimization run.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| user_id | UUID | FK → User | |
| session_type | enum | required | optimization, substitution, discovery, customer_response |
| input_description | text | required | Natural language or structured input |
| input_formulation_id | UUID | FK → MaterialFormulation, optional | For optimization/substitution |
| ingredient_to_replace_id | UUID | FK → Ingredient, optional | For substitution only |
| status | enum | required | pending, running, completed, failed |
| started_at | timestamp | required | |
| completed_at | timestamp | optional | |
| parameters | jsonb | optional | Algorithm parameters, search config |

**State transitions**: pending → running → completed/failed

### DiscoverySessionCandidate

A candidate formulation generated by a discovery session.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| session_id | UUID | FK → DiscoverySession | |
| formulation_id | UUID | FK → MaterialFormulation, optional | If candidate matches existing formulation |
| proposed_composition | jsonb | required | {ingredient_id: percentage} |
| rank | integer | required | Position in ranked results |
| overall_score | decimal | required | Composite ranking score |
| toxicity_status | enum | required | clear, flagged, unknown, pending |
| toxicity_details | jsonb | optional | Specific flags and substances |
| pareto_front | boolean | default false | True if on Pareto front for multi-objective |
| user_feedback | enum | optional | accepted, rejected, modified, pending |
| feedback_notes | text | optional | |

### CandidatePrediction

Predicted property values for a candidate.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| candidate_id | UUID | FK → DiscoverySessionCandidate | |
| property_type | string | required | |
| predicted_value | decimal | required | |
| confidence_low | decimal | required | Lower bound of confidence interval |
| confidence_high | decimal | required | Upper bound of confidence interval |
| prediction_method | enum | required | ml_model, physics_simulation, literature, hybrid |
| unit | string | required | |

### LiteratureReference

Scientific publication supporting a prediction or candidate.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| title | string | required | |
| authors | string | optional | |
| doi | string | unique, optional | |
| source | string | required | e.g., "arXiv", "PubMed", "MaterialsProject" |
| abstract | text | optional | |
| relevance_score | decimal | optional | Semantic similarity to query |
| extracted_properties | jsonb | optional | Property data extracted from paper |
| extracted_methods | jsonb | optional | Synthesis methods described |
| indexed_at | timestamp | required | |

### User

System user with role-based access.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| external_id | string | unique, required | SSO/LDAP identifier |
| name | string | required | |
| email | string | unique, required | |
| role_id | UUID | FK → Role | |
| department | string | optional | |
| is_active | boolean | default true | |

### Role

Access control role.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| id | UUID | PK | |
| name | string | unique, required | rd_engineer, supply_chain, customer_facing |
| visible_fields | jsonb | required | Field-level access mask per entity |
| can_view_compositions | boolean | required | Full ingredient details |
| can_view_raw_data | boolean | required | Source measurements |
| can_submit_feedback | boolean | required | Accept/reject candidates |
| can_run_discovery | boolean | required | Start discovery sessions |

**Default roles**:
- `rd_engineer`: all permissions, all fields visible
- `supply_chain`: can run substitution, sees candidate names + predicted properties, no exact compositions
- `customer_facing`: can run customer response, sees candidate names + key properties only, no IP details
