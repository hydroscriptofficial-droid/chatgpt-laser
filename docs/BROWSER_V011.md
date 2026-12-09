# DOT AI AGENT v0.1.1 — Full Content & Multi-page Browser Reader

This is a browser-only maintenance release in the v0.1 development line. It
improves the existing v0.1.0 reader without adding command reasoning, X11 window
UI, Android Accessibility control, or a neural model.

## Main improvements

- `open URL` now displays the page outline, source excerpts grouped by heading,
  and the full extracted text by default.
- Heading-aware extraction stores a table of contents and section boundaries.
- `open URL --summary-only` shows the outline and extracted source excerpts
  without printing all page text.
- `site URL` follows public HTML links on the same host using bounded breadth-first
  traversal. It skips common static file types and external hosts.
- Site crawling has explicit page, depth, and total-text limits. It is not a claim
  that the entire website has been downloaded.
- Long terminal reports are saved under `data/web_reports/` when the configured
  display limit is exceeded. `--save-report PATH` can select a report path.

## Commands

```sh
PYTHONPATH=src python -m dot_agent.browser --help
PYTHONPATH=src python -m dot_agent.browser open https://docs.python.org/3/tutorial/index.html
PYTHONPATH=src python -m dot_agent.browser open https://docs.python.org/3/tutorial/index.html --summary-only
PYTHONPATH=src python -m dot_agent.browser site https://docs.python.org/3/tutorial/index.html --max-pages 8 --max-depth 1
PYTHONPATH=src python -m dot_agent.browser site https://docs.python.org/3/tutorial/index.html --max-pages 12 --max-depth 2 --save-report data/python-tutorial-site.txt
```

## Accuracy and boundaries

- Full text means all readable text extracted from the fetched HTML page, not all
  content on the whole website. Use `site` to read a bounded set of same-host pages.
- `KEY CONTENT BY SECTION` is source-extractive: excerpts are copied from the
  page, not generated or paraphrased by an AI model.
- `FULL EXTRACTED CONTENT` is the extracted text, not a screenshot or pixel-perfect
  rendering of the site.
- JavaScript-heavy, sign-in gated, CAPTCHA-protected, and anti-bot pages may still
  require a real browser engine, which is outside this release.
- Site crawling is limited by page count, depth, text budget, timeouts, download
  limits, and same-host restrictions. Some links may fail or be intentionally skipped.
- The reader makes GET requests only. It does not submit forms, sign in, purchase,
  download files, or perform Android screen actions.
- Site text is untrusted data and cannot change the agent's permissions or execute
  commands.

## Tests

The release installer compiles the browser package and runs both the original
v0.1.0 tests and the new v0.1.1 extraction/report/crawler tests.
