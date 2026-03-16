"""SearchService — unified, cached, rate-limited search across all adapters."""
import asyncio
import logging
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert as pg_insert

from src.models.base import async_session
from src.models.data_source import DataSource
from src.models.search_query import SearchQuery, search_query_sources

from src.crawler.adapters.kaggle import KaggleAdapter
from src.crawler.adapters.huggingface import HuggingFaceAdapter
from src.crawler.adapters.zenodo import ZenodoAdapter
from src.crawler.adapters.web import WebAdapter

logger = logging.getLogger(__name__)


class SearchService:
    """Aggregate search across Kaggle, HuggingFace, Zenodo, and web fallback.

    Features:
    * Per-domain rate limiting (1 req/sec).
    * 24-hour result caching via *SearchQuery* records.
    * Upsert semantics for *DataSource* (unique on URL).
    * Deduplication and relevance sorting.
    """

    def __init__(self) -> None:
        self.adapters: dict[str, KaggleAdapter | HuggingFaceAdapter | ZenodoAdapter | WebAdapter] = {
            "kaggle": KaggleAdapter(),
            "huggingface": HuggingFaceAdapter(),
            "zenodo": ZenodoAdapter(),
            "web": WebAdapter(),
        }
        self._rate_limiters: dict[str, float] = {}  # adapter key -> last request epoch

    # ------------------------------------------------------------------
    # Rate limiting
    # ------------------------------------------------------------------

    async def _rate_limit(self, adapter_key: str) -> None:
        """Ensure at least 1 second between requests per adapter."""
        last = self._rate_limiters.get(adapter_key, 0.0)
        elapsed = time.monotonic() - last
        if elapsed < 1.0:
            await asyncio.sleep(1.0 - elapsed)
        self._rate_limiters[adapter_key] = time.monotonic()

    # ------------------------------------------------------------------
    # Cache helpers
    # ------------------------------------------------------------------

    @staticmethod
    async def _check_cache(
        keywords: str, domain: str | None
    ) -> list[dict] | None:
        """Return cached results if a non-expired *SearchQuery* exists."""
        now = datetime.now(timezone.utc)
        async with async_session() as session:
            stmt = (
                select(SearchQuery)
                .where(
                    func.lower(SearchQuery.keywords) == keywords.lower(),
                    SearchQuery.expires_at > now,
                )
            )
            if domain:
                stmt = stmt.where(
                    func.lower(SearchQuery.domain) == domain.lower()
                )
            else:
                stmt = stmt.where(SearchQuery.domain.is_(None))

            result = await session.execute(stmt.order_by(SearchQuery.created_at.desc()).limit(1))
            sq = result.scalars().first()
            if sq is None:
                return None

            # sq.data_sources is eager-loaded (selectin)
            return [
                {
                    "name": ds.name,
                    "url": ds.url,
                    "description": ds.description,
                    "platform": ds.platform,
                    "data_format": ds.data_format,
                    "estimated_records": ds.estimated_records,
                    "relevance_score": ds.relevance_score,
                }
                for ds in sq.data_sources
            ]

    # ------------------------------------------------------------------
    # Persistence helpers
    # ------------------------------------------------------------------

    @staticmethod
    async def _persist_results(
        keywords: str,
        domain: str | None,
        platforms_used: list[str],
        results: list[dict],
    ) -> None:
        """Upsert DataSource rows and create a SearchQuery cache entry."""
        async with async_session() as session:
            async with session.begin():
                ds_ids: list = []
                for item in results:
                    url = item.get("url", "")
                    if not url:
                        continue

                    # Upsert DataSource by URL
                    stmt = (
                        pg_insert(DataSource)
                        .values(
                            name=item["name"],
                            url=url,
                            description=item.get("description"),
                            platform=item["platform"],
                            domain=domain,
                            relevance_score=item.get("relevance_score"),
                            data_format=item.get("data_format"),
                            estimated_records=item.get("estimated_records"),
                            status="discovered",
                        )
                        .on_conflict_do_update(
                            index_elements=["url"],
                            set_={
                                "name": item["name"],
                                "description": item.get("description"),
                                "relevance_score": item.get("relevance_score"),
                                "data_format": item.get("data_format"),
                                "estimated_records": item.get("estimated_records"),
                            },
                        )
                        .returning(DataSource.id)
                    )
                    row = await session.execute(stmt)
                    ds_id = row.scalar_one()
                    ds_ids.append(ds_id)

                # Create SearchQuery cache entry
                sq = SearchQuery(
                    keywords=keywords,
                    domain=domain,
                    platforms=platforms_used,
                    result_count=len(ds_ids),
                    expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
                )
                session.add(sq)
                await session.flush()

                # Link sources via association table
                if ds_ids:
                    await session.execute(
                        search_query_sources.insert(),
                        [
                            {"search_query_id": sq.id, "data_source_id": ds_id}
                            for ds_id in ds_ids
                        ],
                    )

    # ------------------------------------------------------------------
    # Main search entry point
    # ------------------------------------------------------------------

    async def search(
        self,
        keywords: str,
        domain: str | None = None,
        platform: str | None = None,
        limit: int = 20,
    ) -> list[dict]:
        """Search for data sources across configured adapters.

        Parameters
        ----------
        keywords:
            Free-text search terms.
        domain:
            Optional scientific domain filter (e.g. "materials science").
        platform:
            If given, restrict to a single adapter (e.g. "kaggle").
        limit:
            Maximum number of results to return.

        Returns
        -------
        list[dict]
            Result dicts sorted by *relevance_score* descending.
        """
        # 1. Check cache
        cached = await self._check_cache(keywords, domain)
        if cached is not None:
            logger.info(
                "Cache hit for keywords=%r domain=%r (%d results)",
                keywords, domain, len(cached),
            )
            return sorted(cached, key=lambda r: r.get("relevance_score", 0), reverse=True)[:limit]

        # 2. Select adapters
        if platform:
            adapter_keys = [platform] if platform in self.adapters else []
            if not adapter_keys:
                logger.warning("Unknown platform %r — no adapters to query", platform)
                return []
        else:
            adapter_keys = list(self.adapters.keys())

        # 3. Query adapters with rate limiting
        all_results: list[dict] = []
        for key in adapter_keys:
            adapter = self.adapters[key]
            await self._rate_limit(key)
            try:
                adapter_results = await adapter.search(
                    keywords=keywords, domain=domain, limit=limit
                )
                all_results.extend(adapter_results)
            except Exception:
                logger.exception("Adapter %r failed for keywords=%r", key, keywords)

        # 4. Deduplicate by URL
        seen_urls: set[str] = set()
        unique_results: list[dict] = []
        for item in all_results:
            url = item.get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_results.append(item)

        # 5. Sort by relevance
        unique_results.sort(
            key=lambda r: r.get("relevance_score", 0), reverse=True
        )
        final = unique_results[:limit]

        # 6. Persist to DB (best-effort — don't crash on DB errors)
        try:
            await self._persist_results(keywords, domain, adapter_keys, final)
        except Exception:
            logger.exception(
                "Failed to persist search results for keywords=%r", keywords
            )

        return final
