"""Unit tests for SearchService, PageInspector, FileDownloader, and CatalogService.

All database and HTTP calls are mocked — no network access or running database required.
"""
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock

import httpx
import pytest

from src.crawler.search import SearchService
from src.crawler.inspector import PageInspector
from src.crawler.downloader import FileDownloader
from src.crawler.catalog import CatalogService


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _mock_response(status_code=200, json_data=None, headers=None, text=""):
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    resp.json.return_value = json_data or {}
    resp.headers = headers or {}
    resp.text = text
    if status_code >= 400:
        resp.raise_for_status.side_effect = httpx.HTTPStatusError(
            message=f"HTTP {status_code}",
            request=MagicMock(spec=httpx.Request),
            response=resp,
        )
    else:
        resp.raise_for_status.return_value = None
    return resp


def _fake_data_source(**overrides):
    """Create a mock DataSource-like object."""
    ds = MagicMock()
    ds.id = overrides.get("id", uuid.uuid4())
    ds.name = overrides.get("name", "Test Dataset")
    ds.url = overrides.get("url", "https://example.com/data.csv")
    ds.description = overrides.get("description", "Test description")
    ds.platform = overrides.get("platform", "kaggle")
    ds.domain = overrides.get("domain", "materials")
    ds.relevance_score = overrides.get("relevance_score", 75)
    ds.data_format = overrides.get("data_format", "csv")
    ds.estimated_records = overrides.get("estimated_records", 1000)
    ds.status = overrides.get("status", "discovered")
    ds.discovered_at = overrides.get("discovered_at", datetime.now(timezone.utc))
    return ds


# ===========================================================================
# SearchService
# ===========================================================================


class TestSearchService:
    @pytest.fixture
    def service(self):
        return SearchService()

    # --- Rate limiting ---

    @pytest.mark.asyncio
    async def test_rate_limiter_initialises_empty(self, service):
        assert service._rate_limiters == {}

    @pytest.mark.asyncio
    async def test_rate_limit_records_timestamp(self, service):
        await service._rate_limit("kaggle")
        assert "kaggle" in service._rate_limiters
        assert service._rate_limiters["kaggle"] > 0

    # --- Cache check ---

    @pytest.mark.asyncio
    async def test_check_cache_returns_none_on_miss(self, service):
        """When no cached search query exists, returns None."""
        # Mock async_session to return no results
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.first.return_value = None
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.search.async_session", return_value=mock_session):
            result = await SearchService._check_cache("rubber formulation", None)

        assert result is None

    @pytest.mark.asyncio
    async def test_check_cache_returns_results_on_hit(self, service):
        """When a cached search query exists, returns list of result dicts."""
        ds1 = _fake_data_source(name="Dataset 1", url="https://example.com/d1")
        ds2 = _fake_data_source(name="Dataset 2", url="https://example.com/d2")

        mock_sq = MagicMock()
        mock_sq.data_sources = [ds1, ds2]

        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.first.return_value = mock_sq
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.search.async_session", return_value=mock_session):
            result = await SearchService._check_cache("rubber", "materials")

        assert result is not None
        assert len(result) == 2
        assert result[0]["name"] == "Dataset 1"
        assert result[0]["url"] == "https://example.com/d1"

    # --- Search with adapters ---

    @pytest.mark.asyncio
    async def test_search_queries_all_adapters(self, service):
        """When no platform filter and cache miss, queries all 4 adapters."""
        with patch.object(service, "_check_cache", new_callable=AsyncMock, return_value=None):
            with patch.object(service, "_persist_results", new_callable=AsyncMock):
                # Mock each adapter's search method
                for key, adapter in service.adapters.items():
                    adapter.search = AsyncMock(return_value=[
                        {
                            "name": f"Result from {key}",
                            "url": f"https://{key}.example.com/data",
                            "description": "test",
                            "platform": key,
                            "data_format": "csv",
                            "estimated_records": None,
                            "relevance_score": 50,
                        }
                    ])

                results = await service.search("rubber formulation")

        assert len(results) == 4
        platforms = {r["platform"] for r in results}
        assert platforms == {"kaggle", "huggingface", "zenodo", "web"}

    @pytest.mark.asyncio
    async def test_search_uses_cache_when_available(self, service):
        """When cache hit, should return cached results without querying adapters."""
        cached = [
            {"name": "Cached", "url": "https://example.com/cached", "platform": "kaggle",
             "relevance_score": 80, "description": "", "data_format": "csv",
             "estimated_records": None}
        ]

        with patch.object(service, "_check_cache", new_callable=AsyncMock, return_value=cached):
            # Adapter search should NOT be called
            for adapter in service.adapters.values():
                adapter.search = AsyncMock(side_effect=AssertionError("should not be called"))

            results = await service.search("rubber")

        assert len(results) == 1
        assert results[0]["name"] == "Cached"

    @pytest.mark.asyncio
    async def test_search_filters_by_platform(self, service):
        with patch.object(service, "_check_cache", new_callable=AsyncMock, return_value=None):
            with patch.object(service, "_persist_results", new_callable=AsyncMock):
                service.adapters["kaggle"].search = AsyncMock(return_value=[
                    {"name": "Kaggle Result", "url": "https://kaggle.com/data",
                     "description": "", "platform": "kaggle", "data_format": "csv",
                     "estimated_records": None, "relevance_score": 70}
                ])

                results = await service.search("rubber", platform="kaggle")

        assert len(results) == 1
        assert results[0]["platform"] == "kaggle"

    @pytest.mark.asyncio
    async def test_search_returns_empty_for_unknown_platform(self, service):
        with patch.object(service, "_check_cache", new_callable=AsyncMock, return_value=None):
            results = await service.search("rubber", platform="nonexistent")

        assert results == []

    @pytest.mark.asyncio
    async def test_search_deduplicates_by_url(self, service):
        """Results with the same URL from different adapters should be deduplicated."""
        duplicate_result = {
            "name": "Same Dataset",
            "url": "https://example.com/same",
            "description": "",
            "platform": "kaggle",
            "data_format": "csv",
            "estimated_records": None,
            "relevance_score": 60,
        }

        with patch.object(service, "_check_cache", new_callable=AsyncMock, return_value=None):
            with patch.object(service, "_persist_results", new_callable=AsyncMock):
                service.adapters["kaggle"].search = AsyncMock(return_value=[duplicate_result])
                hf_dup = {**duplicate_result, "platform": "huggingface"}
                service.adapters["huggingface"].search = AsyncMock(return_value=[hf_dup])
                service.adapters["zenodo"].search = AsyncMock(return_value=[])
                service.adapters["web"].search = AsyncMock(return_value=[])

                results = await service.search("rubber")

        urls = [r["url"] for r in results]
        assert len(urls) == len(set(urls)), "Duplicate URLs should be removed"

    @pytest.mark.asyncio
    async def test_search_sorts_by_relevance(self, service):
        with patch.object(service, "_check_cache", new_callable=AsyncMock, return_value=None):
            with patch.object(service, "_persist_results", new_callable=AsyncMock):
                service.adapters["kaggle"].search = AsyncMock(return_value=[
                    {"name": "Low", "url": "https://a.com", "description": "",
                     "platform": "kaggle", "data_format": "csv",
                     "estimated_records": None, "relevance_score": 20},
                    {"name": "High", "url": "https://b.com", "description": "",
                     "platform": "kaggle", "data_format": "csv",
                     "estimated_records": None, "relevance_score": 90},
                ])
                service.adapters["huggingface"].search = AsyncMock(return_value=[])
                service.adapters["zenodo"].search = AsyncMock(return_value=[])
                service.adapters["web"].search = AsyncMock(return_value=[])

                results = await service.search("rubber")

        assert results[0]["relevance_score"] >= results[-1]["relevance_score"]

    @pytest.mark.asyncio
    async def test_search_continues_on_adapter_failure(self, service):
        """If one adapter raises, the others should still return results."""
        with patch.object(service, "_check_cache", new_callable=AsyncMock, return_value=None):
            with patch.object(service, "_persist_results", new_callable=AsyncMock):
                service.adapters["kaggle"].search = AsyncMock(
                    side_effect=RuntimeError("Kaggle exploded")
                )
                service.adapters["huggingface"].search = AsyncMock(return_value=[
                    {"name": "HF Result", "url": "https://hf.co/data", "description": "",
                     "platform": "huggingface", "data_format": "csv",
                     "estimated_records": None, "relevance_score": 50}
                ])
                service.adapters["zenodo"].search = AsyncMock(return_value=[])
                service.adapters["web"].search = AsyncMock(return_value=[])

                results = await service.search("rubber")

        assert len(results) >= 1
        assert results[0]["platform"] == "huggingface"


# ===========================================================================
# PageInspector — URL helpers (pure logic, no HTTP)
# ===========================================================================


class TestPageInspectorUrlHelpers:
    @pytest.fixture
    def inspector(self):
        return PageInspector()

    def test_extension_csv(self, inspector):
        assert inspector._extension("https://example.com/data.csv") == ".csv"

    def test_extension_with_query_params(self, inspector):
        assert inspector._extension("https://example.com/file.xlsx?token=abc") == ".xlsx"

    def test_extension_no_extension(self, inspector):
        assert inspector._extension("https://example.com/path/to/resource") == ""

    def test_extension_case_insensitive(self, inspector):
        assert inspector._extension("https://example.com/DATA.CSV") == ".csv"

    def test_filename_extraction(self, inspector):
        assert inspector._filename("https://example.com/path/data.csv") == "data.csv"

    def test_filename_fallback(self, inspector):
        result = inspector._filename("https://example.com/")
        # Falls back to the URL when no filename component
        assert result  # should not be empty

    def test_canonical_strips_fragment(self, inspector):
        url = "https://example.com/page#section"
        canonical = inspector._canonical(url)
        assert "#section" not in canonical

    def test_canonical_preserves_query(self, inspector):
        url = "https://example.com/page?q=test"
        canonical = inspector._canonical(url)
        assert "?q=test" in canonical

    def test_same_domain_true(self, inspector):
        assert inspector._same_domain(
            "https://example.com/page1",
            "https://example.com/page2",
        )

    def test_same_domain_false(self, inspector):
        assert not inspector._same_domain(
            "https://example.com/page",
            "https://other.com/page",
        )

    def test_resolve_url_absolute(self, inspector):
        resolved = inspector._resolve_url(
            "https://example.com/dir/page.html",
            "https://other.com/data.csv",
        )
        assert resolved == "https://other.com/data.csv"

    def test_resolve_url_relative(self, inspector):
        resolved = inspector._resolve_url(
            "https://example.com/dir/page.html",
            "data.csv",
        )
        assert resolved == "https://example.com/dir/data.csv"

    def test_resolve_url_root_relative(self, inspector):
        resolved = inspector._resolve_url(
            "https://example.com/dir/page.html",
            "/files/data.csv",
        )
        assert resolved == "https://example.com/files/data.csv"

    # --- Format detection ---

    def test_detect_format_csv(self, inspector):
        assert inspector._detect_format("data.csv") == "csv"

    def test_detect_format_tsv(self, inspector):
        assert inspector._detect_format("data.tsv") == "tsv"

    def test_detect_format_excel(self, inspector):
        assert inspector._detect_format("data.xlsx") == "excel"

    def test_detect_format_json(self, inspector):
        assert inspector._detect_format("data.json") == "json"

    def test_detect_format_unknown(self, inspector):
        assert inspector._detect_format("data.pdf") is None

    # --- Data extensions set ---

    def test_data_extensions_includes_common_formats(self, inspector):
        assert ".csv" in inspector.DATA_EXTENSIONS
        assert ".tsv" in inspector.DATA_EXTENSIONS
        assert ".xlsx" in inspector.DATA_EXTENSIONS
        assert ".json" in inspector.DATA_EXTENSIONS


# ===========================================================================
# FileDownloader
# ===========================================================================


class TestFileDownloader:
    @pytest.fixture
    def downloader(self):
        return FileDownloader()

    # --- Filename derivation ---

    def test_derive_filename_from_url(self, downloader):
        name = downloader._derive_filename("https://example.com/path/data.csv")
        assert name == "data.csv"

    def test_derive_filename_url_encoded(self, downloader):
        name = downloader._derive_filename("https://example.com/path/my%20data.csv")
        assert name == "my data.csv"

    def test_derive_filename_fallback(self, downloader):
        name = downloader._derive_filename("https://example.com/")
        assert name == "downloaded_file"

    def test_derive_filename_no_path(self, downloader):
        name = downloader._derive_filename("https://example.com")
        assert name  # should return something, not crash

    # --- Large file warning logic ---

    def test_large_file_threshold(self, downloader):
        assert downloader.LARGE_FILE_THRESHOLD == 100 * 1024 * 1024

    @pytest.mark.asyncio
    async def test_download_adds_warning_for_large_file(self, downloader, tmp_path):
        """When HEAD returns Content-Length > 100 MB, result should include a warning."""
        head_resp = _mock_response(
            headers={"content-length": str(200 * 1024 * 1024)}  # 200 MB
        )

        # Create a mock streaming response
        small_chunk = b"x" * 100
        mock_stream = AsyncMock()
        mock_stream.raise_for_status = MagicMock()
        mock_stream.aiter_bytes = MagicMock(return_value=AsyncIterator([small_chunk]))
        mock_stream.__aenter__ = AsyncMock(return_value=mock_stream)
        mock_stream.__aexit__ = AsyncMock(return_value=None)

        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.head = AsyncMock(return_value=head_resp)
        mock_client.stream = MagicMock(return_value=mock_stream)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.downloader.httpx.AsyncClient", return_value=mock_client):
            with patch.object(downloader, "_update_db", new_callable=AsyncMock):
                result = await downloader.download(
                    "https://example.com/large.csv",
                    output_dir=str(tmp_path),
                )

        assert "warning" in result
        assert "Large file" in result["warning"]

    @pytest.mark.asyncio
    async def test_download_no_warning_for_small_file(self, downloader, tmp_path):
        """When HEAD returns Content-Length < 100 MB, no warning should be present."""
        head_resp = _mock_response(
            headers={"content-length": str(1024)}  # 1 KB
        )

        small_chunk = b"x" * 100
        mock_stream = AsyncMock()
        mock_stream.raise_for_status = MagicMock()
        mock_stream.aiter_bytes = MagicMock(return_value=AsyncIterator([small_chunk]))
        mock_stream.__aenter__ = AsyncMock(return_value=mock_stream)
        mock_stream.__aexit__ = AsyncMock(return_value=None)

        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.head = AsyncMock(return_value=head_resp)
        mock_client.stream = MagicMock(return_value=mock_stream)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.downloader.httpx.AsyncClient", return_value=mock_client):
            with patch.object(downloader, "_update_db", new_callable=AsyncMock):
                result = await downloader.download(
                    "https://example.com/small.csv",
                    output_dir=str(tmp_path),
                )

        assert "warning" not in result
        assert result["size_bytes"] == 100

    @pytest.mark.asyncio
    async def test_download_saves_file_to_disk(self, downloader, tmp_path):
        """Verify the file is actually written to disk."""
        file_content = b"col1,col2\n1,2\n3,4\n"

        head_resp = _mock_response(headers={"content-length": str(len(file_content))})

        mock_stream = AsyncMock()
        mock_stream.raise_for_status = MagicMock()
        mock_stream.aiter_bytes = MagicMock(return_value=AsyncIterator([file_content]))
        mock_stream.__aenter__ = AsyncMock(return_value=mock_stream)
        mock_stream.__aexit__ = AsyncMock(return_value=None)

        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.head = AsyncMock(return_value=head_resp)
        mock_client.stream = MagicMock(return_value=mock_stream)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.downloader.httpx.AsyncClient", return_value=mock_client):
            with patch.object(downloader, "_update_db", new_callable=AsyncMock):
                result = await downloader.download(
                    "https://example.com/data.csv",
                    output_dir=str(tmp_path),
                )

        saved = Path(result["local_path"])
        assert saved.exists()
        assert saved.read_bytes() == file_content
        assert result["filename"] == "data.csv"
        assert result["size_bytes"] == len(file_content)

    @pytest.mark.asyncio
    async def test_download_custom_filename(self, downloader, tmp_path):
        head_resp = _mock_response(headers={})
        small_chunk = b"data"

        mock_stream = AsyncMock()
        mock_stream.raise_for_status = MagicMock()
        mock_stream.aiter_bytes = MagicMock(return_value=AsyncIterator([small_chunk]))
        mock_stream.__aenter__ = AsyncMock(return_value=mock_stream)
        mock_stream.__aexit__ = AsyncMock(return_value=None)

        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.head = AsyncMock(return_value=head_resp)
        mock_client.stream = MagicMock(return_value=mock_stream)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.downloader.httpx.AsyncClient", return_value=mock_client):
            with patch.object(downloader, "_update_db", new_callable=AsyncMock):
                result = await downloader.download(
                    "https://example.com/data.csv",
                    output_dir=str(tmp_path),
                    filename="custom_name.csv",
                )

        assert result["filename"] == "custom_name.csv"
        assert Path(result["local_path"]).name == "custom_name.csv"


# ===========================================================================
# CatalogService
# ===========================================================================


class TestCatalogService:
    @pytest.fixture
    def service(self):
        return CatalogService()

    @pytest.mark.asyncio
    async def test_list_sources_with_domain_filter(self, service):
        """Verify that list_sources passes domain filter to the query."""
        ds = _fake_data_source(name="Rubber Data", domain="materials")

        mock_session = AsyncMock()
        # First execute call: select(DataSource) returns our mock source
        mock_result1 = MagicMock()
        mock_scalars1 = MagicMock()
        mock_scalars1.all.return_value = [ds]
        mock_result1.scalars.return_value = mock_scalars1

        # Second execute call: count query
        mock_result2 = MagicMock()
        mock_result2.scalar.return_value = 3

        mock_session.execute = AsyncMock(side_effect=[mock_result1, mock_result2])
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.catalog.async_session", return_value=mock_session):
            results = await service.list_sources(domain="materials")

        assert len(results) == 1
        assert results[0]["name"] == "Rubber Data"
        assert results[0]["file_count"] == 3

    @pytest.mark.asyncio
    async def test_list_sources_with_status_filter(self, service):
        ds = _fake_data_source(status="downloaded")

        mock_session = AsyncMock()
        mock_result1 = MagicMock()
        mock_scalars1 = MagicMock()
        mock_scalars1.all.return_value = [ds]
        mock_result1.scalars.return_value = mock_scalars1

        mock_result2 = MagicMock()
        mock_result2.scalar.return_value = 0

        mock_session.execute = AsyncMock(side_effect=[mock_result1, mock_result2])
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.catalog.async_session", return_value=mock_session):
            results = await service.list_sources(status="downloaded")

        assert len(results) == 1
        assert results[0]["status"] == "downloaded"

    @pytest.mark.asyncio
    async def test_list_sources_empty(self, service):
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = []
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.catalog.async_session", return_value=mock_session):
            results = await service.list_sources()

        assert results == []

    @pytest.mark.asyncio
    async def test_get_status_summary(self, service):
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.all.return_value = [
            ("discovered", 10),
            ("downloaded", 5),
            ("imported", 2),
        ]
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.catalog.async_session", return_value=mock_session):
            summary = await service.get_status_summary()

        assert summary["total"] == 17
        assert summary["discovered"] == 10
        assert summary["downloaded"] == 5
        assert summary["imported"] == 2
        assert summary["unavailable"] == 0

    @pytest.mark.asyncio
    async def test_update_status_success(self, service):
        ds = _fake_data_source(status="discovered")

        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = ds
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.commit = AsyncMock()
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.catalog.async_session", return_value=mock_session):
            updated = await service.update_status("https://example.com/data.csv", "downloaded")

        assert updated is True
        assert ds.status == "downloaded"

    @pytest.mark.asyncio
    async def test_update_status_not_found(self, service):
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.catalog.async_session", return_value=mock_session):
            updated = await service.update_status("https://nonexistent.com", "downloaded")

        assert updated is False

    @pytest.mark.asyncio
    async def test_search_sources(self, service):
        ds = _fake_data_source(name="Rubber Compounds")

        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [ds]
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.catalog.async_session", return_value=mock_session):
            results = await service.search_sources("rubber")

        assert len(results) == 1
        assert results[0]["name"] == "Rubber Compounds"

    @pytest.mark.asyncio
    async def test_list_sources_output_keys(self, service):
        """Verify the output dict has all expected keys."""
        ds = _fake_data_source()

        mock_session = AsyncMock()
        mock_result1 = MagicMock()
        mock_scalars1 = MagicMock()
        mock_scalars1.all.return_value = [ds]
        mock_result1.scalars.return_value = mock_scalars1

        mock_result2 = MagicMock()
        mock_result2.scalar.return_value = 0

        mock_session.execute = AsyncMock(side_effect=[mock_result1, mock_result2])
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.catalog.async_session", return_value=mock_session):
            results = await service.list_sources()

        expected_keys = {"id", "name", "url", "platform", "domain",
                         "relevance_score", "status", "discovered_at", "file_count"}
        assert set(results[0].keys()) == expected_keys


# ===========================================================================
# AsyncIterator helper for mocking async streaming
# ===========================================================================


class AsyncIterator:
    """Minimal async iterator for mocking httpx streaming responses."""

    def __init__(self, items):
        self._items = list(items)
        self._index = 0

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self._index >= len(self._items):
            raise StopAsyncIteration
        item = self._items[self._index]
        self._index += 1
        return item
