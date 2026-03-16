# API Contract: Formulations

**Branch**: `001-material-discovery` | **Date**: 2026-03-14

## Endpoints

### GET /api/v1/formulations

Search and list formulations with filtering.

**Query Parameters**:

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| q | string | no | Free-text search query |
| application_domain | string | no | Filter by domain |
| production_status | enum | no | draft, validated, production, deprecated |
| property_filter | string | no | Property range filter, e.g., `tensile_strength_mpa:gt:50` |
| similar_to | UUID | no | Find formulations similar to given ID (vector search) |
| similarity_threshold | float | no | Minimum similarity score (0-1), default 0.7 |
| page | int | no | Page number, default 1 |
| page_size | int | no | Results per page, default 20, max 100 |

**Response 200**:

```json
{
  "items": [
    {
      "id": "uuid",
      "name": "string",
      "application_domain": "string",
      "production_status": "string",
      "ingredients": [
        {
          "ingredient_id": "uuid",
          "name": "string",
          "percentage": 45.0,
          "role": "base polymer"
        }
      ],
      "properties": [
        {
          "property_type": "tensile_strength_mpa",
          "value": 55.2,
          "unit": "MPa"
        }
      ],
      "similarity_score": 0.92
    }
  ],
  "total": 1234,
  "page": 1,
  "page_size": 20
}
```

**RBAC filtering**: `supply_chain` and `customer_facing` roles receive `ingredients` without `percentage` field. `customer_facing` additionally omits `ingredient_id`.

### GET /api/v1/formulations/{id}

Get a single formulation by ID.

**Response 200**: Same item schema as list response (single object, no pagination).

**Response 404**: `{"detail": "Formulation not found"}`

### POST /api/v1/formulations/ingest

Ingest formulation data from file upload.

**Request**: `multipart/form-data`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| file | file | yes | CSV, Excel, or PDF file |
| source_type | enum | yes | csv_import, pdf_extraction |
| application_domain | string | no | Default domain for imported formulations |

**Response 202**:

```json
{
  "ingestion_id": "uuid",
  "status": "processing",
  "estimated_formulations": 150,
  "message": "Ingestion started. Check status at /api/v1/ingestion/{ingestion_id}"
}
```

### GET /api/v1/ingredients

List ingredients with filtering.

**Query Parameters**:

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| q | string | no | Search by name, CAS number, or formula |
| category | string | no | Filter by category |
| availability_status | enum | no | available, limited, discontinued, banned |
| page | int | no | default 1 |
| page_size | int | no | default 20 |

**Response 200**:

```json
{
  "items": [
    {
      "id": "uuid",
      "name": "string",
      "cas_number": "string",
      "category": "string",
      "availability_status": "string",
      "toxicity_summary": {
        "svhc_listed": false,
        "ghs_classifications": ["H302"],
        "cache_stale": false
      },
      "regulatory_status": [
        {
          "jurisdiction": "EU_REACH",
          "status": "approved"
        }
      ]
    }
  ],
  "total": 5432,
  "page": 1,
  "page_size": 20
}
```
