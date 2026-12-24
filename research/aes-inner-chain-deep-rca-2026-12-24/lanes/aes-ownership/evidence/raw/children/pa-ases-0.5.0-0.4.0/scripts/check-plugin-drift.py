#!/usr/bin/env python3
"""Detect drift between an installed plugin cache and its source plugin-dist.

The desktop plugin cache can lag the repository's ``plugin-dist`` tree.  This
module compares both trees by relative path and SHA-256 of file bytes and
reports every difference as machine-readable JSON.  It never mutates either
tree; the only optional write target is the caller-supplied ``--out`` file.

Exit codes:
    0  trees are identical after ignored paths are excluded
    1  a path is missing/unreadable, or the command line is invalid
    2  drift was detected
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Dict, Sequence

SCHEMA_VERSION = 1
KIND = "PLUGIN_DRIFT"

# Installed-side receipts and cache metadata are not product content.
IGNORED_FILENAMES = frozenset(
    {"install-receipt.json", ".codex-remote-plugin-install.json"}
)
# Whole directories that never participate in the comparison.
IGNORED_DIRNAMES = frozenset({".codex-plugin", "__pycache__"})
IGNORED_SUFFIXES = frozenset({".pyc"})

_CHUNK_SIZE = 1024 * 1024


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(_CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _is_ignored(relative: Path) -> bool:
    if relative.name in IGNORED_FILENAMES:
        return True
    return relative.suffix in IGNORED_SUFFIXES


def snapshot(root: Path) -> Dict[str, str]:
    """Return ``{relative_posix_path: sha256}`` for all counted files."""

    root = Path(root)
    files: Dict[str, str] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            name for name in dirnames if name not in IGNORED_DIRNAMES
        )
        for name in sorted(filenames):
            full = Path(dirpath) / name
            relative = full.relative_to(root)
            if _is_ignored(relative):
                continue
            files[relative.as_posix()] = _sha256(full)
    return files


def compare(installed: Path, source: Path) -> dict:
    """Compare two directory trees and return the drift report."""

    installed = Path(installed)
    source = Path(source)
    for label, path in (("installed", installed), ("source", source)):
        if not path.is_dir():
            raise ValueError(f"{label} path is missing or not a directory: {path}")
    installed_files = snapshot(installed)
    source_files = snapshot(source)

    missing = sorted(set(source_files) - set(installed_files))
    extra = sorted(set(installed_files) - set(source_files))
    changed = sorted(
        path
        for path in set(source_files) & set(installed_files)
        if source_files[path] != installed_files[path]
    )

    return {
        "schema_version": SCHEMA_VERSION,
        "kind": KIND,
        "ok": not (missing or extra or changed),
        "installed": str(installed),
        "source": str(source),
        "missing": missing,
        "extra": extra,
        "changed": changed,
        "counts": {
            "installed_files": len(installed_files),
            "source_files": len(source_files),
            "missing": len(missing),
            "extra": len(extra),
            "changed": len(changed),
        },
    }


def _error_document(message: str, installed: Path, source: Path) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": KIND,
        "ok": False,
        "installed": str(installed),
        "source": str(source),
        "error": message,
    }


def _render(document: dict) -> str:
    return json.dumps(document, indent=2, ensure_ascii=False) + "\n"


class _Parser(argparse.ArgumentParser):
    """Treat usage errors as exit code 1 instead of argparse's default 2."""

    def error(self, message: str) -> None:  # type: ignore[override]
        self.print_usage(sys.stderr)
        self.exit(1, f"{self.prog}: error: {message}\n")


def main(argv: Sequence[str] | None = None) -> int:
    parser = _Parser(
        prog="check-plugin-drift",
        description="Compare an installed plugin cache against plugin-dist.",
    )
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)

    for label, path in (("installed", args.installed), ("source", args.source)):
        if not path.is_dir():
            message = f"{label} path is missing or not a directory: {path}"
            sys.stdout.write(
                _render(_error_document(message, args.installed, args.source))
            )
            return 1

    try:
        document = compare(args.installed, args.source)
    except OSError as exc:
        sys.stdout.write(
            _render(_error_document(str(exc), args.installed, args.source))
        )
        return 1

    text = _render(document)
    if args.out is not None:
        try:
            args.out.write_text(text, encoding="utf-8")
        except OSError as exc:
            sys.stdout.write(
                _render(_error_document(str(exc), args.installed, args.source))
            )
            return 1
    sys.stdout.write(text)

    return 0 if document["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
