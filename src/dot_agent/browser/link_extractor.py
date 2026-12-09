"""Convenience API for extracting links from a Page."""


def extract_links(page, *, limit: int = 100):
    return list(page.links[:max(0, limit)])
