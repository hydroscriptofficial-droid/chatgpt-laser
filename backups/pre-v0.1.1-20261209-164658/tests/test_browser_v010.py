from __future__ import annotations

import http.server
import tempfile
import threading
import unittest
from pathlib import Path

from dot_agent.browser.content_extractor import extract_page
from dot_agent.browser.page_loader import PageLoader
from dot_agent.browser.session import BrowserSession
from dot_agent.browser.summarizer import summarize
from dot_agent.browser.search_engine import _SearchParser, _unwrap_ddg_url
from dot_agent.browser.web_client import WebClient
from dot_agent.security.url_validator import URLValidationError, URLValidator


HTML = """<!doctype html>
<html lang="th"><head><title>ตัวอย่างบทความ</title>
<meta name="description" content="คำอธิบายตัวอย่าง"></head>
<body><nav>เมนูเว็บไซต์</nav><main><article>
<h1>ตัวอย่างบทความ</h1>
<p>พลังงานแสงอาทิตย์สามารถนำมาใช้ผลิตกระแสไฟฟ้าได้จากแสงของดวงอาทิตย์</p>
<p>แผงเซลล์แสงอาทิตย์เปลี่ยนพลังงานแสงให้เป็นพลังงานไฟฟ้ากระแสตรง</p>
<p>ระบบอินเวอร์เตอร์ช่วยแปลงไฟฟ้ากระแสตรงให้เหมาะกับการใช้งานในบ้าน</p>
<a href="/more">อ่านเพิ่มเติม</a>
</article></main><script>ignore this secret text</script></body></html>"""


class _Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/article")
            self.end_headers()
            return
        if self.path == "/missing":
            self.send_response(404)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"not found")
            return
        body = HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class BrowserV010Tests(unittest.TestCase):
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

    def setUp(self):
        self.validator = URLValidator(allow_private_hosts=True)
        self.client = WebClient(validator=self.validator, timeout=3)

    def test_html_extraction_and_links(self):
        page = extract_page(
            HTML, requested_url="https://example.org/", final_url="https://example.org/",
            status_code=200, content_type="text/html",
        )
        self.assertEqual(page.title, "ตัวอย่างบทความ")
        self.assertIn("พลังงานแสงอาทิตย์", page.text)
        self.assertNotIn("ignore this secret text", page.text)
        self.assertEqual(page.links[0]["url"], "https://example.org/more")
        self.assertEqual(page.description, "คำอธิบายตัวอย่าง")

    def test_local_page_load_and_redirect(self):
        loader = PageLoader(self.client)
        page = loader.load(self.base_url + "/article")
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.title, "ตัวอย่างบทความ")
        redirected = self.client.fetch(self.base_url + "/redirect")
        self.assertEqual(redirected.status_code, 200)
        self.assertTrue(redirected.final_url.endswith("/article"))

    def test_http_error_is_returned_for_reader_to_report(self):
        response = self.client.fetch(self.base_url + "/missing")
        self.assertEqual(response.status_code, 404)

    def test_search_result_parser(self):
        parser = _SearchParser()
        parser.feed('''<div class="result">
        <a class="result__a" href="https://example.org/page">Example Page</a>
        <div class="result__snippet">A useful page snippet.</div></div>''')
        parser.close()
        self.assertEqual(len(parser.results), 1)
        self.assertEqual(parser.results[0]["title"], "Example Page")
        self.assertEqual(parser.results[0]["snippet"], "A useful page snippet.")
        self.assertEqual(
            _unwrap_ddg_url("https://duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.org%2F"),
            "https://example.org/",
        )

    def test_summary_uses_source_sentences(self):
        text = "\n".join([
            "พลังงานแสงอาทิตย์ใช้แสงจากดวงอาทิตย์เพื่อผลิตกระแสไฟฟ้าได้",
            "แผงเซลล์แสงอาทิตย์เปลี่ยนพลังงานแสงเป็นพลังงานไฟฟ้า",
            "อินเวอร์เตอร์ช่วยแปลงไฟฟ้าให้เหมาะกับระบบไฟฟ้าภายในบ้าน",
            "ระบบดังกล่าวอาจช่วยลดการพึ่งพาแหล่งพลังงานรูปแบบอื่นได้",
            "การติดตั้งต้องพิจารณาพื้นที่และความเหมาะสมของสถานที่",
        ])
        result = summarize(text, max_sentences=3)
        self.assertTrue(result)
        self.assertLessEqual(len(result.splitlines()), 3)
        for sentence in result.splitlines():
            self.assertIn(sentence, text)

    def test_tabs_and_history_persist(self):
        with tempfile.TemporaryDirectory() as temp:
            session = BrowserSession(temp)
            page = extract_page(
                HTML, requested_url="https://example.org/", final_url="https://example.org/",
                status_code=200,
            )
            tab = session.open_tab(page)
            self.assertEqual(len(session.list_tabs()), 1)
            reloaded_open = BrowserSession(temp)
            self.assertEqual(len(reloaded_open.list_tabs()), 1)
            self.assertTrue(session.close_tab(tab.tab_id))
            reloaded = BrowserSession(temp)
            self.assertEqual(reloaded.list_history(1)[0]["url"], "https://example.org/")
            self.assertEqual(reloaded.list_history(0), [])
            self.assertEqual(len(reloaded.list_tabs()), 0)
            # A separate process/session sees the persisted tab before it closes.
            second_session = BrowserSession(temp)
            self.assertEqual(second_session.list_tabs(), [])

    def test_private_hosts_blocked_by_default(self):
        validator = URLValidator()
        with self.assertRaises(URLValidationError):
            validator.validate("http://127.0.0.1/")
        with self.assertRaises(URLValidationError):
            validator.validate("file:///etc/passwd")
        with self.assertRaises(URLValidationError):
            validator.validate("http://user:pass@example.com/")


if __name__ == "__main__":
    unittest.main(verbosity=2)
