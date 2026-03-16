# CLI Commands Contract: Data Source Crawler

**Feature**: 004-data-source-crawler
**Date**: 2026-03-16

All commands extend the existing `cli.py` via argparse subcommands under `crawl`.

---

## `crawl search` — Search Data Repositories

### `crawl search <keywords> [--domain <domain>] [--platform <platform>] [--limit <n>]`

Search data repository platforms for material formulation datasets.

```
$ uv run cli.py crawl search "rubber formulation composition" --domain polymer
Searching: Kaggle, HuggingFace, Zenodo...

Found 12 data sources:

#   Score  Name                                    Format   Records  URL
1   92     Rubber Compound Formulations Dataset     CSV      1,200    https://kaggle.com/...
2   85     Polymer Blend Compositions              Excel    340      https://huggingface.co/...
3   78     Elastomer Material Database              CSV      5,600    https://zenodo.org/...
4   71     Industrial Rubber Recipes               JSON     890      https://kaggle.com/...
...

12 sources found. Use 'crawl inspect <url>' to see files.
```

**Args**:
- `<keywords>`: Search terms (required, positional)
- `--domain`: Material domain filter (default: none)
- `--platform`: Limit to specific platform: kaggle, huggingface, zenodo, web (default: all)
- `--limit`: Max results (default: 20)

**Exit 0**: At least 1 result found.
**Exit 1**: No results or network error.

---

## `crawl inspect` — Discover Files in a Data Source

### `crawl inspect <url> [--depth <n>]`

Crawl a data source URL and list available data files.

```
$ uv run cli.py crawl inspect "https://kaggle.com/datasets/user/rubber-formulations"
Inspecting: https://kaggle.com/datasets/user/rubber-formulations
Crawling (depth: 2)...

Found 3 data files:

#   Name                      Format   Size      Rows    Cols
1   formulations.csv          CSV      2.4 MB    1,200   15
2   ingredients_lookup.csv    CSV      12 KB     48      3
3   properties.xlsx           Excel    890 KB    1,200   8

Use 'crawl download <url> [--file <name>]' to download.
```

**Args**:
- `<url>`: Data source URL (required, positional)
- `--depth`: Max link depth to follow (default: 2, max: 3)

**Exit 0**: At least 1 file found.
**Exit 1**: URL unreachable, no files found, or auth required.

---

## `crawl download` — Download Data Files

### `crawl download <url> [--file <name>] [--all] [--output <dir>]`

Download data files from a data source.

```
$ uv run cli.py crawl download "https://kaggle.com/datasets/user/rubber-formulations" --file formulations.csv
Downloading: formulations.csv (2.4 MB)...
Saved to: data/downloads/formulations.csv

Preview (first 5 rows):
Natural Rubber  SBR    Carbon Black N330  Silica  ZnO   Sulfur
60.0            0.0    25.0               0.0     5.0   10.0
45.0            15.0   20.0               10.0    4.0   6.0
...

Compatibility: 95/100 (likely formulation data)
  - 15 columns detected as ingredient names
  - Values in 0-100 range, rows sum to ~100%
  - Ready for import: cli.py data import --file data/downloads/formulations.csv
```

**Args**:
- `<url>`: Data source URL (required, positional)
- `--file`: Specific file name to download (default: none = interactive selection)
- `--all`: Download all data files from this source
- `--output`: Download directory (default: `data/downloads/`)

**Exit 0**: At least 1 file downloaded.
**Exit 1**: Download failed or file not found.

**Behavior**:
- Files > 100 MB: prints warning with size, asks for confirmation (unless `--all` used with `--yes`)
- Auto-creates output directory if it doesn't exist
- After download, runs preview + compatibility check automatically

---

## `crawl preview` — Preview and Assess a Local File

### `crawl preview <file_path>`

Preview a local data file and assess formulation compatibility.

```
$ uv run cli.py crawl preview data/downloads/formulations.csv
File: data/downloads/formulations.csv (2.4 MB)
Format: CSV (delimiter: comma)
Rows: 1,200 | Columns: 15

First 5 rows:
Natural Rubber  SBR    Carbon Black N330  Silica  ZnO   Sulfur  ...
60.0            0.0    25.0               0.0     5.0   10.0    ...
45.0            15.0   20.0               10.0    4.0   6.0     ...
...

Compatibility: 95/100 (likely formulation data)
  - 15 columns detected as ingredient names
  - Values in 0-100 range
  - Row sums: mean=99.2%, std=1.8%
  - 12/15 column names match known ingredients

To import: cli.py data import --file data/downloads/formulations.csv --domain polymer
```

**Args**:
- `<file_path>`: Path to local file (required, positional)

**Exit 0**: File readable and previewed.
**Exit 1**: File not found or unreadable.

---

## `crawl catalog` — Manage Data Source Catalog

### `crawl catalog [list|search|status] [options]`

View and manage the persistent catalog of discovered data sources.

```
$ uv run cli.py crawl catalog list
Data Source Catalog (23 sources):

#   Status       Score  Name                                    Domain    Files
1   imported     92     Rubber Compound Formulations Dataset     polymer   3
2   downloaded   85     Polymer Blend Compositions              polymer   2
3   discovered   78     Elastomer Material Database              polymer   5
...

$ uv run cli.py crawl catalog search "rubber"
Found 5 sources matching "rubber":
...

$ uv run cli.py crawl catalog status
Catalog Summary:
  Total sources:    23
  Discovered:       15
  Downloaded:        5
  Imported:          3
  Unavailable:       0
```

**Subcommands**:
- `list [--domain <d>] [--status <s>]`: List all catalog entries, filterable
- `search <keywords>`: Search catalog by keyword
- `status`: Show summary counts

**Exit 0**: Always (catalog may be empty).
