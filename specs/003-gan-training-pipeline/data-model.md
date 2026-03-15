# Data Model: GAN Training Pipeline

**Feature**: 003-gan-training-pipeline
**Date**: 2026-03-15

## Existing Entities (No Changes)

### Ingredient
*File: `src/models/ingredient.py` — Table: `ingredients`*

| Field              | Type          | Constraints                  |
|--------------------|---------------|------------------------------|
| id                 | UUID          | PK, auto-generated           |
| name               | String(255)   | NOT NULL                     |
| cas_number         | String(50)    | UNIQUE, optional             |
| chemical_formula   | String(255)   | optional                     |
| category           | String(255)   | NOT NULL                     |
| cost_per_kg        | Decimal(12,4) | optional                     |
| availability_status| Enum          | available/limited/discontinued/banned |
| supplier_info      | JSONB         | optional                     |
| created_at         | DateTime      | auto                         |
| updated_at         | DateTime      | auto                         |

**Usage in this feature**: Stores ingredient vocabulary. Auto-populated during CSV import for unknown ingredients (category="unknown").

### MaterialFormulation
*File: `src/models/formulation.py` — Table: `material_formulations`*

| Field              | Type          | Constraints                  |
|--------------------|---------------|------------------------------|
| id                 | UUID          | PK                           |
| name               | String(255)   | UNIQUE, NOT NULL             |
| description        | Text          | optional                     |
| application_domain | String(255)   | NOT NULL                     |
| production_status  | Enum          | draft/validated/production/deprecated |
| source_type        | Enum          | lims/csv_import/pdf_extraction/manual |
| source_reference   | String(512)   | optional (filename for CSV imports) |
| embedding          | Vector(512)   | optional                     |
| created_at         | DateTime      | auto                         |
| updated_at         | DateTime      | auto                         |

**Usage in this feature**: Each imported CSV row creates one record. `source_type="csv_import"`, `source_reference` stores the filename. Existing DB formulations (any source_type) are also used for training.

### FormulationIngredient
*File: `src/models/formulation_ingredient.py` — Table: `formulation_ingredients`*

| Field           | Type          | Constraints                         |
|-----------------|---------------|-------------------------------------|
| id              | UUID          | PK                                  |
| formulation_id  | UUID          | FK → material_formulations, CASCADE |
| ingredient_id   | UUID          | FK → ingredients, CASCADE           |
| percentage      | Decimal(7,4)  | CHECK: >= 0 AND <= 100              |
| role            | String(255)   | optional                            |
| created_at      | DateTime      | auto                                |
| updated_at      | DateTime      | auto                                |

**Usage in this feature**: Links each formulation to its ingredients with percentages. The GAN training tensor is built from these records.

---

## New Entity

### TrainingRun
*File: `src/models/training_run.py` — Table: `training_runs`*

| Field              | Type          | Constraints                  |
|--------------------|---------------|------------------------------|
| id                 | UUID          | PK, auto-generated           |
| model_path         | String(512)   | NOT NULL — path to saved .pt file |
| material_domain    | String(255)   | optional — domain metadata   |
| epochs_completed   | Integer       | NOT NULL, default 0          |
| epochs_requested   | Integer       | NOT NULL                     |
| batch_size         | Integer       | NOT NULL, default 32         |
| learning_rate      | Float         | NOT NULL, default 1e-4       |
| critic_loss_final  | Float         | optional — final critic loss |
| generator_loss_final| Float        | optional — final generator loss |
| dataset_size       | Integer       | NOT NULL — number of formulations used |
| ingredient_count   | Integer       | NOT NULL — dimension of composition vector |
| ingredient_names   | JSONB         | NOT NULL — ordered list of ingredient names (defines GAN input/output mapping) |
| status             | String(50)    | NOT NULL — training/completed/failed/interrupted |
| started_at         | DateTime      | NOT NULL                     |
| completed_at       | DateTime      | optional                     |
| created_at         | DateTime      | auto                         |
| updated_at         | DateTime      | auto                         |

**Relationships**: None (standalone record).

**State transitions**: `training` → `completed` | `failed` | `interrupted`

**Key design note**: `ingredient_names` stores the ordered ingredient list used during training. This is critical because the GAN's input/output dimensions correspond to this exact ordering. When loading a trained model for generation, the same ordering must be used.

---

## Entity Relationship Summary

```
Ingredient (existing)
    ↕ many-to-many via FormulationIngredient
MaterialFormulation (existing)

TrainingRun (new, standalone)
    └── references ingredient_names (JSONB snapshot)
    └── references model_path (filesystem)
```

## Data Flow

1. **Ingredient Import**: CSV → `ingredients` table (or `cli.py ingredients add`)
2. **Formulation Import**: CSV → `material_formulations` + `formulation_ingredients` (or existing DB rows)
3. **Training**: Query all formulations → build tensor (rows × ingredient_count) → train WGAN-GP → save weights to `model_path` → record in `training_runs`
4. **Generation**: Load latest `training_run` → load weights from `model_path` → generate with `ingredient_names` mapping → output compositions
