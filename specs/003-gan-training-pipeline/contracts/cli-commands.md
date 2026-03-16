# CLI Commands Contract: GAN Training Pipeline

**Feature**: 003-gan-training-pipeline
**Date**: 2026-03-15

All commands extend the existing `cli.py` via argparse subcommands.

---

## `ingredients` — Manage Ingredient Vocabulary

### `ingredients create --file <path.csv>`

Import ingredients from CSV. CSV columns: `name`, `category`, `cas_number` (optional).

```
$ uv run cli.py ingredients create --file ingredients.csv
Imported 15 ingredients (3 base_polymer, 5 filler, 4 additive, 3 curing_agent)
Skipped 1 duplicate: "Carbon Black N330"
```

**Exit 0**: All valid rows imported.
**Exit 1**: File not found or no valid rows.

### `ingredients add <name> --category <cat> [--cas <number>]`

Add a single ingredient.

```
$ uv run cli.py ingredients add "Carbon Black N774" --category filler
Added: Carbon Black N774 (filler)
```

**Exit 1**: Duplicate name.

### `ingredients list [--category <cat>]`

List all ingredients, optionally filtered.

```
$ uv run cli.py ingredients list
Name                    Category        CAS
Natural Rubber          base_polymer    9006-04-6
Carbon Black N330       filler          1333-86-4
ZnO                     curing_agent    1314-13-2
... (15 total)
```

### `ingredients remove <name>`

Remove an ingredient by name.

```
$ uv run cli.py ingredients remove "FKM"
Removed: FKM
Warning: 3 formulations reference this ingredient
```

---

## `data` — Manage Training Data

### `data import --file <path.csv> [--domain <domain>] [--tolerance <pct>]`

Import formulations from wide-format CSV. Column headers = ingredient names, values = percentages.

```
$ uv run cli.py data import --file formulations.csv --domain polymer
Import complete:
  Total rows: 200
  Imported:   187
  Skipped:    13 (8 invalid percentages, 5 sum out of tolerance)
  Auto-added ingredients: 2 (unknown category)
    - "Silane A-174"
    - "Naphthenic Oil"
```

**Args**:
- `--domain`: Material domain metadata (default: "general")
- `--tolerance`: Percentage sum tolerance (default: 5.0)

**Exit 0**: At least 1 row imported.
**Exit 1**: File not found or 0 valid rows.

### `data use-db [--domain <domain>]`

Mark existing DB formulations as available for training.

```
$ uv run cli.py data use-db --domain polymer
Found 342 formulations in database (domain: polymer)
Ready for training.
```

### `data stats`

Show training data statistics.

```
$ uv run cli.py data stats
Training Data Summary:
  Total formulations: 529 (187 imported, 342 from DB)
  Unique ingredients: 47
  Domain: polymer

  Top ingredients by frequency:
    Natural Rubber      89% of formulations
    Carbon Black N330   76% of formulations
    ZnO                 71% of formulations
    Sulfur              68% of formulations
    ...

  Percentage ranges:
    Natural Rubber:     15.0% - 80.0% (mean: 45.2%)
    Carbon Black N330:   5.0% - 50.0% (mean: 22.1%)
    ...
```

---

## `train` — Train the GAN

### `train [--epochs <n>] [--batch-size <n>] [--lr <float>] [--domain <domain>] [--resume] [--output <path>]`

Train WGAN-GP on imported formulation data.

```
$ uv run cli.py train --epochs 200 --domain polymer
Loading training data... 529 formulations, 47 ingredients
Training WGAN-GP (epochs=200, batch_size=32, lr=0.0001):
  Epoch  10/200  critic_loss: -2.341  gen_loss: 1.872
  Epoch  20/200  critic_loss: -3.102  gen_loss: 1.234
  ...
  Epoch 200/200  critic_loss: -4.567  gen_loss: 0.321

Training complete in 4m 32s
Model saved: models/gan/polymer_200ep_20260315.pt
Training run ID: a1b2c3d4-...
```

**Args**:
- `--epochs`: Number of epochs (default: 100)
- `--batch-size`: Batch size (default: 32)
- `--lr`: Learning rate (default: 1e-4)
- `--domain`: Filter training data by domain (default: all)
- `--resume`: Resume from latest checkpoint
- `--output`: Custom output path for weights

**Exit 1**: Fewer than 50 formulations available.

### `train --resume`

Resume training from the latest checkpoint.

```
$ uv run cli.py train --resume --epochs 100
Resuming from: models/gan/polymer_200ep_20260315.pt (200 epochs completed)
Training WGAN-GP (epochs=100 additional):
  Epoch 210/300  critic_loss: -4.601  gen_loss: 0.298
  ...
```

---

## `generate` — Generate Candidates (updated)

### `generate [--count <n>] [--model <path>] [--simulate] [--export <path.csv>] [--exclude <name>] [--require <name>] [--domain <domain>]`

Generate candidates using a trained model.

```
$ uv run cli.py generate -n 50 --simulate --export results.csv
Loading model: models/gan/polymer_200ep_20260315.pt
Generating 50 candidates...
Running simulation on 50 candidates...

Generated 50 candidates (48 valid, 2 rejected):
  Natural Rubber:    22.1% - 58.3%
  Carbon Black N330: 10.2% - 35.7%
  ...

Simulated properties:
  density:           0.92 - 1.15 g/cm3
  glass_transition:  -45°C - 120°C
  ...

Exported to: results.csv
```

**Args**:
- `--count`, `-n`: Number of candidates (default: 100)
- `--model`: Path to .pt file (default: latest from DB)
- `--simulate`: Run each candidate through simulation pipeline
- `--export`: Export to CSV file
- `--exclude`: Ingredient to exclude (repeatable)
- `--require`: Ingredient to require (repeatable)
- `--domain`: Material domain for simulation (default: from training run)

**Exit 1**: No trained model found.

---

## CSV Format Specifications

### Ingredient CSV (`ingredients create --file`)

```csv
name,category,cas_number
Natural Rubber,base_polymer,9006-04-6
Carbon Black N330,filler,1333-86-4
ZnO,curing_agent,1314-13-2
Stearic Acid,additive,57-11-4
```

### Formulation CSV (`data import --file`)

Wide-format: each column header is an ingredient name, each row is a formulation.

```csv
Natural Rubber,Carbon Black N330,ZnO,Stearic Acid,Sulfur
60.0,25.0,5.0,2.0,8.0
45.0,30.0,5.0,3.0,7.0
55.0,20.0,6.0,2.5,6.5
```

Empty cells or 0 = ingredient not present in that formulation.
