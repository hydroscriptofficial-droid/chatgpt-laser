DOT AI AGENT v0.1.1 — FULL CONTENT & MULTI-PAGE BROWSER READER

This is an update for an existing ~/DOT_AI_AGENT project. It does not modify
or import the separate ~/DOT AI project.

1. Extract the ZIP into the existing ~/DOT_AI_AGENT folder (merge folders).
2. In Termux run:

   clear
   cd ~/DOT_AI_AGENT
   bash release_v011/install.sh

The installer backs up every replaced file under backups/pre-v0.1.1-*/ before
installing. It compiles the Python modules and runs the v0.1.0 regression tests
plus v0.1.1 tests. On validation failure, it attempts to roll back modified files.

Commands:
  PYTHONPATH=src python -m dot_agent.browser --help
  PYTHONPATH=src python -m dot_agent.browser open https://docs.python.org/3/tutorial/index.html
  PYTHONPATH=src python -m dot_agent.browser site https://docs.python.org/3/tutorial/index.html --max-pages 8 --max-depth 1

`open` prints the heading outline, source excerpts grouped by section, and all
readable text extracted from that page. `site` reads a bounded set of same-host
HTML pages. Site reading is NOT a full mirror of the entire website.
