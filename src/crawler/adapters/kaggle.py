"""Kaggle dataset search adapter."""
import logging
import os
from base64 import b64encode

import httpx

logger = logging.getLogger(__name__)

_KAGGLE_API_BASE = "https://www.kaggle.com/api/v1"


class KaggleAdapter:
    """Search Kaggle datasets via the public API.

    Authentication is optional.  If *KAGGLE_USERNAME* and *KAGGLE_KEY*
    environment variables are set they will be sent as HTTP Basic auth;
    otherwise the request is attempted unauthenticated and failures are
    silently degraded to an empty result set.
    """

    platform = "kaggle"

    def _auth_headers(self) -> dict[str, str]:
        username = os.environ.get("KAGGLE_USERNAME", "")
        key = os.environ.get("KAGGLE_KEY", "")
        if username and key:
            token = b64encode(f"{username}:{key}".encode()).decode()
            return {"Authorization": f"Basic {token}"}
        return {}

    @staticmethod
    def _relevance_score(
        title: str,
        description: str,
        keywords: str,
        domain: str | None,
    ) -> int:
        """Compute a 0-100 relevance score from keyword / domain overlap."""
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

    async def search(
        self,
        keywords: str,
        domain: str | None = None,
        limit: int = 20,
    ) -> list[dict]:
        """Search Kaggle datasets and return normalised result dicts."""
        params: dict[str, str | int] = {
            "search": keywords,
            "filetype": "csv",
            "page": 1,
            "pageSize": limit,
        }
        headers = self._auth_headers()

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(
                    f"{_KAGGLE_API_BASE}/datasets/list",
                    params=params,
                    headers=headers,
                )
                resp.raise_for_status()
                datasets = resp.json()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code in (401, 403):
                logger.warning(
                    "Kaggle API auth error (%s) — returning empty results. "
                    "Set KAGGLE_USERNAME and KAGGLE_KEY env vars for access.",
                    exc.response.status_code,
                )
            else:
                logger.warning("Kaggle API HTTP error: %s", exc)
            return []
        except httpx.HTTPError as exc:
            logger.warning("Kaggle API request failed: %s", exc)
            return []

        if not isinstance(datasets, list):
            logger.warning("Unexpected Kaggle API response type: %s", type(datasets))
            return []

        results: list[dict] = []
        for ds in datasets[:limit]:
            title = ds.get("title", ds.get("ref", ""))
            ref = ds.get("ref", "")
            desc = ds.get("subtitle", "") or ds.get("description", "") or ""
            url = f"https://www.kaggle.com/datasets/{ref}" if ref else ""

            results.append(
                {
                    "name": title,
                    "url": url,
                    "description": desc,
                    "platform": self.platform,
                    "data_format": "csv",
                    "estimated_records": ds.get("totalBytes"),
                    "relevance_score": self._relevance_score(
                        title, desc, keywords, domain
                    ),
                }
            )

        return results
