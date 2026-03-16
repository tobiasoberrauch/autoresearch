"""FileDownloader — download data files from discovered sources."""
import logging
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlparse

import httpx
from sqlalchemy import select

from src.models.base import async_session
from src.models.data_file import DataFile
from src.models.data_source import DataSource

logger = logging.getLogger(__name__)


class FileDownloader:
    """Download data files from discovered sources."""

    DEFAULT_DIR = "data/downloads"
    LARGE_FILE_THRESHOLD = 100 * 1024 * 1024  # 100 MB
    CHUNK_SIZE = 8192

    async def download(
        self,
        file_url: str,
        output_dir: str | None = None,
        filename: str | None = None,
    ) -> dict:
        """Download a file and return a result dict.

        Returns a dict with keys:
        - local_path: path where the file was saved
        - size_bytes: actual file size on disk
        - filename: saved filename
        - warning: present only if the file exceeds 100 MB
        """
        dest = Path(output_dir or self.DEFAULT_DIR)
        dest.mkdir(parents=True, exist_ok=True)

        if not filename:
            filename = self._derive_filename(file_url)

        local_path = dest / filename
        result: dict = {"filename": filename}

        async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
            # HEAD request to check Content-Length before downloading
            content_length: int | None = None
            try:
                head_resp = await client.head(file_url)
                head_resp.raise_for_status()
                cl_header = head_resp.headers.get("content-length")
                if cl_header is not None:
                    content_length = int(cl_header)
            except (httpx.HTTPError, ValueError) as exc:
                logger.debug("HEAD request failed for %s: %s", file_url, exc)

            if content_length is not None and content_length > self.LARGE_FILE_THRESHOLD:
                result["warning"] = (
                    f"Large file detected: {content_length / (1024 * 1024):.1f} MB. "
                    "Download may take a while."
                )

            # Stream download
            size_bytes = 0
            async with client.stream("GET", file_url) as response:
                response.raise_for_status()
                with open(local_path, "wb") as fh:
                    async for chunk in response.aiter_bytes(self.CHUNK_SIZE):
                        fh.write(chunk)
                        size_bytes += len(chunk)

        result["local_path"] = str(local_path)
        result["size_bytes"] = size_bytes

        # If the HEAD didn't warn but the actual size is large, add a warning now
        if (
            "warning" not in result
            and size_bytes > self.LARGE_FILE_THRESHOLD
        ):
            result["warning"] = (
                f"Large file downloaded: {size_bytes / (1024 * 1024):.1f} MB."
            )

        # Update database records
        await self._update_db(file_url, str(local_path), size_bytes)

        return result

    async def download_all(
        self,
        source_url: str,
        output_dir: str | None = None,
    ) -> list[dict]:
        """Download all files associated with a data source URL.

        Looks up DataFile records whose parent DataSource matches *source_url*,
        then downloads each one.
        """
        file_urls = await self._get_file_urls(source_url)
        if not file_urls:
            logger.warning("No files found for data source: %s", source_url)
            return []

        results: list[dict] = []
        for url in file_urls:
            try:
                result = await self.download(url, output_dir=output_dir)
                results.append(result)
            except httpx.HTTPError as exc:
                logger.error("Failed to download %s: %s", url, exc)
                results.append({"url": url, "error": str(exc)})
        return results

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _derive_filename(url: str) -> str:
        """Extract a reasonable filename from a URL."""
        parsed = urlparse(url)
        path = unquote(parsed.path)
        name = Path(path).name
        if not name or name == "/":
            name = "downloaded_file"
        return name

    @staticmethod
    async def _get_file_urls(source_url: str) -> list[str]:
        """Look up DataFile URLs linked to a DataSource by its URL."""
        async with async_session() as session:
            stmt = (
                select(DataFile.url)
                .join(DataSource, DataFile.data_source_id == DataSource.id)
                .where(DataSource.url == source_url)
            )
            rows = await session.execute(stmt)
            return [row[0] for row in rows.all()]

    @staticmethod
    async def _update_db(file_url: str, local_path: str, size_bytes: int) -> None:
        """Update the DataFile and its parent DataSource after a download."""
        now = datetime.now(timezone.utc)
        async with async_session() as session:
            # Update DataFile
            stmt = select(DataFile).where(DataFile.url == file_url)
            result = await session.execute(stmt)
            data_file = result.scalar_one_or_none()
            if data_file is not None:
                data_file.local_path = local_path
                data_file.size_bytes = size_bytes
                data_file.downloaded_at = now

                # Update parent DataSource status
                source_stmt = select(DataSource).where(
                    DataSource.id == data_file.data_source_id
                )
                source_result = await session.execute(source_stmt)
                data_source = source_result.scalar_one_or_none()
                if data_source is not None:
                    data_source.status = "downloaded"

                await session.commit()
            else:
                logger.debug(
                    "No DataFile record found for URL %s — skipping DB update.",
                    file_url,
                )
