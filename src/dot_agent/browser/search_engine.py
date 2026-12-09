"""DuckDuckGo HTML search adapter with bounded result extraction."""
from __future__ import annotations

from html.parser import HTMLParser
from urllib.parse import parse_qs, quote_plus, urlsplit, urlunsplit

from dot_agent.browser.models import SearchResult
from dot_agent.browser.web_client import WebClient


class _SearchParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.results: list[dict[str, str]] = []
        self.current: dict[str, str] | None = None
        self.capture_anchor = False
        self.capture_snippet = False

    def handle_starttag(self, tag, attrs):
        attrs = {k: v or "" for k, v in attrs}
        classes = set(attrs.get("class", "").split())
        if tag == "a" and "result__a" in classes:
            self.current = {"title": "", "url": attrs.get("href", ""), "snippet": ""}
            self.results.append(self.current)
            self.capture_anchor = True
            self.capture_snippet = False
        elif self.current is not None and tag in {"a", "div"} and "result__snippet" in classes:
            self.capture_snippet = True
            self.capture_anchor = False

    def handle_endtag(self, tag):
        if tag == "a":
            self.capture_anchor = False
        if tag == "div" and self.capture_snippet:
            self.capture_snippet = False

    def handle_data(self, data):
        if self.current is None:
            return
        if self.capture_anchor:
            self.current["title"] += data
        elif self.capture_snippet:
            self.current["snippet"] += data


def _unwrap_ddg_url(url: str) -> str:
    parts = urlsplit(url)
    if parts.path.startswith("/l/"):
        target = parse_qs(parts.query).get("uddg", [""])[0]
        if target:
            url = target
    return url


class DuckDuckGoSearch:
    def __init__(self, client: WebClient | None = None, *, max_results: int = 10):
        self.client = client or WebClient(max_bytes=2 * 1024 * 1024)
        self.max_results = max(1, min(max_results, 20))

    def search(self, query: str) -> list[SearchResult]:
        query = " ".join((query or "").split())
        if not query:
            raise ValueError("Search query cannot be empty.")
        url = "https://html.duckduckgo.com/html/?q=" + quote_plus(query)
        response = self.client.fetch(url)
        html = self.client.decode_body(response)
        parser = _SearchParser()
        parser.feed(html)
        parser.close()

        results: list[SearchResult] = []
        seen: set[str] = set()
        for item in parser.results:
            target = _unwrap_ddg_url(item["url"].strip())
            parts = urlsplit(target)
            if parts.scheme not in {"http", "https"} or not parts.hostname:
                continue
            if target in seen:
                continue
            seen.add(target)
            results.append(SearchResult(
                title=" ".join(item["title"].split())[:300],
                url=target,
                snippet=" ".join(item["snippet"].split())[:600],
            ))
            if len(results) >= self.max_results:
                break
        return results
