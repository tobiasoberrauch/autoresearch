import re
from typing import Any

class RequirementExtractor:
    """Extract structured property targets from natural language customer requirements."""

    PROPERTY_PATTERNS = {
        "temperature": r"(\d+)\s*[°]?\s*[Cc]",
        "pressure": r"(\d+)\s*(?:bar|MPa|psi|kPa)",
        "tensile_strength": r"tensile\s+strength\s*(?:of\s+)?(\d+(?:\.\d+)?)\s*(?:MPa|N/mm)",
        "elongation": r"elongation\s*(?:of\s+)?(\d+(?:\.\d+)?)\s*%",
        "hardness": r"(?:shore\s+[Aa]?\s*)?hardness\s*(?:of\s+)?(\d+)",
    }

    MATERIAL_KEYWORDS = {
        "sealing": ["sealant", "seal", "gasket", "o-ring"],
        "adhesive": ["adhesive", "bonding", "glue"],
        "coating": ["coating", "paint", "surface"],
        "insulation": ["insulation", "insulating", "dielectric"],
    }

    def extract(self, requirement_text: str) -> dict[str, Any]:
        """Parse natural language requirement into structured targets."""
        text = requirement_text.lower()
        targets = []

        # Extract temperature requirements
        temp_match = re.search(self.PROPERTY_PATTERNS["temperature"], requirement_text)
        if temp_match:
            targets.append({
                "property_type": "thermal_stability_c",
                "direction": "minimize",
                "target_value": float(temp_match.group(1)),
                "tolerance_low": float(temp_match.group(1)) * 0.9,
                "tolerance_high": None,
                "unit": "°C",
                "priority_weight": 1.0,
            })

        # Extract pressure requirements
        pressure_match = re.search(self.PROPERTY_PATTERNS["pressure"], requirement_text)
        if pressure_match:
            targets.append({
                "property_type": "pressure_resistance_bar",
                "direction": "minimize",
                "target_value": float(pressure_match.group(1)),
                "tolerance_low": float(pressure_match.group(1)) * 0.9,
                "tolerance_high": None,
                "unit": "bar",
                "priority_weight": 1.0,
            })

        # Detect application domain
        application = "general"
        for domain, keywords in self.MATERIAL_KEYWORDS.items():
            if any(kw in text for kw in keywords):
                application = domain
                break

        # Extract chemical compatibility
        chemicals = []
        chemical_keywords = ["hydrogen", "oxygen", "nitrogen", "methane", "co2", "h2s", "ammonia"]
        for chem in chemical_keywords:
            if chem in text:
                chemicals.append(chem)

        if chemicals:
            for chem in chemicals:
                targets.append({
                    "property_type": f"chemical_resistance_{chem}",
                    "direction": "maximize",
                    "target_value": 1.0,
                    "unit": "compatibility_index",
                    "priority_weight": 0.8,
                })

        return {
            "targets": targets,
            "application_domain": application,
            "detected_chemicals": chemicals,
            "raw_text": requirement_text,
        }
