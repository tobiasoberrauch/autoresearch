import json
import time
from typing import Any, Optional
import redis.asyncio as redis
from src.lib.config import get_settings


class CacheManager:
    def __init__(self):
        settings = get_settings()
        self._redis = redis.from_url(settings.REDIS_URL, decode_responses=True)
        self._ttl = settings.CACHE_TTL_HOURS * 3600
        self._stale_threshold = settings.CACHE_STALE_HOURS * 3600

    async def get(self, key: str) -> tuple[Any | None, bool]:
        """Returns (value, is_stale). Returns (None, False) if not cached."""
        raw = await self._redis.get(key)
        if raw is None:
            return None, False
        entry = json.loads(raw)
        age = time.time() - entry["stored_at"]
        is_stale = age > self._stale_threshold
        return entry["value"], is_stale

    async def set(self, key: str, value: Any) -> None:
        entry = {"value": value, "stored_at": time.time()}
        await self._redis.set(key, json.dumps(entry))

    async def get_or_fetch(self, key: str, fetch_fn, force_refresh: bool = False) -> tuple[Any, list]:
        """Fetch with graceful degradation. Returns (value, warnings)."""
        warnings = []
        if not force_refresh:
            cached, is_stale = await self.get(key)
            if cached is not None and not is_stale:
                return cached, []

        try:
            value = await fetch_fn()
            await self.set(key, value)
            return value, []
        except Exception:
            cached, is_stale = await self.get(key)
            if cached is not None:
                age_hours = int((time.time() - (await self._get_stored_at(key))) / 3600)
                warnings.append({
                    "type": "stale_cache",
                    "message": f"Using cached data ({age_hours}h old)",
                    "cache_age_hours": age_hours,
                })
                return cached, warnings
            warnings.append({
                "type": "no_data",
                "message": "Service unavailable and no cached data exists",
            })
            return None, warnings

    async def _get_stored_at(self, key: str) -> float:
        raw = await self._redis.get(key)
        if raw:
            return json.loads(raw).get("stored_at", 0)
        return 0

    async def close(self):
        await self._redis.close()


_cache_manager: CacheManager | None = None


def get_cache() -> CacheManager:
    global _cache_manager
    if _cache_manager is None:
        _cache_manager = CacheManager()
    return _cache_manager
