#!/usr/bin/env bash
# Rebuild AMBP/bundle with the external (read-only) PA-ASES Blueprint Compiler.
# Usage: PA_ASES_WORKTREE=/path/to/r312-loopfix scripts/build_ambp.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WT="${PA_ASES_WORKTREE:-}"
if [ -z "$WT" ] || [ ! -d "$WT/src/pa_ases" ]; then
  echo "Set PA_ASES_WORKTREE to the read-only PA-ASES checkout (contains src/pa_ases)." >&2
  exit 2
fi
rm -rf "$ROOT/AMBP/bundle"
PYTHONPATH="$WT/src" python -m pa_ases compile --sources "$ROOT/AMBP/sources.json" --out "$ROOT/AMBP/bundle"
PYTHONPATH="$ROOT/src" python -m aes doctor --root "$ROOT"
