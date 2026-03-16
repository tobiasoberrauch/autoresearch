"""PageInspector — crawl data source URLs to discover downloadable data files."""
import asyncio
import logging
import time
from pathlib import PurePosixPath
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup
from sqlalchemy import select
from sqlalchemy.sql import func

from src.models.base import async_session
from src.models.data_file import DataFile
from src.models.data_source import DataSource

logger = logging.getLogger(__name__)

MAX_DEPTH = 3
DEFAULT_DEPTH = 2
RATE_LIMIT_SECONDS = 1.0
REQUEST_TIMEOUT = 30.0


class PageInspector:
    """Crawl data source URLs to discover downloadable data files."""

    DATA_EXTENSIONS: set[str] = {".csv", ".tsv", ".xlsx", ".xls", ".json"}

    EXTENSION_FORMAT_MAP: dict[str, str] = {
        ".csv": "csv",
        ".tsv": "tsv",
        ".xlsx": "excel",
        ".xls": "excel",
        ".json": "json",
    }

    def __init__(self) -> None:
        self._visited: set[str] = set()
        self._domain_last_request: dict[str, float] = {}
        self._robots_cache: dict[str, RobotFileParser | None] = {}

    async def inspect(self, url: str, depth: int = DEFAULT_DEPTH) -> list[dict]:
        """Crawl *url* up to *depth* levels and discover downloadable data files.

        Returns a list of dicts, each with keys:
            name, url, format, size_bytes, row_count, column_count
        """
        depth = min(depth, MAX_DEPTH)
        self._visited.clear()
        self._domain_last_request.clear()
        self._robots_cache.clear()

        discovered: dict[str, dict] = {}  # keyed by canonical URL

        async with httpx.AsyncClient(
            timeout=REQUEST_TIMEOUT,
            follow_redirects=True,
            headers={"User-Agent": "AutoresearchBot/1.0 (+https://github.com/autoresearch)"},
        ) as client:
            await self._crawl(client, url, depth, discovered)

        results = list(discovered.values())

        await self._persist(url, results)

        return results

    # ------------------------------------------------------------------
    # Internal crawling
    # ------------------------------------------------------------------

    async def _crawl(
        self,
        client: httpx.AsyncClient,
        url: str,
        depth: int,
        discovered: dict[str, dict],
    ) -> None:
        """Recursively crawl *url*, collecting data-file links."""
        canonical = self._canonical(url)
        if canonical in self._visited:
            return
        self._visited.add(canonical)

        parsed = urlparse(url)
        base_url = f"{parsed.scheme}://{parsed.netloc}"

        if not await self._check_robots_txt(client, base_url, parsed.path):
            logger.debug("Disallowed by robots.txt: %s", url)
            return

        html = await self._fetch_page(client, url)
        if html is None:
            return

        soup = BeautifulSoup(html, "html.parser")
        links = soup.find_all("a", href=True)

        child_pages: list[str] = []

        for tag in links:
            href: str = tag["href"].strip()
            if not href or href.startswith(("#", "mailto:", "javascript:")):
                continue

            resolved = self._resolve_url(url, href)
            ext = self._extension(resolved)

            if ext in self.DATA_EXTENSIONS:
                if resolved not in discovered:
                    fmt = self._detect_format(resolved)
                    name = self._filename(resolved)
                    size_bytes = await self._get_file_size(client, resolved)
                    discovered[resolved] = {
                        "name": name,
                        "url": resolved,
                        "format": fmt,
                        "size_bytes": size_bytes,
                        "row_count": None,
                        "column_count": None,
                    }
            elif depth > 0 and self._same_domain(url, resolved):
                child_pages.append(resolved)

        for child_url in child_pages:
            await self._crawl(client, child_url, depth - 1, discovered)

    async def _fetch_page(self, client: httpx.AsyncClient, url: str) -> str | None:
        """GET *url* respecting per-domain rate limits. Returns HTML or None."""
        await self._rate_limit(url)
        try:
            resp = await client.get(url)
            resp.raise_for_status()
            content_type = resp.headers.get("content-type", "")
            if "text/html" not in content_type and "application/xhtml" not in content_type:
                return None
            return resp.text
        except (httpx.HTTPStatusError, httpx.RequestError, httpx.TimeoutException) as exc:
            logger.warning("Failed to fetch %s: %s", url, exc)
            return None

    # ------------------------------------------------------------------
    # robots.txt
    # ------------------------------------------------------------------

    async def _check_robots_txt(
        self, client: httpx.AsyncClient, base_url: str, path: str
    ) -> bool:
        """Return True if *path* is allowed by robots.txt for the domain."""
        if base_url not in self._robots_cache:
            rp = await self._fetch_robots(client, base_url)
            self._robots_cache[base_url] = rp

        rp = self._robots_cache[base_url]
        if rp is None:
            return True  # no robots.txt or fetch failed — assume allowed

        return rp.can_fetch("*", path)

    async def _fetch_robots(
        self, client: httpx.AsyncClient, base_url: str
    ) -> RobotFileParser | None:
        """Fetch and parse robots.txt. Return None on any error."""
        robots_url = f"{base_url}/robots.txt"
        try:
            await self._rate_limit(robots_url)
            resp = await client.get(robots_url)
            if resp.status_code != 200:
                return None
            rp = RobotFileParser()
            rp.parse(resp.text.splitlines())
            return rp
        except (httpx.RequestError, httpx.TimeoutException) as exc:
            logger.debug("Could not fetch robots.txt at %s: %s", robots_url, exc)
            return None

    # ------------------------------------------------------------------
    # HEAD / file size
    # ------------------------------------------------------------------

    async def _get_file_size(self, client: httpx.AsyncClient, url: str) -> int | None:
        """HEAD request to read Content-Length. Returns None on failure."""
        await self._rate_limit(url)
        try:
            resp = await client.head(url)
            resp.raise_for_status()
            length = resp.headers.get("content-length")
            if length is not None:
                return int(length)
        except (
            httpx.HTTPStatusError,
            httpx.RequestError,
            httpx.TimeoutException,
            ValueError,
        ):
            pass
        return None

    # ------------------------------------------------------------------
    # URL helpers
    # ------------------------------------------------------------------

    def _resolve_url(self, base_url: str, href: str) -> str:
        """Resolve a potentially relative *href* against *base_url*."""
        return urljoin(base_url, href)

    def _detect_format(self, filename: str) -> str | None:
        """Map file extension to a canonical format string."""
        ext = self._extension(filename)
        return self.EXTENSION_FORMAT_MAP.get(ext)

    @staticmethod
    def _extension(url: str) -> str:
        """Extract lowercase file extension from a URL path (ignoring query/fragment)."""
        path = urlparse(url).path
        return PurePosixPath(path).suffix.lower()

    @staticmethod
    def _filename(url: str) -> str:
        """Extract the filename component from a URL path."""
        path = urlparse(url).path
        name = PurePosixPath(path).name
        return name or url

    @staticmethod
    def _canonical(url: str) -> str:
        """Normalise a URL for deduplication (strip fragment)."""
        p = urlparse(url)
        return f"{p.scheme}://{p.netloc}{p.path}" + (f"?{p.query}" if p.query else "")

    @staticmethod
    def _same_domain(url_a: str, url_b: str) -> bool:
        """Return True if both URLs share the same network location."""
        return urlparse(url_a).netloc == urlparse(url_b).netloc

    # ------------------------------------------------------------------
    # Rate limiting
    # ------------------------------------------------------------------

    async def _rate_limit(self, url: str) -> None:
        """Sleep if necessary to enforce 1 request/second per domain."""
        domain = urlparse(url).netloc
        now = time.monotonic()
        last = self._domain_last_request.get(domain, 0.0)
        wait = RATE_LIMIT_SECONDS - (now - last)
        if wait > 0:
            await asyncio.sleep(wait)
        self._domain_last_request[domain] = time.monotonic()

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    async def _persist(self, source_url: str, files: list[dict]) -> None:
        """Save discovered DataFile records and update DataSource.last_crawled_at."""
        async with async_session() as session:
            async with session.begin():
                # Look up the DataSource by its URL
                stmt = select(DataSource).where(DataSource.url == source_url)
                result = await session.execute(stmt)
                data_source = result.scalar_one_or_none()

                if data_source is None:
                    logger.warning(
                        "No DataSource found for URL %s — skipping persistence",
                        source_url,
                    )
                    return

                # Fetch existing file URLs for this source to avoid duplicates
                existing_stmt = (
                    select(DataFile.url)
                    .where(DataFile.data_source_id == data_source.id)
                )
                existing_result = await session.execute(existing_stmt)
                existing_urls: set[str] = {row[0] for row in existing_result.all()}

                for file_info in files:
                    if file_info["url"] in existing_urls:
                        continue
                    data_file = DataFile(
                        data_source_id=data_source.id,
                        name=file_info["name"],
                        url=file_info["url"],
                        format=file_info["format"] or "unknown",
                        size_bytes=file_info["size_bytes"],
                        row_count=file_info["row_count"],
                        column_count=file_info["column_count"],
                    )
                    session.add(data_file)

                data_source.last_crawled_at = func.now()
