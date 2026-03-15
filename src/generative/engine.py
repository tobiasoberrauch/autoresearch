"""Generative engine orchestrator — dispatches to GAN or Diffusion."""
import logging
import time
from typing import Optional

import torch

from src.generative.gan.model import WGAN_GP
from src.generative.gan.generator import CandidateGenerator
from src.generative.diffusion.refiner import DiffusionRefiner

logger = logging.getLogger(__name__)

# Default ingredient vocabulary (matches seed data)
DEFAULT_INGREDIENTS = [
    "Natural Rubber", "SBR", "EPDM", "NBR", "VMQ", "CR", "FKM", "NR",
    "Carbon Black N330", "Carbon Black N550", "Carbon Black N660",
    "Silica", "Precipitated Silica", "ZnO", "Stearic Acid", "Sulfur",
    "Paraffinic Oil", "TBBS", "Calcium Carbonate", "Talc",
]


class GenerativeEngine:
    """Orchestrates candidate generation via GAN and Diffusion models."""

    def __init__(self, ingredient_names: list[str] | None = None,
                 model_path: str | None = None, device: str = "cpu"):
        self.ingredient_names = ingredient_names or DEFAULT_INGREDIENTS
        self.device = device

        # Initialize GAN
        self.gan = WGAN_GP(
            latent_dim=64,
            composition_dim=len(self.ingredient_names),
            hidden_dim=128,
        ).to(device)

        if model_path:
            try:
                self.gan.load_state_dict(torch.load(model_path, map_location=device, weights_only=True))
                logger.info(f"Loaded GAN weights from {model_path}")
            except Exception as e:
                logger.warning(f"Could not load GAN weights: {e}. Using untrained model.")

        self._generator = CandidateGenerator(self.gan, self.ingredient_names, device)
        self._refiner = DiffusionRefiner()

    async def generate_candidates(self, num_candidates: int = 100,
                                  excluded_ingredients: list[str] | None = None,
                                  required_ingredients: list[str] | None = None,
                                  min_percentage: float = 1.0) -> dict:
        """Generate candidates via GAN.

        Returns dict with candidates list and metadata.
        """
        start = time.monotonic()

        if excluded_ingredients or required_ingredients:
            candidates = self._generator.generate_with_constraints(
                num_candidates, required_ingredients, excluded_ingredients, min_percentage
            )
        else:
            candidates = self._generator.generate(num_candidates, min_percentage)

        elapsed_ms = (time.monotonic() - start) * 1000

        return {
            "candidates": candidates,
            "engine_type": "gan",
            "num_generated": len(candidates),
            "num_requested": num_candidates,
            "generation_time_ms": round(elapsed_ms, 2),
            "provenance": "gan_generated",
        }

    async def refine_candidates(self, candidates: list[dict[str, float]],
                                target: str = "energy_minimum",
                                top_k: int = 10) -> dict:
        """Refine top candidates via Diffusion model.

        Returns dict with refined candidates and metadata.
        """
        start = time.monotonic()

        refined = await self._refiner.refine(candidates, target, top_k)

        elapsed_ms = (time.monotonic() - start) * 1000

        return {
            "refined_candidates": refined,
            "engine_type": "diffusion",
            "num_refined": len(refined),
            "refinement_time_ms": round(elapsed_ms, 2),
        }

    async def full_pipeline(self, num_candidates: int = 100,
                            refine_top_k: int = 10,
                            excluded_ingredients: list[str] | None = None) -> dict:
        """Full generation pipeline: GAN → filter → Diffusion refine."""
        # Step 1: GAN generation
        gen_result = await self.generate_candidates(
            num_candidates, excluded_ingredients=excluded_ingredients
        )

        # Step 2: Diffusion refinement of top candidates
        ref_result = await self.refine_candidates(
            gen_result["candidates"], top_k=refine_top_k
        )

        return {
            "gan_candidates": gen_result["candidates"],
            "refined_candidates": ref_result["refined_candidates"],
            "total_generated": gen_result["num_generated"],
            "total_refined": ref_result["num_refined"],
            "generation_time_ms": gen_result["generation_time_ms"],
            "refinement_time_ms": ref_result["refinement_time_ms"],
        }
