"""Extract structured, readable content from an HTML document."""
from __future__ import annotations

from urllib.parse import urljoin, urlsplit, urlunsplit

from dot_agent.browser.html_parser import Node, parse_html, walk
from dot_agent.browser.models import Page
from dot_agent.browser.text_cleaner import clean_text

CONTENT_TAGS = {"p", "li", "pre", "blockquote", "dt", "dd", "td", "th", "address"}
HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}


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
    paragraph_count = sum(1 for item in nodes if item.tag in CONTENT_TAGS)
    link_chars = sum(len(_node_text(item)) for item in nodes if item.tag == "a")
    semantic = 900 if node.tag == "article" else 700 if node.tag == "main" else 0
    marker = (node.attrs.get("id", "") + " " + node.attrs.get("class", "") + " " + node.attrs.get("role", "")).lower()
    if any(term in marker for term in ("article", "content", "post", "story", "entry", "document", "main-content")):
        semantic += 450
    if any(term in marker for term in ("nav", "menu", "sidebar", "footer", "header", "comment", "breadcrumb")):
        semantic -= 1200
    return len(text) + paragraph_count * 110 + semantic - link_chars * 0.75


def _normalize_link(base_url: str, href: str) -> str:
    absolute = urljoin(base_url, href.strip())
    parts = urlsplit(absolute)
    if parts.scheme.lower() not in {"http", "https"} or not parts.hostname:
        return ""
    # Drop fragments; query parameters may identify different content.
    return urlunsplit((parts.scheme, parts.netloc, parts.path or "/", parts.query, ""))


def _has_content_descendant(node: Node) -> bool:
    return any(item is not node and item.tag in CONTENT_TAGS for item in walk(node))


def _extract_blocks(selected: Node) -> tuple[list[str], list[dict[str, object]], list[dict[str, object]], str]:
    """Return de-duplicated block text, outline and heading-based sections."""
    blocks: list[str] = []
    headings: list[dict[str, object]] = []
    sections: list[dict[str, object]] = []
    seen_blocks: set[str] = set()
    current_title = "Introduction"
    current_level = 0
    current_blocks: list[str] = []

    def flush_section() -> None:
        nonlocal current_blocks
        if current_blocks:
            sections.append({
                "title": current_title,
                "level": current_level,
                "blocks": current_blocks,
                "text": "\n\n".join(current_blocks),
            })
        current_blocks = []

    for node in walk(selected):
        if node.tag in HEADING_TAGS:
            heading_text = _node_text(node)
            if not heading_text:
                continue
            flush_section()
            current_title = heading_text
            current_level = int(node.tag[1])
            headings.append({"level": current_level, "text": heading_text})
            continue

        if node.tag not in CONTENT_TAGS:
            continue
        # Avoid taking an outer list item/table container and then its children twice.
        if node.tag in {"li", "td", "th", "dd"} and _has_content_descendant(node):
            continue
        block = _node_text(node)
        if len(block) < 2 or block in seen_blocks:
            continue
        seen_blocks.add(block)
        blocks.append(block)
        current_blocks.append(block)

    flush_section()

    # Some sites render their article copy directly in generic containers.
    # Only use this fallback when structured paragraph tags yielded nothing.
    if not blocks:
        fallback = _node_text(selected)
        if fallback:
            blocks = [fallback]
            sections = [{"title": "Main content", "level": 1, "blocks": [fallback], "text": fallback}]

    if not headings:
        first_heading = _node_text(next((n for n in walk(selected) if n.tag == "h1"), selected))
        if first_heading:
            headings.append({"level": 1, "text": first_heading})

    text_parts: list[str] = []
    for section in sections:
        title = str(section["title"])
        if title != "Introduction":
            text_parts.append(title)
        section_text = str(section["text"])
        if section_text:
            text_parts.append(section_text)
    full_text = "\n\n".join(text_parts).strip() or "\n\n".join(blocks)
    return blocks, headings, sections, full_text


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
    paragraphs, headings, sections, text = _extract_blocks(selected)

    links: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    for node in walk(selected):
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
        links=links[:1000],
        headings=headings[:500],
        sections=sections[:500],
        published_at=published_at[:100],
        warnings=warnings,
    )
