"""Batch candidate generation from trained WGAN-GP."""
import logging
import time
from typing import Optional

import torch
import numpy as np

from src.generative.gan.model import WGAN_GP

logger = logging.getLogger(__name__)


class CandidateGenerator:
    """Generate candidate material compositions from trained GAN."""

    def __init__(self, model: WGAN_GP, ingredient_names: list[str], device: str = "cpu"):
        self.model = model
        self.ingredient_names = ingredient_names
        self.device = device
        self.model.eval()

    def generate(self, num_candidates: int,
                 min_percentage: float = 1.0,
                 max_ingredients: int = 10) -> list[dict[str, float]]:
        """Generate candidate compositions.

        Args:
            num_candidates: Number of candidates to generate
            min_percentage: Minimum percentage to include an ingredient
            max_ingredients: Maximum ingredients per composition

        Returns:
            List of composition dicts {ingredient: percentage}
        """
        start = time.monotonic()

        with torch.no_grad():
            raw = self.model.generate(num_candidates, self.device)
            compositions_np = raw.cpu().numpy()

        candidates = []
        for row in compositions_np:
            comp = {}
            # Sort by percentage descending, keep top max_ingredients
            indices = np.argsort(row)[::-1][:max_ingredients]

            for idx in indices:
                if idx < len(self.ingredient_names) and row[idx] >= min_percentage:
                    comp[self.ingredient_names[idx]] = round(float(row[idx]), 2)

            # Normalize to 100%
            if comp:
                total = sum(comp.values())
                if total > 0:
                    comp = {k: round(v / total * 100, 2) for k, v in comp.items()}
                candidates.append(comp)

        elapsed_ms = (time.monotonic() - start) * 1000
        logger.info(f"Generated {len(candidates)} candidates in {elapsed_ms:.0f}ms")

        return candidates

    def generate_with_constraints(self, num_candidates: int,
                                  required_ingredients: list[str] | None = None,
                                  excluded_ingredients: list[str] | None = None,
                                  min_percentage: float = 1.0) -> list[dict[str, float]]:
        """Generate candidates with ingredient constraints."""
        # Generate more than needed, then filter
        oversample = max(num_candidates * 3, 100)
        all_candidates = self.generate(oversample, min_percentage)

        filtered = []
        for comp in all_candidates:
            # Check excluded
            if excluded_ingredients and any(ing in comp for ing in excluded_ingredients):
                continue
            # Check required
            if required_ingredients and not all(ing in comp for ing in required_ingredients):
                continue
            filtered.append(comp)
            if len(filtered) >= num_candidates:
                break

        return filtered
