"""Hugging Face dataset search adapter."""
import logging

import httpx

logger = logging.getLogger(__name__)

_HF_API_BASE = "https://huggingface.co/api"


class HuggingFaceAdapter:
    """Search Hugging Face datasets via the public API (no auth required)."""

    platform = "huggingface"

    @staticmethod
    def _relevance_score(
        dataset_id: str,
        description: str,
        keywords: str,
        domain: str | None,
        downloads: int,
    ) -> int:
        """Compute a 0-100 relevance score."""
        kw_tokens = {t.strip().lower() for t in keywords.split() if t.strip()}
        text = f"{dataset_id} {description}".lower()

        if not kw_tokens:
            return 50

        matched = sum(1 for t in kw_tokens if t in text)
        keyword_ratio = matched / len(kw_tokens)

        domain_bonus = 0
        if domain and domain.lower() in text:
            domain_bonus = 15

        # Slight boost for popular datasets (max 10 pts)
        popularity_bonus = min(10, int(downloads / 10_000)) if downloads else 0

        score = int(keyword_ratio * 75) + domain_bonus + popularity_bonus
        return min(score, 100)

    async def search(
        self,
        keywords: str,
        domain: str | None = None,
        limit: int = 20,
    ) -> list[dict]:
        """Search HF datasets and return normalised result dicts."""
        params: dict[str, str | int] = {
            "search": keywords,
            "limit": limit,
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(
                    f"{_HF_API_BASE}/datasets",
                    params=params,
                )
                resp.raise_for_status()
                datasets = resp.json()
        except httpx.HTTPError as exc:
            logger.warning("HuggingFace API request failed: %s", exc)
            return []

        if not isinstance(datasets, list):
            logger.warning(
                "Unexpected HuggingFace API response type: %s", type(datasets)
            )
            return []

        results: list[dict] = []
        for ds in datasets[:limit]:
            dataset_id = ds.get("id", "")
            desc = ds.get("description", "") or ""
            downloads = ds.get("downloads", 0) or 0
            tags = ds.get("tags", []) or []

            # Infer data format from tags
            data_format = None
            format_tags = {"csv", "json", "parquet", "arrow", "text"}
            for tag in tags:
                tag_lower = tag.lower()
                if tag_lower in format_tags:
                    data_format = tag_lower
                    break

            results.append(
                {
                    "name": dataset_id,
                    "url": f"https://huggingface.co/datasets/{dataset_id}",
                    "description": desc[:500] if desc else "",
                    "platform": self.platform,
                    "data_format": data_format,
                    "estimated_records": None,
                    "relevance_score": self._relevance_score(
                        dataset_id, desc, keywords, domain, downloads
                    ),
                }
            )

        return results
