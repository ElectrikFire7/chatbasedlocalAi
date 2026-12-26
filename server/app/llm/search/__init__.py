"""Web search providers, tried in the order listed in SEARCH_PROVIDERS.

To add one: subclass SearchProvider, register it in PROVIDERS, and put its name in
SEARCH_PROVIDERS. If a provider fails, the next one in the list is used.
"""

import logging

from app.llm import config
from app.llm.search.base import Page, SearchProvider, SearchResult
from app.llm.search.duckduckgo import DuckDuckGoProvider

__all__ = ["Page", "SearchError", "SearchProvider", "SearchResult", "enabled", "fetch", "images", "search"]

log = logging.getLogger("uvicorn.error")

PROVIDERS: dict[str, type[SearchProvider]] = {
    "duckduckgo": DuckDuckGoProvider,
}


class SearchError(Exception):
    """Every configured provider failed."""


def _providers() -> list[SearchProvider]:
    unknown = [n for n in config.SEARCH_PROVIDERS if n not in PROVIDERS]
    if unknown:
        log.warning("Unknown search provider(s) ignored: %s", ", ".join(unknown))
    return [PROVIDERS[n]() for n in config.SEARCH_PROVIDERS if n in PROVIDERS]


def enabled() -> bool:
    return any(n in PROVIDERS for n in config.SEARCH_PROVIDERS)


def _first_success(action: str, argument):
    errors = []
    empty = False
    for provider in _providers():
        try:
            result = getattr(provider, action)(argument)
            if result:
                return result
            empty = True  # give the next provider a chance
        except Exception as e:
            log.warning("%s %s failed for %r: %s", provider.name, action, argument, e)
            errors.append(f"{provider.name}: {e}")
    if empty:
        return []
    raise SearchError("; ".join(errors) or "no search provider is configured")


def search(query: str) -> list[SearchResult]:
    return _first_success("search", query)


def images(query: str) -> list[str]:
    return _first_success("images", query)


def fetch(url: str) -> Page:
    return _first_success("fetch", url)
