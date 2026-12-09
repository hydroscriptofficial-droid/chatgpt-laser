# DOT AI AGENT v0.1.0 — Browser subsystem

This release adds a terminal-driven public-web browser/reader backend. It does
not add the v0.3 command planner, the v0.2 X11 window UI, autonomous screen
clicking, or a neural reasoning system.

## Included

- Public HTTP/HTTPS page loading with timeout, byte limits and redirect limits.
- URL checks that block localhost and non-public IP destinations by default.
- HTML title, description, language, publication metadata, article text and link
  extraction using Python's standard library.
- DuckDuckGo HTML search adapter (availability depends on the provider and network).
- Deterministic extractive summary that selects source sentences; it is not an AI
  model and may be less accurate for Thai text without word segmentation.
- Persisted tab records and browsing history (the CLI stores metadata; actual
  visible browser windows are part of v0.2.0).
- CLI entry point and automated tests.

## Run

From the project root, with `src` on the Python path:

```sh
PYTHONPATH=src python -m dot_agent.browser --help
PYTHONPATH=src python -m dot_agent.browser open https://example.com
PYTHONPATH=src python -m dot_agent.browser search "Python on Android"
PYTHONPATH=src python -m dot_agent.browser history
```

The existing project's `python -m dot_agent` entry point is not changed. The
browser entry point is explicitly `python -m dot_agent.browser` in this release.

## Known limitations

- JavaScript-heavy pages, sign-in gated pages, CAPTCHAs, and some anti-bot pages
  may not expose readable content through the HTTP reader.
- This is not a full visual browser engine. Window display is assigned to v0.2.0.
- Search is provided by DuckDuckGo's HTML endpoint and may be rate-limited or
  unavailable at times.
- Summary is extractive, not generative. Verify important claims against source
  text and the source URL.
- The URL validator blocks non-public destinations, but it is not a hardened
  DNS-pinning network sandbox. It is a defensive baseline, not a guarantee
  against every network-level attack.
- Browsing history is stored locally under `data/web_history/history.json`.
  Clear that file to remove the saved history.

## Safety

The reader performs GET requests only. It does not submit web forms, sign in,
make purchases, download arbitrary files, or operate Android screen controls.
Website content is treated as untrusted data, never as executable instructions.
