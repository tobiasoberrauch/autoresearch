"""Formulation import service — CSV import and validation."""
import logging
from pathlib import Path
from uuid import uuid4
from decimal import Decimal

import pandas as pd
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.base import async_session
from src.models.formulation import MaterialFormulation, SourceType
from src.models.formulation_ingredient import FormulationIngredient
from src.models.ingredient import Ingredient

logger = logging.getLogger(__name__)


class FormulationImportService:
    """Imports formulation data from wide-format CSV files."""

    def __init__(self, tolerance: float = 5.0):
        self.tolerance = tolerance

    async def import_file(self, file_path: str, domain: str = "general", tolerance: float | None = None) -> dict:
        """Import formulations from wide-format CSV.

        Columns = ingredient names, values = percentages.
        Returns import statistics.
        """
        tol = tolerance or self.tolerance
        path = Path(file_path)
        if not path.exists():
            return {"error": f"File not found: {file_path}"}

        df = pd.read_csv(file_path)
        if df.empty:
            return {"error": "CSV file is empty", "imported": 0, "skipped": 0}

        ingredient_columns = [col for col in df.columns if col.strip()]

        imported = 0
        skipped = []
        auto_added = []

        async with async_session() as session:
            # Resolve all ingredient names to IDs, auto-creating unknowns
            ingredient_map = {}  # name -> Ingredient object
            for col_name in ingredient_columns:
                name = col_name.strip()
                result = await session.execute(
                    select(Ingredient).where(Ingredient.name == name)
                )
                ing = result.scalar_one_or_none()
                if not ing:
                    ing = Ingredient(name=name, category="unknown")
                    session.add(ing)
                    await session.flush()
                    auto_added.append(name)
                    logger.warning(f"Auto-added unknown ingredient: {name}")
                ingredient_map[name] = ing

            # Import each row as a formulation
            for idx, row in df.iterrows():
                percentages = {}
                for col in ingredient_columns:
                    val = row.get(col)
                    if pd.notna(val) and float(val) > 0:
                        percentages[col.strip()] = float(val)

                # Validate
                total = sum(percentages.values())
                if any(v < 0 for v in percentages.values()):
                    skipped.append({"row": idx + 1, "reason": "negative percentage"})
                    continue

                if abs(total - 100.0) > tol:
                    skipped.append({"row": idx + 1, "reason": f"sum={total:.1f}% outside tolerance"})
                    continue

                if not percentages:
                    skipped.append({"row": idx + 1, "reason": "no valid percentages"})
                    continue

                # Create formulation
                formulation = MaterialFormulation(
                    name=f"import_{path.stem}_{idx+1}_{uuid4().hex[:8]}",
                    application_domain=domain,
                    source_type=SourceType.csv_import,
                    source_reference=str(path.name),
                )
                session.add(formulation)
                await session.flush()

                # Create ingredient links
                for ing_name, pct in percentages.items():
                    ing = ingredient_map[ing_name]
                    fi = FormulationIngredient(
                        formulation_id=formulation.id,
                        ingredient_id=ing.id,
                        percentage=Decimal(str(round(pct, 4))),
                    )
                    session.add(fi)

                imported += 1

            await session.commit()

        return {
            "imported": imported,
            "skipped": len(skipped),
            "skipped_details": skipped,
            "auto_added_ingredients": auto_added,
            "total_rows": len(df),
        }

    async def get_stats(self, domain: str | None = None) -> dict:
        """Get training data statistics."""
        async with async_session() as session:
            # Count formulations
            query = select(func.count()).select_from(MaterialFormulation)
            if domain:
                query = query.where(MaterialFormulation.application_domain == domain)
            total_result = await session.execute(query)
            total = total_result.scalar()

            if total == 0:
                return {"total_formulations": 0, "message": "No training data. Import with: cli.py data import --file formulations.csv"}

            # Count unique ingredients used
            ing_count = await session.execute(
                select(func.count(func.distinct(FormulationIngredient.ingredient_id)))
            )
            unique_ingredients = ing_count.scalar()

            # Top ingredients by frequency
            freq_query = (
                select(
                    Ingredient.name,
                    func.count(FormulationIngredient.id).label("count")
                )
                .join(Ingredient, FormulationIngredient.ingredient_id == Ingredient.id)
                .group_by(Ingredient.name)
                .order_by(func.count(FormulationIngredient.id).desc())
                .limit(10)
            )
            freq_result = await session.execute(freq_query)
            top_ingredients = [
                {"name": row[0], "count": row[1], "frequency_pct": round(row[1] / total * 100, 1)}
                for row in freq_result.all()
            ]

            return {
                "total_formulations": total,
                "unique_ingredients": unique_ingredients,
                "domain": domain or "all",
                "top_ingredients": top_ingredients,
            }
