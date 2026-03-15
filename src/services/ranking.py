from typing import Any


class CandidateRanker:
    """Rank candidate formulations by composite score."""

    def rank(
        self,
        candidates: list[dict],
        targets: list[dict],
        weights: dict[str, float] | None = None,
    ) -> list[dict]:
        """Rank candidates by weighted score across targets, toxicity, and confidence."""
        default_weights = {
            "property_match": 0.4,
            "confidence": 0.2,
            "toxicity": 0.3,
            "literature_support": 0.1,
        }
        weights = weights or default_weights

        scored = []
        for candidate in candidates:
            score = 0.0

            # Property match score
            prop_score = self._property_match_score(candidate, targets)
            score += weights["property_match"] * prop_score

            # Confidence score (average confidence width - narrower is better)
            conf_score = self._confidence_score(candidate)
            score += weights["confidence"] * conf_score

            # Toxicity score
            tox_score = 1.0 if candidate.get("toxicity_status") == "clear" else 0.0
            score += weights["toxicity"] * tox_score

            # Literature support
            lit_score = min(len(candidate.get("literature_refs", [])) / 5.0, 1.0)
            score += weights["literature_support"] * lit_score

            candidate["overall_score"] = round(score, 4)
            scored.append(candidate)

        scored.sort(key=lambda c: c["overall_score"], reverse=True)
        for rank, candidate in enumerate(scored, 1):
            candidate["rank"] = rank

        return scored

    def _property_match_score(self, candidate: dict, targets: list[dict]) -> float:
        predictions = candidate.get("predictions", {})
        if not targets:
            return 0.5
        scores = []
        for target in targets:
            prop = target["property_type"]
            pred = predictions.get(prop, {})
            pred_val = pred.get("predicted_value", 0)
            target_val = target.get("target_value", 0)
            tol = max(abs(target.get("tolerance_high", target_val) - target_val),
                      abs(target_val - target.get("tolerance_low", target_val)), 1e-6)
            error = abs(pred_val - target_val) / tol
            scores.append(max(0, 1 - error) * target.get("priority_weight", 1.0))
        return sum(scores) / max(sum(t.get("priority_weight", 1.0) for t in targets), 1e-6)

    def _confidence_score(self, candidate: dict) -> float:
        predictions = candidate.get("predictions", {})
        if not predictions:
            return 0.0
        widths = []
        for pred in predictions.values():
            if isinstance(pred, dict):
                low = pred.get("confidence_low", 0)
                high = pred.get("confidence_high", 0)
                val = pred.get("predicted_value", 1)
                if val != 0:
                    widths.append(1 - min((high - low) / abs(val), 1.0))
        return sum(widths) / max(len(widths), 1)
