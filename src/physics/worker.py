import asyncio
import logging
import time
from uuid import UUID, uuid4
from typing import Any, Optional
from dataclasses import dataclass, field
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

MAX_CONCURRENT_JOBS = 10


@dataclass
class SimulationJob:
    id: UUID
    composition: dict[str, float]
    property_types: list[str]
    material_domain: str = "polymer"
    tier: str = "auto"
    accuracy_level: str = "standard"
    status: str = "queued"
    results: dict[str, Any] = field(default_factory=dict)
    explainability: dict[str, Any] | None = None
    regulatory: dict[str, Any] | None = None
    runtime_ms: float | None = None
    error_message: str | None = None
    submitted_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: datetime | None = None
    completed_at: datetime | None = None
    ml_fallback: bool = False


class PhysicsSimulationWorker:
    """Interface to physics simulation backends with 3-tier cascade.

    Dispatches simulations through SimulationDispatcher, caches results
    via SimulationCacheManager, and auto-generates regulatory profiles
    (REACH + CBAM + DPP) upon completion.
    """

    def __init__(self):
        from src.physics.dispatcher import SimulationDispatcher
        from src.physics.cache import SimulationCacheManager
        from src.lib.config import get_settings

        self._dispatcher = SimulationDispatcher()
        self._cache = SimulationCacheManager()
        self._settings = get_settings()
        self._jobs: dict[UUID, SimulationJob] = {}
        self._active_count = 0
        self._semaphore = asyncio.Semaphore(MAX_CONCURRENT_JOBS)
        self._register_tiers()

    def _register_tiers(self):
        """Register all available simulation tiers with the dispatcher."""
        # PINNs tier (fast, all domains)
        try:
            from src.physics.tiers.pinns import PINNsTier
            tier = PINNsTier()
            for domain in tier.supported_domains:
                self._dispatcher.register_tier(tier.tier_name, domain, tier)
        except Exception as e:
            logger.warning(f"Failed to register PINNs tier: {e}")

        # Group Contribution tier (medium speed, polymer-focused)
        try:
            from src.physics.tiers.group_contribution.van_krevelen import VanKrevelenTier
            tier = VanKrevelenTier()
            for domain in tier.supported_domains:
                self._dispatcher.register_tier(tier.tier_name, domain, tier)
        except Exception as e:
            logger.debug(f"VanKrevelen tier not available: {e}")

        try:
            from src.physics.tiers.group_contribution.bicerano import BiceranoTier
            tier = BiceranoTier()
            for domain in tier.supported_domains:
                self._dispatcher.register_tier(tier.tier_name, domain, tier)
        except Exception as e:
            logger.debug(f"Bicerano tier not available: {e}")

        # Detailed tier (slow, high accuracy)
        try:
            from src.physics.tiers.detailed.lammps_runner import LAMMPSTier
            tier = LAMMPSTier()
            for domain in tier.supported_domains:
                self._dispatcher.register_tier(tier.tier_name, domain, tier)
        except Exception as e:
            logger.debug(f"LAMMPS tier not available: {e}")

        try:
            from src.physics.tiers.detailed.dft_runner import DFTTier
            tier = DFTTier()
            for domain in tier.supported_domains:
                self._dispatcher.register_tier(tier.tier_name, domain, tier)
        except Exception as e:
            logger.debug(f"DFT tier not available: {e}")

        available = self._dispatcher.get_available_tiers("polymer")
        logger.info(f"Registered tiers for polymer domain: {available}")

    async def submit(
        self,
        composition: dict[str, float],
        property_types: list[str],
        material_domain: str = "polymer",
        tier: str = "auto",
        accuracy_level: str = "standard",
    ) -> SimulationJob:
        """Submit a simulation job. Returns immediately with a queued job.

        Args:
            composition: Ingredient-to-percentage mapping.
            property_types: Properties to compute (e.g. ['density', 'tensile_strength']).
            material_domain: Material class ('polymer', 'alloy', 'ceramic', 'inorganic').
            tier: Simulation tier ('pinns', 'group_contribution', 'detailed', or 'auto').
            accuracy_level: 'screening', 'standard', or 'high' (used when tier='auto').

        Returns:
            SimulationJob with status 'queued' (or 'completed' on cache hit).
        """
        # Validate composition
        valid, reason = self._dispatcher.validate_composition(composition)
        if not valid:
            job = SimulationJob(
                id=uuid4(),
                composition=composition,
                property_types=property_types,
                material_domain=material_domain,
                tier=tier,
                accuracy_level=accuracy_level,
                status="failed",
                error_message=f"Invalid composition: {reason}",
            )
            self._jobs[job.id] = job
            return job

        # Resolve tier
        resolved_tier = self._dispatcher.select_tier(tier, accuracy_level, material_domain)

        job = SimulationJob(
            id=uuid4(),
            composition=composition,
            property_types=property_types,
            material_domain=material_domain,
            tier=resolved_tier,
            accuracy_level=accuracy_level,
        )
        self._jobs[job.id] = job

        # Check cache before launching simulation
        comp_hash = self._dispatcher.compute_composition_hash(composition)
        cached = await self._cache.get_cached_result(comp_hash, resolved_tier)
        if cached is not None:
            logger.info(f"Job {job.id}: cache hit for tier={resolved_tier}")
            job.status = "completed"
            job.results = cached.get("property_values", cached)
            job.explainability = cached.get("explainability")
            job.regulatory = cached.get("regulatory")
            job.runtime_ms = 0.0
            job.started_at = datetime.now(timezone.utc)
            job.completed_at = datetime.now(timezone.utc)
            return job

        # Launch simulation in background, respecting concurrency limit
        asyncio.create_task(self._run_with_semaphore(job))
        return job

    async def get_status(self, job_id: UUID) -> SimulationJob | None:
        """Return the current state of a job, or None if not found."""
        return self._jobs.get(job_id)

    async def wait_for_result(
        self, job_id: UUID, timeout: float | None = None
    ) -> SimulationJob:
        """Wait for simulation to complete with timeout.

        Args:
            job_id: The job UUID returned by submit().
            timeout: Max seconds to wait (defaults to PHYSICS_WORKER_TIMEOUT setting).

        Raises:
            ValueError: If job_id is unknown.
        """
        timeout = timeout or self._settings.PHYSICS_WORKER_TIMEOUT
        job = self._jobs.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        start = asyncio.get_event_loop().time()
        while job.status in ("queued", "running"):
            if asyncio.get_event_loop().time() - start > timeout:
                job.status = "timeout"
                job.error_message = f"Exceeded timeout of {timeout}s"
                logger.warning(f"Job {job.id}: timed out after {timeout}s")
                break
            await asyncio.sleep(0.25)
        return job

    async def _run_with_semaphore(self, job: SimulationJob):
        """Acquire the concurrency semaphore, then run the simulation."""
        try:
            async with self._semaphore:
                self._active_count += 1
                logger.info(
                    f"Job {job.id}: acquired slot ({self._active_count}/{MAX_CONCURRENT_JOBS} active)"
                )
                try:
                    await self._run_simulation(job)
                finally:
                    self._active_count -= 1
        except Exception as exc:
            logger.exception(f"Job {job.id}: unexpected error in semaphore wrapper")
            if job.status not in ("completed", "failed"):
                job.status = "failed"
                job.error_message = str(exc)

    async def _run_simulation(self, job: SimulationJob):
        """Execute the simulation through the dispatcher with cascade and ML fallback."""
        from src.physics.tiers.base import SimulationInput

        job.status = "running"
        job.started_at = datetime.now(timezone.utc)
        t0 = time.monotonic()
        comp_hash = self._dispatcher.compute_composition_hash(job.composition)

        # Mark pending in cache for deduplication
        self._cache.mark_pending(comp_hash, job.tier)

        current_tier = job.tier
        last_error: str | None = None

        try:
            # Attempt simulation with auto-cascade on failure
            while current_tier is not None:
                tier_instance = self._dispatcher.get_tier(current_tier, job.material_domain)
                if tier_instance is None:
                    logger.warning(
                        f"Job {job.id}: tier '{current_tier}' not available for "
                        f"domain '{job.material_domain}', cascading..."
                    )
                    current_tier = self._dispatcher.get_cascade_target(current_tier)
                    continue

                sim_input = SimulationInput(
                    composition=job.composition,
                    material_domain=job.material_domain,
                    requested_properties=job.property_types,
                )

                # Validate
                valid, reason = await tier_instance.validate(sim_input)
                if not valid:
                    logger.warning(
                        f"Job {job.id}: tier '{current_tier}' validation failed: {reason}, cascading..."
                    )
                    last_error = reason
                    current_tier = self._dispatcher.get_cascade_target(current_tier)
                    continue

                # Run simulation
                try:
                    logger.info(f"Job {job.id}: running tier '{current_tier}'")
                    output = await tier_instance.simulate(sim_input)

                    # Collect results
                    job.results = output.property_values
                    job.tier = current_tier  # record which tier actually ran

                    # Generate explainability
                    try:
                        job.explainability = await tier_instance.explain(sim_input, output)
                    except Exception as exp_err:
                        logger.warning(f"Job {job.id}: explainability generation failed: {exp_err}")

                    # Record timing
                    elapsed_ms = (time.monotonic() - t0) * 1000
                    job.runtime_ms = round(elapsed_ms, 2)
                    job.status = "completed"
                    job.completed_at = datetime.now(timezone.utc)

                    # Generate regulatory profile
                    try:
                        job.regulatory = await self._generate_regulatory(
                            job.composition, job.results
                        )
                    except Exception as reg_err:
                        logger.warning(f"Job {job.id}: regulatory generation failed: {reg_err}")

                    # Store in cache
                    cache_payload = {
                        "property_values": job.results,
                        "explainability": job.explainability,
                        "regulatory": job.regulatory,
                    }
                    await self._cache.store_result(comp_hash, current_tier, cache_payload, job.id)

                    logger.info(
                        f"Job {job.id}: completed via tier '{current_tier}' "
                        f"in {job.runtime_ms}ms, {len(job.results)} properties"
                    )
                    return  # success

                except Exception as sim_err:
                    last_error = str(sim_err)
                    logger.warning(
                        f"Job {job.id}: tier '{current_tier}' simulation failed: {sim_err}, cascading..."
                    )
                    current_tier = self._dispatcher.get_cascade_target(current_tier)

            # All tiers exhausted -- try ML fallback (T034)
            logger.warning(f"Job {job.id}: all tiers exhausted, attempting ML fallback")
            await self._ml_fallback(job)

        except Exception as exc:
            elapsed_ms = (time.monotonic() - t0) * 1000
            job.runtime_ms = round(elapsed_ms, 2)
            job.status = "failed"
            job.error_message = str(exc)
            job.completed_at = datetime.now(timezone.utc)
            logger.exception(f"Job {job.id}: simulation failed after {job.runtime_ms}ms: {exc}")

        finally:
            self._cache.clear_pending(comp_hash, job.tier)

    async def _ml_fallback(self, job: SimulationJob):
        """ML fallback: return placeholder predictions with a warning flag (T034).

        When all physics tiers fail, generate approximate values using the
        PINNs predictor directly (no physics constraints) so downstream
        consumers still receive data with a clear ``ml_fallback`` flag.
        """
        t0 = time.monotonic()
        try:
            from src.physics.tiers.pinns import PINNsPropertyPredictor

            predictor = PINNsPropertyPredictor()
            comp_vector = list(job.composition.values())
            predictions = predictor.predict(comp_vector, job.property_types)

            # Mark every predicted value with a fallback warning
            for prop, val in predictions.items():
                val["method"] = "ml_fallback"
                val["warning"] = "Physics simulation unavailable; value is approximate"

            job.results = predictions
            job.ml_fallback = True
            job.status = "completed"
            job.completed_at = datetime.now(timezone.utc)
            job.runtime_ms = round((time.monotonic() - t0) * 1000, 2)

            # Still generate regulatory even for fallback results
            try:
                job.regulatory = await self._generate_regulatory(
                    job.composition, job.results
                )
            except Exception as reg_err:
                logger.warning(f"Job {job.id}: regulatory generation failed in ML fallback: {reg_err}")

            logger.info(
                f"Job {job.id}: ML fallback completed in {job.runtime_ms}ms "
                f"({len(job.results)} properties, ml_fallback=True)"
            )
        except Exception as fb_err:
            job.status = "failed"
            job.error_message = f"All tiers failed and ML fallback also failed: {fb_err}"
            job.completed_at = datetime.now(timezone.utc)
            job.runtime_ms = round((time.monotonic() - t0) * 1000, 2)
            logger.error(f"Job {job.id}: ML fallback failed: {fb_err}")

    async def _generate_regulatory(
        self,
        composition: dict[str, float],
        property_values: dict[str, Any],
    ) -> dict[str, Any]:
        """Generate REACH + CBAM + DPP regulatory profile for a completed simulation.

        Args:
            composition: The original ingredient-to-percentage mapping.
            property_values: Simulation result property values.

        Returns:
            Dict with 'reach', 'cbam', and 'dpp' sub-keys.
        """
        from src.regulatory.reach import REACHChecker
        from src.regulatory.cbam import CBAMEstimator
        from src.regulatory.dpp import DPPScorer

        reach_checker = REACHChecker()
        cbam_estimator = CBAMEstimator()
        dpp_scorer = DPPScorer()

        reach_result = reach_checker.check_composition(composition)
        cbam_result = cbam_estimator.estimate_footprint(composition)
        dpp_result = dpp_scorer.score(
            composition=composition,
            reach_result=reach_result,
            cbam_result=cbam_result,
            has_simulation=bool(property_values),
            has_supplier_info=False,
        )

        regulatory = {
            "reach": reach_result,
            "cbam": cbam_result,
            "dpp": dpp_result,
        }

        if reach_result.get("has_svhc"):
            logger.warning(
                f"Regulatory alert: composition contains SVHC substances"
            )

        return regulatory
