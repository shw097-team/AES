"""Parse all JSON/JSONL artifacts emitted by the research lanes."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    ns = ap.parse_args()
    root = Path(ns.root).resolve()
    json_files = []
    jsonl_files = []
    errors = []
    for p in sorted(root.rglob("*.json")):
        try:
            json.loads(p.read_text(encoding="utf-8"))
            json_files.append(str(p.relative_to(root)))
        except Exception as exc:  # noqa: BLE001
            errors.append({"file": str(p.relative_to(root)), "error": str(exc)})
    for p in sorted(root.rglob("*.jsonl")):
        rows = 0
        try:
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    json.loads(line)
                    rows += 1
            jsonl_files.append({"file": str(p.relative_to(root)), "rows": rows})
        except Exception as exc:  # noqa: BLE001
            errors.append({"file": str(p.relative_to(root)), "error": str(exc)})
    payload = {
        "schema_version": 1,
        "root": str(root),
        "json_files": json_files,
        "jsonl_files": jsonl_files,
        "errors": errors,
        "status": "PASS" if not errors else "FAIL",
    }
    Path(ns.out).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": payload["status"], "json_count": len(json_files), "jsonl_count": len(jsonl_files), "errors": len(errors)}))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
