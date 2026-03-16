"""REACH 2.0 SVHC substance checker."""
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# SVHC Candidate List (simplified subset from ECHA)
# In production, load from CSV downloaded from echa.europa.eu
SVHC_LIST = {
    "Lead": {"cas": "7439-92-1", "svhc": True, "restricted": True, "annex": "XVII", "reason": "Toxic to reproduction"},
    "Cadmium": {"cas": "7440-43-9", "svhc": True, "restricted": True, "annex": "XVII", "reason": "Carcinogenic"},
    "Mercury": {"cas": "7439-97-6", "svhc": True, "restricted": True, "annex": "XVII", "reason": "Toxic"},
    "Chromium VI": {"cas": "18540-29-9", "svhc": True, "restricted": True, "annex": "XVII", "reason": "Carcinogenic"},
    "Bisphenol A": {"cas": "80-05-7", "svhc": True, "restricted": False, "annex": None, "reason": "Endocrine disruptor"},
    "DEHP": {"cas": "117-81-7", "svhc": True, "restricted": True, "annex": "XVII", "reason": "Toxic to reproduction"},
    "DBP": {"cas": "84-74-2", "svhc": True, "restricted": True, "annex": "XVII", "reason": "Toxic to reproduction"},
    "DOTE": {"cas": "15571-58-1", "svhc": True, "restricted": False, "annex": None, "reason": "Toxic to reproduction"},
    "Arsenic": {"cas": "7440-38-2", "svhc": True, "restricted": True, "annex": "XVII", "reason": "Carcinogenic"},
    "Cobalt dichloride": {"cas": "7646-79-9", "svhc": True, "restricted": False, "annex": None, "reason": "Carcinogenic"},
}

# Common safe ingredients (not SVHC)
SAFE_INGREDIENTS = {
    "Natural Rubber", "NR", "SBR", "EPDM", "NBR", "VMQ", "CR", "FKM",
    "Carbon Black N330", "Carbon Black N550", "Carbon Black N660", "Carbon Black",
    "Silica", "Precipitated Silica", "Fumed Silica",
    "ZnO", "Zinc Oxide", "Stearic Acid", "Sulfur",
    "TBBS", "CBS", "MBT", "TMTD",  # Accelerators
    "Paraffinic Oil", "Naphthenic Oil", "Process Oil",
    "Calcium Carbonate", "CaCO3", "Talc", "Clay", "Kaolin",
}


class REACHChecker:
    """Check ingredients against REACH 2.0 SVHC Candidate List."""

    def __init__(self, svhc_data: Optional[dict] = None):
        self._svhc = svhc_data or SVHC_LIST

    def check_ingredient(self, ingredient_name: str) -> dict:
        """Check a single ingredient against SVHC list."""
        # Direct match
        if ingredient_name in self._svhc:
            entry = self._svhc[ingredient_name]
            return {
                "svhc": entry["svhc"],
                "restricted": entry["restricted"],
                "annex": entry.get("annex"),
                "reason": entry.get("reason"),
                "cas": entry.get("cas"),
            }

        # Known safe
        if ingredient_name in SAFE_INGREDIENTS:
            return {"svhc": False, "restricted": False, "annex": None, "reason": None, "cas": None}

        # Unknown — flag for review
        return {"svhc": False, "restricted": False, "annex": None, "reason": "Not in database — review recommended", "cas": None}

    def check_composition(self, composition: dict[str, float]) -> dict:
        """Check all ingredients in a composition."""
        flags = {}
        has_svhc = False
        has_restricted = False

        for ingredient in composition:
            result = self.check_ingredient(ingredient)
            flags[ingredient] = result
            if result["svhc"]:
                has_svhc = True
            if result["restricted"]:
                has_restricted = True

        return {
            "flags": flags,
            "has_svhc": has_svhc,
            "has_restricted": has_restricted,
        }
