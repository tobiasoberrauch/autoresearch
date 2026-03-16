# Data Model: Data Source Crawler

**Feature**: 004-data-source-crawler
**Date**: 2026-03-16

## New Entities

### DataSource
*File: `src/models/data_source.py` — Table: `data_sources`*

| Field            | Type          | Constraints                        |
|------------------|---------------|------------------------------------|
| id               | UUID          | PK, auto-generated                 |
| name             | String(512)   | NOT NULL                           |
| url              | String(2048)  | NOT NULL, UNIQUE                   |
| description      | Text          | optional                           |
| platform         | String(100)   | NOT NULL — kaggle/huggingface/zenodo/web |
| domain           | String(255)   | optional — material domain filter  |
| relevance_score  | Integer       | optional — 0 to 100               |
| data_format      | String(50)    | optional — csv/excel/json/mixed    |
| estimated_records| Integer       | optional                           |
| status           | String(50)    | NOT NULL, default "discovered" — discovered/downloaded/imported/unavailable |
| discovered_at    | DateTime      | NOT NULL, auto                     |
| last_crawled_at  | DateTime      | optional                           |
| created_at       | DateTime      | auto                               |
| updated_at       | DateTime      | auto                               |

**State transitions**: `discovered` → `downloaded` → `imported` | `unavailable`

**Usage**: Each search result becomes one DataSource record. Status tracks the lifecycle from discovery through import.

### DataFile
*File: `src/models/data_file.py` — Table: `data_files`*

| Field              | Type          | Constraints                        |
|--------------------|---------------|------------------------------------|
| id                 | UUID          | PK, auto-generated                 |
| data_source_id     | UUID          | FK → data_sources, CASCADE         |
| name               | String(512)   | NOT NULL                           |
| url                | String(2048)  | NOT NULL                           |
| format             | String(50)    | NOT NULL — csv/tsv/excel/json/other|
| size_bytes         | BigInteger    | optional                           |
| row_count          | Integer       | optional                           |
| column_count       | Integer       | optional                           |
| column_names       | JSONB         | optional — list of column names    |
| local_path         | String(1024)  | optional — path after download     |
| compatibility_score| Integer       | optional — 0 to 100               |
| downloaded_at      | DateTime      | optional                           |
| created_at         | DateTime      | auto                               |
| updated_at         | DateTime      | auto                               |

**Relationships**: Many DataFiles belong to one DataSource (CASCADE delete).

**Usage**: Populated during crawl/inspect phase. `local_path` set after download. `compatibility_score` set after preview analysis.

### SearchQuery
*File: `src/models/search_query.py` — Table: `search_queries`*

| Field          | Type          | Constraints                        |
|----------------|---------------|------------------------------------|
| id             | UUID          | PK, auto-generated                 |
| keywords       | String(1024)  | NOT NULL                           |
| domain         | String(255)   | optional                           |
| platforms      | JSONB         | optional — list of platforms searched |
| result_count   | Integer       | default 0                          |
| expires_at     | DateTime      | NOT NULL — search_time + 24 hours  |
| created_at     | DateTime      | auto                               |

**Relationships**: Many-to-many with DataSource via `search_query_sources` join table.

**Usage**: Cache key for search results. If `expires_at > now()` and keywords+domain match, return cached results instead of re-searching.

### search_query_sources (Join Table)
*File: `src/models/search_query.py` — Table: `search_query_sources`*

| Field           | Type | Constraints                          |
|-----------------|------|--------------------------------------|
| search_query_id | UUID | FK → search_queries, CASCADE         |
| data_source_id  | UUID | FK → data_sources, CASCADE           |

---

## Entity Relationship Summary

```
SearchQuery ←many-to-many→ DataSource
                               ↓ one-to-many
                            DataFile
```

## Data Flow

1. **Search**: User runs keywords → search adapters query platforms → results stored as DataSource records → linked to SearchQuery for caching
2. **Inspect**: User provides DataSource URL → crawler discovers files → DataFile records created with metadata
3. **Download**: User selects DataFile → downloaded to local path → `local_path` updated, `downloaded_at` set
4. **Preview**: Downloaded file analyzed → `compatibility_score`, `row_count`, `column_count`, `column_names` updated
5. **Import**: User runs `cli.py data import --file <local_path>` → DataSource status updated to "imported"
