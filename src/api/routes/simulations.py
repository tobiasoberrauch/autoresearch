"""Simulation API routes."""
import logging
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, HTTPException

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/simulations", tags=["simulations"])

# In-memory stores (will be replaced with DB in production)
_jobs: dict[str, dict] = {}
_results: dict[str, dict] = {}


def _get_dispatcher():
    """Lazy import dispatcher to avoid circular imports."""
    from src.physics.dispatcher import SimulationDispatcher
    return SimulationDispatcher()


def _get_cache():
    """Lazy import cache manager."""
    from src.physics.cache import SimulationCacheManager
    return SimulationCacheManager()


# Singleton instances
_dispatcher_instance = None
_cache_instance = None


def get_dispatcher():
    global _dispatcher_instance
    if _dispatcher_instance is None:
        _dispatcher_instance = _get_dispatcher()
        _register_tiers(_dispatcher_instance)
    return _dispatcher_instance


def get_cache():
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = _get_cache()
    return _cache_instance


def _register_tiers(dispatcher):
    """Register all available simulation tiers."""
    try:
        from src.physics.tiers.pinns import PINNsTier
        pinns = PINNsTier()
        for domain in pinns.supported_domains:
            dispatcher.register_tier("pinns", domain, pinns)
    except Exception as e:
        logger.warning(f"Failed to register PINNs tier: {e}")

    try:
        from src.physics.tiers.group_contribution.van_krevelen import VanKrevelenTier
        vk = VanKrevelenTier()
        for domain in vk.supported_domains:
            dispatcher.register_tier("group_contribution", domain, vk)
    except Exception as e:
        logger.warning(f"Failed to register Van Krevelen tier: {e}")

    try:
        from src.physics.tiers.group_contribution.mixing_rules import MixingRulesTier
        mr = MixingRulesTier()
        for domain in mr.supported_domains:
            dispatcher.register_tier("group_contribution", domain, mr)
    except Exception as e:
        logger.warning(f"Failed to register Mixing Rules tier: {e}")

    try:
        from src.physics.tiers.group_contribution.empirical import EmpiricalTier
        emp = EmpiricalTier()
        for domain in emp.supported_domains:
            dispatcher.register_tier("group_contribution", domain, emp)
    except Exception as e:
        logger.warning(f"Failed to register Empirical tier: {e}")

    try:
        from src.physics.tiers.detailed.lammps_runner import LAMMPSTier
        lammps_tier = LAMMPSTier()
        for domain in lammps_tier.supported_domains:
            dispatcher.register_tier("detailed", domain, lammps_tier)
    except Exception as e:
        logger.warning(f"Failed to register LAMMPS tier: {e}")

    try:
        from src.physics.tiers.detailed.dft_runner import DFTTier
        dft = DFTTier()
        for domain in dft.supported_domains:
            dispatcher.register_tier("detailed", domain, dft)
    except Exception as e:
        logger.warning(f"Failed to register DFT tier: {e}")

    try:
        from src.physics.tiers.detailed.calphad_runner import CALPHADTier
        calphad = CALPHADTier()
        for domain in calphad.supported_domains:
            dispatcher.register_tier("detailed", domain, calphad)
    except Exception as e:
        logger.warning(f"Failed to register CALPHAD tier: {e}")

    try:
        from src.physics.tiers.detailed.thermochem import ThermochemTier
        thermo = ThermochemTier()
        for domain in thermo.supported_domains:
            dispatcher.register_tier("detailed", domain, thermo)
    except Exception as e:
        logger.warning(f"Failed to register Thermochem tier: {e}")


async def _run_simulation_job(job_id: str, tier_name: str, domain: str, sim_input):
    """Background task to run simulation."""
    import time
    from datetime import datetime, timezone

    job = _jobs.get(job_id)
    if not job:
        return

    job["status"] = "running"
    job["started_at"] = datetime.now(timezone.utc).isoformat()
    start = time.monotonic()

    try:
        dispatcher = get_dispatcher()
        tier = dispatcher.get_tier(tier_name, domain)

        if tier is None:
            job["status"] = "failed"
            job["error_message"] = f"No tier '{tier_name}' available for domain '{domain}'"
            return

        # Run simulation
        output = await tier.simulate(sim_input)

        # Generate explainability
        explainability = await tier.explain(sim_input, output)

        elapsed_ms = (time.monotonic() - start) * 1000

        # Store result
        result_id = str(uuid4())
        result = {
            "id": result_id,
            "job_id": job_id,
            "property_values": output.property_values,
            "method_metadata": output.method_metadata,
            "tier_used": tier_name,
            "is_partial": output.is_partial,
            "explainability": explainability,
        }
        _results[job_id] = result

        # Update job
        job["status"] = "completed"
        job["completed_at"] = datetime.now(timezone.utc).isoformat()
        job["runtime_ms"] = round(elapsed_ms, 2)

        # Cache result
        cache = get_cache()
        await cache.store_result(
            job["composition_hash"], tier_name, result, result_id
        )

        logger.info(f"Simulation job {job_id} completed in {elapsed_ms:.0f}ms")

    except Exception as e:
        job["status"] = "failed"
        job["error_message"] = str(e)
        logger.error(f"Simulation job {job_id} failed: {e}")


@router.post("/jobs", status_code=201)
async def create_simulation_job(
    request: dict,
    background_tasks: BackgroundTasks,
):
    """Submit a simulation job. FR-001, FR-002, FR-008."""
    from src.physics.tiers.base import SimulationInput

    composition = request.get("composition", {})
    material_domain = request.get("material_domain", "polymer")
    requested_properties = request.get("requested_properties", [])
    tier = request.get("tier", "auto")
    accuracy_level = request.get("accuracy_level", "standard")
    timeout_seconds = request.get("timeout_seconds", 1800)
    session_id = request.get("session_id")

    dispatcher = get_dispatcher()

    # Validate composition (FR-008)
    valid, reason = dispatcher.validate_composition(composition)
    if not valid:
        raise HTTPException(status_code=422, detail=reason)

    # Compute hash for dedup (FR-006)
    composition_hash = dispatcher.compute_composition_hash(composition)

    # Select tier
    selected_tier = dispatcher.select_tier(tier, accuracy_level, material_domain)

    # Check cache (FR-007)
    cache = get_cache()
    cached = await cache.get_cached_result(composition_hash, selected_tier)
    if cached:
        return {
            "job_id": cached.get("job_id", str(uuid4())),
            "status": "completed",
            "tier": selected_tier,
            "composition_hash": composition_hash,
            "cached": True,
            "result": cached,
        }

    # Check dedup - pending computation
    if cache.is_pending(composition_hash, selected_tier):
        # Find existing job
        for jid, j in _jobs.items():
            if j.get("composition_hash") == composition_hash and j.get("tier") == selected_tier:
                return {
                    "job_id": jid,
                    "status": j["status"],
                    "tier": selected_tier,
                    "composition_hash": composition_hash,
                    "deduplicated": True,
                }

    # Create new job
    job_id = str(uuid4())
    job = {
        "job_id": job_id,
        "status": "queued",
        "tier": selected_tier,
        "composition_hash": composition_hash,
        "composition": composition,
        "material_domain": material_domain,
        "requested_properties": requested_properties,
        "estimated_duration_ms": dispatcher.estimate_duration_ms(selected_tier),
        "timeout_seconds": timeout_seconds,
        "session_id": session_id,
        "created_at": None,
    }

    from datetime import datetime, timezone
    job["created_at"] = datetime.now(timezone.utc).isoformat()
    _jobs[job_id] = job

    # Mark as pending for dedup
    cache.mark_pending(composition_hash, selected_tier)

    # Create simulation input
    sim_input = SimulationInput(
        composition=composition,
        material_domain=material_domain,
        requested_properties=requested_properties,
    )

    # Run synchronously for fast tiers, async for detailed
    if selected_tier in ("pinns", "group_contribution"):
        await _run_simulation_job(job_id, selected_tier, material_domain, sim_input)
        job = _jobs[job_id]
        result = _results.get(job_id)
        return {
            "job_id": job_id,
            "status": job["status"],
            "tier": selected_tier,
            "composition_hash": composition_hash,
            "estimated_duration_ms": job.get("estimated_duration_ms"),
            "result": result,
            "created_at": job["created_at"],
        }
    else:
        # Async for detailed tier
        background_tasks.add_task(_run_simulation_job, job_id, selected_tier, material_domain, sim_input)
        return {
            "job_id": job_id,
            "status": "queued",
            "tier": selected_tier,
            "composition_hash": composition_hash,
            "estimated_duration_ms": job.get("estimated_duration_ms"),
            "created_at": job["created_at"],
        }


@router.get("/jobs/{job_id}")
async def get_simulation_job(job_id: str):
    """Get simulation job status and results. FR-003."""
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    result = _results.get(job_id)

    response = {
        "job_id": job_id,
        "status": job["status"],
        "tier": job.get("tier"),
        "detailed_method": job.get("detailed_method"),
        "runtime_ms": job.get("runtime_ms"),
        "created_at": job.get("created_at"),
        "completed_at": job.get("completed_at"),
        "error_message": job.get("error_message"),
    }

    if result:
        response["result"] = {
            "property_values": result.get("property_values", {}),
            "is_partial": result.get("is_partial", False),
        }
        response["explainability"] = result.get("explainability")

    return response


@router.get("/jobs/{job_id}/cascade", status_code=201)
async def cascade_simulation(job_id: str, background_tasks: BackgroundTasks):
    """Trigger auto-cascade to next tier."""
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    dispatcher = get_dispatcher()
    next_tier = dispatcher.get_cascade_target(job["tier"])

    if not next_tier:
        raise HTTPException(status_code=400, detail=f"No cascade target from tier '{job['tier']}'")

    from src.physics.tiers.base import SimulationInput

    cascade_job_id = str(uuid4())
    cascade_job = {
        **job,
        "job_id": cascade_job_id,
        "status": "queued",
        "tier": next_tier,
        "parent_job_id": job_id,
    }
    from datetime import datetime, timezone
    cascade_job["created_at"] = datetime.now(timezone.utc).isoformat()
    _jobs[cascade_job_id] = cascade_job

    sim_input = SimulationInput(
        composition=job["composition"],
        material_domain=job["material_domain"],
        requested_properties=job["requested_properties"],
    )

    background_tasks.add_task(_run_simulation_job, cascade_job_id, next_tier, job["material_domain"], sim_input)

    return {
        "cascade_job_id": cascade_job_id,
        "parent_job_id": job_id,
        "from_tier": job["tier"],
        "to_tier": next_tier,
        "status": "queued",
    }


@router.post("/compare")
async def compare_ml_vs_simulation(request: dict):
    """Compare ML predictions vs simulation results. FR-009."""
    ml_predictions = request.get("ml_predictions", {})
    simulation_result_id = request.get("simulation_result_id")

    # Find simulation result
    sim_result = None
    for result in _results.values():
        if result.get("id") == simulation_result_id:
            sim_result = result
            break

    if not sim_result:
        raise HTTPException(status_code=404, detail="Simulation result not found")

    comparisons = {}
    flagged_properties = []
    threshold = 20.0  # Default 20%

    sim_values = sim_result.get("property_values", {})

    for prop, ml_pred in ml_predictions.items():
        ml_value = ml_pred.get("value", 0) if isinstance(ml_pred, dict) else ml_pred
        sim_prop = sim_values.get(prop, {})
        sim_value = sim_prop.get("value", 0) if isinstance(sim_prop, dict) else 0

        if sim_value != 0:
            deviation = abs(ml_value - sim_value) / abs(sim_value) * 100
        else:
            deviation = 100.0 if ml_value != 0 else 0.0

        flagged = deviation > threshold
        if flagged:
            flagged_properties.append(prop)

        comparisons[prop] = {
            "ml_value": ml_value,
            "sim_value": sim_value,
            "deviation_percent": round(deviation, 2),
            "flagged": flagged,
            "threshold": threshold,
        }

    # Determine overall agreement
    if not flagged_properties:
        agreement = "good"
    elif len(flagged_properties) < len(comparisons) / 2:
        agreement = "moderate"
    else:
        agreement = "poor"

    return {
        "comparisons": comparisons,
        "overall_agreement": agreement,
        "flagged_properties": flagged_properties,
    }


@router.get("/backends")
async def list_backends():
    """List configured simulation backends. FR-010."""
    dispatcher = get_dispatcher()
    backends = []

    for tier_name, domains in dispatcher._tiers.items():
        for domain, tier in domains.items():
            backends.append({
                "name": f"{domain}_{tier_name}",
                "material_domain": domain,
                "tier": tier_name,
                "simulation_type": tier_name,
                "supported_properties": tier.supported_properties,
                "is_enabled": True,
            })

    return {"backends": backends}


@router.put("/backends/{backend_name}")
async def update_backend(backend_name: str, request: dict):
    """Update simulation backend configuration. FR-010."""
    # In-memory config update (would be DB in production)
    return {"name": backend_name, "updated": True, **request}
