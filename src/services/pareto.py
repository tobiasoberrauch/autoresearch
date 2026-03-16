import numpy as np
from typing import Any
from dataclasses import dataclass


@dataclass
class ParetoSolution:
    candidate_idx: int
    objectives: dict[str, float]
    is_pareto_optimal: bool


class ParetoOptimizer:
    """NSGA-II based multi-objective optimization for material properties."""

    def find_pareto_front(
        self,
        candidates: list[dict],
        targets: list[dict],
    ) -> list[ParetoSolution]:
        """Find Pareto-optimal solutions from candidates given multiple targets.

        Each target: {property_type, direction (minimize/maximize/target), target_value, priority_weight}
        Each candidate: {predictions: {property_type: predicted_value}}
        """
        if not candidates or not targets:
            return []

        n = len(candidates)
        # Calculate objective values for each candidate
        objectives = np.zeros((n, len(targets)))

        for i, candidate in enumerate(candidates):
            predictions = candidate.get("predictions", {})
            for j, target in enumerate(targets):
                prop = target["property_type"]
                pred_value = predictions.get(prop, {}).get("predicted_value", 0)

                if target["direction"] == "minimize":
                    objectives[i, j] = pred_value
                elif target["direction"] == "maximize":
                    objectives[i, j] = -pred_value  # negate for minimization
                else:  # target
                    objectives[i, j] = abs(pred_value - target["target_value"])

        # Find non-dominated solutions
        pareto_mask = self._find_non_dominated(objectives)

        solutions = []
        for i in range(n):
            obj_dict = {}
            for j, target in enumerate(targets):
                obj_dict[target["property_type"]] = float(objectives[i, j])
            solutions.append(ParetoSolution(
                candidate_idx=i,
                objectives=obj_dict,
                is_pareto_optimal=bool(pareto_mask[i]),
            ))

        return solutions

    def _find_non_dominated(self, objectives: np.ndarray) -> np.ndarray:
        """Find non-dominated (Pareto-optimal) points."""
        n = len(objectives)
        is_pareto = np.ones(n, dtype=bool)

        for i in range(n):
            if not is_pareto[i]:
                continue
            for j in range(n):
                if i == j or not is_pareto[j]:
                    continue
                # Check if j dominates i
                if np.all(objectives[j] <= objectives[i]) and np.any(objectives[j] < objectives[i]):
                    is_pareto[i] = False
                    break

        return is_pareto
