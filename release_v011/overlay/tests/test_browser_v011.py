from __future__ import annotations

import http.server
import tempfile
import threading
import unittest
from pathlib import Path

from dot_agent.browser.browser_agent import BrowserAgent
from dot_agent.browser.content_extractor import extract_page
from dot_agent.browser.page_loader import PageLoader
from dot_agent.browser.session import BrowserSession
from dot_agent.browser.website_crawler import WebsiteCrawler
from dot_agent.browser.web_client import WebClient
from dot_agent.security.url_validator import URLValidator
from dot_agent.browser.__main__ import _page_report


HTML_HOME = """<!doctype html><html lang="en"><head><title>Large Documentation</title>
<meta name="description" content="A documentation test site"></head><body>
<nav><a href="/nav-only">Navigation link</a></nav>
<main><article><h1>Large Documentation</h1>
<p>This is the introduction paragraph with enough words to be included as readable content.</p>
<h2>First chapter</h2>
<p>First chapter content explains the first important topic in a detailed paragraph for readers.</p>
<p>Another paragraph expands the first chapter with extra context and a useful explanation.</p>
<h2>Second chapter</h2>
<p>Second chapter content explains a different topic and contains a separate important detail.</p>
<a href="/more">Continue to the next page</a>
<a href="https://external.invalid/leave-site">External site</a>
<a href="/download.pdf">PDF file</a>
</article></main></body></html>"""

HTML_MORE = """<!doctype html><html><head><title>Second Documentation Page</title></head>
<body><main><article><h1>Second Documentation Page</h1>
<p>This is the second page and it contains additional documentation content with enough length.</p>
</article></main></body></html>"""


class _Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/more":
            body = HTML_MORE.encode("utf-8")
        else:
            body = HTML_HOME.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class BrowserV011Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def _loader(self):
        client = WebClient(validator=URLValidator(allow_private_hosts=True), timeout=3)
        return PageLoader(client)

    def test_extracts_heading_outline_and_sections(self):
        page = extract_page(
            HTML_HOME, requested_url=self.base_url, final_url=self.base_url,
            status_code=200, content_type="text/html",
        )
        headings = [item["text"] for item in page.headings]
        self.assertEqual(headings, ["Large Documentation", "First chapter", "Second chapter"])
        self.assertEqual(len(page.sections), 3)
        self.assertIn("Second chapter content", page.text)
        self.assertNotIn("Navigation link", page.text)
        self.assertIn("/more", " ".join(link["url"] for link in page.links))

    def test_inline_html_whitespace_is_preserved(self):
        html = "<html><body><main><article><h1>Inline spacing</h1><p>Python <em>is</em> powerful.</p></article></main></body></html>"
        page = extract_page(
            html, requested_url="https://example.org/", final_url="https://example.org/",
            status_code=200, content_type="text/html",
        )
        self.assertIn("Python is powerful.", page.text)

    def test_full_report_includes_full_page_text_and_outline(self):
        page = self._loader().load(self.base_url)
        report = _page_report(page, include_full=True)
        self.assertIn("TABLE OF CONTENTS", report)
        self.assertIn("FULL EXTRACTED CONTENT", report)
        self.assertIn("Another paragraph expands the first chapter", report)
        self.assertIn("Second chapter content", report)

    def test_summary_only_omits_full_text_section(self):
        page = self._loader().load(self.base_url)
        report = _page_report(page, include_full=False, summary_only=True)
        self.assertIn("KEY CONTENT BY SECTION", report)
        self.assertNotIn("FULL EXTRACTED CONTENT", report)

    def test_crawler_reads_same_host_pages_and_skips_external_and_files(self):
        crawler = WebsiteCrawler(self._loader())
        result = crawler.crawl(self.base_url, max_pages=5, max_depth=1)
        self.assertEqual(len(result.pages), 2)
        self.assertEqual(result.pages[1].title, "Second Documentation Page")
        self.assertFalse(any("external.invalid" in url for url in result.visited_urls))
        self.assertFalse(any("download.pdf" in url for url in result.visited_urls))

    def test_crawler_respects_page_limit(self):
        crawler = WebsiteCrawler(self._loader())
        result = crawler.crawl(self.base_url, max_pages=1, max_depth=2)
        self.assertEqual(len(result.pages), 1)
        self.assertTrue(result.truncated)

    def test_browser_agent_exposes_site_reader(self):
        with tempfile.TemporaryDirectory() as temp:
            loader = self._loader()
            agent = BrowserAgent(
                page_loader=loader,
                session=BrowserSession(temp),
                crawler=WebsiteCrawler(loader),
            )
            result = agent.read_website(self.base_url, max_pages=2, max_depth=1)
            self.assertEqual(len(result.pages), 2)
            self.assertGreater(result.total_characters, 100)


if __name__ == "__main__":
    unittest.main(verbosity=2)
