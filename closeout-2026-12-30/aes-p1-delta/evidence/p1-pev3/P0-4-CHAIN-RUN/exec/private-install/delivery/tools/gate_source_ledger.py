#!/usr/bin/env python3
"""SRC04:T01/T03 + SRC06:G-INTENT: source ledger vs intent ledger, both ways.

  * every source turn appears exactly once in discovery, with the same role
    and the same text (no silent rewrite, no dropped turn)
  * every discovery item traces back to a source turn (no invented item)
  * PACK01's ledger lists exactly those ids with the same roles
  * missing / conflict / rejected markers agree with the source and with the
    bundle's declared scope state

  python gate_source_ledger.py --sources sources.json --bundle <dir> --out EV.json
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

LEDGER_RX = re.compile(r"^- `([^`]+)` \[(\w+)\] (.*)$")


def read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def ledger_lines(pack01_text: str) -> dict:
    rows = {}
    for line in pack01_text.splitlines():
        m = LEDGER_RX.match(line.strip())
        if m:
            rows[m.group(1)] = {"role": m.group(2), "text": m.group(3)}
    return rows


def evaluate(sources_path: Path, bundle_dir: Path) -> dict:
    checks = []

    def add(name, ok, detail=None):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    sources = read_json(sources_path)
    turns = sources.get("turns") or []
    src = {t.get("id"): t for t in turns if t.get("id")}
    add("source_ids_unique", len(src) == len(turns),
        {"turns": len(turns), "unique": len(src)})

    bundle_dir = Path(bundle_dir)
    discovery_path = bundle_dir / "discovery.json"
    if not discovery_path.is_file():
        add("discovery_present", False, str(discovery_path))
        return {"schema_version": 1, "kind": "GATE_SOURCE_LEDGER",
                "verdict": "FAIL", "checks": checks}
    discovery = read_json(discovery_path)
    items = discovery.get("items") or []
    add("discovery_present", True, discovery_path.name)

    item_ids = [i.get("turn") for i in items]
    add("discovery_ids_unique", len(set(item_ids)) == len(item_ids),
        {"items": len(items), "unique": len(set(item_ids))})
    add("source_set_equals_discovery_set", set(src) == set(item_ids),
        {"missing_from_discovery": sorted(set(src) - set(item_ids))[:5],
         "invented_in_discovery": sorted(set(item_ids) - set(src))[:5]})

    rewritten = []
    role_mismatch = []
    for item in items:
        turn = src.get(item.get("turn"))
        if turn is None:
            continue
        if item.get("role") != turn.get("role", "explicit"):
            role_mismatch.append(item["turn"])
        if item.get("text") != turn.get("text", ""):
            rewritten.append(item["turn"])
    add("discovery_keeps_original_text", not rewritten, rewritten[:5])
    add("discovery_keeps_original_role", not role_mismatch, role_mismatch[:5])

    bundle = read_json(bundle_dir / "bundle.json")
    pack01 = bundle_dir / "packs" / "01-intent-outcomes.md"
    if not pack01.is_file():
        candidates = sorted(bundle_dir.glob("*intent*.md"))
        pack01 = candidates[0] if candidates else pack01
    if pack01.is_file():
        rows = ledger_lines(pack01.read_text(encoding="utf-8"))
        add("pack01_ledger_present", bool(rows), {"lines": len(rows),
                                                  "file": pack01.name})
        add("pack01_set_equals_source_set", set(rows) == set(src),
            {"missing_in_pack01": sorted(set(src) - set(rows))[:5],
             "extra_in_pack01": sorted(set(rows) - set(src))[:5]})
        bad_role = [cid for cid in rows if cid in src
                    and rows[cid]["role"] != src[cid].get("role", "explicit")]
        add("pack01_roles_match_source", not bad_role, bad_role[:5])
        bad_text = [cid for cid in rows if cid in src
                    and rows[cid]["text"] != src[cid].get("text", "")]
        add("pack01_text_matches_source", not bad_text, bad_text[:5])
    else:
        add("pack01_ledger_present", False, "PACK01 not found")

    missing_roles = {cid for cid, t in src.items() if t.get("role") == "missing"}
    reported_missing = {i.get("turn") for i in items if i.get("role") == "missing"}
    add("missing_markers_agree", missing_roles == reported_missing,
        {"source": sorted(missing_roles), "discovery": sorted(reported_missing)})

    conflicts = [i for i in items if i.get("role") == "conflict"]
    add("conflicts_carry_supersedes",
        all(isinstance(c.get("supersedes"), list) for c in conflicts),
        {"conflicts": len(conflicts)})

    blocked = bool(discovery.get("blocked"))
    expected_scope = "HOLD" if missing_roles else "OPEN"
    add("scope_state_matches_missing", bundle.get("scope_state") == expected_scope,
        {"bundle": bundle.get("scope_state"), "expected": expected_scope})
    # A missing turn only blocks when the source marks it as blocking; the
    # ledger must not upgrade an ordinary gap into a hard stop.
    blocking = any(bool(t.get("blocking")) for t in turns
                   if t.get("role") == "missing")
    add("blocked_flag_matches_blocking_marker", blocked == blocking,
        {"blocked": blocked, "blocking_marked": blocking,
         "missing_roles": sorted(missing_roles)})

    ok = all(c["ok"] for c in checks)
    return {
        "schema_version": 1,
        "kind": "GATE_SOURCE_LEDGER",
        "formal": False,
        "sources": str(sources_path),
        "bundle": str(bundle_dir),
        "bundle_digest": bundle.get("bundle_digest"),
        "turns": len(src),
        "checks": checks,
        "verdict": "PASS" if ok else "FAIL",
        "note": ("Raw evidence for SRC04:T01/T03 and SRC06:G-INTENT. A fresh reviewer "
                 "still has to judge whether the split into requirement atoms is right."),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", required=True)
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = evaluate(Path(a.sources), Path(a.bundle))
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8", newline="\n")
    failed = [c["check"] for c in out["checks"] if not c["ok"]]
    print(json.dumps({"verdict": out["verdict"], "failed": failed}, ensure_ascii=False))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
