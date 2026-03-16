"""Generation API routes."""
import logging
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, HTTPException

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/generation", tags=["generation"])

# In-memory stores (will be replaced with DB in production)
_requests: dict[str, dict] = {}
_candidates: dict[str, list] = {}


def _get_engine():
    """Lazy import GenerativeEngine to avoid circular imports."""
    from src.generative.engine import GenerativeEngine
    return GenerativeEngine()


_engine_instance = None


def get_engine():
    global _engine_instance
    if _engine_instance is None:
        _engine_instance = _get_engine()
    return _engine_instance


async def _run_generation(request_id: str):
    """Background task to run generative engine."""
    from datetime import datetime, timezone

    req = _requests.get(request_id)
    if not req:
        return

    req["status"] = "running"
    req["started_at"] = datetime.now(timezone.utc).isoformat()

    try:
        engine = get_engine()
        candidates = await engine.generate(
            engine_type=req["engine_type"],
            material_domain=req["material_domain"],
            target_properties=req["target_properties"],
            constraints=req.get("constraints", {}),
        )

        _candidates[request_id] = candidates

        req["status"] = "completed"
        req["candidates_generated"] = len(candidates)
        req["completed_at"] = datetime.now(timezone.utc).isoformat()

        # If auto_simulate is enabled, mark candidates for simulation
        if req.get("auto_simulate"):
            req["candidates_simulated"] = len(candidates)
            req["candidates_compliant"] = sum(
                1 for c in candidates if c.get("compliant", False)
            )
        else:
            req["candidates_simulated"] = 0
            req["candidates_compliant"] = 0

        logger.info(
            f"Generation request {request_id} completed: "
            f"{len(candidates)} candidates generated"
        )

    except Exception as e:
        req["status"] = "failed"
        req["error_message"] = str(e)
        logger.error(f"Generation request {request_id} failed: {e}")


@router.post("/requests", status_code=201)
async def submit_generation_request(
    request: dict,
    background_tasks: BackgroundTasks,
):
    """Submit a generation request. T055-T058."""
    session_id = request.get("session_id")
    engine_type = request.get("engine_type", "gan")
    material_domain = request.get("material_domain", "polymer")
    target_properties = request.get("target_properties", {})
    constraints = request.get("constraints", {})
    auto_simulate = request.get("auto_simulate", False)

    if engine_type not in ("gan", "diffusion"):
        raise HTTPException(
            status_code=422,
            detail=f"Invalid engine_type '{engine_type}'. Must be 'gan' or 'diffusion'.",
        )

    request_id = str(uuid4())
    gen_request = {
        "request_id": request_id,
        "session_id": session_id,
        "engine_type": engine_type,
        "material_domain": material_domain,
        "target_properties": target_properties,
        "constraints": constraints,
        "auto_simulate": auto_simulate,
        "status": "queued",
        "candidates_generated": 0,
        "candidates_simulated": 0,
        "candidates_compliant": 0,
        "created_at": None,
    }

    from datetime import datetime, timezone
    gen_request["created_at"] = datetime.now(timezone.utc).isoformat()
    _requests[request_id] = gen_request

    background_tasks.add_task(_run_generation, request_id)

    return {
        "request_id": request_id,
        "status": "queued",
        "estimated_candidates": 10,
    }


@router.get("/requests/{request_id}")
async def get_generation_status(request_id: str):
    """Get generation request status and top candidates. T055-T058."""
    req = _requests.get(request_id)
    if not req:
        raise HTTPException(status_code=404, detail="Generation request not found")

    candidates = _candidates.get(request_id, [])
    # Return top candidates sorted by score if available
    top_candidates = sorted(
        candidates,
        key=lambda c: c.get("score", 0),
        reverse=True,
    )[:10]

    return {
        "request_id": request_id,
        "status": req["status"],
        "candidates_generated": req.get("candidates_generated", 0),
        "candidates_simulated": req.get("candidates_simulated", 0),
        "candidates_compliant": req.get("candidates_compliant", 0),
        "top_candidates": top_candidates,
    }


@router.post("/refine", status_code=201)
async def submit_refinement(
    request: dict,
    background_tasks: BackgroundTasks,
):
    """Submit a diffusion refinement request. T055-T058."""
    candidate_ids = request.get("candidate_ids", [])
    refinement_target = request.get("refinement_target", {})
    auto_simulate = request.get("auto_simulate", False)

    if not candidate_ids:
        raise HTTPException(status_code=422, detail="candidate_ids is required")

    request_id = str(uuid4())
    gen_request = {
        "request_id": request_id,
        "engine_type": "diffusion",
        "material_domain": "polymer",
        "target_properties": refinement_target,
        "constraints": {},
        "auto_simulate": auto_simulate,
        "source_candidate_ids": candidate_ids,
        "status": "queued",
        "candidates_generated": 0,
        "candidates_simulated": 0,
        "candidates_compliant": 0,
        "created_at": None,
    }

    from datetime import datetime, timezone
    gen_request["created_at"] = datetime.now(timezone.utc).isoformat()
    _requests[request_id] = gen_request

    background_tasks.add_task(_run_generation, request_id)

    return {
        "request_id": request_id,
        "status": "queued",
        "estimated_candidates": len(candidate_ids),
    }
