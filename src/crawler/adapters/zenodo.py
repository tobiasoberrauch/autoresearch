"""Zenodo dataset search adapter."""
import logging

import httpx

logger = logging.getLogger(__name__)

_ZENODO_API_BASE = "https://zenodo.org/api"


class ZenodoAdapter:
    """Search Zenodo records filtered to datasets (no auth required)."""

    platform = "zenodo"

    @staticmethod
    def _relevance_score(
        title: str,
        description: str,
        keywords: str,
        domain: str | None,
    ) -> int:
        """Compute a 0-100 relevance score."""
        kw_tokens = {t.strip().lower() for t in keywords.split() if t.strip()}
        text = f"{title} {description}".lower()

        if not kw_tokens:
            return 50

        matched = sum(1 for t in kw_tokens if t in text)
        keyword_ratio = matched / len(kw_tokens)

        domain_bonus = 0
        if domain and domain.lower() in text:
            domain_bonus = 20

        score = int(keyword_ratio * 80) + domain_bonus
        return min(score, 100)

    @staticmethod
    def _infer_format(files: list[dict]) -> str | None:
        """Best-effort data format from the file list."""
        format_priority = ["csv", "json", "hdf5", "parquet", "xlsx", "zip"]
        extensions: set[str] = set()
        for f in files:
            key = f.get("key", "") or f.get("filename", "")
            if "." in key:
                extensions.add(key.rsplit(".", 1)[-1].lower())
        for fmt in format_priority:
            if fmt in extensions:
                return fmt
        return next(iter(extensions), None) if extensions else None

    async def search(
        self,
        keywords: str,
        domain: str | None = None,
        limit: int = 20,
    ) -> list[dict]:
        """Search Zenodo for dataset records."""
        query = keywords
        if domain:
            query = f"{keywords} {domain}"

        params: dict[str, str | int] = {
            "q": query,
            "type": "dataset",
            "size": limit,
            "sort": "mostrecent",
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(
                    f"{_ZENODO_API_BASE}/records",
                    params=params,
                )
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError as exc:
            logger.warning("Zenodo API request failed: %s", exc)
            return []

        hits = data.get("hits", {}).get("hits", [])
        if not isinstance(hits, list):
            logger.warning("Unexpected Zenodo response structure")
            return []

        results: list[dict] = []
        for record in hits[:limit]:
            metadata = record.get("metadata", {})
            title = metadata.get("title", "")
            desc = metadata.get("description", "") or ""
            doi = record.get("doi", "")
            record_id = record.get("id", "")
            files = record.get("files", []) or []

            url = f"https://doi.org/{doi}" if doi else f"https://zenodo.org/records/{record_id}"

            results.append(
                {
                    "name": title,
                    "url": url,
                    "description": desc[:500] if desc else "",
                    "platform": self.platform,
                    "data_format": self._infer_format(files),
                    "estimated_records": None,
                    "relevance_score": self._relevance_score(
                        title, desc, keywords, domain
                    ),
                }
            )

        return results
