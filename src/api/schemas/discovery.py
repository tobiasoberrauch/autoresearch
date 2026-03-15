from pydantic import BaseModel, Field
from uuid import UUID
from src.api.schemas.base import PropertyTargetSchema

class DiscoveryConstraints(BaseModel):
    exclude_ingredients: list[UUID] = Field(default_factory=list)
    max_candidates: int = Field(default=10, ge=1, le=100)

class DiscoveryRequest(BaseModel):
    description: str
    targets: list[PropertyTargetSchema]
    constraints: DiscoveryConstraints = Field(default_factory=DiscoveryConstraints)

class ValidationStep(BaseModel):
    property: str
    test_method: str
    estimated_cost: str | None = None

class ValidationPlan(BaseModel):
    candidate_id: UUID | None = None
    steps: list[ValidationStep] = Field(default_factory=list)
    estimated_duration: str = "4-8 weeks"
    estimated_resources: str = ""

class DiscoveryCandidateResponse(BaseModel):
    candidate_id: UUID | None = None
    rank: int
    composition_summary: str = ""
    predicted_properties: list[dict] = Field(default_factory=list)
    confidence_intervals: list[dict] = Field(default_factory=list)
    literature_references: list[dict] = Field(default_factory=list)
    validation_plan: ValidationPlan | None = None
    synthesis_feasibility: float = 0.0
