from uuid import UUID
from sqlalchemy import select, and_, text
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.formulation import MaterialFormulation
from src.models.measured_property import MeasuredProperty
from src.models.formulation_ingredient import FormulationIngredient
from src.models.ingredient import Ingredient
from src.ml.embeddings import CompositionEmbedder

class FormulationSearchService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.embedder = CompositionEmbedder()

    async def search_similar(
        self,
        query_embedding: list[float],
        threshold: float = 0.7,
        limit: int = 20,
        property_filters: list[dict] | None = None,
    ) -> list[dict]:
        """Hybrid search: vector similarity + structured property filters."""
        # pgvector cosine distance search
        stmt = (
            select(
                MaterialFormulation,
                MaterialFormulation.embedding.cosine_distance(query_embedding).label("distance"),
            )
            .where(MaterialFormulation.embedding.isnot(None))
            .order_by("distance")
            .limit(limit)
        )

        result = await self.db.execute(stmt)
        formulations = []
        for row in result:
            formulation = row[0]
            distance = row[1]
            similarity = 1 - distance
            if similarity >= threshold:
                formulations.append({
                    "formulation": formulation,
                    "similarity_score": round(similarity, 4),
                })
        return formulations

    async def search_by_properties(
        self,
        property_filters: list[dict],
        limit: int = 20,
    ) -> list[dict]:
        """Search by property range filters. Each filter: {property_type, operator, value}"""
        stmt = select(MaterialFormulation).join(MeasuredProperty)
        for f in property_filters:
            if f["operator"] == "gt":
                stmt = stmt.where(
                    and_(
                        MeasuredProperty.property_type == f["property_type"],
                        MeasuredProperty.value > f["value"],
                    )
                )
            elif f["operator"] == "lt":
                stmt = stmt.where(
                    and_(
                        MeasuredProperty.property_type == f["property_type"],
                        MeasuredProperty.value < f["value"],
                    )
                )
        stmt = stmt.limit(limit)
        result = await self.db.execute(stmt)
        return [{"formulation": r, "similarity_score": None} for r in result.scalars().all()]
