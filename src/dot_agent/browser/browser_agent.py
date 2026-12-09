"""Browser subsystem facade for DOT AI AGENT v0.1.1."""
from __future__ import annotations

from dot_agent.browser.page_loader import PageLoader
from dot_agent.browser.search_engine import DuckDuckGoSearch
from dot_agent.browser.session import BrowserSession
from dot_agent.browser.source_manager import source_record
from dot_agent.browser.summarizer import summarize
from dot_agent.browser.website_crawler import WebsiteCrawler


class BrowserAgent:
    def __init__(self, *, page_loader=None, search_engine=None, session=None, crawler=None):
        self.page_loader = page_loader or PageLoader()
        self.search_engine = search_engine or DuckDuckGoSearch()
        self.session = session or BrowserSession()
        self.crawler = crawler or WebsiteCrawler(self.page_loader)

    def search(self, query: str, *, limit: int = 10):
        results = self.search_engine.search(query)
        return results[:max(1, min(limit, 20))]

    def open_page(self, url: str, *, summary_sentences: int = 12):
        page = self.page_loader.load(url)
        tab = self.session.open_tab(page)
        summary = summarize(page.text, max_sentences=summary_sentences, max_chars=6000)
        return {
            "page": page,
            "summary": summary,
            "source": source_record(page),
            "tab": tab,
        }

    def read_website(self, url: str, *, max_pages: int = 8,
                     max_depth: int = 1, max_total_chars: int = 180_000):
        return self.crawler.crawl(
            url, max_pages=max_pages, max_depth=max_depth,
            max_total_chars=max_total_chars,
        )

    def list_tabs(self):
        return self.session.list_tabs()

    def close_tab(self, tab_id: int):
        return self.session.close_tab(tab_id)

    def history(self, limit: int = 20):
        return self.session.list_history(limit)
