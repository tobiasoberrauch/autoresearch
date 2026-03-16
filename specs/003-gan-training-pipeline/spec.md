# Feature Specification: GAN Training Pipeline & Data Acquisition

**Feature Branch**: `003-gan-training-pipeline`
**Created**: 2026-03-15
**Status**: Draft
**Input**: User description: "wie komme ich an echte trainingsdaten, wie mache ich das gan-training und wie erstelle ich eine ingredienz liste?"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Curate an Ingredient List (Priority: P1)

A materials researcher defines the ingredient vocabulary for their specific domain. They specify which raw materials, fillers, additives, and base compounds are relevant to their work. The system validates the list, checks for duplicates, and stores it as the foundation for all downstream generation and simulation.

**Why this priority**: Without a defined ingredient list, neither training data nor generation can produce meaningful results. This is the prerequisite for everything else.

**Independent Test**: Can be fully tested by creating an ingredient list via CLI, verifying it persists, and confirming it's usable by the GAN and simulation modules.

**Acceptance Scenarios**:

1. **Given** a researcher has a CSV file with 15 polymer ingredients, **When** they run `cli.py ingredients create --file ingredients.csv`, **Then** the system imports all 15 ingredients with names, categories, and optional CAS numbers.
2. **Given** an ingredient list exists, **When** the researcher runs `cli.py ingredients list`, **Then** they see all ingredients with their categories and any metadata.
3. **Given** an ingredient list exists, **When** the researcher runs `cli.py ingredients add "Carbon Black N774" --category filler`, **Then** the ingredient is appended to the existing list.
4. **Given** a duplicate ingredient is submitted, **When** the researcher tries to add it, **Then** the system warns about the duplicate and skips it.

---

### User Story 2 - Acquire and Import Training Data (Priority: P1)

A researcher gathers real formulation data from one or more sources — their own lab records (CSV/Excel), public datasets, or literature — and imports it into the system. The system validates that compositions use known ingredients, normalizes percentages, and stores the formulations as training data for the GAN.

**Why this priority**: The GAN cannot be trained without real formulation data. This is equally critical as the ingredient list.

**Independent Test**: Can be tested by importing a CSV of formulations, verifying the data is stored correctly, and confirming statistics (count, coverage, distribution) are reported.

**Acceptance Scenarios**:

1. **Given** a CSV file with columns for ingredients and their percentages, **When** the researcher runs `cli.py data import --file formulations.csv`, **Then** the system imports all valid formulations, reports how many were imported, and flags any rows with unknown ingredients or invalid percentages.
2. **Given** no training data exists yet, **When** the researcher runs `cli.py data stats`, **Then** the system reports 0 formulations and suggests importing data.
3. **Given** 200 formulations have been imported, **When** the researcher runs `cli.py data stats`, **Then** the system shows total count, ingredient frequency distribution, and composition range statistics.
4. **Given** a formulation row has percentages summing to 85%, **When** imported, **Then** the system either normalizes to 100% (with a warning) or rejects the row, based on a configurable tolerance.

---

### User Story 3 - Train the GAN on Real Data (Priority: P2)

A researcher triggers GAN training on their imported formulation data. The system trains the WGAN-GP model, reports progress (loss curves, epoch count), and saves the trained model weights. After training, the researcher can immediately generate candidates that reflect real formulation patterns.

**Why this priority**: Depends on US1 + US2 being complete. Training transforms raw data into a usable generative model.

**Independent Test**: Can be tested by importing sample data, running training, verifying the model file is saved, and confirming generated candidates differ from the untrained model output.

**Acceptance Scenarios**:

1. **Given** 100+ formulations are imported, **When** the researcher runs `cli.py train --epochs 200`, **Then** the system trains the GAN, displays epoch progress with critic/generator loss, and saves the model weights.
2. **Given** training completes, **When** the researcher runs `cli.py generate -n 10`, **Then** the generated candidates reflect patterns from the training data (ingredient distributions are plausible, not uniform random).
3. **Given** fewer than 20 formulations exist, **When** the researcher tries to train, **Then** the system warns that the dataset is too small and recommends a minimum of 50 formulations.
4. **Given** a trained model exists, **When** the researcher runs `cli.py train --resume`, **Then** training continues from the previous checkpoint.

---

### User Story 4 - Generate and Evaluate Candidates (Priority: P2)

After training, a researcher generates new candidate compositions and optionally runs them through the physics simulation pipeline to get property predictions. They can filter by constraints (required/excluded ingredients, property targets) and export results.

**Why this priority**: This is the payoff — generating useful new formulations. Depends on US3.

**Independent Test**: Can be tested by generating candidates from a trained model, running simulation on them, and exporting results to CSV.

**Acceptance Scenarios**:

1. **Given** a trained GAN model exists, **When** the researcher runs `cli.py generate -n 50 --simulate`, **Then** 50 candidates are generated and each is run through the simulation pipeline, returning compositions with predicted properties.
2. **Given** generated candidates, **When** the researcher runs `cli.py generate -n 20 --exclude "FKM" --require "Natural Rubber"`, **Then** all 20 candidates contain Natural Rubber and none contain FKM.
3. **Given** simulated candidates, **When** the researcher runs `cli.py generate -n 50 --simulate --export results.csv`, **Then** a CSV file is created with columns for each ingredient percentage and each predicted property.

---

### Edge Cases

- What happens when the ingredient list is empty and the user tries to import data?
- How does the system handle a CSV with inconsistent column names or formats?
- What happens when training is interrupted (Ctrl+C) — is a partial checkpoint saved?
- How does the system behave when all ingredients in a formulation are unknown?
- What happens when the user tries to generate candidates before any training has occurred?

## Requirements *(mandatory)*

### Functional Requirements

**Ingredient Management**:

- **FR-001**: System MUST allow creating an ingredient list from a CSV file (columns: name, category, optional CAS number).
- **FR-002**: System MUST allow adding, removing, and listing individual ingredients.
- **FR-003**: System MUST validate ingredient names for uniqueness and reject duplicates with a warning.
- **FR-004**: System MUST support ingredient categories (e.g., base_polymer, filler, additive, plasticizer, curing_agent, antioxidant).

**Data Acquisition & Import**:

- **FR-005**: System MUST import formulation data from wide-format CSV files where each row is a formulation, column headers are ingredient names, and cell values are percentages.
- **FR-006**: System MUST auto-add unknown ingredients to the ingredient list with category "unknown" and emit a warning. The import continues; no rows are skipped due to unknown ingredients alone.
- **FR-007**: System MUST validate that ingredient percentages are non-negative and sum to approximately 100% (configurable tolerance, default 5%).
- **FR-008**: System MUST report import statistics: total rows, successfully imported, skipped (with reasons).
- **FR-009**: System MUST support importing from multiple files, merging into a single training dataset.
- **FR-009a**: System MUST support using existing formulations from the PostgreSQL database as training data without re-import (e.g., `cli.py data use-db`).

**GAN Training**:

- **FR-010**: System MUST train the WGAN-GP model on imported formulation data with configurable epochs, batch size, and learning rate.
- **FR-011**: System MUST display training progress including epoch number, critic loss, and generator loss.
- **FR-012**: System MUST save trained model weights to a configurable path after training completes.
- **FR-013**: System MUST support resuming training from a previously saved checkpoint.
- **FR-014**: System MUST refuse to train when fewer than 50 formulations are available and explain why.

**Generation with Trained Model**:

- **FR-015**: System MUST load trained model weights when generating candidates (instead of using untrained random weights).
- **FR-016**: System MUST allow generating candidates with constraints (excluded ingredients, required ingredients, minimum percentage).
- **FR-017**: System MUST optionally run generated candidates through the simulation pipeline for property prediction.
- **FR-018**: System MUST support exporting generated candidates (with or without simulation results) to CSV.

### Key Entities

- **Ingredient**: A raw material or compound used in formulations. Has a name, category, and optional CAS number. Defines the vocabulary for the GAN's composition space.
- **Formulation**: A specific combination of ingredients with their percentages, summing to 100%. Used as training data for the GAN.
- **TrainingRun**: A record of a GAN training session. Tracks epochs, final losses, model path, and dataset size.
- **GenerationBatch**: A set of generated candidates from a single generation request. Links to the model version used and any applied constraints.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Researchers can define an ingredient list and import formulation data in under 5 minutes.
- **SC-002**: GAN training on 500 formulations completes within 10 minutes on a single GPU.
- **SC-003**: Generated candidates from a trained model show ingredient distributions that match the training data within 15% relative frequency deviation.
- **SC-004**: At least 80% of generated candidates pass composition validation (percentages sum to 100% +/- 5%, no negative values).
- **SC-005**: The full workflow (ingredient list → import data → train → generate → simulate) is executable entirely via CLI without editing source code.
- **SC-006**: Researchers can go from raw CSV data to generated candidates in under 15 minutes (excluding training time).

## Clarifications

### Session 2026-03-15

- Q: Wo sollen Ingredient-Listen und Trainingsdaten gespeichert werden? → A: Bestehende PostgreSQL-Datenbank (braucht laufenden DB-Server)
- Q: Welches CSV-Format für Trainingsdaten? → A: Wide-Format (Spalten = Ingredient-Namen, Werte = Prozente)
- Q: Soll die Training-Pipeline domänenspezifisch oder domänenübergreifend sein? → A: Domain-agnostisch — Ingredient-Liste bestimmt den Raum, Domäne als Metadatum
- Q: Was passiert beim Import mit unbekannten Zutaten? → A: Automatisch zur Ingredient-Liste hinzufügen (Kategorie "unknown") mit Warnung
- Q: Sollen bestehende DB-Formulierungen als Trainingsdaten nutzbar sein? → A: Ja — bestehende Formulierungen aus der DB direkt als Trainingsdaten nutzbar

## Scope Boundaries

### In Scope

- CLI-based ingredient management (create, list, add, remove)
- CSV import for formulation data
- WGAN-GP training with progress reporting
- Checkpoint save/resume
- Constrained generation with simulation integration
- CSV export of results

### Out of Scope

- Web UI for ingredient or data management
- Automatic data scraping from literature or databases
- Hyperparameter auto-tuning (manual configuration only)
- Multi-GPU distributed training
- Real-time training monitoring dashboards

### Assumptions

- Training data is provided by the researcher in CSV format with a consistent column structure.
- The researcher knows which ingredients are relevant to their domain.
- The training pipeline is domain-agnostic. The ingredient list defines the composition space. Material domain is stored as metadata with each training run but does not constrain the model architecture.
- A single GPU (or CPU) is sufficient for training on datasets up to 10,000 formulations.
- The existing WGAN-GP architecture in `src/generative/gan/model.py` is suitable — no architectural changes needed, only training pipeline and data plumbing.
- Ingredient lists and training data are persisted in the existing PostgreSQL database, using the existing SQLAlchemy models and connection infrastructure.
