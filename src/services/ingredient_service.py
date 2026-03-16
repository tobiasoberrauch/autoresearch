"""Ingredient management service — async CRUD using existing Ingredient model."""
import csv
import logging
from uuid import UUID
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.ingredient import Ingredient
from src.models.base import async_session

logger = logging.getLogger(__name__)


class IngredientService:
    """Manages ingredient vocabulary for GAN training."""

    async def create_from_csv(self, file_path: str) -> dict:
        """Import ingredients from CSV (columns: name, category, cas_number).
        Returns dict with counts: imported, skipped_duplicates."""
        imported = 0
        skipped = []

        with open(file_path, 'r') as f:
            reader = csv.DictReader(f)
            async with async_session() as session:
                for row in reader:
                    name = row.get('name', '').strip()
                    category = row.get('category', 'unknown').strip()
                    cas_number = row.get('cas_number', '').strip() or None

                    if not name:
                        continue

                    # Check for duplicate
                    existing = await session.execute(
                        select(Ingredient).where(Ingredient.name == name)
                    )
                    if existing.scalar_one_or_none():
                        skipped.append(name)
                        continue

                    ingredient = Ingredient(
                        name=name,
                        category=category,
                        cas_number=cas_number,
                    )
                    session.add(ingredient)
                    imported += 1

                await session.commit()

        return {"imported": imported, "skipped": skipped}

    async def add(self, name: str, category: str = "unknown", cas_number: str | None = None) -> dict:
        """Add a single ingredient. Returns the created ingredient or error."""
        async with async_session() as session:
            existing = await session.execute(
                select(Ingredient).where(Ingredient.name == name)
            )
            if existing.scalar_one_or_none():
                return {"error": f"Ingredient '{name}' already exists", "duplicate": True}

            ingredient = Ingredient(name=name, category=category, cas_number=cas_number)
            session.add(ingredient)
            await session.commit()
            return {"name": name, "category": category, "cas_number": cas_number, "id": str(ingredient.id)}

    async def remove(self, name: str) -> dict:
        """Remove an ingredient by name. Returns info about affected formulations."""
        async with async_session() as session:
            result = await session.execute(
                select(Ingredient).where(Ingredient.name == name)
            )
            ingredient = result.scalar_one_or_none()
            if not ingredient:
                return {"error": f"Ingredient '{name}' not found"}

            # Count affected formulations
            from src.models.formulation_ingredient import FormulationIngredient
            count_result = await session.execute(
                select(func.count()).where(FormulationIngredient.ingredient_id == ingredient.id)
            )
            affected = count_result.scalar()

            await session.delete(ingredient)
            await session.commit()
            return {"removed": name, "affected_formulations": affected}

    async def list_all(self, category: str | None = None) -> list[dict]:
        """List all ingredients, optionally filtered by category."""
        async with async_session() as session:
            query = select(Ingredient).order_by(Ingredient.name)
            if category:
                query = query.where(Ingredient.category == category)

            result = await session.execute(query)
            ingredients = result.scalars().all()
            return [
                {"name": i.name, "category": i.category, "cas_number": i.cas_number, "id": str(i.id)}
                for i in ingredients
            ]

    async def get_by_name(self, name: str) -> dict | None:
        """Get a single ingredient by name."""
        async with async_session() as session:
            result = await session.execute(
                select(Ingredient).where(Ingredient.name == name)
            )
            i = result.scalar_one_or_none()
            if not i:
                return None
            return {"name": i.name, "category": i.category, "cas_number": i.cas_number, "id": str(i.id)}

    async def get_or_create(self, name: str, category: str = "unknown") -> dict:
        """Get existing ingredient or create with given category. Used during CSV import."""
        async with async_session() as session:
            result = await session.execute(
                select(Ingredient).where(Ingredient.name == name)
            )
            existing = result.scalar_one_or_none()
            if existing:
                return {"name": existing.name, "id": str(existing.id), "created": False}

            ingredient = Ingredient(name=name, category=category)
            session.add(ingredient)
            await session.commit()
            await session.refresh(ingredient)
            return {"name": ingredient.name, "id": str(ingredient.id), "created": True}

    async def get_all_names(self) -> list[str]:
        """Get list of all ingredient names."""
        async with async_session() as session:
            result = await session.execute(
                select(Ingredient.name).order_by(Ingredient.name)
            )
            return [row[0] for row in result.all()]
