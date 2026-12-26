"""The interface every search provider implements."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.llm.search import fetcher


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str


@dataclass
class Page:
    title: str
    text: str
    images: list[str] = field(default_factory=list)


class SearchProvider(ABC):
    name: str

    @abstractmethod
    def search(self, query: str) -> list[SearchResult]:
        """Return results, best first. An empty list means nothing matched; raise if the service fails."""

    def images(self, query: str) -> list[str]:
        """Return image addresses, best first. Override if the service has image search."""
        return []

    def fetch(self, url: str) -> Page:
        """Read a page. Downloads it directly; override if the service can read pages itself."""
        return Page(*fetcher.fetch_text(url))
