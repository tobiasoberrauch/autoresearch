from pydantic import BaseModel, Field
from uuid import UUID
from typing import Optional
from src.api.schemas.base import PropertyTargetSchema, Warning


class OptimizationConstraints(BaseModel):
    exclude_ingredients: list[UUID] = Field(default_factory=list)
    max_candidates: int = Field(default=10, ge=1, le=100)


class OptimizationRequest(BaseModel):
    formulation_id: UUID
    targets: list[PropertyTargetSchema]
    constraints: OptimizationConstraints = Field(default_factory=OptimizationConstraints)


class PredictionResponse(BaseModel):
    property_type: str
    predicted_value: float
    confidence_low: float
    confidence_high: float
    prediction_method: str
    unit: str = ""


class LiteratureRefResponse(BaseModel):
    title: str
    doi: str | None = None
    relevance_score: float = 0.0


class CandidateResponse(BaseModel):
    candidate_id: UUID | None = None
    rank: int
    overall_score: float
    proposed_composition: list[dict] = Field(default_factory=list)
    predictions: list[PredictionResponse] = Field(default_factory=list)
    toxicity_status: str = "unknown"
    toxicity_details: dict | None = None
    pareto_front: bool = False
    literature_references: list[LiteratureRefResponse] = Field(default_factory=list)


class OptimizationResultResponse(BaseModel):
    session_id: UUID
    session_type: str = "optimization"
    status: str
    candidates: list[CandidateResponse] = Field(default_factory=list)
    warnings: list[Warning] = Field(default_factory=list)
