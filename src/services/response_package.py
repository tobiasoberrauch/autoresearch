from typing import Any
from datetime import datetime

class ResponsePackageGenerator:
    """Generate customer-facing response packages."""

    def generate(
        self,
        existing_matches: list[dict],
        new_candidates: list[dict],
        extracted_targets: list[dict],
        customer_context: dict | None = None,
    ) -> dict[str, Any]:
        """Combine matches and candidates into a response package."""
        package = {
            "generated_at": datetime.utcnow().isoformat(),
            "requirement_analysis": {
                "extracted_targets": extracted_targets,
                "application_context": customer_context or {},
            },
            "existing_products": [],
            "new_candidates": [],
            "recommendation": "",
        }

        # Format existing matches
        for match in existing_matches:
            package["existing_products"].append({
                "name": match.get("name", ""),
                "match_score": match.get("match_score", 0),
                "properties": match.get("properties", []),
                "availability": "in_production",
            })

        # Format new candidates
        for candidate in new_candidates:
            package["new_candidates"].append({
                "composition_summary": candidate.get("composition_summary", ""),
                "predicted_properties": candidate.get("predictions", {}),
                "confidence": candidate.get("overall_score", 0),
                "estimated_development_time": "4-8 weeks",
            })

        # Generate recommendation
        if existing_matches:
            package["recommendation"] = f"Found {len(existing_matches)} existing product(s) matching requirements. Recommended: {existing_matches[0].get('name', 'N/A')}."
        elif new_candidates:
            package["recommendation"] = f"No existing products match. {len(new_candidates)} new candidate(s) proposed for development."
        else:
            package["recommendation"] = "No matches found. Manual formulation development recommended."

        return package
