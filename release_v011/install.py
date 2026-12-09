#!/usr/bin/env python3
"""Safely overlay DOT AI AGENT v0.1.1 onto an existing project."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

RELEASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = RELEASE_DIR.parent
OVERLAY = RELEASE_DIR / "overlay"


def main() -> int:
    if not OVERLAY.is_dir():
        print(f"ERROR: release overlay not found: {OVERLAY}", file=sys.stderr)
        return 2

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_root = PROJECT_ROOT / "backups" / f"pre-v0.1.1-{stamp}"
    manifest: list[tuple[Path, Path | None]] = []
    overlay_files = sorted(path for path in OVERLAY.rglob("*") if path.is_file())

    try:
        print(f"Project root: {PROJECT_ROOT}")
        print(f"Release files: {len(overlay_files)}")
        for source in overlay_files:
            relative = source.relative_to(OVERLAY)
            destination = PROJECT_ROOT / relative
            previous = None
            if destination.exists():
                previous = backup_root / relative
                previous.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(destination, previous)
            manifest.append((destination, previous))
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

        pyproject = PROJECT_ROOT / "pyproject.toml"
        if pyproject.exists():
            original = pyproject.read_text(encoding="utf-8")
            updated, count = re.subn(
                r'(?m)^(version\s*=\s*)["\'][^"\']+["\']',
                r'\g<1>"0.1.1"', original, count=1,
            )
            if count:
                previous = backup_root / "pyproject.toml"
                previous.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(pyproject, previous)
                manifest.append((pyproject, previous))
                pyproject.write_text(updated, encoding="utf-8")

        env = os.environ.copy()
        env["PYTHONPATH"] = str(PROJECT_ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")

        print("[1/3] Compiling Python modules...")
        subprocess.run(
            [sys.executable, "-m", "compileall", "-q", "src", "tests"],
            cwd=PROJECT_ROOT, env=env, check=True,
        )
        print("[2/3] Running browser regression and v0.1.1 tests...")
        subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests",
             "-p", "test_browser_v01*.py", "-v"],
            cwd=PROJECT_ROOT, env=env, check=True,
        )
        print("[3/3] Installation and validation completed successfully.")
        if backup_root.exists():
            print(f"Backup of replaced files: {backup_root}")
        else:
            print("No existing files needed backup.")
        print("Open one page: PYTHONPATH=src python -m dot_agent.browser open https://example.com")
        print("Read a site:   PYTHONPATH=src python -m dot_agent.browser site https://example.com --max-pages 8")
        return 0
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: installation/validation failed: {exc}", file=sys.stderr)
        print("Restoring files touched by this installer...", file=sys.stderr)
        for destination, previous in reversed(manifest):
            try:
                if previous is not None and previous.exists():
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(previous, destination)
                else:
                    destination.unlink(missing_ok=True)
            except OSError as restore_error:
                print(f"ROLLBACK WARNING: {destination}: {restore_error}", file=sys.stderr)
        print("Rollback attempt finished. Check the error above.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
