"""Loads a public web page and returns extracted readable page data."""
from __future__ import annotations

from dot_agent.browser.content_extractor import extract_page
from dot_agent.browser.web_client import WebClient


class PageLoader:
    def __init__(self, client: WebClient | None = None):
        self.client = client or WebClient()

    def load(self, url: str):
        response = self.client.fetch(url)
        content_type = response.headers.get("Content-Type", "") if response.headers else ""
        html = self.client.decode_body(response)
        return extract_page(
            html,
            requested_url=response.requested_url,
            final_url=response.final_url,
            status_code=response.status_code,
            content_type=content_type,
            truncated=response.truncated,
        )
