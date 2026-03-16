from pydantic import BaseModel, Field
from uuid import UUID

class PerformanceEnvelope(BaseModel):
    maintain_properties: list[str]
    tolerance_percent: float = 10.0

class SubstitutionRequest(BaseModel):
    formulation_id: UUID
    ingredient_to_replace_id: UUID
    reason: str = "general"  # regulatory_ban, supply_chain, cost, sustainability
    performance_envelope: PerformanceEnvelope
    regulatory_requirements: list[str] = Field(default_factory=list)
    max_candidates: int = Field(default=10, ge=1, le=100)

class SubstituteCandidate(BaseModel):
    ingredient_name: str
    cas_number: str | None = None
    predicted_impact: dict = Field(default_factory=dict)
    regulatory_status: list[dict] = Field(default_factory=list)
    is_multi_ingredient: bool = False
    components: list[dict] = Field(default_factory=list)
    similarity_score: float = 0.0
