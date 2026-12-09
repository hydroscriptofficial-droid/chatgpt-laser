"""Extract the most likely readable article content from an HTML document."""
from __future__ import annotations

import re
from urllib.parse import urljoin, urlsplit, urlunsplit

from dot_agent.browser.html_parser import BLOCK_TAGS, Node, parse_html, walk
from dot_agent.browser.models import Page
from dot_agent.browser.text_cleaner import clean_text


def _node_text(node: Node) -> str:
    return clean_text(node.text_content())


def _meta_value(meta_items, *keys) -> str:
    wanted = {key.lower() for key in keys}
    for attrs in meta_items:
        key = (attrs.get("name") or attrs.get("property") or attrs.get("itemprop") or "").lower()
        if key in wanted and attrs.get("content"):
            return clean_text(attrs["content"])
    return ""


def _candidate_score(node: Node) -> float:
    text = _node_text(node)
    if len(text) < 80:
        return -1
    nodes = list(walk(node))
    paragraph_count = sum(1 for item in nodes if item.tag in {"p", "blockquote", "li"})
    link_chars = sum(len(_node_text(item)) for item in nodes if item.tag == "a")
    semantic = 700 if node.tag == "article" else 550 if node.tag == "main" else 0
    marker = (node.attrs.get("id", "") + " " + node.attrs.get("class", "")).lower()
    if any(term in marker for term in ("article", "content", "post", "story", "entry")):
        semantic += 350
    if any(term in marker for term in ("nav", "menu", "sidebar", "footer", "header", "comment")):
        semantic -= 1000
    return len(text) + paragraph_count * 90 + semantic - link_chars * 0.65


def _blocks(node: Node) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for item in walk(node):
        if item.tag in BLOCK_TAGS:
            text = _node_text(item)
            if len(text) >= 25 and text not in seen:
                seen.add(text)
                result.append(text)
    if not result:
        text = _node_text(node)
        if text:
            result = [text]
    return result


def _normalize_link(base_url: str, href: str) -> str:
    absolute = urljoin(base_url, href.strip())
    parts = urlsplit(absolute)
    if parts.scheme.lower() not in {"http", "https"} or not parts.hostname:
        return ""
    # Drop fragments; preserve query parameters because they may be meaningful.
    return urlunsplit((parts.scheme, parts.netloc, parts.path or "/", parts.query, ""))


def extract_page(html: str, *, requested_url: str, final_url: str,
                 status_code: int, content_type: str = "",
                 truncated: bool = False) -> Page:
    parser = parse_html(html)
    nodes = list(walk(parser.root))

    title = ""
    for node in nodes:
        if node.tag == "title":
            title = _node_text(node)
            if title:
                break
    if not title:
        for node in nodes:
            if node.tag == "h1":
                title = _node_text(node)
                if title:
                    break

    description = _meta_value(parser.meta, "description", "og:description", "twitter:description")
    language = ""
    for node in nodes:
        if node.tag == "html":
            language = node.attrs.get("lang", "")
            break
    published_at = _meta_value(
        parser.meta, "article:published_time", "date", "datePublished", "pubdate"
    )

    candidates = [node for node in nodes if node.tag in {"article", "main", "section", "div", "body"}]
    selected = max(candidates, key=_candidate_score, default=parser.root)
    paragraphs = _blocks(selected)
    text = "\n\n".join(paragraphs)

    links: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    # Link text is captured from the parsed node tree instead of relying on
    # malformed-HTML-sensitive parser event ordering.
    for node in nodes:
        if node.tag != "a" or not node.attrs.get("href"):
            continue
        href = _normalize_link(final_url, node.attrs["href"])
        label = _node_text(node)
        if href and href not in seen_urls:
            seen_urls.add(href)
            links.append({"text": label[:300], "url": href})

    warnings = []
    if truncated:
        warnings.append("Page content was truncated at the configured download limit.")
    if not text:
        warnings.append("No readable article text was extracted; the page may require JavaScript.")

    return Page(
        requested_url=requested_url,
        final_url=final_url,
        status_code=status_code,
        title=title[:500],
        description=description[:1000],
        language=language[:40],
        content_type=content_type,
        text=text,
        paragraphs=paragraphs,
        links=links[:500],
        published_at=published_at[:100],
        warnings=warnings,
    )
