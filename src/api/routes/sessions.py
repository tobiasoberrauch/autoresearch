from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from uuid import UUID, uuid4
from datetime import datetime
from src.api.schemas.base import SessionResponse, SessionStatusEnum
from src.api.schemas.optimization import OptimizationRequest, OptimizationResultResponse

router = APIRouter()

# In-memory session store (replace with DB in production)
_sessions: dict[UUID, dict] = {}


@router.post("/sessions/optimize", status_code=202, response_model=SessionResponse)
async def create_optimization_session(
    request: OptimizationRequest,
    background_tasks: BackgroundTasks,
):
    session_id = uuid4()
    session = {
        "session_id": session_id,
        "session_type": "optimization",
        "status": "pending",
        "started_at": datetime.utcnow(),
        "completed_at": None,
        "result": None,
    }
    _sessions[session_id] = session
    background_tasks.add_task(_run_optimization, session_id, request)
    return SessionResponse(
        session_id=session_id,
        session_type="optimization",
        status=SessionStatusEnum.pending,
        started_at=session["started_at"],
    )


@router.post("/sessions/substitute", status_code=202, response_model=SessionResponse)
async def create_substitution_session(request: dict, background_tasks: BackgroundTasks):
    session_id = uuid4()
    session = {
        "session_id": session_id, "session_type": "substitution",
        "status": "pending", "started_at": datetime.utcnow(),
        "completed_at": None, "result": None,
    }
    _sessions[session_id] = session
    background_tasks.add_task(_run_substitution, session_id, request)
    return SessionResponse(session_id=session_id, session_type="substitution",
                           status=SessionStatusEnum.pending, started_at=session["started_at"])


@router.post("/sessions/discover", status_code=202, response_model=SessionResponse)
async def create_discovery_session(request: dict, background_tasks: BackgroundTasks):
    session_id = uuid4()
    session = {
        "session_id": session_id, "session_type": "discovery",
        "status": "pending", "started_at": datetime.utcnow(),
        "completed_at": None, "result": None,
    }
    _sessions[session_id] = session
    background_tasks.add_task(_run_discovery, session_id, request)
    return SessionResponse(session_id=session_id, session_type="discovery",
                           status=SessionStatusEnum.pending, started_at=session["started_at"])


@router.post("/sessions/respond", status_code=202, response_model=SessionResponse)
async def create_response_session(request: dict, background_tasks: BackgroundTasks):
    session_id = uuid4()
    session = {
        "session_id": session_id, "session_type": "customer_response",
        "status": "pending", "started_at": datetime.utcnow(),
        "completed_at": None, "result": None,
    }
    _sessions[session_id] = session
    background_tasks.add_task(_run_response, session_id, request)
    return SessionResponse(session_id=session_id, session_type="customer_response",
                           status=SessionStatusEnum.pending, started_at=session["started_at"])


@router.get("/sessions/{session_id}")
async def get_session(session_id: UUID):
    session = _sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    response = {
        "session_id": session["session_id"],
        "session_type": session["session_type"],
        "status": session["status"],
        "started_at": session["started_at"],
        "completed_at": session.get("completed_at"),
    }
    if session["status"] == "completed" and session.get("result"):
        response["candidates"] = session["result"].get("candidates", [])
        response["warnings"] = session["result"].get("warnings", [])
    return response


@router.post("/sessions/{session_id}/candidates/{candidate_id}/feedback")
async def submit_feedback(session_id: UUID, candidate_id: UUID, feedback: dict):
    session = _sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return {
        "candidate_id": str(candidate_id),
        "user_feedback": feedback.get("feedback", "pending"),
        "feedback_notes": feedback.get("notes", ""),
        "recorded_at": datetime.utcnow(),
    }


async def _run_optimization(session_id: UUID, request: OptimizationRequest):
    session = _sessions[session_id]
    session["status"] = "running"
    try:
        from src.agents.optimizer import OptimizerAgent
        agent = OptimizerAgent()
        result = await agent.run(
            session_id=session_id,
            formulation_id=request.formulation_id,
            targets=[t.model_dump() for t in request.targets],
            constraints=request.constraints.model_dump(),
        )
        session["result"] = result
        session["status"] = "completed"
        session["completed_at"] = datetime.utcnow()
    except Exception as e:
        session["status"] = "failed"
        session["result"] = {"error": str(e)}


async def _run_substitution(session_id: UUID, request: dict):
    session = _sessions[session_id]
    session["status"] = "running"
    try:
        from src.agents.substitutor import SubstitutorAgent
        agent = SubstitutorAgent()
        result = await agent.run(
            session_id=session_id,
            ingredient_id=request.get("ingredient_id", ""),
            reason=request.get("reason", ""),
            jurisdictions=request.get("jurisdictions", []),
            max_candidates=request.get("max_candidates", 10),
        )
        session["result"] = result
        session["status"] = "completed"
        session["completed_at"] = datetime.utcnow()
    except Exception as e:
        session["status"] = "failed"
        session["result"] = {"error": str(e)}


async def _run_discovery(session_id: UUID, request: dict):
    session = _sessions[session_id]
    session["status"] = "running"
    try:
        from src.agents.discoverer import DiscovererAgent
        agent = DiscovererAgent()
        result = await agent.run(
            session_id=session_id,
            description=request.get("description", ""),
            targets=request.get("targets", []),
            constraints=request.get("constraints"),
        )
        session["result"] = result
        session["status"] = "completed"
        session["completed_at"] = datetime.utcnow()
    except Exception as e:
        session["status"] = "failed"
        session["result"] = {"error": str(e)}


async def _run_response(session_id: UUID, request: dict):
    session = _sessions[session_id]
    session["status"] = "running"
    try:
        from src.agents.responder import ResponderAgent
        agent = ResponderAgent()
        result = await agent.run(
            session_id=session_id,
            customer_request=request.get("customer_request", ""),
            customer_id=request.get("customer_id"),
        )
        session["result"] = result
        session["status"] = "completed"
        session["completed_at"] = datetime.utcnow()
    except Exception as e:
        session["status"] = "failed"
        session["result"] = {"error": str(e)}
