"""Bounded same-host website reader for public HTML pages."""
from __future__ import annotations

from collections import deque
from urllib.parse import urlsplit, urldefrag

from dot_agent.browser.models import CrawlFailure, CrawlReport
from dot_agent.browser.page_loader import PageLoader

NON_PAGE_SUFFIXES = {
    ".7z", ".avi", ".css", ".csv", ".doc", ".docx", ".dmg", ".exe",
    ".gif", ".gz", ".ico", ".jpeg", ".jpg", ".js", ".json", ".mp3",
    ".mp4", ".pdf", ".png", ".ppt", ".pptx", ".rar", ".svg", ".tar",
    ".webp", ".xls", ".xlsx", ".xml", ".zip",
}


class WebsiteCrawler:
    """Read a bounded set of pages from one host; never submits forms."""

    def __init__(self, page_loader: PageLoader | None = None):
        self.page_loader = page_loader or PageLoader()

    @staticmethod
    def _host(url: str) -> str:
        return (urlsplit(url).hostname or "").lower().rstrip(".")

    @staticmethod
    def _usable_page_url(url: str) -> bool:
        parts = urlsplit(url)
        return (
            parts.scheme.lower() in {"http", "https"}
            and bool(parts.hostname)
            and not any(parts.path.lower().endswith(suffix) for suffix in NON_PAGE_SUFFIXES)
        )

    def crawl(self, start_url: str, *, max_pages: int = 8,
              max_depth: int = 1, max_total_chars: int = 180_000) -> CrawlReport:
        max_pages = max(1, min(int(max_pages), 25))
        max_depth = max(0, min(int(max_depth), 3))
        max_total_chars = max(2_000, min(int(max_total_chars), 1_000_000))

        start_parts = urlsplit(start_url)
        start_host = (start_parts.hostname or "").lower().rstrip(".")
        if not start_host:
            raise ValueError("Start URL must include a hostname.")

        report = CrawlReport(start_url=start_url)
        queue = deque([(urldefrag(start_url).url, 0)])
        queued = {urldefrag(start_url).url}
        visited: set[str] = set()
        total_chars = 0

        while queue and len(report.pages) < max_pages:
            url, depth = queue.popleft()
            if url in visited:
                continue
            visited.add(url)
            report.visited_urls.append(url)
            try:
                page = self.page_loader.load(url)
            except Exception as exc:  # Preserve the other pages if one link fails.
                report.failures.append(CrawlFailure(url=url, error=str(exc)[:500]))
                continue

            # Do not include a cross-host redirect in this same-host crawl.
            if self._host(page.final_url) != start_host:
                report.failures.append(CrawlFailure(
                    url=url, error="Redirect left the starting host; page omitted from site crawl."
                ))
                continue

            remaining = max_total_chars - total_chars
            if len(page.text) > remaining:
                page.text = page.text[:remaining]
                page.paragraphs = []
                page.sections = []
                page.headings = []
                page.warnings.append("Site crawl stopped at the total extracted-text budget; only the remaining text excerpt was retained.")
                report.truncated = True
            report.pages.append(page)
            total_chars += len(page.text)
            if report.truncated:
                break
            if total_chars >= max_total_chars:
                if any(
                    self._host(str(link.get("url", ""))) == start_host
                    and self._usable_page_url(str(link.get("url", "")))
                    for link in page.links
                ):
                    report.truncated = True
                break

            if depth >= max_depth:
                if any(
                    self._host(str(link.get("url", ""))) == start_host
                    and self._usable_page_url(str(link.get("url", "")))
                    and urldefrag(str(link.get("url", ""))).url not in visited
                    for link in page.links
                ):
                    report.truncated = True
                continue
            for link in page.links:
                link_url = urldefrag(str(link.get("url", ""))).url
                if not link_url or link_url in queued or link_url in visited:
                    continue
                if self._host(link_url) != start_host or not self._usable_page_url(link_url):
                    continue
                queued.add(link_url)
                queue.append((link_url, depth + 1))
                if len(queued) >= 500:
                    report.truncated = True
                    break

        if queue and len(report.pages) >= max_pages:
            report.truncated = True
        return report
