from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
from datetime import datetime


class PropertyTarget(BaseModel):
    min: Optional[float] = None
    max: Optional[float] = None
    unit: str


class GenerationConstraints(BaseModel):
    max_ingredients: Optional[int] = None
    excluded_ingredients: Optional[list[str]] = None
    max_candidates: Optional[int] = None


class GenerationRequestCreate(BaseModel):
    session_id: UUID
    engine_type: str  # gan, diffusion
    material_domain: str
    target_properties: dict[str, PropertyTarget]
    constraints: Optional[GenerationConstraints] = None
    auto_simulate: bool = True


class GenerationRequestResponse(BaseModel):
    request_id: UUID
    engine_type: str
    status: str
    estimated_candidates: Optional[int] = None
    auto_simulate: bool


class GeneratedCandidateResponse(BaseModel):
    id: UUID
    composition: dict[str, float]
    provenance: str  # gan_generated, diffusion_refined
    generation_score: Optional[float] = None
    simulation_tier: Optional[str] = None
    properties: Optional[dict] = None
    regulatory: Optional[dict] = None


class GenerationDetailResponse(BaseModel):
    request_id: UUID
    status: str
    candidates_generated: int
    candidates_simulated: int
    candidates_compliant: int
    top_candidates: list[GeneratedCandidateResponse]


class RefineRequest(BaseModel):
    candidate_ids: list[UUID]
    refinement_target: str = "energy_minimum"
    auto_simulate: bool = True


class RefineResponse(BaseModel):
    request_id: UUID
    engine_type: str = "diffusion"
    status: str
    source_candidates: int
