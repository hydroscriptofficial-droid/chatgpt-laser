"""Data models for the v0.1.0 browser subsystem."""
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
