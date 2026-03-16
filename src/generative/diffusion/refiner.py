"""Diffusion-based candidate refinement pipeline."""
import logging
from typing import Optional

from src.generative.diffusion.client import MatterGenClient

logger = logging.getLogger(__name__)


class DiffusionRefiner:
    """Refine top GAN candidates using diffusion model for energy-minimum compositions."""

    def __init__(self, client: Optional[MatterGenClient] = None):
        self.client = client or MatterGenClient()

    async def refine(self, candidates: list[dict[str, float]],
                     target: str = "energy_minimum",
                     top_k: int = 10) -> list[dict]:
        """Refine top candidates through diffusion process.

        Args:
            candidates: GAN-generated compositions
            target: Refinement objective
            top_k: Number of top candidates to refine

        Returns:
            List of refined candidate results with provenance
        """
        # Select top candidates for refinement
        to_refine = candidates[:top_k]

        logger.info(f"Refining {len(to_refine)} candidates via diffusion ({target})")

        results = await self.client.refine_candidates(to_refine, target)

        # Annotate with provenance
        refined = []
        for i, result in enumerate(results):
            entry = {
                "original_composition": to_refine[i] if i < len(to_refine) else {},
                "refined_composition": result.get("composition", to_refine[i] if i < len(to_refine) else {}),
                "was_refined": result.get("refined", False),
                "provenance": "diffusion_refined" if result.get("refined") else "gan_generated",
                "energy_score": result.get("energy_score"),
                "stability_score": result.get("stability_score"),
            }
            refined.append(entry)

        logger.info(f"Refinement complete: {sum(1 for r in refined if r['was_refined'])}/{len(refined)} refined")
        return refined
