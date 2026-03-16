from typing import Any
from src.cache.manager import get_cache

class RegulatoryChecker:
    """Check per-jurisdiction regulatory status for ingredients."""

    JURISDICTIONS = {
        "EU_REACH": "European REACH regulation",
        "US_TSCA": "US Toxic Substances Control Act",
        "CN_IECSC": "China Inventory of Existing Chemical Substances",
        "JP_CSCL": "Japan Chemical Substances Control Law",
        "KR_KECI": "Korea Existing Chemicals Inventory",
    }

    def __init__(self):
        self._cache = get_cache()

    async def check_ingredient(
        self, cas_number: str, jurisdictions: list[str] | None = None
    ) -> list[dict[str, Any]]:
        """Check regulatory status across jurisdictions."""
        jurisdictions = jurisdictions or list(self.JURISDICTIONS.keys())
        results = []

        for jurisdiction in jurisdictions:
            cache_key = f"regulatory:{cas_number}:{jurisdiction}"

            cached, is_stale = await self._cache.get(cache_key)
            if cached is not None:
                cached["cache_stale"] = is_stale
                results.append(cached)
            else:
                # Default to under_review when no data available
                results.append({
                    "cas_number": cas_number,
                    "jurisdiction": jurisdiction,
                    "status": "under_review",
                    "restriction_details": None,
                    "cache_stale": False,
                    "warning": "No regulatory data available for this jurisdiction",
                })

        return results

    async def check_ingredients(
        self, cas_numbers: list[str], jurisdictions: list[str] | None = None
    ) -> dict[str, list[dict]]:
        """Check multiple ingredients. Returns {cas_number: [status_per_jurisdiction]}."""
        result = {}
        for cas in cas_numbers:
            result[cas] = await self.check_ingredient(cas, jurisdictions)
        return result

    async def update_status(
        self, cas_number: str, jurisdiction: str, status_data: dict
    ) -> None:
        """Update cached regulatory status."""
        cache_key = f"regulatory:{cas_number}:{jurisdiction}"
        await self._cache.set(cache_key, status_data)
