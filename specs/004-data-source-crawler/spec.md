# Feature Specification: Data Source Crawler

**Feature Branch**: `004-data-source-crawler`
**Created**: 2026-03-16
**Status**: Draft
**Input**: User description: "can you create a crawler to find a relevant data sources and its files"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Search for Relevant Data Sources (Priority: P1)

A materials researcher wants to find publicly available datasets containing material formulation data (ingredient compositions with percentages) for their specific domain (e.g., polymers, alloys, ceramics). They specify their domain and keywords, and the system searches known data repository platforms and the web to return a ranked list of potentially relevant data sources with metadata (title, description, format, URL, estimated record count).

**Why this priority**: Without discovering data sources first, no downloading or importing can happen. This is the foundational capability that unlocks the entire training data acquisition workflow.

**Independent Test**: Can be fully tested by running a search command with a domain keyword and verifying the system returns a list of data sources with titles, URLs, and relevance scores.

**Acceptance Scenarios**:

1. **Given** the crawler is configured, **When** the researcher runs a search with keywords like "rubber formulation" and domain "polymer", **Then** the system returns a ranked list of at least 5 data sources with title, URL, format, and relevance score.
2. **Given** a search has been run, **When** the researcher reviews the results, **Then** each result includes: source name, description (up to 200 characters), data format (CSV/Excel/PDF/JSON), estimated record count (if available), URL, and a relevance score (0-100).
3. **Given** the researcher searches with very specific niche terms, **When** no results are found, **Then** the system reports zero results and suggests broadening the search terms.
4. **Given** a previous search was run, **When** the researcher runs the same search again within 24 hours, **Then** the system uses cached results to avoid redundant external requests.

---

### User Story 2 - Discover Downloadable Files from a Data Source (Priority: P1)

Once a researcher identifies a promising data source, they want to inspect what downloadable files it contains. The system crawls the data source page or repository, discovers all available data files (CSV, Excel, JSON, TSV), and presents a file listing with names, sizes, and detected column structure (if accessible).

**Why this priority**: Equally critical to US1 — knowing which files exist in a data source is required before downloading. Together with US1, this completes the discovery workflow.

**Independent Test**: Can be tested by providing a data source URL and verifying the system lists available data files with their metadata.

**Acceptance Scenarios**:

1. **Given** a data source URL pointing to a repository with data files, **When** the researcher asks to inspect it, **Then** the system lists all data files with name, size, format, and number of rows/columns (if detectable).
2. **Given** a data source page with nested links, **When** inspected, **Then** the system follows links up to 2 levels deep to find data files.
3. **Given** a data source with mixed file types, **When** inspected, **Then** the system only lists data-relevant files (CSV, TSV, Excel, JSON) and ignores images, scripts, and documentation files.
4. **Given** a data source URL that is unreachable or returns an error, **When** inspected, **Then** the system reports the error clearly and does not crash.

---

### User Story 3 - Download and Preview Data Files (Priority: P2)

A researcher selects one or more files from a discovered data source and downloads them locally. The system saves files to a designated directory, previews the first few rows, and reports whether the data appears to be formulation-compatible (columns look like ingredient names, values look like percentages).

**Why this priority**: Depends on US1 + US2. Downloading is the bridge between discovery and the existing data import pipeline.

**Independent Test**: Can be tested by selecting a discovered file, downloading it, and verifying it is saved locally with a preview of the first 5 rows and a compatibility assessment.

**Acceptance Scenarios**:

1. **Given** a list of discovered files, **When** the researcher selects a file to download, **Then** the system downloads it to a local directory and confirms the save location and file size.
2. **Given** a downloaded CSV file, **When** previewed, **Then** the system shows the first 5 rows, column names, and a compatibility score indicating whether it matches the expected formulation format (columns as ingredient names, values as percentages).
3. **Given** a file that is too large (over 100 MB), **When** download is requested, **Then** the system warns about the file size and asks for confirmation before proceeding.
4. **Given** multiple files selected, **When** download is triggered, **Then** all files are downloaded and a summary shows success/failure status for each file.

---

### User Story 4 - Catalog and Track Data Sources (Priority: P2)

A researcher wants to keep a persistent catalog of discovered data sources and their files, so they can revisit sources, track which ones have been downloaded, and know which sources contributed to their training data. The catalog persists across sessions and is searchable.

**Why this priority**: Depends on US1-US3. Cataloging improves long-term workflow efficiency but is not required for initial discovery.

**Independent Test**: Can be tested by running multiple searches, verifying sources are cataloged, and confirming the catalog is searchable and persistent.

**Acceptance Scenarios**:

1. **Given** data sources have been discovered, **When** the researcher lists their catalog, **Then** all previously discovered sources appear with their status (discovered, downloaded, imported).
2. **Given** a file was downloaded and imported via the existing data import command, **When** the catalog is viewed, **Then** the source is marked as "imported" with a timestamp.
3. **Given** a large catalog with 50+ sources, **When** the researcher searches by keyword or domain, **Then** only matching sources are shown.

---

### Edge Cases

- What happens when a data source URL requires authentication or login? The system reports that authentication is needed and skips the source.
- What happens when a discovered file is in an unsupported format (e.g., HDF5, Parquet)? The system lists it with a "format not directly supported" note but still allows download.
- What happens when the network is unavailable? The system reports the connectivity issue and falls back to cached or cataloged results.
- What happens when a data source has been removed since the last crawl? The system marks it as "unavailable" in the catalog.
- What happens when a CSV file uses semicolons instead of commas? The system auto-detects the delimiter during preview.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST search at least 3 known data repository platforms for material formulation datasets based on user-provided keywords and domain.
- **FR-002**: System MUST return search results ranked by relevance to the specified material domain and keywords.
- **FR-003**: Each search result MUST include: source name, description, data format, URL, and relevance score (0-100).
- **FR-004**: System MUST crawl a given data source URL and discover all downloadable data files (CSV, TSV, Excel, JSON) up to 2 link levels deep.
- **FR-005**: System MUST display discovered files with name, size, format, and detected row/column count where possible.
- **FR-006**: System MUST download selected data files to a configurable local directory (default: `data/downloads/`).
- **FR-007**: System MUST preview downloaded files by showing the first 5 rows and column names.
- **FR-008**: System MUST assess formulation compatibility of downloaded files — detecting whether columns appear to be ingredient names and values appear to be percentages.
- **FR-009**: System MUST maintain a persistent catalog of discovered data sources with their status (discovered, downloaded, imported).
- **FR-010**: System MUST cache search results for 24 hours to avoid redundant external requests.
- **FR-011**: System MUST handle unreachable URLs, authentication-required sources, and network errors gracefully with clear error messages.
- **FR-012**: System MUST respect robots.txt and rate-limit external requests to a maximum of 1 request per second per domain.
- **FR-013**: System MUST warn before downloading files larger than 100 MB.
- **FR-014**: System MUST auto-detect CSV delimiters (comma, semicolon, tab) during file preview.

### Key Entities

- **DataSource**: A discovered data repository or web page containing material data. Key attributes: name, URL, description, domain, relevance score, discovery date, status (discovered/downloaded/imported).
- **DataFile**: A specific downloadable file within a data source. Key attributes: name, URL, format, size, row count, column count, local path (if downloaded), compatibility score.
- **SearchQuery**: A saved search with keywords, domain filter, and timestamp. Linked to discovered data sources.
- **CrawlResult**: Cached results from crawling a data source, including discovered files and metadata. Expires after 24 hours.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Researchers can discover at least 10 relevant data sources for a given material domain within 60 seconds.
- **SC-002**: At least 70% of discovered data files are correctly identified as formulation-compatible or non-compatible.
- **SC-003**: Downloaded files are ready for import via the existing data import command without manual conversion in at least 80% of cases.
- **SC-004**: The catalog retains 100% of previously discovered sources across sessions with no data loss.
- **SC-005**: The system handles network errors and unavailable sources without crashing in 100% of failure cases.
- **SC-006**: Search results are returned within 30 seconds for standard keyword queries.

## Assumptions

- The researcher has internet access for searching external data repositories.
- Data sources are publicly accessible (no paid subscriptions or login-walled content in scope for MVP).
- The existing data import command handles the actual import of downloaded CSV files — this feature focuses only on discovery and download.
- Material formulation data follows a recognizable pattern: column headers as ingredient names, cell values as percentages or weight fractions.
- Rate limiting (1 request per second) is sufficient to avoid being blocked by data repositories.
- The local download directory is created automatically if it does not exist.

## Scope Boundaries

### In Scope

- Searching public data repositories (Kaggle, HuggingFace Datasets, Zenodo, and web search)
- Crawling data source pages to discover downloadable data files
- Downloading data files locally
- Previewing file contents and assessing formulation compatibility
- Persistent catalog of discovered sources and files

### Out of Scope

- Automatic import of downloaded data (handled by existing data import command)
- Crawling login-protected or subscription-based data sources
- PDF table extraction (handled by separate tooling if needed)
- Real-time monitoring of data sources for updates
- Data cleaning or transformation of downloaded files
