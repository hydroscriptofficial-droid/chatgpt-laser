"""Minimal tab and browsing-history manager with atomic JSON persistence."""
from __future__ import annotations

import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from dot_agent.browser.models import BrowserTab, utc_now


class BrowserSession:
    def __init__(self, data_dir="data/web_history", *, max_history: int = 500):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.history_file = self.data_dir / "history.json"
        self.tabs_file = self.data_dir / "tabs.json"
        self.max_history = max(1, max_history)
        self.tabs = self._load_tabs()
        self.next_tab_id = max(self.tabs, default=0) + 1
        self.history = self._load_history()

    def _load_history(self):
        try:
            data = json.loads(self.history_file.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (OSError, json.JSONDecodeError):
            return []

    def _atomic_json_write(self, destination: Path, payload):
        encoded = json.dumps(payload, ensure_ascii=False, indent=2)
        with NamedTemporaryFile("w", encoding="utf-8", dir=self.data_dir,
                               delete=False) as handle:
            handle.write(encoded)
            temp_name = handle.name
        Path(temp_name).replace(destination)

    def _save_history(self):
        self._atomic_json_write(self.history_file, self.history[-self.max_history:])

    def _load_tabs(self):
        try:
            records = json.loads(self.tabs_file.read_text(encoding="utf-8"))
            if not isinstance(records, list):
                return {}
            tabs = {}
            for record in records:
                if not isinstance(record, dict):
                    continue
                tab = BrowserTab(
                    tab_id=int(record["tab_id"]),
                    url=str(record["url"]),
                    title=str(record.get("title", "Untitled page")),
                    opened_at=str(record.get("opened_at", utc_now())),
                    status=str(record.get("status", "OPEN")),
                )
                tabs[tab.tab_id] = tab
            return tabs
        except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
            return {}

    def _save_tabs(self):
        self._atomic_json_write(
            self.tabs_file,
            [tab.__dict__ for tab in self.tabs.values()],
        )

    def open_tab(self, page):
        tab = BrowserTab(
            tab_id=self.next_tab_id,
            url=page.final_url,
            title=page.title or "Untitled page",
        )
        self.tabs[tab.tab_id] = tab
        self.next_tab_id += 1
        self._save_tabs()
        self.history.append({
            "url": page.final_url,
            "title": page.title,
            "status_code": page.status_code,
            "visited_at": utc_now(),
        })
        self.history = self.history[-self.max_history:]
        self._save_history()
        return tab

    def close_tab(self, tab_id: int) -> bool:
        removed = self.tabs.pop(int(tab_id), None) is not None
        if removed:
            self._save_tabs()
        return removed

    def list_tabs(self):
        return [tab.__dict__.copy() for tab in self.tabs.values()]

    def list_history(self, limit: int = 20):
        count = max(0, int(limit))
        if count == 0:
            return []
        return list(reversed(self.history[-count:]))
