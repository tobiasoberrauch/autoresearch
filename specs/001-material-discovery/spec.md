# Feature Specification: Autonomous Material Discovery

**Feature Branch**: `001-material-discovery`
**Created**: 2026-03-14
**Status**: Draft
**Input**: User description: "Agentic system for discovering, screening, and optimizing material candidates using proprietary data, physics-based modeling, toxicity screening, and machine learning"

## Clarifications

### Session 2026-03-14

- Q: What format is proprietary formulation data in? → A: All sources — structured databases (LIMS/ELN), spreadsheet/CSV imports, and unstructured documents (PDFs, lab notebooks) requiring extraction.
- Q: How are user roles and access levels structured? → A: Role-based — R&D engineers have full access to formulations, compositions, and raw data; customer-facing and supply chain users see filtered results without proprietary IP details.
- Q: What is the expected scale of the formulation catalog? → A: Large scale — 50,000-500,000 formulations, 5,000+ ingredients.
- Q: What is explicitly out of scope? → A: Nothing excluded. The system scope is open-ended — it may extend into production scale-up, procurement, lab automation, experiment planning, validation tracking, and manufacturing process control as needed.
- Q: How should the system behave when 3rd-party agents are unavailable? → A: Degrade gracefully with cached fallback — use last-known-good data from external services when available (flagging staleness), warn clearly when no data exists at all, and never block result delivery.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Optimize Existing Product Line (Priority: P1)

An R&D materials engineer submits a current material formulation and a target performance goal (e.g., improved heat resistance, lower cost, higher tensile strength). The system autonomously searches the proprietary data catalog, runs physics-based simulations, and proposes ranked candidate formulations that meet the target while passing toxicity screening.

**Why this priority**: Optimizing existing products delivers immediate ROI — the materials are already in production, the data exists, and improvements go straight to revenue. This is the lowest-risk, highest-value starting point.

**Independent Test**: Can be fully tested by submitting one existing formulation with a single optimization target and verifying the system returns ranked candidates with simulation-backed scores and toxicity clearance.

**Acceptance Scenarios**:

1. **Given** an existing material formulation and a target metric (e.g., "increase thermal stability by 15%"), **When** the engineer submits the optimization request, **Then** the system returns at least 3 ranked candidate formulations within the defined processing window, each with predicted performance scores and toxicity status.
2. **Given** a candidate formulation flagged as toxic, **When** the system presents results, **Then** the toxic candidate is excluded from the primary recommendations and listed separately with a clear warning and the specific substance(s) triggering the flag.
3. **Given** an optimization request with conflicting targets (e.g., "reduce cost AND increase strength"), **When** the system cannot satisfy all targets simultaneously, **Then** it presents Pareto-optimal trade-off options with clear explanations of each trade-off.

---

### User Story 2 - Ingredient Substitution (Priority: P2)

A supply chain manager or formulation engineer identifies a raw material that needs replacement (due to supply chain disruption, regulatory ban, cost increase, or sustainability goals). The system searches for substitute ingredients that maintain equivalent material performance, comply with regulations, and pass toxicity screening.

**Why this priority**: Supply chain disruptions and regulatory changes are frequent and time-sensitive. Rapid substitution directly prevents production downtime and revenue loss.

**Independent Test**: Can be tested by specifying one ingredient to replace, its constraints (performance bounds, regulatory requirements), and verifying the system returns viable substitutes with performance predictions.

**Acceptance Scenarios**:

1. **Given** a specific ingredient to replace and the performance envelope it must maintain, **When** the engineer requests substitution candidates, **Then** the system returns substitute options ranked by performance similarity, each with predicted impact on overall formulation properties.
2. **Given** a substitution request where no single ingredient matches, **When** the system cannot find a 1:1 replacement, **Then** it proposes multi-ingredient combinations that collectively achieve the required performance envelope.
3. **Given** a substitution driven by regulatory compliance, **When** results are returned, **Then** each candidate includes its regulatory status across relevant jurisdictions (EU REACH, US TSCA, etc.).

---

### User Story 3 - Novel Material Discovery (Priority: P3)

A product development team defines a target application with desired material properties (e.g., "biodegradable sealant with temperature resistance up to 200C"). The system explores the materials design space — combining literature scrubbing, ML-predicted property models, physics-based screening, and toxicity checks — to propose entirely new material candidates not currently in the company's portfolio.

**Why this priority**: Novel materials represent the highest innovation potential and entry into new markets, but carry more risk and require longer validation cycles. Best pursued once P1/P2 workflows prove the system's reliability.

**Independent Test**: Can be tested by defining a novel application profile with 3-5 desired properties and verifying the system returns candidate compositions with predicted property values, confidence levels, and synthesis feasibility indicators.

**Acceptance Scenarios**:

1. **Given** a target application profile with desired material properties, **When** the team submits a discovery request, **Then** the system returns candidate material compositions with predicted property values, confidence intervals, and references to supporting literature or similar known materials.
2. **Given** a discovery request, **When** the system identifies a promising candidate, **Then** it provides a recommended experimental validation plan (key properties to test, suggested test methods, expected resource requirements).
3. **Given** a discovery result set, **When** the user selects a candidate for further exploration, **Then** the system refines predictions by running additional simulations and literature analysis, narrowing confidence intervals.

---

### User Story 4 - Customer Request Response (Priority: P2)

A customer-facing engineer receives a specific material requirement from a customer (e.g., "we need a sealing compound compatible with hydrogen gas at 350 bar"). The system maps this requirement to material properties, searches existing formulations, and if no match exists, triggers the discovery pipeline to propose candidates — providing the engineer with a response package including candidate materials, predicted performance, and estimated development timeline.

**Why this priority**: Direct customer requests drive revenue and retention. Fast, data-backed responses differentiate the company competitively.

**Independent Test**: Can be tested by entering a customer requirement description and verifying the system returns a response package with matching existing formulations (if any) and new candidates with predicted performance.

**Acceptance Scenarios**:

1. **Given** a customer material requirement in natural language, **When** the engineer submits it, **Then** the system extracts quantifiable property targets and searches for matches in existing formulations first, then proposes new candidates if no existing match meets all requirements.
2. **Given** a customer request that matches an existing product, **When** results are returned, **Then** the existing product is highlighted with full performance data and the customer response can be generated within minutes.

---

### Edge Cases

- What happens when proprietary data contains inconsistent or contradictory measurements for the same material?
- How does the system handle requests for material properties outside the range of training data (extrapolation beyond known materials)?
- What happens when toxicity screening databases are temporarily unavailable? → System uses cached last-known-good toxicity data (flagging staleness); if no cache exists, results are returned with a clear warning that toxicity screening is pending.
- How does the system behave when a regulatory framework changes and previously approved materials become restricted?
- What happens when the user provides an incomplete or ambiguous material requirement?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST accept material requirements as structured property targets (numerical ranges for thermal, mechanical, chemical properties) and as natural language descriptions.
- **FR-013**: System MUST ingest proprietary formulation data from structured databases (LIMS, ELN), spreadsheet/CSV files, and unstructured documents (PDFs, lab notebooks), extracting and normalizing formulation data into a unified internal representation.
- **FR-002**: System MUST search and rank existing proprietary formulations against submitted requirements, using similarity scoring based on property matching.
- **FR-003**: System MUST run physics-based property predictions for candidate formulations, providing predicted values with confidence intervals.
- **FR-004**: System MUST screen all candidate materials against toxicity databases and flag substances of concern, excluding toxic candidates from primary recommendations.
- **FR-005**: System MUST scrub relevant scientific literature to identify related materials, synthesis methods, and known property data to augment predictions.
- **FR-006**: System MUST train and maintain ML models on proprietary experimental data to predict material properties from composition.
- **FR-007**: System MUST present results as ranked candidate lists with performance predictions, toxicity status, confidence levels, and supporting evidence (literature references, similar known materials).
- **FR-008**: System MUST support multi-objective optimization, presenting Pareto-optimal solutions when targets conflict.
- **FR-009**: System MUST track all discovery sessions, preserving the search parameters, candidates evaluated, and final recommendations for audit and reproducibility.
- **FR-010**: System MUST protect proprietary formulation data — all data processing occurs within the organization's security boundary; no proprietary data is sent to external services without explicit authorization.
- **FR-014**: System MUST enforce role-based access control: R&D engineers have full access to formulations, compositions, and raw data; customer-facing and supply chain users see filtered results (candidate recommendations, performance predictions) without proprietary formulation details (exact compositions, ingredient ratios).
- **FR-011**: System MUST integrate with 3rd-party agent services for specialized analyses (e.g., environmental impact assessment, regulatory compliance checks) via defined interfaces.
- **FR-015**: System MUST degrade gracefully when 3rd-party services are unavailable: use cached last-known-good data (flagging staleness and cache age), warn clearly when no cached data exists, and never block result delivery due to external service outages.
- **FR-012**: System MUST allow R&D teams to provide feedback on candidate quality (accepted/rejected/modified), feeding this back into ML model improvement.

### Key Entities

- **Material Formulation**: A composition of ingredients with specified proportions and processing parameters. Key attributes: composition (ingredient list with percentages), target application, measured properties, production status.
- **Ingredient**: A raw material or chemical substance used in formulations. Key attributes: chemical identity, supplier information, cost, availability, regulatory status, toxicity profile.
- **Property Target**: A desired material characteristic with acceptable range. Key attributes: property type (thermal, mechanical, chemical, etc.), target value, acceptable tolerance, priority weight.
- **Discovery Session**: A single search/optimization run. Key attributes: input requirements, search parameters, candidates generated, rankings, user feedback, timestamp.
- **Toxicity Profile**: Safety and regulatory assessment of a substance. Key attributes: substance identity, hazard classifications, regulatory status by jurisdiction, exposure limits.
- **Literature Reference**: A scientific publication or data source used to support predictions. Key attributes: source, relevance score, extracted property data, synthesis methods described.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: R&D engineers can go from material requirement to ranked candidate list in under 4 hours (vs. current multi-week manual process).
- **SC-002**: At least 70% of system-proposed candidates pass initial lab validation (predicted properties within 20% of measured values).
- **SC-003**: Ingredient substitution requests are resolved with viable candidates within 2 hours, reducing supply chain disruption response time by 80%.
- **SC-004**: The system identifies at least 1 novel material candidate per quarter that enters the experimental validation pipeline.
- **SC-005**: Customer material requests receive data-backed response packages within 1 business day, improving response time by 60%.
- **SC-006**: 90% of R&D team members rate the system's recommendations as "useful" or "very useful" in quarterly satisfaction surveys.
- **SC-007**: Zero proprietary formulation data leaves the organization's security boundary without explicit authorization (100% data sovereignty compliance).
- **SC-008**: Cost of raw materials in optimized formulations decreases by at least 10% on average while maintaining equivalent performance.

## Assumptions

- The organization has proprietary material formulation data in multiple formats: structured databases (LIMS/ELN), spreadsheets/CSV, and unstructured documents (PDFs, lab notebooks). All must be ingested.
- The formulation catalog is large scale: 50,000-500,000 formulations with 5,000+ distinct ingredients. Search, ranking, and ML training must perform efficiently at this scale.
- Physics-based simulation models (e.g., molecular dynamics, finite element analysis for material properties) are available or can be integrated.
- Toxicity screening databases (e.g., ECHA, EPA ToxCast) are accessible for automated queries.
- R&D teams have domain expertise to validate and provide feedback on system-generated candidates.
- The organization's IT infrastructure supports the computational requirements for ML model training and physics-based simulations.
- Standard authentication and authorization mechanisms are in place for role-based user access control (R&D full access, customer-facing/supply chain filtered views).
