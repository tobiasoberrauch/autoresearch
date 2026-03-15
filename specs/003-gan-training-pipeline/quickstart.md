# Quickstart: GAN Training Pipeline

**Feature**: 003-gan-training-pipeline

## Prerequisites

- PostgreSQL running with `material_discovery` database
- `uv sync` completed
- `.env` file with `DATABASE_URL` configured

## Full Workflow (5 Steps)

### Step 1: Define Ingredients

```bash
# Option A: From CSV
uv run cli.py ingredients create --file my_ingredients.csv

# Option B: One by one
uv run cli.py ingredients add "Natural Rubber" --category base_polymer --cas 9006-04-6
uv run cli.py ingredients add "Carbon Black N330" --category filler --cas 1333-86-4
uv run cli.py ingredients add "ZnO" --category curing_agent
uv run cli.py ingredients add "Sulfur" --category curing_agent

# Verify
uv run cli.py ingredients list
```

### Step 2: Import Training Data

```bash
# From CSV file (wide-format)
uv run cli.py data import --file formulations.csv --domain polymer

# Or use existing DB formulations
uv run cli.py data use-db --domain polymer

# Check what's available
uv run cli.py data stats
```

### Step 3: Train the GAN

```bash
# Train for 200 epochs
uv run cli.py train --epochs 200 --domain polymer

# Resume if interrupted
uv run cli.py train --resume --epochs 100
```

### Step 4: Generate Candidates

```bash
# Basic generation
uv run cli.py generate -n 50

# With constraints
uv run cli.py generate -n 50 --require "Natural Rubber" --exclude "FKM"

# With simulation + export
uv run cli.py generate -n 50 --simulate --export results.csv
```

### Step 5: Evaluate Results

```bash
# Run simulation on a specific composition from the CSV
uv run cli.py simulate -c '{"Natural Rubber":60,"Carbon Black N330":25,"ZnO":5,"Sulfur":10}' -d polymer

# Check regulatory compliance
uv run cli.py regulatory -c '{"Natural Rubber":60,"Carbon Black N330":25,"ZnO":5,"Sulfur":10}'
```

## Verification Scenarios

### V1: Ingredient round-trip
```bash
uv run cli.py ingredients add "TestIngredient" --category filler
uv run cli.py ingredients list | grep TestIngredient  # should appear
uv run cli.py ingredients remove "TestIngredient"
uv run cli.py ingredients list | grep TestIngredient  # should not appear
```

### V2: CSV import with unknown ingredients
```bash
echo "KnownIngredient,UnknownStuff" > /tmp/test.csv
echo "60,40" >> /tmp/test.csv
uv run cli.py data import --file /tmp/test.csv
# Should auto-add "UnknownStuff" with category "unknown" and warn
```

### V3: Training minimum check
```bash
# With < 50 formulations, training should refuse
uv run cli.py train --epochs 10
# Expected: error message about minimum 50 formulations
```

### V4: Trained vs untrained generation comparison
```bash
# Generate before training (untrained = random)
uv run cli.py generate -n 5 > /tmp/before.json

# Train
uv run cli.py train --epochs 100

# Generate after training (should reflect training data patterns)
uv run cli.py generate -n 5 > /tmp/after.json

# Compare: after.json should show ingredient distributions similar to training data
```

## Sample Ingredient CSV

```csv
name,category,cas_number
Natural Rubber,base_polymer,9006-04-6
SBR,base_polymer,9003-55-8
Carbon Black N330,filler,1333-86-4
Carbon Black N550,filler,1333-86-4
Silica,filler,7631-86-9
ZnO,curing_agent,1314-13-2
Stearic Acid,additive,57-11-4
Sulfur,curing_agent,7704-34-9
TBBS,curing_agent,95-31-8
Paraffinic Oil,plasticizer,
```

## Sample Formulation CSV

```csv
Natural Rubber,SBR,Carbon Black N330,Silica,ZnO,Stearic Acid,Sulfur,TBBS,Paraffinic Oil
60,0,25,0,5,2,5,1.5,1.5
0,55,30,0,5,2,5,1.5,1.5
45,15,20,10,4,2,2,1,1
50,0,0,35,5,2,4,1.5,2.5
30,30,15,10,5,2,5,1.5,1.5
```
