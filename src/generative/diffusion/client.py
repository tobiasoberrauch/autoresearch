"""HTTP client for isolated MatterGen diffusion model container."""
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# MatterGen runs in isolated container due to dependency conflicts
MATTERGEN_DEFAULT_URL = "http://localhost:8010"


class MatterGenClient:
    """Client for MatterGen diffusion model running in isolated Docker container."""

    def __init__(self, base_url: str = MATTERGEN_DEFAULT_URL):
        self.base_url = base_url.rstrip("/")
        self._available = None

    async def is_available(self) -> bool:
        """Check if MatterGen container is running."""
        try:
            import httpx
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/health")
                self._available = resp.status_code == 200
        except Exception:
            self._available = False
        return self._available

    async def refine_candidates(self, candidates: list[dict[str, float]],
                                target: str = "energy_minimum",
                                num_steps: int = 100) -> list[dict]:
        """Submit candidates for diffusion-based refinement.

        Args:
            candidates: List of composition dicts to refine
            target: Refinement target (energy_minimum, stability, etc.)
            num_steps: Number of diffusion steps

        Returns:
            List of refined candidate results
        """
        if not await self.is_available():
            logger.warning("MatterGen container not available. Returning unrefined candidates.")
            return [{"composition": c, "refined": False, "reason": "MatterGen unavailable"} for c in candidates]

        try:
            import httpx
            async with httpx.AsyncClient(timeout=300.0) as client:
                resp = await client.post(
                    f"{self.base_url}/refine",
                    json={
                        "candidates": candidates,
                        "target": target,
                        "num_steps": num_steps,
                    },
                )
                resp.raise_for_status()
                return resp.json().get("results", [])
        except Exception as e:
            logger.error(f"MatterGen refinement failed: {e}")
            return [{"composition": c, "refined": False, "reason": str(e)} for c in candidates]

    async def generate_structures(self, composition: dict[str, float],
                                  num_structures: int = 10) -> list[dict]:
        """Generate crystal structures for a given composition."""
        if not await self.is_available():
            return []

        try:
            import httpx
            async with httpx.AsyncClient(timeout=300.0) as client:
                resp = await client.post(
                    f"{self.base_url}/generate",
                    json={
                        "composition": composition,
                        "num_structures": num_structures,
                    },
                )
                resp.raise_for_status()
                return resp.json().get("structures", [])
        except Exception as e:
            logger.error(f"MatterGen generation failed: {e}")
            return []
