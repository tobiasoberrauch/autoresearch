"""Web fallback search adapter — returns links to search-result pages on
well-known data repositories rather than individual dataset records."""
import logging
from urllib.parse import quote_plus

logger = logging.getLogger(__name__)

# Curated list of data repository search URLs.
_SEARCH_TEMPLATES: list[dict[str, str]] = [
    {
        "name": "Google Dataset Search",
        "url_template": "https://datasetsearch.research.google.com/search?query={q}",
        "description": "Google aggregated dataset search across multiple repositories.",
    },
    {
        "name": "UCI Machine Learning Repository",
        "url_template": "https://archive.ics.uci.edu/datasets?search={q}",
        "description": "Classic ML dataset repository from UC Irvine.",
    },
    {
        "name": "OpenML",
        "url_template": "https://www.openml.org/search?q={q}&type=data",
        "description": "Open platform for sharing machine learning datasets.",
    },
    {
        "name": "Mendeley Data",
        "url_template": "https://data.mendeley.com/research-data/?search={q}",
        "description": "Research data repository by Elsevier.",
    },
    {
        "name": "Figshare",
        "url_template": "https://figshare.com/search?q={q}&itemType=3",
        "description": "Open access repository for research outputs.",
    },
]


class WebAdapter:
    """Fallback adapter that constructs search-result page URLs for known
    data repositories.  No HTTP requests are made — results are synthetic
    pointers to external search pages."""

    platform = "web"

    @staticmethod
    def _relevance_score(name: str, keywords: str, domain: str | None) -> int:
        """Static score: web fallback results get a lower baseline."""
        base = 30
        if domain and domain.lower() in name.lower():
            base += 10
        return min(base, 100)

    async def search(
        self,
        keywords: str,
        domain: str | None = None,
        limit: int = 20,
    ) -> list[dict]:
        """Return synthetic search-page links for the given keywords."""
        query = f"{keywords} {domain}" if domain else keywords
        encoded = quote_plus(query)

        results: list[dict] = []
        for tmpl in _SEARCH_TEMPLATES[:limit]:
            url = tmpl["url_template"].replace("{q}", encoded)
            results.append(
                {
                    "name": f"{tmpl['name']} — {keywords}",
                    "url": url,
                    "description": tmpl["description"],
                    "platform": self.platform,
                    "data_format": None,
                    "estimated_records": None,
                    "relevance_score": self._relevance_score(
                        tmpl["name"], keywords, domain
                    ),
                }
            )

        return results
