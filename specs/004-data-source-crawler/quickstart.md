# Quickstart: Data Source Crawler

**Feature**: 004-data-source-crawler

## Prerequisites

- PostgreSQL running with `material_discovery` database
- `uv sync` completed
- `.env` file with `DATABASE_URL` configured
- Internet access for searching data repositories

## Full Workflow (4 Steps)

### Step 1: Search for Data Sources

```bash
# Search for polymer formulation datasets
uv run cli.py crawl search "polymer formulation composition" --domain polymer

# Search a specific platform
uv run cli.py crawl search "rubber compound recipe" --platform kaggle

# Search with a result limit
uv run cli.py crawl search "alloy composition" --domain alloy --limit 10
```

### Step 2: Inspect a Data Source

```bash
# Inspect a discovered data source to see its files
uv run cli.py crawl inspect "https://kaggle.com/datasets/user/rubber-formulations"

# Inspect with deeper link crawling
uv run cli.py crawl inspect "https://zenodo.org/record/12345" --depth 3
```

### Step 3: Download and Preview Files

```bash
# Download a specific file
uv run cli.py crawl download "https://kaggle.com/datasets/user/rubber-formulations" --file formulations.csv

# Download all data files from a source
uv run cli.py crawl download "https://kaggle.com/datasets/user/rubber-formulations" --all

# Preview a local file for compatibility
uv run cli.py crawl preview data/downloads/formulations.csv
```

### Step 4: Import into Training Pipeline

```bash
# Import the downloaded file using the existing data import command
uv run cli.py data import --file data/downloads/formulations.csv --domain polymer

# Verify the import
uv run cli.py data stats
```

## Managing Your Catalog

```bash
# List all discovered sources
uv run cli.py crawl catalog list

# Filter by domain
uv run cli.py crawl catalog list --domain polymer

# Search the catalog
uv run cli.py crawl catalog search "rubber"

# View catalog summary
uv run cli.py crawl catalog status
```

## Verification Scenarios

### V1: Search and discover
```bash
uv run cli.py crawl search "rubber formulation" --domain polymer
# Should return at least 1 data source with relevance score
```

### V2: Inspect a source
```bash
# Use a URL from step V1
uv run cli.py crawl inspect "<url-from-v1>"
# Should list data files with name, format, size
```

### V3: Download and preview
```bash
uv run cli.py crawl download "<url-from-v1>" --file "<file-from-v2>"
# Should download file and show preview with compatibility score
```

### V4: End-to-end pipeline
```bash
# Search → inspect → download → import → verify
uv run cli.py crawl search "polymer blend" --domain polymer --limit 5
uv run cli.py crawl inspect "<top-result-url>"
uv run cli.py crawl download "<top-result-url>" --file "<csv-file>"
uv run cli.py data import --file data/downloads/<csv-file> --domain polymer
uv run cli.py data stats
# Should show increased formulation count after import
```

### V5: Catalog persistence
```bash
uv run cli.py crawl search "ceramic composition" --domain ceramic
uv run cli.py crawl catalog list
# Should show the ceramic sources in the catalog
uv run cli.py crawl catalog status
# Should show total count including all previous searches
```

### V6: Cache behavior
```bash
uv run cli.py crawl search "rubber formulation" --domain polymer
# First run: fetches from external sources
uv run cli.py crawl search "rubber formulation" --domain polymer
# Second run (within 24h): should return cached results faster
```
