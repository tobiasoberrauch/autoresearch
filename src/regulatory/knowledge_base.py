"""Regulatory knowledge base manager."""
import logging
from pathlib import Path
from typing import Optional

from src.regulatory.reach import REACHChecker
from src.regulatory.cbam import CBAMEstimator
from src.regulatory.dpp import DPPScorer

logger = logging.getLogger(__name__)


class RegulatoryKnowledgeBase:
    """Manages regulatory data and provides compliance assessment."""

    def __init__(self):
        self._reach = REACHChecker()
        self._cbam = CBAMEstimator()
        self._dpp = DPPScorer()

    def assess_composition(self, composition: dict[str, float],
                          has_simulation: bool = False,
                          has_supplier_info: bool = False) -> dict:
        """Full regulatory assessment for a composition.

        Returns dict with REACH flags, CBAM footprint, DPP score, and overall compliance.
        """
        # REACH 2.0 check
        reach_result = self._reach.check_composition(composition)

        # CBAM footprint
        cbam_result = self._cbam.estimate_footprint(composition)

        # DPP readiness
        dpp_result = self._dpp.score(
            composition=composition,
            reach_result=reach_result,
            cbam_result=cbam_result,
            has_simulation=has_simulation,
            has_supplier_info=has_supplier_info,
        )

        # Overall compliance status
        if reach_result["has_restricted"]:
            overall = "non_compliant"
            reasons = [f"Contains restricted SVHC substance(s)"]
        elif reach_result["has_svhc"]:
            overall = "flagged"
            reasons = ["Contains SVHC candidate substance(s) — authorization may be required"]
        else:
            overall = "compliant"
            reasons = []

        # Flag high carbon footprint
        if cbam_result["total_kg_co2e_per_kg"] > 10.0:
            if overall == "compliant":
                overall = "flagged"
            reasons.append(f"High carbon footprint: {cbam_result['total_kg_co2e_per_kg']:.1f} kg CO2e/kg")

        return {
            "overall_compliance": overall,
            "flagged_reasons": reasons if reasons else None,
            "reach_flags": reach_result["flags"],
            "cbam_co2e_per_kg": cbam_result["total_kg_co2e_per_kg"],
            "cbam_breakdown": cbam_result["breakdown"],
            "dpp_readiness_score": dpp_result["total_score"],
            "dpp_details": dpp_result,
            "checked_at": None,  # Set by caller with current timestamp
        }

    def update_svhc_list(self, new_data: dict) -> None:
        """Update SVHC list with new data."""
        self._reach = REACHChecker(svhc_data=new_data)
        logger.info(f"Updated SVHC list with {len(new_data)} entries")

    def update_emission_factors(self, new_factors: dict[str, float]) -> None:
        """Update CBAM emission factors."""
        self._cbam = CBAMEstimator(emission_factors=new_factors)
        logger.info(f"Updated emission factors with {len(new_factors)} entries")
