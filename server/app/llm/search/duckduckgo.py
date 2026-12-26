"""DuckDuckGo-style search through the `ddgs` library: free, no API key, unofficial."""

from ddgs import DDGS
from ddgs.exceptions import DDGSException

from app.llm import config
from app.llm.search.base import SearchProvider, SearchResult


ATTEMPTS = 3  # each attempt may land on a different engine


class DuckDuckGoProvider(SearchProvider):
    name = "duckduckgo"

    def search(self, query: str) -> list[SearchResult]:
        error = None
        for _ in range(ATTEMPTS):
            try:
                rows = DDGS(timeout=config.SEARCH_TIMEOUT).text(query, max_results=config.SEARCH_MAX_RESULTS)
            except DDGSException as e:
                error = e
                continue
            # Some engines return relative redirect links, which can't be cited or opened.
            results = [
                SearchResult(r.get("title", ""), r["href"], r.get("body", ""))
                for r in rows
                if r.get("href", "").startswith(("http://", "https://"))
            ]
            if results:
                return results
            error = DDGSException("no usable results")
        if "No results found" in str(error):
            return []
        raise error

    def images(self, query: str) -> list[str]:
        error = None
        for _ in range(ATTEMPTS):
            try:
                rows = DDGS(timeout=config.SEARCH_TIMEOUT).images(query, max_results=config.SEARCH_MAX_RESULTS)
            except DDGSException as e:
                error = e
                continue
            # Thumbnails come from the search engine's own host, which rarely refuses downloads.
            urls = (r.get("thumbnail") or r.get("image") or "" for r in rows)
            return [u for u in urls if u.startswith(("http://", "https://"))]
        raise error
