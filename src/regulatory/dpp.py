"""Digital Product Passport (DPP) readiness scorer."""
import logging

logger = logging.getLogger(__name__)


class DPPScorer:
    """Score Digital Product Passport readiness for a material composition."""

    # Scoring criteria and weights
    CRITERIA = {
        "composition_completeness": {
            "weight": 25,
            "description": "All ingredients identified with percentages summing to ~100%",
        },
        "cas_coverage": {
            "weight": 20,
            "description": "Ingredients have CAS numbers for traceability",
        },
        "regulatory_screening": {
            "weight": 20,
            "description": "REACH/SVHC screening completed",
        },
        "environmental_footprint": {
            "weight": 15,
            "description": "Carbon footprint (CBAM) data available",
        },
        "property_data": {
            "weight": 10,
            "description": "Physical properties measured or simulated",
        },
        "supplier_info": {
            "weight": 10,
            "description": "Supplier and sourcing data available",
        },
    }

    def score(self, composition: dict[str, float],
              reach_result: dict | None = None,
              cbam_result: dict | None = None,
              has_simulation: bool = False,
              has_supplier_info: bool = False) -> dict:
        """Score DPP readiness (0-100).

        Args:
            composition: {ingredient: percentage}
            reach_result: Output from REACHChecker
            cbam_result: Output from CBAMEstimator
            has_simulation: Whether simulation data is available
            has_supplier_info: Whether supplier data is available
        """
        scores = {}

        # Composition completeness
        total_pct = sum(composition.values())
        if 95 <= total_pct <= 105 and len(composition) >= 2:
            scores["composition_completeness"] = 25
        elif 90 <= total_pct <= 110:
            scores["composition_completeness"] = 15
        else:
            scores["composition_completeness"] = 5

        # CAS coverage (simplified — check if ingredients are known)
        known_count = sum(1 for ing in composition if ing.replace(" ", "").isalpha() or len(ing) > 2)
        cas_ratio = known_count / max(len(composition), 1)
        scores["cas_coverage"] = round(20 * cas_ratio)

        # Regulatory screening
        if reach_result:
            scores["regulatory_screening"] = 20
        else:
            scores["regulatory_screening"] = 0

        # Environmental footprint
        if cbam_result:
            scores["environmental_footprint"] = 15
        else:
            scores["environmental_footprint"] = 0

        # Property data
        if has_simulation:
            scores["property_data"] = 10
        else:
            scores["property_data"] = 0

        # Supplier info
        if has_supplier_info:
            scores["supplier_info"] = 10
        else:
            scores["supplier_info"] = 0

        total_score = sum(scores.values())

        return {
            "total_score": total_score,
            "max_score": 100,
            "criteria_scores": scores,
            "readiness_level": self._readiness_level(total_score),
        }

    def _readiness_level(self, score: int) -> str:
        if score >= 80:
            return "high"
        elif score >= 50:
            return "medium"
        elif score >= 25:
            return "low"
        else:
            return "insufficient"
