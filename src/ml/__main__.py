"""CLI entry point for ML model training.

Usage:
    uv run python -m src.ml --initial          Train all property models from DB data
    uv run python -m src.ml --property tensile_strength_mpa   Train one model
    uv run python -m src.ml --demo             Train with synthetic demo data (no DB needed)
"""

import argparse
import asyncio
import numpy as np
from src.ml.training import ModelTrainer
from src.ml.embeddings import CompositionEmbedder


PROPERTY_TYPES = [
    "tensile_strength_mpa",
    "elongation_percent",
    "hardness_shore_a",
    "thermal_stability_c",
    "compression_set_pct",
    "density_g_cm3",
]

# Synthetic training data for demo mode (no DB needed)
DEMO_COMPOSITIONS = [
    {"Natural Rubber (NR)": 50, "Carbon Black N330": 30, "Zinc Oxide": 3, "Sulfur": 2},
    {"Natural Rubber (NR)": 60, "Carbon Black N330": 25, "Zinc Oxide": 3, "Sulfur": 2},
    {"Natural Rubber (NR)": 70, "Carbon Black N330": 15, "Zinc Oxide": 3, "Sulfur": 2},
    {"Nitrile Rubber (NBR)": 55, "Carbon Black N330": 25, "Silica (Precipitated)": 10},
    {"Nitrile Rubber (NBR)": 60, "Carbon Black N330": 20, "Silica (Precipitated)": 10},
    {"EPDM": 55, "Carbon Black N330": 25, "Paraffinic Oil": 10, "Zinc Oxide": 3},
    {"EPDM": 50, "Carbon Black N330": 30, "Paraffinic Oil": 12, "Zinc Oxide": 3},
    {"Silicone Rubber (VMQ)": 65, "Silica (Precipitated)": 25, "Titanium Dioxide": 5},
    {"SBR": 50, "Natural Rubber (NR)": 15, "Carbon Black N330": 25, "Paraffinic Oil": 5},
    {"SBR": 45, "Natural Rubber (NR)": 20, "Silica (Precipitated)": 20, "Paraffinic Oil": 8},
    {"Natural Rubber (NR)": 55, "SBR": 15, "Carbon Black N330": 20, "Zinc Oxide": 3},
    {"Natural Rubber (NR)": 45, "SBR": 25, "Carbon Black N330": 22, "Zinc Oxide": 3},
    {"Nitrile Rubber (NBR)": 50, "Carbon Black N330": 30, "Clay (Kaolin)": 8},
    {"EPDM": 60, "Carbon Black N330": 20, "Calcium Carbonate": 10, "Zinc Oxide": 3},
    {"Silicone Rubber (VMQ)": 70, "Silica (Precipitated)": 20, "Magnesium Oxide": 5},
    {"Natural Rubber (NR)": 65, "Carbon Black N330": 20, "Naphthenic Oil": 8, "Zinc Oxide": 3},
    {"SBR": 55, "Carbon Black N330": 28, "Paraffinic Oil": 10, "Zinc Oxide": 3},
    {"Nitrile Rubber (NBR)": 45, "Carbon Black N330": 30, "Naphthenic Oil": 5, "Zinc Oxide": 3},
    {"EPDM": 45, "Carbon Black N330": 35, "Paraffinic Oil": 8, "Zinc Oxide": 3},
    {"Natural Rubber (NR)": 40, "SBR": 30, "Carbon Black N330": 20, "Zinc Oxide": 3},
]

# Approximate property values correlated with composition
DEMO_PROPERTIES = {
    "tensile_strength_mpa": [22, 24, 18, 18, 20, 15, 12, 9, 20, 16, 23, 21, 17, 14, 8, 18, 19, 16, 13, 20],
    "elongation_percent":   [450, 500, 600, 300, 280, 350, 300, 400, 400, 500, 480, 460, 320, 340, 420, 550, 380, 310, 290, 470],
    "hardness_shore_a":     [65, 55, 40, 70, 72, 60, 65, 50, 62, 58, 60, 63, 68, 62, 48, 42, 64, 69, 67, 61],
    "thermal_stability_c":  [100, 105, 95, 120, 115, 150, 140, 280, 90, 92, 102, 98, 110, 145, 285, 98, 88, 118, 142, 96],
    "compression_set_pct":  [18, 15, 10, 22, 25, 20, 25, 15, 20, 18, 16, 17, 24, 22, 14, 12, 21, 23, 26, 19],
    "density_g_cm3":        [1.15, 1.13, 1.08, 1.25, 1.26, 1.10, 1.12, 1.18, 1.18, 1.12, 1.14, 1.16, 1.24, 1.11, 1.19, 1.09, 1.19, 1.23, 1.13, 1.15],
}


def train_demo(property_types: list[str] | None = None):
    """Train models with synthetic demo data — no database needed."""
    embedder = CompositionEmbedder()
    trainer = ModelTrainer()

    # Embed all compositions
    X = embedder.embed_batch(DEMO_COMPOSITIONS)
    types_to_train = property_types or PROPERTY_TYPES

    print(f"Training on {len(DEMO_COMPOSITIONS)} demo compositions, {X.shape[1]}-dim embeddings")
    print()

    for prop_type in types_to_train:
        if prop_type not in DEMO_PROPERTIES:
            print(f"  SKIP {prop_type} — no demo data")
            continue

        y = np.array(DEMO_PROPERTIES[prop_type], dtype=np.float32)
        result = trainer.train_ensemble(X, y, prop_type, n_models=5)
        print(f"  {prop_type}:")
        print(f"    models: {result['n_models']}, val R2: {result['mean_val_r2']:.3f}")
        print(f"    saved:  {result['model_path']}")
        print()

    print("Done. Models ready for prediction.")


async def train_from_db(property_types: list[str] | None = None):
    """Train models from actual database data."""
    from src.models.base import async_session
    from src.models.formulation import MaterialFormulation
    from src.models.measured_property import MeasuredProperty
    from sqlalchemy import select

    embedder = CompositionEmbedder()
    trainer = ModelTrainer()
    types_to_train = property_types or PROPERTY_TYPES

    async with async_session() as session:
        # Load all formulations with embeddings
        result = await session.execute(
            select(MaterialFormulation).where(MaterialFormulation.embedding.isnot(None))
        )
        formulations = result.scalars().all()

        if not formulations:
            print("No formulations with embeddings found in DB. Use --demo for synthetic data.")
            return

        print(f"Found {len(formulations)} formulations with embeddings")

        for prop_type in types_to_train:
            # Get formulations that have this property measured
            prop_result = await session.execute(
                select(MeasuredProperty).where(MeasuredProperty.property_type == prop_type)
            )
            props = prop_result.scalars().all()

            # Build X, y arrays
            form_id_to_embedding = {f.id: f.embedding for f in formulations}
            X_list, y_list = [], []
            for prop in props:
                emb = form_id_to_embedding.get(prop.formulation_id)
                if emb is not None:
                    X_list.append(np.array(emb, dtype=np.float32))
                    y_list.append(float(prop.value))

            if len(X_list) < 5:
                print(f"  SKIP {prop_type} — only {len(X_list)} samples (need >= 5)")
                continue

            X = np.array(X_list)
            y = np.array(y_list, dtype=np.float32)

            result = trainer.train_ensemble(X, y, prop_type, n_models=5)
            print(f"  {prop_type}: {len(X_list)} samples, val R2: {result['mean_val_r2']:.3f}")
            print(f"    saved: {result['model_path']}")

    print("\nDone. Models ready for prediction.")


def main():
    parser = argparse.ArgumentParser(description="Train ML property prediction models")
    parser.add_argument("--initial", action="store_true", help="Train all models from DB data")
    parser.add_argument("--demo", action="store_true", help="Train with synthetic demo data (no DB)")
    parser.add_argument("--property", type=str, help="Train a specific property type only")
    args = parser.parse_args()

    prop_types = [args.property] if args.property else None

    if args.demo:
        train_demo(prop_types)
    elif args.initial or args.property:
        asyncio.run(train_from_db(prop_types))
    else:
        print("Usage:")
        print("  uv run python -m src.ml --demo       Train with synthetic data (no DB)")
        print("  uv run python -m src.ml --initial     Train from DB data")
        print("  uv run python -m src.ml --property tensile_strength_mpa")


if __name__ == "__main__":
    main()
