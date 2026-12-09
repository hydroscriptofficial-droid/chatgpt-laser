#!/data/data/com.termux/files/usr/bin/bash
set -eu
clear
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
python "$ROOT/release_v010/install.py"
