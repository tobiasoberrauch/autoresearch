from pydantic import BaseModel, Field
from uuid import UUID

class CustomerContext(BaseModel):
    industry: str | None = None
    application: str | None = None

class CustomerResponseRequest(BaseModel):
    customer_requirement: str
    customer_context: CustomerContext = Field(default_factory=CustomerContext)
    max_candidates: int = Field(default=5, ge=1, le=50)

class ExistingMatch(BaseModel):
    formulation_id: UUID
    name: str
    match_score: float
    properties: list[dict] = Field(default_factory=list)

class ResponsePackage(BaseModel):
    existing_matches: list[ExistingMatch] = Field(default_factory=list)
    new_candidates: list[dict] = Field(default_factory=list)
    extracted_targets: list[dict] = Field(default_factory=list)
