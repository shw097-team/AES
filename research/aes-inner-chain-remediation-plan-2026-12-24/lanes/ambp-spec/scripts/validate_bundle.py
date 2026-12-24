#!/usr/bin/env python3
"""Validate the candidate bundle with the committed PA-ASES validators."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from pa_ases.bundle import validate_bundle
from pa_ases.compiler_v1 import validate_bundle_v1


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: validate_bundle.py <bundle_dir>", file=sys.stderr)
        return 2
    bundle_dir = Path(sys.argv[1]).resolve()
    legacy = validate_bundle(bundle_dir)
    v1 = validate_bundle_v1(bundle_dir, require_exact_six=True, require_open=True)
    print(json.dumps({
        "legacy_validator": {
            "ok": True,
            "revision": legacy["revision"],
            "bundle_digest": legacy["bundle_digest"],
            "content_digest": legacy["content_digest"],
            "scope_state": legacy["scope_state"],
            "file_count": len(legacy["files"]),
        },
        "compiler_v1_validator": v1,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
