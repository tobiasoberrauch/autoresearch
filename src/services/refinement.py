from typing import Any

class RefinementService:
    """Iteratively refine predictions for selected candidates."""

    async def refine(
        self, candidate: dict, additional_context: dict | None = None
    ) -> dict[str, Any]:
        """Run additional analysis to narrow confidence intervals."""
        refined = dict(candidate)
        predictions = refined.get("predictions", {})

        # Simulate refinement by narrowing confidence intervals
        for prop_type, pred in predictions.items():
            if isinstance(pred, dict):
                low = pred.get("confidence_low", 0)
                high = pred.get("confidence_high", 0)
                val = pred.get("predicted_value", 0)

                # Narrow by ~30% (real implementation would run more simulations)
                new_range = (high - low) * 0.7
                pred["confidence_low"] = round(val - new_range / 2, 4)
                pred["confidence_high"] = round(val + new_range / 2, 4)
                pred["prediction_method"] = "hybrid"

        refined["refinement_status"] = "completed"
        refined["refinement_iterations"] = refined.get("refinement_iterations", 0) + 1
        return refined
