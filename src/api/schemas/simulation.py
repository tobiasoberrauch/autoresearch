from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
from datetime import datetime


class SimulationJobCreate(BaseModel):
    composition: dict[str, float]  # {"ingredient": percentage}
    material_domain: str  # polymer, inorganic, alloy, ceramic
    requested_properties: list[str]
    tier: str = "auto"  # auto, pinns, group_contribution, detailed
    accuracy_level: str = "standard"  # screening, standard, high
    session_id: Optional[UUID] = None
    timeout_seconds: int = 1800


class PropertyValue(BaseModel):
    value: float
    unit: str
    uncertainty: Optional[float] = None


class ExplainabilityData(BaseModel):
    report_type: str  # shap_lime, equation_trace, convergence_analysis
    feature_importances: Optional[dict] = None
    equation_chain: Optional[dict] = None
    convergence_data: Optional[dict] = None
    compliance_summary: Optional[str] = None


class RegulatoryData(BaseModel):
    overall_compliance: str  # compliant, flagged, non_compliant
    reach_flags: dict  # {ingredient: {svhc: bool, restricted: bool}}
    cbam_co2e_per_kg: Optional[float] = None
    dpp_readiness_score: Optional[int] = None
    flagged_reasons: Optional[list[str]] = None


class SimulationResultData(BaseModel):
    property_values: dict[str, PropertyValue]
    is_partial: bool = False


class SimulationJobResponse(BaseModel):
    job_id: UUID
    status: str
    tier: str
    composition_hash: str
    estimated_duration_ms: Optional[int] = None
    created_at: datetime


class SimulationJobDetailResponse(BaseModel):
    job_id: UUID
    status: str
    tier: str
    detailed_method: Optional[str] = None
    runtime_ms: Optional[int] = None
    result: Optional[SimulationResultData] = None
    explainability: Optional[ExplainabilityData] = None
    regulatory: Optional[RegulatoryData] = None
    created_at: datetime
    completed_at: Optional[datetime] = None


class CascadeResponse(BaseModel):
    cascade_job_id: UUID
    parent_job_id: UUID
    from_tier: str
    to_tier: str
    status: str


class ComparisonRequest(BaseModel):
    candidate_id: UUID
    composition: dict[str, float]
    ml_predictions: dict[str, PropertyValue]
    simulation_result_id: UUID


class PropertyComparison(BaseModel):
    ml_value: float
    sim_value: float
    deviation_percent: float
    flagged: bool
    threshold: float = 20.0


class ComparisonResponse(BaseModel):
    comparisons: dict[str, PropertyComparison]
    overall_agreement: str  # good, moderate, poor
    flagged_properties: list[str]


class SimulationBackendResponse(BaseModel):
    id: UUID
    name: str
    material_domain: str
    tier: str
    simulation_type: str
    supported_properties: list[str]
    accuracy_level: str
    is_enabled: bool


class SimulationBackendUpdate(BaseModel):
    accuracy_level: Optional[str] = None
    max_timeout_seconds: Optional[int] = None
    max_concurrent_jobs: Optional[int] = None
    is_enabled: Optional[bool] = None
    config: Optional[dict] = None
