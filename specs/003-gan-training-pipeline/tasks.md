# Tasks: GAN Training Pipeline & Data Acquisition

**Input**: Design documents from `/specs/003-gan-training-pipeline/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

---

## Phase 1: Setup

**Purpose**: Create new model and service files, directory structure

- [ ] T001 Create TrainingRun SQLAlchemy model in src/models/training_run.py — fields: id, model_path, material_domain, epochs_completed, epochs_requested, batch_size, learning_rate, critic_loss_final, generator_loss_final, dataset_size, ingredient_count, ingredient_names (JSONB), status, started_at, completed_at
- [ ] T002 Register TrainingRun model in src/models/__init__.py
- [ ] T003 Generate Alembic migration for training_runs table: `alembic revision --autogenerate -m "add training_runs table"`
- [ ] T004 Create models/gan/ directory for saved model weights with .gitkeep

**Checkpoint**: New model registered and migrated. Ready for service layer.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Service layer that all user stories depend on

**⚠️ CRITICAL**: No user story CLI work can begin until these services exist

- [ ] T005 Create IngredientService in src/services/ingredient_service.py — async CRUD using existing Ingredient model: create_from_csv(file_path), add(name, category, cas_number), remove(name), list_all(category_filter), get_by_name(name), get_or_create(name, category)
- [ ] T006 [P] Create FormulationImportService in src/services/formulation_import.py — async import from wide-format CSV using pandas: parse_csv(file_path), validate_row(percentages, tolerance), create_formulation(row, ingredients, domain), import_file(file_path, domain, tolerance), get_stats()
- [ ] T007 [P] Create TrainingService in src/services/training_service.py — orchestrate GAN training using existing GANTrainer: load_training_data(domain), train(epochs, batch_size, lr, domain, resume), save_checkpoint(training_run, model), load_latest_model(domain), get_training_runs()

**Checkpoint**: Foundation ready — user story CLI implementation can begin

---

## Phase 3: User Story 1 — Curate an Ingredient List (Priority: P1) 🎯 MVP

**Goal**: Researchers define their ingredient vocabulary via CLI, persisted in PostgreSQL

**Independent Test**: Run `cli.py ingredients create --file ingredients.csv` → verify ingredients appear in DB via `cli.py ingredients list`

### Implementation for User Story 1

- [ ] T008 [US1] Add `ingredients` subcommand to cli.py with subparsers: `create --file`, `add <name> --category --cas`, `list [--category]`, `remove <name>`
- [ ] T009 [US1] Implement `cmd_ingredients_create` in cli.py — parse CSV (name,category,cas_number columns), call IngredientService.create_from_csv(), print import summary
- [ ] T010 [US1] Implement `cmd_ingredients_add` in cli.py — call IngredientService.add(), handle duplicate warning
- [ ] T011 [US1] Implement `cmd_ingredients_list` in cli.py — call IngredientService.list_all(), format as table with Name/Category/CAS columns
- [ ] T012 [US1] Implement `cmd_ingredients_remove` in cli.py — call IngredientService.remove(), warn if formulations reference this ingredient

**Checkpoint**: `cli.py ingredients create/add/list/remove` all functional with PostgreSQL persistence

---

## Phase 4: User Story 2 — Acquire and Import Training Data (Priority: P1)

**Goal**: Researchers import formulation data from wide-format CSV or existing DB, validated and stored in PostgreSQL

**Independent Test**: Run `cli.py data import --file formulations.csv` → verify formulations stored via `cli.py data stats`

### Implementation for User Story 2

- [ ] T013 [US2] Add `data` subcommand to cli.py with subparsers: `import --file --domain --tolerance`, `use-db --domain`, `stats`
- [ ] T014 [US2] Implement `cmd_data_import` in cli.py — read wide-format CSV with pandas, validate each row (percentages sum ≈ 100%), auto-add unknown ingredients (category="unknown") via IngredientService.get_or_create(), call FormulationImportService.import_file(), print import summary with counts and auto-added ingredients
- [ ] T015 [US2] Implement `cmd_data_use_db` in cli.py — query existing MaterialFormulation records by domain, report count of formulations available for training
- [ ] T016 [US2] Implement `cmd_data_stats` in cli.py — call FormulationImportService.get_stats(), display: total formulations, unique ingredients, top ingredients by frequency, percentage ranges per ingredient
- [ ] T017 [US2] Handle edge cases in FormulationImportService: empty CSV, all-unknown ingredients, percentage sum normalization within tolerance, skip rows with negative values

**Checkpoint**: `cli.py data import/use-db/stats` all functional. Training data ready.

---

## Phase 5: User Story 3 — Train the GAN on Real Data (Priority: P2)

**Goal**: Researchers train the WGAN-GP on imported data, with progress display and checkpoint save/resume

**Independent Test**: Import ≥50 formulations, run `cli.py train --epochs 50` → verify model file saved and training_runs record created in DB

### Implementation for User Story 3

- [ ] T018 [US3] Add `train` subcommand to cli.py with args: `--epochs`, `--batch-size`, `--lr`, `--domain`, `--resume`, `--output`
- [ ] T019 [US3] Implement `cmd_train` in cli.py — load training data via TrainingService.load_training_data(), validate minimum 50 formulations (FR-014), call TrainingService.train() with progress callback
- [ ] T020 [US3] Update GANTrainer.train() in src/generative/gan/trainer.py — add progress_callback parameter that receives (epoch, epochs_total, critic_loss, gen_loss) after each epoch for CLI display
- [ ] T021 [US3] Implement checkpoint save in TrainingService — after training completes, save model to models/gan/{domain}_{epochs}ep_{date}.pt, create TrainingRun DB record
- [ ] T022 [US3] Implement `--resume` in TrainingService — load latest TrainingRun for domain, load weights from model_path, continue training for additional epochs, update TrainingRun record
- [ ] T023 [US3] Handle training interruption (KeyboardInterrupt) — save partial checkpoint with status="interrupted", record epochs_completed

**Checkpoint**: `cli.py train` works with progress display, checkpoint save/resume, and DB tracking

---

## Phase 6: User Story 4 — Generate and Evaluate Candidates (Priority: P2)

**Goal**: Generate candidates from a trained model, optionally simulate and export to CSV

**Independent Test**: After training, run `cli.py generate -n 10 --simulate --export results.csv` → verify CSV contains compositions + simulated properties

### Implementation for User Story 4

- [ ] T024 [US4] Update `generate` subcommand in cli.py — add `--model`, `--simulate`, `--export`, `--exclude` (repeatable), `--require` (repeatable) args
- [ ] T025 [US4] Implement trained model loading in cmd_generate — load latest TrainingRun from DB, instantiate GenerativeEngine with model_path and ingredient_names from TrainingRun record
- [ ] T026 [US4] Update GenerativeEngine.__init__() in src/generative/engine.py — accept optional model_path parameter, load weights if provided, use ingredient_names from TrainingRun instead of DEFAULT_INGREDIENTS
- [ ] T027 [US4] Implement `--simulate` in cmd_generate — for each generated candidate, construct composition dict from ingredient_names, run through PhysicsSimulationWorker.submit(), collect results
- [ ] T028 [US4] Implement `--export` in cmd_generate — write CSV with columns: ingredient percentages + simulated property values (if --simulate). Use pandas DataFrame.to_csv()
- [ ] T029 [US4] Implement `--exclude` and `--require` in cmd_generate — pass to CandidateGenerator.generate_with_constraints(), validate that constraint ingredients exist in the trained model's ingredient_names

**Checkpoint**: Full pipeline works: `cli.py generate -n 50 --simulate --export results.csv`

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Final integration, validation, and edge case hardening

- [ ] T030 Add `--help` text and usage examples to all CLI subcommands in cli.py
- [ ] T031 Run quickstart.md verification scenarios V1-V4 and fix any failures
- [ ] T032 Validate SC-003: generated candidates from trained model show ingredient distributions matching training data within 15% deviation
- [ ] T033 Validate SC-004: at least 80% of generated candidates pass composition validation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on T001-T003 (TrainingRun model must exist)
- **US1 (Phase 3)**: Depends on T005 (IngredientService)
- **US2 (Phase 4)**: Depends on T005 + T006 (IngredientService + FormulationImportService)
- **US3 (Phase 5)**: Depends on US2 complete (needs training data) + T007 (TrainingService)
- **US4 (Phase 6)**: Depends on US3 complete (needs trained model)
- **Polish (Phase 7)**: Depends on all previous phases

### User Story Dependencies

- **US1 (P1)**: Can start after Foundational — no dependencies on other stories — **MVP part 1**
- **US2 (P1)**: Can start after Foundational — depends on US1 only for ingredient list — **MVP part 2**
- **US3 (P2)**: Depends on US2 (needs imported formulations to train on)
- **US4 (P2)**: Depends on US3 (needs trained model to generate from)

### Within Each User Story

- Services before CLI commands
- Core implementation before edge cases
- Each CLI command is independently testable after its service dependency

### Parallel Opportunities

- T005, T006, T007 (all services) can run in parallel — different files, no cross-dependencies
- T008-T012 (US1 CLI commands) are sequential (shared cli.py file) but each is small
- T013-T017 (US2 CLI commands) are sequential (shared cli.py file) but each is small
- US1 and US2 can overlap if IngredientService (T005) is complete first

---

## Parallel Example: Foundational Phase

```bash
# All three services can be written in parallel:
Task: "Create IngredientService in src/services/ingredient_service.py"
Task: "Create FormulationImportService in src/services/formulation_import.py"
Task: "Create TrainingService in src/services/training_service.py"
```

---

## Implementation Strategy

### MVP First (US1 + US2)

1. Complete Phase 1: Setup (T001-T004)
2. Complete Phase 2: Foundational (T005-T007)
3. Complete Phase 3: US1 — Ingredient Management (T008-T012)
4. Complete Phase 4: US2 — Data Import (T013-T017)
5. **STOP and VALIDATE**: Create ingredient list → import CSV → check stats

### Full Pipeline

6. Complete Phase 5: US3 — Train GAN (T018-T023)
7. Complete Phase 6: US4 — Generate & Evaluate (T024-T029)
8. Complete Phase 7: Polish (T030-T033)
9. **VALIDATE**: Run full workflow from quickstart.md

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- All CLI commands are in the single existing cli.py file (extend, don't create new)
- Existing GAN classes (WGAN_GP, GANTrainer, CandidateGenerator) are reused — only minor updates needed (T020, T026)
- DB connection uses existing async_session from src/models/base.py
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
