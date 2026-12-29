#!/usr/bin/env python3
"""SRC06:T-SOURCE raw evidence: the source snapshot still exists as recorded.

  * every ``sources.json`` entry resolves under the root, with the recorded
    bytes and sha256 (the source was not edited after it was frozen)
  * turn, requirement, unit and decision ledgers only name declared source ids
  * unit rows point at a pack file that exists in the revision

  python gate_source_snapshot.py --root <R> --revision <rev dir> --out EV.json
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

ID_RX = re.compile(r"\b(?:SRC|CTRL)\d{2}\b")


def read_tsv(path: Path) -> list:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def evaluate(root: Path, revision: Path) -> dict:
    root, revision = Path(root), Path(revision)
    gov = revision / "governance"
    checks = []

    def add(name, ok, detail=None):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    sources_path = gov / "sources.json"
    if not sources_path.is_file():
        add("sources_json_present", False, str(sources_path))
        return {"schema_version": 1, "kind": "GATE_SOURCE_SNAPSHOT",
                "verdict": "FAIL", "checks": checks}
    sources = json.loads(sources_path.read_text(encoding="utf-8"))
    add("sources_json_present", True, len(sources))
    known = {s.get("id") for s in sources if isinstance(s, dict)}
    add("source_ids_unique", len(known) == len(sources),
        {"entries": len(sources), "unique": len(known)})

    missing, mismatch = [], []
    for item in sources:
        rel = item.get("path")
        target = root / rel if isinstance(rel, str) else None
        if target is None or not target.is_file():
            missing.append({"id": item.get("id"), "path": rel})
            continue
        data = target.read_bytes()
        if (item.get("bytes") is not None and len(data) != item["bytes"]) or \
                hashlib.sha256(data).hexdigest() != item.get("sha256"):
            mismatch.append({"id": item.get("id"), "path": rel})
    add("every_source_resolves_with_recorded_digest",
        bool(sources) and not missing and not mismatch,
        {"missing": missing[:5], "mismatch": mismatch[:5], "count": len(sources)})

    ledgers = ("turns.tsv", "requirements.tsv", "unit-sources.tsv",
               "decisions-and-registries.tsv")
    missing_ledgers = [name for name in ledgers if not (gov / name).is_file()]
    add("every_ledger_present", not missing_ledgers, missing_ledgers)
    unknowns = {}
    for name in ledgers:
        rows = read_tsv(gov / name)
        if not rows:
            continue
        unknown = set()
        for row in rows:
            for field in ("source", "source_designators"):
                value = row.get(field)
                if isinstance(value, str):
                    for token in ID_RX.findall(value):
                        if token not in known:
                            unknown.add(token)
        unknowns[name] = sorted(unknown)
    add("ledgers_only_name_declared_sources",
        all(not v for v in unknowns.values()), unknowns)

    packs_checked, packs_bad = 0, []
    for row in read_tsv(gov / "unit-sources.tsv"):
        pack = row.get("pack")
        if not isinstance(pack, str) or not pack:
            continue
        packs_checked += 1
        if not (revision / pack).is_file() and not (root / pack).is_file():
            packs_bad.append(pack)
    add("unit_rows_point_at_existing_packs",
        packs_checked > 0 and not packs_bad,
        {"checked": packs_checked, "missing": packs_bad[:5]})

    ok = all(c["ok"] for c in checks)
    return {
        "schema_version": 1,
        "kind": "GATE_SOURCE_SNAPSHOT",
        "formal": False,
        "root": str(root),
        "revision": revision.name,
        "sources_json_sha256": hashlib.sha256(sources_path.read_bytes()).hexdigest(),
        "checks": checks,
        "verdict": "PASS" if ok else "FAIL",
        "note": ("Raw evidence for SRC06:T-SOURCE. A source that cannot be resolved "
                 "keeps its claim UNVERIFIED/CR; this file does not decide that."),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--revision", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = evaluate(Path(a.root), Path(a.revision))
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8", newline="\n")
    failed = [c["check"] for c in out["checks"] if not c["ok"]]
    print(json.dumps({"verdict": out["verdict"], "failed": failed}, ensure_ascii=False))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
