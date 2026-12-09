"""Terminal interface for the v0.1.0 browser subsystem (no X11 window)."""
from __future__ import annotations

import argparse
import json
import sys

from dot_agent.browser.browser_agent import BrowserAgent
from dot_agent.security.url_validator import URLValidationError


def _print_page(result):
    page = result["page"]
    print("\n=== DOT AI AGENT — WEB READER ===")
    print(f"Title: {page.title or 'Untitled page'}")
    print(f"Status: HTTP {page.status_code}")
    print(f"Source: {page.final_url}")
    if page.published_at:
        print(f"Published: {page.published_at}")
    print("\nSUMMARY (extractive; not AI-generated)")
    print(result["summary"] or "No readable text was extracted.")
    print(f"\nExtracted text: {len(page.text)} characters | Links: {len(page.links)}")
    for warning in page.warnings:
        print(f"WARNING: {warning}")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m dot_agent.browser")
    sub = parser.add_subparsers(dest="command")
    open_parser = sub.add_parser("open", help="Open and read a public website")
    open_parser.add_argument("url")
    search_parser = sub.add_parser("search", help="Search the public web")
    search_parser.add_argument("query", nargs="+")
    tabs_parser = sub.add_parser("tabs", help="List open in-session tabs")
    history_parser = sub.add_parser("history", help="Show browsing history")
    history_parser.add_argument("--limit", type=int, default=20)
    close_parser = sub.add_parser("close", help="Close an in-session tab")
    close_parser.add_argument("tab_id", type=int)
    args = parser.parse_args(argv)

    agent = BrowserAgent()
    try:
        if args.command == "open":
            result = agent.open_page(args.url)
            _print_page(result)
        elif args.command == "search":
            results = agent.search(" ".join(args.query))
            for index, item in enumerate(results, 1):
                print(f"{index}. {item.title}\n   {item.url}")
                if item.snippet:
                    print(f"   {item.snippet}")
        elif args.command == "tabs":
            print(json.dumps(agent.list_tabs(), ensure_ascii=False, indent=2))
        elif args.command == "history":
            print(json.dumps(agent.history(args.limit), ensure_ascii=False, indent=2))
        elif args.command == "close":
            print("CLOSED" if agent.close_tab(args.tab_id) else "TAB_NOT_FOUND")
        else:
            parser.print_help()
    except (ValueError, URLValidationError, RuntimeError) as exc:
        print(f"Browser error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
