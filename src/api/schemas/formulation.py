from pydantic import BaseModel, Field
from uuid import UUID
from typing import Optional


class IngredientInFormulation(BaseModel):
    ingredient_id: UUID | None = None
    name: str
    percentage: float | None = None
    role: str | None = None


class PropertyResponse(BaseModel):
    property_type: str
    value: float
    unit: str


class FormulationResponse(BaseModel):
    id: UUID
    name: str
    application_domain: str
    production_status: str
    ingredients: list[IngredientInFormulation] = Field(default_factory=list)
    properties: list[PropertyResponse] = Field(default_factory=list)
    similarity_score: float | None = None


class FormulationDetailResponse(FormulationResponse):
    description: str | None = None
    source_type: str | None = None
    source_reference: str | None = None


class IngredientResponse(BaseModel):
    id: UUID
    name: str
    cas_number: str | None = None
    category: str
    availability_status: str
    toxicity_summary: dict | None = None
    regulatory_status: list[dict] = Field(default_factory=list)
