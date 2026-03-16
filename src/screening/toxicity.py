import httpx
from typing import Any
from src.lib.config import get_settings
from src.cache.manager import get_cache

class ToxicityScreener:
    """Screen ingredients against ECHA and EPA ToxCast databases with caching."""

    def __init__(self):
        settings = get_settings()
        self._echa_key = settings.ECHA_API_KEY
        self._epa_key = settings.EPA_API_KEY
        self._cache = get_cache()
        self._timeout = 10.0

    async def screen_ingredient(self, cas_number: str) -> dict[str, Any]:
        """Screen a single ingredient by CAS number. Returns toxicity data with warnings."""
        cache_key = f"toxicity:{cas_number}"

        result, warnings = await self._cache.get_or_fetch(
            cache_key,
            lambda: self._fetch_toxicity(cas_number),
        )

        if result is None:
            return {
                "cas_number": cas_number,
                "status": "unknown",
                "svhc_listed": None,
                "ghs_classifications": [],
                "warnings": warnings,
            }

        result["warnings"] = warnings
        return result

    async def screen_ingredients(self, cas_numbers: list[str]) -> list[dict]:
        """Screen multiple ingredients. Returns list of toxicity results."""
        results = []
        for cas in cas_numbers:
            result = await self.screen_ingredient(cas)
            results.append(result)
        return results

    async def _fetch_toxicity(self, cas_number: str) -> dict[str, Any]:
        """Fetch from ECHA + EPA with fallback."""
        data = {"cas_number": cas_number, "sources": []}

        # Try ECHA
        echa_data = await self._fetch_echa(cas_number)
        if echa_data:
            data.update(echa_data)
            data["sources"].append("ECHA")

        # Try EPA ToxCast
        epa_data = await self._fetch_epa(cas_number)
        if epa_data:
            data.update(epa_data)
            data["sources"].append("EPA_ToxCast")

        data["status"] = "flagged" if data.get("svhc_listed") else "clear"
        return data

    async def _fetch_echa(self, cas_number: str) -> dict | None:
        """Query ECHA database. Returns None on failure."""
        if not self._echa_key:
            return None
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                # Placeholder URL - real ECHA API endpoint would go here
                response = await client.get(
                    f"https://echa.europa.eu/api/v1/substances/{cas_number}",
                    headers={"Authorization": f"Bearer {self._echa_key}"},
                )
                if response.status_code == 200:
                    return response.json()
                return None
        except (httpx.TimeoutException, httpx.HTTPError):
            return None

    async def _fetch_epa(self, cas_number: str) -> dict | None:
        """Query EPA ToxCast. Returns None on failure."""
        if not self._epa_key:
            return None
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.get(
                    f"https://comptox.epa.gov/api/v1/chemicals/{cas_number}",
                    headers={"Authorization": f"Bearer {self._epa_key}"},
                )
                if response.status_code == 200:
                    return response.json()
                return None
        except (httpx.TimeoutException, httpx.HTTPError):
            return None
