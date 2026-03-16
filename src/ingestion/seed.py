"""Seed database with sample ingredients and formulations for development/demo.

Usage: uv run python -m src.ingestion.seed
"""

import asyncio
import uuid
import numpy as np
from decimal import Decimal

from src.models.base import engine, async_session, Base
from src.models.ingredient import Ingredient, AvailabilityStatus
from src.models.formulation import MaterialFormulation, ProductionStatus, SourceType
from src.models.formulation_ingredient import FormulationIngredient
from src.models.measured_property import MeasuredProperty, ConfidenceLevel
from src.ml.embeddings import CompositionEmbedder

# ---------------------------------------------------------------------------
# Sample data
# ---------------------------------------------------------------------------

INGREDIENTS = [
    {"name": "Natural Rubber (NR)", "cas_number": "9006-04-6", "category": "elastomer", "cost_per_kg": 2.50},
    {"name": "Styrene-Butadiene Rubber (SBR)", "cas_number": "9003-55-8", "category": "elastomer", "cost_per_kg": 1.80},
    {"name": "Ethylene Propylene Diene (EPDM)", "cas_number": "25038-36-2", "category": "elastomer", "cost_per_kg": 3.20},
    {"name": "Nitrile Rubber (NBR)", "cas_number": "9003-18-3", "category": "elastomer", "cost_per_kg": 3.50},
    {"name": "Silicone Rubber (VMQ)", "cas_number": "63148-62-9", "category": "elastomer", "cost_per_kg": 8.00},
    {"name": "Carbon Black N330", "cas_number": "1333-86-4", "category": "filler", "cost_per_kg": 1.20},
    {"name": "Silica (Precipitated)", "cas_number": "7631-86-9", "category": "filler", "cost_per_kg": 1.50},
    {"name": "Calcium Carbonate", "cas_number": "471-34-1", "category": "filler", "cost_per_kg": 0.30},
    {"name": "Zinc Oxide", "cas_number": "1314-13-2", "category": "activator", "cost_per_kg": 2.80},
    {"name": "Stearic Acid", "cas_number": "57-11-4", "category": "activator", "cost_per_kg": 1.10},
    {"name": "Sulfur", "cas_number": "7704-34-9", "category": "vulcanizing_agent", "cost_per_kg": 0.50},
    {"name": "TBBS Accelerator", "cas_number": "95-31-8", "category": "accelerator", "cost_per_kg": 5.50},
    {"name": "DPG Accelerator", "cas_number": "102-06-7", "category": "accelerator", "cost_per_kg": 4.80},
    {"name": "Paraffinic Oil", "cas_number": "64742-65-0", "category": "plasticizer", "cost_per_kg": 1.00},
    {"name": "Naphthenic Oil", "cas_number": "64742-53-6", "category": "plasticizer", "cost_per_kg": 1.30},
    {"name": "IPPD Antioxidant", "cas_number": "101-72-4", "category": "antioxidant", "cost_per_kg": 6.00},
    {"name": "TMQ Antioxidant", "cas_number": "26780-96-1", "category": "antioxidant", "cost_per_kg": 5.20},
    {"name": "Titanium Dioxide", "cas_number": "13463-67-7", "category": "pigment", "cost_per_kg": 3.00},
    {"name": "Clay (Kaolin)", "cas_number": "1332-58-7", "category": "filler", "cost_per_kg": 0.25},
    {"name": "Magnesium Oxide", "cas_number": "1309-48-4", "category": "activator", "cost_per_kg": 1.50},
]

# Formulations: name -> {ingredients: {name: %}, properties: {type: (value, unit)}}
FORMULATIONS = [
    {
        "name": "Tire Tread Compound A",
        "domain": "automotive",
        "ingredients": {"Natural Rubber (NR)": 50, "Styrene-Butadiene Rubber (SBR)": 20, "Carbon Black N330": 22, "Zinc Oxide": 3, "Stearic Acid": 1, "Sulfur": 2, "TBBS Accelerator": 1, "IPPD Antioxidant": 1},
        "properties": {"tensile_strength_mpa": (22.5, "MPa"), "elongation_percent": (450, "%"), "hardness_shore_a": (65, "Shore A"), "density_g_cm3": (1.15, "g/cm3")},
    },
    {
        "name": "Engine Mount Compound",
        "domain": "automotive",
        "ingredients": {"Natural Rubber (NR)": 60, "Carbon Black N330": 30, "Zinc Oxide": 3, "Stearic Acid": 1, "Sulfur": 2.5, "TBBS Accelerator": 1.5, "IPPD Antioxidant": 1, "TMQ Antioxidant": 1},
        "properties": {"tensile_strength_mpa": (25.0, "MPa"), "elongation_percent": (500, "%"), "hardness_shore_a": (55, "Shore A"), "compression_set_pct": (15, "%")},
    },
    {
        "name": "Seal Compound EPDM-1",
        "domain": "sealing",
        "ingredients": {"Ethylene Propylene Diene (EPDM)": 55, "Carbon Black N330": 25, "Paraffinic Oil": 10, "Zinc Oxide": 3, "Stearic Acid": 1, "Sulfur": 2, "TBBS Accelerator": 1, "Calcium Carbonate": 3},
        "properties": {"tensile_strength_mpa": (15.0, "MPa"), "elongation_percent": (350, "%"), "hardness_shore_a": (60, "Shore A"), "thermal_stability_c": (150, "C"), "compression_set_pct": (20, "%")},
    },
    {
        "name": "Chemical Resistant Gasket",
        "domain": "industrial",
        "ingredients": {"Nitrile Rubber (NBR)": 60, "Carbon Black N330": 20, "Silica (Precipitated)": 10, "Zinc Oxide": 3, "Stearic Acid": 1, "Sulfur": 2, "DPG Accelerator": 1, "TMQ Antioxidant": 1, "Naphthenic Oil": 2},
        "properties": {"tensile_strength_mpa": (18.0, "MPa"), "hardness_shore_a": (70, "Shore A"), "thermal_stability_c": (120, "C")},
    },
    {
        "name": "High-Temp Silicone Seal",
        "domain": "aerospace",
        "ingredients": {"Silicone Rubber (VMQ)": 65, "Silica (Precipitated)": 25, "Titanium Dioxide": 5, "Magnesium Oxide": 3, "Calcium Carbonate": 2},
        "properties": {"tensile_strength_mpa": (9.0, "MPa"), "elongation_percent": (400, "%"), "hardness_shore_a": (50, "Shore A"), "thermal_stability_c": (280, "C")},
    },
    {
        "name": "Conveyor Belt Cover",
        "domain": "industrial",
        "ingredients": {"Styrene-Butadiene Rubber (SBR)": 50, "Natural Rubber (NR)": 15, "Carbon Black N330": 25, "Paraffinic Oil": 5, "Zinc Oxide": 2, "Stearic Acid": 1, "Sulfur": 1.5, "TBBS Accelerator": 0.5},
        "properties": {"tensile_strength_mpa": (20.0, "MPa"), "elongation_percent": (400, "%"), "hardness_shore_a": (62, "Shore A"), "density_g_cm3": (1.18, "g/cm3")},
    },
    {
        "name": "Vibration Dampener",
        "domain": "automotive",
        "ingredients": {"Natural Rubber (NR)": 70, "Carbon Black N330": 15, "Naphthenic Oil": 8, "Zinc Oxide": 3, "Stearic Acid": 1, "Sulfur": 1.5, "TBBS Accelerator": 0.8, "IPPD Antioxidant": 0.7},
        "properties": {"tensile_strength_mpa": (18.0, "MPa"), "elongation_percent": (600, "%"), "hardness_shore_a": (40, "Shore A"), "compression_set_pct": (10, "%")},
    },
    {
        "name": "Shoe Sole Compound",
        "domain": "footwear",
        "ingredients": {"Styrene-Butadiene Rubber (SBR)": 45, "Natural Rubber (NR)": 20, "Silica (Precipitated)": 20, "Paraffinic Oil": 8, "Zinc Oxide": 2, "Stearic Acid": 1, "Sulfur": 1.5, "DPG Accelerator": 1, "TBBS Accelerator": 0.5, "Titanium Dioxide": 1},
        "properties": {"tensile_strength_mpa": (16.0, "MPa"), "elongation_percent": (500, "%"), "hardness_shore_a": (58, "Shore A"), "density_g_cm3": (1.12, "g/cm3")},
    },
    {
        "name": "Oil-Resistant Hose Liner",
        "domain": "industrial",
        "ingredients": {"Nitrile Rubber (NBR)": 55, "Carbon Black N330": 25, "Clay (Kaolin)": 8, "Zinc Oxide": 3, "Stearic Acid": 1, "Sulfur": 2, "TBBS Accelerator": 1, "TMQ Antioxidant": 1, "DPG Accelerator": 0.5, "Naphthenic Oil": 3.5},
        "properties": {"tensile_strength_mpa": (17.0, "MPa"), "hardness_shore_a": (68, "Shore A"), "thermal_stability_c": (110, "C"), "density_g_cm3": (1.25, "g/cm3")},
    },
    {
        "name": "Weatherstrip EPDM-2",
        "domain": "automotive",
        "ingredients": {"Ethylene Propylene Diene (EPDM)": 50, "Carbon Black N330": 30, "Paraffinic Oil": 12, "Zinc Oxide": 3, "Stearic Acid": 1, "Sulfur": 1.5, "TBBS Accelerator": 0.8, "IPPD Antioxidant": 0.7, "Calcium Carbonate": 1},
        "properties": {"tensile_strength_mpa": (12.0, "MPa"), "elongation_percent": (300, "%"), "hardness_shore_a": (65, "Shore A"), "thermal_stability_c": (140, "C"), "compression_set_pct": (25, "%")},
    },
]


async def seed():
    """Seed database with sample ingredients and formulations."""
    print("Seeding database...")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    embedder = CompositionEmbedder()
    ingredient_map: dict[str, uuid.UUID] = {}

    async with async_session() as session:
        # --- Ingredients ---
        print(f"  Creating {len(INGREDIENTS)} ingredients...")
        for ing_data in INGREDIENTS:
            ing_id = uuid.uuid4()
            ing = Ingredient(
                id=ing_id,
                name=ing_data["name"],
                cas_number=ing_data["cas_number"],
                category=ing_data["category"],
                cost_per_kg=Decimal(str(ing_data["cost_per_kg"])),
                availability_status=AvailabilityStatus.available,
            )
            session.add(ing)
            ingredient_map[ing_data["name"]] = ing_id

        await session.flush()

        # --- Formulations ---
        print(f"  Creating {len(FORMULATIONS)} formulations with embeddings...")
        for form_data in FORMULATIONS:
            # Compute embedding
            composition = {k: float(v) for k, v in form_data["ingredients"].items()}
            embedding = embedder.embed(composition)

            formulation = MaterialFormulation(
                name=form_data["name"],
                description=f"Sample {form_data['domain']} formulation",
                application_domain=form_data["domain"],
                production_status=ProductionStatus.validated,
                source_type=SourceType.manual,
                source_reference="seed_data",
                embedding=embedding.tolist(),
            )
            session.add(formulation)
            await session.flush()

            # Junction table entries
            for ing_name, pct in form_data["ingredients"].items():
                if ing_name in ingredient_map:
                    fi = FormulationIngredient(
                        formulation_id=formulation.id,
                        ingredient_id=ingredient_map[ing_name],
                        percentage=Decimal(str(pct)),
                        role=None,
                    )
                    session.add(fi)

            # Measured properties
            for prop_type, (value, unit) in form_data["properties"].items():
                mp = MeasuredProperty(
                    formulation_id=formulation.id,
                    property_type=prop_type,
                    value=Decimal(str(value)),
                    unit=unit,
                    confidence=ConfidenceLevel.measured,
                    source="seed_data",
                )
                session.add(mp)

        await session.commit()

    print(f"  Done: {len(INGREDIENTS)} ingredients, {len(FORMULATIONS)} formulations")
    print("  Each formulation has a 512-dim pgvector embedding for similarity search.")


if __name__ == "__main__":
    asyncio.run(seed())
