#!/data/data/com.termux/files/usr/bin/bash
set -eu
clear 2>/dev/null || true
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
python "$ROOT/release_v011/install.py"
