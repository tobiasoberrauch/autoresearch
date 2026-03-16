"""Unit tests for search adapters: Kaggle, HuggingFace, Zenodo, Web."""
import os
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from src.crawler.adapters.kaggle import KaggleAdapter
from src.crawler.adapters.huggingface import HuggingFaceAdapter
from src.crawler.adapters.zenodo import ZenodoAdapter
from src.crawler.adapters.web import WebAdapter


# ---------------------------------------------------------------------------
# Helper — build a mock httpx response
# ---------------------------------------------------------------------------


def _mock_response(status_code: int = 200, json_data=None, headers=None):
    """Create a mock httpx.Response."""
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    resp.json.return_value = json_data or []
    resp.headers = headers or {}
    if status_code >= 400:
        resp.raise_for_status.side_effect = httpx.HTTPStatusError(
            message=f"HTTP {status_code}",
            request=MagicMock(spec=httpx.Request),
            response=resp,
        )
    else:
        resp.raise_for_status.return_value = None
    return resp


# ===========================================================================
# KaggleAdapter
# ===========================================================================


class TestKaggleAdapter:
    @pytest.fixture
    def adapter(self):
        return KaggleAdapter()

    @pytest.fixture
    def kaggle_api_response(self):
        return [
            {
                "ref": "user/rubber-formulation-dataset",
                "title": "Rubber Formulation Dataset",
                "subtitle": "Rubber compound formulations with properties",
                "totalBytes": 1024000,
            },
            {
                "ref": "user/polymer-data",
                "title": "Polymer Data",
                "description": "Various polymer compositions",
                "totalBytes": 512000,
            },
        ]

    @pytest.mark.asyncio
    async def test_search_returns_formatted_results(self, adapter, kaggle_api_response):
        mock_resp = _mock_response(json_data=kaggle_api_response)
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.get = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.adapters.kaggle.httpx.AsyncClient", return_value=mock_client):
            results = await adapter.search("rubber formulation")

        assert len(results) == 2
        r0 = results[0]
        assert r0["name"] == "Rubber Formulation Dataset"
        assert r0["url"] == "https://www.kaggle.com/datasets/user/rubber-formulation-dataset"
        assert r0["platform"] == "kaggle"
        assert r0["data_format"] == "csv"
        assert isinstance(r0["relevance_score"], int)
        assert 0 <= r0["relevance_score"] <= 100

    @pytest.mark.asyncio
    async def test_search_handles_http_error(self, adapter):
        mock_resp = _mock_response(status_code=500)
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.get = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.adapters.kaggle.httpx.AsyncClient", return_value=mock_client):
            results = await adapter.search("rubber")

        assert results == []

    @pytest.mark.asyncio
    async def test_search_handles_auth_error(self, adapter):
        mock_resp = _mock_response(status_code=401)
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.get = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.adapters.kaggle.httpx.AsyncClient", return_value=mock_client):
            results = await adapter.search("rubber")

        assert results == []

    @pytest.mark.asyncio
    async def test_search_handles_timeout(self, adapter):
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.get = AsyncMock(side_effect=httpx.TimeoutException("timeout"))
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.adapters.kaggle.httpx.AsyncClient", return_value=mock_client):
            results = await adapter.search("rubber")

        assert results == []

    @pytest.mark.asyncio
    async def test_search_handles_unexpected_response_type(self, adapter):
        mock_resp = _mock_response(json_data={"error": "unexpected"})
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.get = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.adapters.kaggle.httpx.AsyncClient", return_value=mock_client):
            results = await adapter.search("rubber")

        assert results == []

    def test_auth_headers_with_env_vars(self, adapter, monkeypatch):
        monkeypatch.setenv("KAGGLE_USERNAME", "testuser")
        monkeypatch.setenv("KAGGLE_KEY", "testkey123")
        headers = adapter._auth_headers()
        assert "Authorization" in headers
        assert headers["Authorization"].startswith("Basic ")

    def test_auth_headers_without_env_vars(self, adapter, monkeypatch):
        monkeypatch.delenv("KAGGLE_USERNAME", raising=False)
        monkeypatch.delenv("KAGGLE_KEY", raising=False)
        headers = adapter._auth_headers()
        assert headers == {}

    # --- Relevance scoring ---

    def test_relevance_score_all_keywords_match(self):
        score = KaggleAdapter._relevance_score(
            title="Rubber Formulation Dataset",
            description="Contains rubber compound formulations",
            keywords="rubber formulation",
            domain=None,
        )
        assert score >= 60

    def test_relevance_score_no_keywords_match(self):
        score = KaggleAdapter._relevance_score(
            title="Weather Data 2023",
            description="Daily temperatures across US cities",
            keywords="rubber formulation",
            domain=None,
        )
        assert score <= 40

    def test_relevance_score_with_domain_match(self):
        score_without = KaggleAdapter._relevance_score(
            title="Material Data",
            description="Various material compositions",
            keywords="material",
            domain=None,
        )
        score_with = KaggleAdapter._relevance_score(
            title="Material Data",
            description="Various material compositions",
            keywords="material",
            domain="material",
        )
        assert score_with > score_without

    def test_relevance_score_empty_keywords(self):
        score = KaggleAdapter._relevance_score(
            title="Anything", description="Anything", keywords="", domain=None
        )
        assert score == 50


# ===========================================================================
# HuggingFaceAdapter
# ===========================================================================


class TestHuggingFaceAdapter:
    @pytest.fixture
    def adapter(self):
        return HuggingFaceAdapter()

    @pytest.fixture
    def hf_api_response(self):
        return [
            {
                "id": "user/polymer-dataset",
                "description": "Polymer formulation data with properties",
                "downloads": 50000,
                "tags": ["csv", "materials-science"],
            },
            {
                "id": "user/rubber-compounds",
                "description": "Rubber compound compositions",
                "downloads": 200,
                "tags": ["parquet"],
            },
        ]

    @pytest.mark.asyncio
    async def test_search_returns_formatted_results(self, adapter, hf_api_response):
        mock_resp = _mock_response(json_data=hf_api_response)
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.get = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.adapters.huggingface.httpx.AsyncClient", return_value=mock_client):
            results = await adapter.search("polymer formulation")

        assert len(results) == 2
        r0 = results[0]
        assert r0["name"] == "user/polymer-dataset"
        assert r0["url"] == "https://huggingface.co/datasets/user/polymer-dataset"
        assert r0["platform"] == "huggingface"
        assert r0["data_format"] == "csv"
        assert isinstance(r0["relevance_score"], int)

    @pytest.mark.asyncio
    async def test_parquet_format_detected(self, adapter, hf_api_response):
        mock_resp = _mock_response(json_data=hf_api_response)
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.get = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.adapters.huggingface.httpx.AsyncClient", return_value=mock_client):
            results = await adapter.search("rubber")

        # Second result has "parquet" tag
        assert results[1]["data_format"] == "parquet"

    @pytest.mark.asyncio
    async def test_search_handles_http_error(self, adapter):
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.get = AsyncMock(
            side_effect=httpx.ConnectError("connection refused")
        )
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.adapters.huggingface.httpx.AsyncClient", return_value=mock_client):
            results = await adapter.search("rubber")

        assert results == []

    def test_relevance_score_popularity_bonus(self):
        low_pop = HuggingFaceAdapter._relevance_score(
            dataset_id="test/data",
            description="rubber compounds",
            keywords="rubber",
            domain=None,
            downloads=100,
        )
        high_pop = HuggingFaceAdapter._relevance_score(
            dataset_id="test/data",
            description="rubber compounds",
            keywords="rubber",
            domain=None,
            downloads=100_000,
        )
        assert high_pop >= low_pop

    def test_relevance_score_capped_at_100(self):
        score = HuggingFaceAdapter._relevance_score(
            dataset_id="rubber polymer silica carbon",
            description="rubber polymer silica carbon zinc sulfur filler",
            keywords="rubber polymer silica carbon",
            domain="rubber",
            downloads=1_000_000,
        )
        assert score <= 100


# ===========================================================================
# ZenodoAdapter
# ===========================================================================


class TestZenodoAdapter:
    @pytest.fixture
    def adapter(self):
        return ZenodoAdapter()

    @pytest.fixture
    def zenodo_api_response(self):
        return {
            "hits": {
                "hits": [
                    {
                        "id": 12345,
                        "doi": "10.5281/zenodo.12345",
                        "metadata": {
                            "title": "Rubber Compound Formulations",
                            "description": "Dataset of rubber formulations with mechanical properties",
                        },
                        "files": [
                            {"key": "data.csv"},
                            {"key": "readme.txt"},
                        ],
                    },
                    {
                        "id": 67890,
                        "doi": "",
                        "metadata": {
                            "title": "Polymer Composition Data",
                            "description": "Various polymer compositions",
                        },
                        "files": [
                            {"key": "dataset.json"},
                        ],
                    },
                ]
            }
        }

    @pytest.mark.asyncio
    async def test_search_returns_formatted_results(self, adapter, zenodo_api_response):
        mock_resp = _mock_response(json_data=zenodo_api_response)
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.get = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.adapters.zenodo.httpx.AsyncClient", return_value=mock_client):
            results = await adapter.search("rubber formulation")

        assert len(results) == 2
        r0 = results[0]
        assert r0["name"] == "Rubber Compound Formulations"
        assert r0["url"] == "https://doi.org/10.5281/zenodo.12345"
        assert r0["platform"] == "zenodo"
        assert r0["data_format"] == "csv"
        assert isinstance(r0["relevance_score"], int)

    @pytest.mark.asyncio
    async def test_record_without_doi_uses_zenodo_url(self, adapter, zenodo_api_response):
        mock_resp = _mock_response(json_data=zenodo_api_response)
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.get = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.adapters.zenodo.httpx.AsyncClient", return_value=mock_client):
            results = await adapter.search("polymer")

        # Second record has empty DOI
        assert results[1]["url"] == "https://zenodo.org/records/67890"

    @pytest.mark.asyncio
    async def test_search_handles_http_error(self, adapter):
        mock_resp = _mock_response(status_code=503)
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.get = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.adapters.zenodo.httpx.AsyncClient", return_value=mock_client):
            results = await adapter.search("rubber")

        assert results == []

    @pytest.mark.asyncio
    async def test_search_handles_timeout(self, adapter):
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.get = AsyncMock(side_effect=httpx.TimeoutException("timeout"))
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.adapters.zenodo.httpx.AsyncClient", return_value=mock_client):
            results = await adapter.search("rubber")

        assert results == []

    # --- Format inference ---

    def test_infer_format_csv(self):
        files = [{"key": "data.csv"}, {"key": "readme.txt"}]
        assert ZenodoAdapter._infer_format(files) == "csv"

    def test_infer_format_json(self):
        files = [{"key": "results.json"}]
        assert ZenodoAdapter._infer_format(files) == "json"

    def test_infer_format_priority(self):
        """CSV should be preferred over json when both are present."""
        files = [{"key": "data.json"}, {"key": "data.csv"}]
        assert ZenodoAdapter._infer_format(files) == "csv"

    def test_infer_format_empty_files(self):
        assert ZenodoAdapter._infer_format([]) is None

    def test_infer_format_no_extension(self):
        files = [{"key": "README"}]
        assert ZenodoAdapter._infer_format(files) is None

    def test_infer_format_uses_filename_key(self):
        files = [{"filename": "output.parquet"}]
        assert ZenodoAdapter._infer_format(files) == "parquet"

    # --- Relevance scoring ---

    def test_relevance_score_with_domain(self):
        score = ZenodoAdapter._relevance_score(
            title="Material Formulations",
            description="Rubber compound data",
            keywords="rubber formulation",
            domain="rubber",
        )
        # Both keywords match + domain bonus
        assert score >= 60

    def test_relevance_score_no_match(self):
        score = ZenodoAdapter._relevance_score(
            title="Climate Data",
            description="Global temperature records",
            keywords="rubber formulation",
            domain=None,
        )
        assert score <= 20


# ===========================================================================
# WebAdapter
# ===========================================================================


class TestWebAdapter:
    @pytest.fixture
    def adapter(self):
        return WebAdapter()

    @pytest.mark.asyncio
    async def test_search_returns_synthetic_urls(self, adapter):
        results = await adapter.search("rubber formulation")
        assert len(results) > 0
        for r in results:
            assert "url" in r
            assert "rubber" in r["url"].lower() or "formulation" in r["url"].lower() or "rubber+formulation" in r["url"].lower()
            assert r["platform"] == "web"
            assert r["data_format"] is None
            assert r["estimated_records"] is None

    @pytest.mark.asyncio
    async def test_search_includes_known_repositories(self, adapter):
        results = await adapter.search("polymer data")
        urls = [r["url"] for r in results]
        # Should include Google Dataset Search, UCI, OpenML, etc.
        assert any("datasetsearch.research.google.com" in url for url in urls)
        assert any("archive.ics.uci.edu" in url for url in urls)

    @pytest.mark.asyncio
    async def test_search_url_encodes_query(self, adapter):
        results = await adapter.search("rubber & polymer")
        for r in results:
            # URL-encoded ampersand should be present (+ or %26)
            assert "rubber" in r["url"].lower()

    @pytest.mark.asyncio
    async def test_search_with_domain(self, adapter):
        results_no_domain = await adapter.search("rubber", domain=None)
        results_with_domain = await adapter.search("rubber", domain="materials science")
        # With a domain, the query is different so URLs will differ
        assert results_no_domain[0]["url"] != results_with_domain[0]["url"]

    @pytest.mark.asyncio
    async def test_search_respects_limit(self, adapter):
        results = await adapter.search("test", limit=2)
        assert len(results) <= 2

    @pytest.mark.asyncio
    async def test_search_result_structure(self, adapter):
        results = await adapter.search("data")
        for r in results:
            assert "name" in r
            assert "url" in r
            assert "description" in r
            assert "platform" in r
            assert "data_format" in r
            assert "estimated_records" in r
            assert "relevance_score" in r

    def test_relevance_score_baseline(self):
        score = WebAdapter._relevance_score("Google Dataset Search", "rubber", domain=None)
        assert score == 30

    def test_relevance_score_with_domain_in_name(self):
        score = WebAdapter._relevance_score("Google Dataset Search", "rubber", domain="Google")
        assert score == 40

    def test_relevance_score_capped(self):
        score = WebAdapter._relevance_score("Test", "test", domain=None)
        assert score <= 100


# ===========================================================================
# Cross-adapter: Result structure consistency
# ===========================================================================


class TestResultStructureConsistency:
    """Verify that all adapters produce results with the same set of keys."""

    EXPECTED_KEYS = {"name", "url", "description", "platform", "data_format",
                     "estimated_records", "relevance_score"}

    @pytest.mark.asyncio
    async def test_web_adapter_has_expected_keys(self):
        adapter = WebAdapter()
        results = await adapter.search("test")
        for r in results:
            assert set(r.keys()) == self.EXPECTED_KEYS

    @pytest.mark.asyncio
    async def test_kaggle_adapter_has_expected_keys(self):
        adapter = KaggleAdapter()
        api_data = [
            {"ref": "user/test", "title": "Test", "subtitle": "desc", "totalBytes": 100}
        ]
        mock_resp = _mock_response(json_data=api_data)
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.get = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.adapters.kaggle.httpx.AsyncClient", return_value=mock_client):
            results = await adapter.search("test")

        for r in results:
            assert set(r.keys()) == self.EXPECTED_KEYS

    @pytest.mark.asyncio
    async def test_huggingface_adapter_has_expected_keys(self):
        adapter = HuggingFaceAdapter()
        api_data = [
            {"id": "user/test", "description": "desc", "downloads": 10, "tags": ["csv"]}
        ]
        mock_resp = _mock_response(json_data=api_data)
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.get = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.adapters.huggingface.httpx.AsyncClient", return_value=mock_client):
            results = await adapter.search("test")

        for r in results:
            assert set(r.keys()) == self.EXPECTED_KEYS

    @pytest.mark.asyncio
    async def test_zenodo_adapter_has_expected_keys(self):
        adapter = ZenodoAdapter()
        api_data = {
            "hits": {
                "hits": [
                    {
                        "id": 1,
                        "doi": "10.5281/zenodo.1",
                        "metadata": {"title": "Test", "description": "desc"},
                        "files": [{"key": "data.csv"}],
                    }
                ]
            }
        }
        mock_resp = _mock_response(json_data=api_data)
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.get = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("src.crawler.adapters.zenodo.httpx.AsyncClient", return_value=mock_client):
            results = await adapter.search("test")

        for r in results:
            assert set(r.keys()) == self.EXPECTED_KEYS
