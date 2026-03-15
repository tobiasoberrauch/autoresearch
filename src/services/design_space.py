import numpy as np
from typing import Any

class DesignSpaceExplorer:
    """Explore materials design space for novel compositions."""

    def explore(
        self,
        targets: list[dict],
        known_formulations: list[dict],
        max_candidates: int = 10,
    ) -> list[dict]:
        """Generate novel compositions by interpolating/extrapolating from known formulations."""
        if not known_formulations:
            return []

        candidates = []
        n = len(known_formulations)

        # Strategy 1: Interpolation between similar formulations
        for i in range(min(n, 5)):
            for j in range(i + 1, min(n, 5)):
                for alpha in [0.3, 0.5, 0.7]:
                    new_comp = self._interpolate(
                        known_formulations[i], known_formulations[j], alpha
                    )
                    if new_comp:
                        candidates.append({
                            "composition": new_comp,
                            "method": "interpolation",
                            "parents": [i, j],
                            "alpha": alpha,
                        })

        # Strategy 2: Perturbation of top formulations
        for i in range(min(n, 5)):
            for _ in range(3):
                perturbed = self._perturb(known_formulations[i])
                if perturbed:
                    candidates.append({
                        "composition": perturbed,
                        "method": "perturbation",
                        "parent": i,
                    })

        return candidates[:max_candidates]

    def _interpolate(self, form_a: dict, form_b: dict, alpha: float) -> dict | None:
        """Linearly interpolate between two formulation compositions."""
        comp_a = form_a.get("composition", {})
        comp_b = form_b.get("composition", {})
        all_ingredients = set(comp_a.keys()) | set(comp_b.keys())

        new_comp = {}
        for ing in all_ingredients:
            val_a = comp_a.get(ing, 0)
            val_b = comp_b.get(ing, 0)
            new_val = alpha * val_a + (1 - alpha) * val_b
            if new_val > 0.5:  # Only include meaningful amounts
                new_comp[ing] = round(new_val, 2)

        # Normalize to 100%
        total = sum(new_comp.values())
        if total > 0:
            new_comp = {k: round(v / total * 100, 2) for k, v in new_comp.items()}
        return new_comp if new_comp else None

    def _perturb(self, formulation: dict, magnitude: float = 0.1) -> dict | None:
        """Randomly perturb a formulation composition."""
        comp = formulation.get("composition", {})
        if not comp:
            return None

        new_comp = {}
        for ing, pct in comp.items():
            delta = np.random.uniform(-magnitude, magnitude) * pct
            new_val = max(0, pct + delta)
            if new_val > 0.5:
                new_comp[ing] = round(new_val, 2)

        # Normalize
        total = sum(new_comp.values())
        if total > 0:
            new_comp = {k: round(v / total * 100, 2) for k, v in new_comp.items()}
        return new_comp if new_comp else None
