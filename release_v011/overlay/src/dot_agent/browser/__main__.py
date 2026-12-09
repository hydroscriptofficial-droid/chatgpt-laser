"""Terminal interface for DOT AI AGENT's browser/reader subsystem."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from dot_agent.browser.browser_agent import BrowserAgent
from dot_agent.browser.summarizer import summarize_sections
from dot_agent.security.url_validator import URLValidationError


def _page_report(page, *, include_full=True, summary_only=False):
    lines = [
        "=" * 76,
        "DOT AI AGENT — WEB READER",
        "=" * 76,
        f"Title: {page.title or 'Untitled page'}",
        f"Status: HTTP {page.status_code}",
        f"Source: {page.final_url}",
        f"Language: {page.language or 'not specified'}",
        f"Published: {page.published_at or 'not specified'}",
        f"Extracted: {len(page.text):,} characters | Blocks: {len(page.paragraphs):,} | "
        f"Headings: {len(page.headings):,} | Links: {len(page.links):,}",
    ]
    if page.description:
        lines.extend(["", "DESCRIPTION", page.description])

    if page.headings:
        lines.extend(["", f"TABLE OF CONTENTS ({len(page.headings)})"])
        for heading in page.headings[:250]:
            level = max(1, min(6, int(heading.get("level", 1))))
            lines.append(f"{'  ' * (level - 1)}- {heading.get('text', '')}")
        if len(page.headings) > 250:
            lines.append(f"... {len(page.headings) - 250} more headings omitted from outline")

    detailed = summarize_sections(page.sections, max_sections=30, max_chars=9000)
    if detailed:
        lines.extend([
            "", "KEY CONTENT BY SECTION",
            "(ข้อความด้านล่างคัดจากต้นฉบับ ไม่ใช่ข้อความที่ AI แต่งขึ้น)",
            detailed,
        ])

    if not summary_only and include_full:
        lines.extend(["", "FULL EXTRACTED CONTENT", "-" * 76, page.text or "No readable content."])

    if page.warnings:
        lines.extend(["", "WARNINGS"])
        lines.extend(f"- {warning}" for warning in page.warnings)
    return "\n".join(lines)


def _crawl_report(report, *, include_full=True, summary_only=False):
    lines = [
        "=" * 76,
        "DOT AI AGENT — WEBSITE READER",
        "=" * 76,
        f"Starting URL: {report.start_url}",
        f"Pages read: {len(report.pages)}",
        f"Total extracted text: {report.total_characters:,} characters",
        f"Links found across pages: {report.total_links:,}",
        f"Failed pages: {len(report.failures)}",
        f"Crawl limited: {'YES' if report.truncated else 'NO'}",
        "",
        "READ PAGES",
    ]
    for index, page in enumerate(report.pages, 1):
        lines.extend([
            f"{index}. {page.title or 'Untitled page'}",
            f"   HTTP {page.status_code} | {len(page.text):,} characters | "
            f"{len(page.headings)} headings | {len(page.links)} links",
            f"   {page.final_url}",
        ])
    for index, page in enumerate(report.pages, 1):
        lines.extend(["", "#" * 76, f"PAGE {index}: {page.title or page.final_url}", "#" * 76])
        detail = _page_report(page, include_full=include_full, summary_only=summary_only)
        # Avoid repeating each page's top-level banner inside the multi-page report.
        lines.append(detail.split("\n", 3)[-1])

    if report.failures:
        lines.extend(["", "FAILED LINKS"])
        for failure in report.failures:
            lines.append(f"- {failure.url}\n  {failure.error}")
    if report.truncated:
        lines.extend([
            "",
            "NOTE: The crawl stopped at a configured page/depth/text limit. "
            "This is not a claim that the entire website was read.",
        ])
    return "\n".join(lines)


def _emit_report(text, *, max_output_chars: int, save_path: str | None):
    full_text = text
    if save_path:
        target = Path(save_path).expanduser()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(full_text, encoding="utf-8")
        print(f"Full report saved: {target}")

    if len(full_text) > max_output_chars:
        if not save_path:
            reports = Path("data/web_reports")
            reports.mkdir(parents=True, exist_ok=True)
            target = reports / f"web-report-{datetime.now().strftime('%Y%m%d-%H%M%S')}.txt"
            target.write_text(full_text, encoding="utf-8")
            print(f"Full report saved: {target}")
        print(full_text[:max_output_chars])
        print("\n[DISPLAY LIMIT REACHED — full report saved to the path shown above]")
    else:
        print(full_text)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m dot_agent.browser")
    sub = parser.add_subparsers(dest="command")

    open_parser = sub.add_parser("open", help="Open and read a public website page")
    open_parser.add_argument("url")
    open_parser.add_argument("--summary-only", action="store_true",
                              help="Show outline and source excerpts without full page text")
    open_parser.add_argument("--max-output-chars", type=int, default=120000)
    open_parser.add_argument("--save-report", metavar="PATH")

    site_parser = sub.add_parser("site", help="Read multiple linked pages on the same host")
    site_parser.add_argument("url")
    site_parser.add_argument("--max-pages", type=int, default=8)
    site_parser.add_argument("--max-depth", type=int, default=1)
    site_parser.add_argument("--max-total-chars", type=int, default=180000)
    site_parser.add_argument("--summary-only", action="store_true")
    site_parser.add_argument("--max-output-chars", type=int, default=200000)
    site_parser.add_argument("--save-report", metavar="PATH")

    search_parser = sub.add_parser("search", help="Search the public web")
    search_parser.add_argument("query", nargs="+")
    search_parser.add_argument("--limit", type=int, default=10)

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
            text = _page_report(
                result["page"], include_full=not args.summary_only,
                summary_only=args.summary_only,
            )
            _emit_report(text, max_output_chars=max(1000, min(args.max_output_chars, 500000)),
                         save_path=args.save_report)
        elif args.command == "site":
            report = agent.read_website(
                args.url, max_pages=args.max_pages, max_depth=args.max_depth,
                max_total_chars=args.max_total_chars,
            )
            text = _crawl_report(
                report, include_full=not args.summary_only,
                summary_only=args.summary_only,
            )
            _emit_report(text, max_output_chars=max(1000, min(args.max_output_chars, 500000)),
                         save_path=args.save_report)
        elif args.command == "search":
            results = agent.search(" ".join(args.query), limit=args.limit)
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
