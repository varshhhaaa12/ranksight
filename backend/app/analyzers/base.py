from dataclasses import dataclass, field

from ..crawler import CrawlResult, FetchedPage


@dataclass
class AuditContext:
    crawl: CrawlResult
    key_pages: set[str] = field(default_factory=set)   # filled by severity.page_importance
    counter: dict[str, int] = field(default_factory=dict)

    @property
    def pages(self) -> list[FetchedPage]:
        return self.crawl.html_pages()

    def next_id(self, prefix: str) -> str:
        self.counter[prefix] = self.counter.get(prefix, 0) + 1
        return f"{prefix}-{self.counter[prefix]:03d}"


def plural(n: int, word: str, many: str | None = None) -> str:
    return f"{n} {word if n == 1 else (many or word + 's')}"
