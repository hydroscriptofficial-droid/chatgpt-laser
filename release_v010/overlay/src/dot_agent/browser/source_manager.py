"""Source metadata and traceability helpers."""
from __future__ import annotations

from urllib.parse import urlsplit


def source_record(page) -> dict[str, str | int]:
    parts = urlsplit(page.final_url)
    return {
        "title": page.title or "Untitled page",
        "url": page.final_url,
        "domain": parts.hostname or "",
        "status_code": page.status_code,
        "published_at": page.published_at,
        "fetched_at": page.fetched_at,
    }
