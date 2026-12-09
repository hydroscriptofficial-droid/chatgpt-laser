"""Data models for the DOT AI AGENT browser subsystem."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Page:
    requested_url: str
    final_url: str
    status_code: int
    title: str = ""
    description: str = ""
    language: str = ""
    content_type: str = ""
    text: str = ""
    paragraphs: list[str] = field(default_factory=list)
    links: list[dict[str, str]] = field(default_factory=list)
    headings: list[dict[str, Any]] = field(default_factory=list)
    sections: list[dict[str, Any]] = field(default_factory=list)
    published_at: str = ""
    fetched_at: str = field(default_factory=utc_now)
    warnings: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "requested_url": self.requested_url,
            "final_url": self.final_url,
            "status_code": self.status_code,
            "title": self.title,
            "description": self.description,
            "language": self.language,
            "content_type": self.content_type,
            "text": self.text,
            "paragraphs": self.paragraphs,
            "links": self.links,
            "headings": self.headings,
            "sections": self.sections,
            "published_at": self.published_at,
            "fetched_at": self.fetched_at,
            "warnings": self.warnings,
        }


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str = ""
    provider: str = "DuckDuckGo HTML"


@dataclass
class BrowserTab:
    tab_id: int
    url: str
    title: str
    opened_at: str = field(default_factory=utc_now)
    status: str = "OPEN"


@dataclass
class CrawlFailure:
    url: str
    error: str


@dataclass
class CrawlReport:
    start_url: str
    pages: list[Page] = field(default_factory=list)
    failures: list[CrawlFailure] = field(default_factory=list)
    visited_urls: list[str] = field(default_factory=list)
    truncated: bool = False

    @property
    def total_characters(self) -> int:
        return sum(len(page.text) for page in self.pages)

    @property
    def total_links(self) -> int:
        return sum(len(page.links) for page in self.pages)
