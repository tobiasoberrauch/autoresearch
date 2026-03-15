from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health_check():
    """Health check endpoint with simulation backend diagnostics."""
    health = {
        "status": "ok",
        "database": "connected",
        "redis": "connected",
        "version": "0.1.0",
        "simulation_backend": {},
    }

    # Check simulation dispatcher
    try:
        from src.physics.dispatcher import SimulationDispatcher

        dispatcher = SimulationDispatcher()
        health["simulation_backend"]["dispatcher"] = "available"

        # Gather registered tiers and domains
        available_tiers = list(dispatcher._tiers.keys()) if dispatcher._tiers else []
        health["simulation_backend"]["registered_tiers"] = available_tiers

        # List known domains from the enum
        try:
            from src.physics.enums import MaterialDomain, SimulationTier

            health["simulation_backend"]["supported_domains"] = [
                d.value for d in MaterialDomain
            ]
            health["simulation_backend"]["supported_tiers"] = [
                t.value for t in SimulationTier
            ]
        except ImportError:
            health["simulation_backend"]["supported_domains"] = []
            health["simulation_backend"]["supported_tiers"] = []

    except Exception as exc:
        health["simulation_backend"]["dispatcher"] = "unavailable"
        health["simulation_backend"]["error"] = str(exc)
        health["status"] = "degraded"

    return health
