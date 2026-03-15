import logging
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

logger = logging.getLogger(__name__)


class SimulationCacheManager:
    """Manages simulation result caching and deduplication."""

    def __init__(self, default_ttl_hours: int = 24):
        self._cache: dict[str, dict] = {}  # composition_hash:tier -> result
        self._pending: dict[str, list] = {}  # composition_hash:tier -> [waiting futures]
        self.default_ttl_hours = default_ttl_hours

    def _make_key(self, composition_hash: str, tier: str) -> str:
        return f"{composition_hash}:{tier}"

    async def get_cached_result(self, composition_hash: str, tier: str) -> Optional[dict]:
        """Check cache for existing result. Returns None if not found or expired."""
        key = self._make_key(composition_hash, tier)
        entry = self._cache.get(key)

        if entry is None:
            return None

        # Check expiration
        if entry.get("expires_at") and datetime.now(timezone.utc) > entry["expires_at"]:
            del self._cache[key]
            logger.info(f"Cache expired for {key}")
            return None

        entry["hit_count"] = entry.get("hit_count", 0) + 1
        logger.info(f"Cache hit for {key} (hits: {entry['hit_count']})")
        return entry.get("result")

    async def store_result(self, composition_hash: str, tier: str,
                           result: dict, result_id: UUID,
                           ttl_hours: Optional[int] = None) -> None:
        """Store simulation result in cache."""
        key = self._make_key(composition_hash, tier)
        ttl = ttl_hours or self.default_ttl_hours

        self._cache[key] = {
            "result": result,
            "result_id": result_id,
            "hit_count": 0,
            "stored_at": datetime.now(timezone.utc),
            "expires_at": datetime.now(timezone.utc) + timedelta(hours=ttl),
        }
        logger.info(f"Cached result for {key} (TTL: {ttl}h)")

        # Resolve any pending waiters
        if key in self._pending:
            for future_callback in self._pending.pop(key, []):
                future_callback(result)

    def is_pending(self, composition_hash: str, tier: str) -> bool:
        """Check if a computation is already in progress for this key."""
        key = self._make_key(composition_hash, tier)
        return key in self._pending

    def mark_pending(self, composition_hash: str, tier: str) -> None:
        """Mark a computation as in progress for deduplication."""
        key = self._make_key(composition_hash, tier)
        if key not in self._pending:
            self._pending[key] = []

    def clear_pending(self, composition_hash: str, tier: str) -> None:
        """Clear pending status (on failure or completion)."""
        key = self._make_key(composition_hash, tier)
        self._pending.pop(key, None)

    async def get_stats(self) -> dict:
        """Return cache statistics."""
        total_entries = len(self._cache)
        total_hits = sum(e.get("hit_count", 0) for e in self._cache.values())
        return {
            "total_entries": total_entries,
            "total_hits": total_hits,
            "pending_computations": len(self._pending),
        }
