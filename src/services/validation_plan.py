from typing import Any

class ValidationPlanGenerator:
    """Generate experimental validation plans for candidate materials."""

    STANDARD_TESTS = {
        "tensile_strength_mpa": {"method": "ISO 37 / ASTM D412", "estimated_cost": "$200-500"},
        "elongation_percent": {"method": "ISO 37 / ASTM D412", "estimated_cost": "$200-500"},
        "hardness_shore_a": {"method": "ISO 7619 / ASTM D2240", "estimated_cost": "$100-200"},
        "thermal_stability_c": {"method": "TGA (ISO 11358)", "estimated_cost": "$300-600"},
        "compression_set_pct": {"method": "ISO 815 / ASTM D395", "estimated_cost": "$200-400"},
        "chemical_resistance": {"method": "ISO 1817 immersion test", "estimated_cost": "$300-800"},
        "density_g_cm3": {"method": "ISO 1183 / ASTM D792", "estimated_cost": "$50-100"},
    }

    def generate(
        self, candidate: dict, target_properties: list[str]
    ) -> dict[str, Any]:
        """Generate a validation plan for a candidate formulation."""
        steps = []
        total_cost_low = 0
        total_cost_high = 0

        for prop in target_properties:
            test_info = self.STANDARD_TESTS.get(prop, {
                "method": "Custom test method required",
                "estimated_cost": "$500-1000",
            })

            cost_range = test_info["estimated_cost"].replace("$", "").split("-")
            cost_low = int(cost_range[0])
            cost_high = int(cost_range[1]) if len(cost_range) > 1 else cost_low
            total_cost_low += cost_low
            total_cost_high += cost_high

            steps.append({
                "property": prop,
                "test_method": test_info["method"],
                "estimated_cost": test_info["estimated_cost"],
                "priority": "high" if prop in target_properties[:3] else "medium",
            })

        return {
            "steps": steps,
            "estimated_duration": f"{max(2, len(steps))-1}-{max(4, len(steps) * 2)} weeks",
            "estimated_total_cost": f"${total_cost_low}-{total_cost_high}",
            "recommended_sample_size": "5 specimens per test",
        }
