"""Small dependency-free HTML tree parser used by the browser reader."""
from __future__ import annotations

from dataclasses import dataclass, field
from html.parser import HTMLParser


VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}
IGNORED_TAGS = {"script", "style", "noscript", "svg", "canvas", "iframe", "template"}
BLOCK_TAGS = {
    "address", "blockquote", "dd", "div", "dt", "h1", "h2", "h3", "h4",
    "h5", "h6", "li", "main", "article", "p", "pre", "section", "td", "th",
    "ul", "ol", "table", "tr", "figure", "figcaption",
}


@dataclass
class Node:
    tag: str
    attrs: dict[str, str] = field(default_factory=dict)
    children: list["Node | str"] = field(default_factory=list)

    def text_content(self) -> str:
        # Preserve inline text adjacency (important for Thai, which commonly has
        # no spaces between words) while separating block-level elements.
        parts: list[str] = []
        for child in self.children:
            if isinstance(child, Node):
                text = child.text_content()
                if text and child.tag in BLOCK_TAGS:
                    parts.extend(("\n", text, "\n"))
                elif text:
                    parts.append(text)
            elif child:
                parts.append(child)
        return "".join(parts)


class DocumentParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("document")
        self.stack = [self.root]
        self.ignored_depth = 0
        self.meta: list[dict[str, str]] = []
        self.links: list[dict[str, str]] = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        attributes = {str(k).lower(): (v or "") for k, v in attrs}
        if tag in IGNORED_TAGS:
            self.ignored_depth += 1
            return
        if self.ignored_depth:
            return
        if tag == "meta":
            self.meta.append(attributes)
        if tag == "a" and attributes.get("href"):
            self.links.append({"href": attributes["href"], "text": ""})
        node = Node(tag, attributes)
        self.stack[-1].children.append(node)
        if tag not in VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag.lower() not in VOID_TAGS and not self.ignored_depth:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in IGNORED_TAGS:
            if self.ignored_depth:
                self.ignored_depth -= 1
            return
        if self.ignored_depth or len(self.stack) <= 1:
            return
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                return

    def handle_data(self, data):
        # Preserve whitespace around inline elements (for example, "Python <em>is</em>")
        # and inside preformatted code. clean_text() normalizes layout whitespace later.
        if self.ignored_depth or not data:
            return
        self.stack[-1].children.append(data)


def parse_html(html: str) -> DocumentParser:
    parser = DocumentParser()
    parser.feed(html)
    parser.close()
    return parser


def walk(node: Node):
    yield node
    for child in node.children:
        if isinstance(child, Node):
            yield from walk(child)
