#!/usr/bin/env python3
"""SRC06:T-WRITER / CTRL01:PB-G07 raw evidence: one writable spec, one change.

Checks the *shape* of a single-writer workspace by reading the tree:

  * exactly one active OpenSpec change (archived ones live under changes/archive)
  * exactly one spec.md under that change
  * exactly one tasks.md, and the frozen slice count is still 12
  * .openspec.yaml is present once at the change root
  * the working spec is byte-identical to the AMBP revision's frozen copy

  python gate_writer.py --repo <checkout> --revision <AMBP revision> --out EV.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

CHANGE = "openspec/changes/build-private-ase-stack"
SPEC_REL = f"{CHANGE}/specs/private-engineering/spec.md"
SLICE_RX = re.compile(r"^- \[[ x]\] \d+\.\d+ slice:S\d\d")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def lf(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def evaluate(repo: Path, revision: Path) -> dict:
    repo, revision = Path(repo), Path(revision)
    checks = []

    def add(name, ok, detail=None):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    changes = repo / Path(CHANGE).parent
    active = sorted(p for p in changes.iterdir()
                    if p.is_dir() and p.name != "archive") if changes.is_dir() else []
    add("exactly_one_active_change", len(active) == 1, [p.name for p in active])

    spec_root = repo / CHANGE / "specs"
    specs = sorted(spec_root.rglob("spec.md")) if spec_root.is_dir() else []
    add("exactly_one_spec_file", len(specs) == 1,
        {"count": len(specs), "files": [p.relative_to(repo).as_posix() for p in specs[:5]]})

    tasks = sorted((repo / CHANGE).glob("tasks.md"))
    add("exactly_one_tasks_file", len(tasks) == 1,
        [p.name for p in tasks])
    slices = 0
    unchecked = 0
    if tasks:
        text = tasks[0].read_text(encoding="utf-8")
        rows = [l for l in text.splitlines() if SLICE_RX.match(l.strip())]
        slices = len(rows)
        unchecked = sum(1 for l in rows if l.strip().startswith("- [ ]"))
    add("slice_count_is_12", slices == 12, {"slices": slices, "unchecked": unchecked})

    configs = sorted((repo / CHANGE).glob(".openspec.yaml"))
    add("openspec_config_present_once", len(configs) == 1, [p.name for p in configs])

    frozen = revision / SPEC_REL
    working = repo / SPEC_REL
    if frozen.is_file() and working.is_file():
        same = lf(frozen.read_bytes()) == lf(working.read_bytes())
        add("working_spec_matches_frozen_copy", same,
            {"working": sha(working), "frozen": sha(frozen)})
    else:
        add("working_spec_matches_frozen_copy", False,
            {"frozen": frozen.is_file(), "working": working.is_file()})

    ok = all(c["ok"] for c in checks)
    return {
        "schema_version": 1,
        "kind": "GATE_WRITER_RAW",
        "formal": False,
        "repo": str(repo),
        "revision": revision.name,
        "checks": checks,
        "verdict": "PASS" if ok else "FAIL",
        "note": ("Raw evidence for SRC06:T-WRITER / CTRL01:PB-G07. It shows the "
                 "single-writer shape and the frozen-copy equality; it does not "
                 "perform a real external write attempt."),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--revision", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = evaluate(Path(a.repo), Path(a.revision))
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8", newline="\n")
    failed = [c["check"] for c in out["checks"] if not c["ok"]]
    print(json.dumps({"verdict": out["verdict"], "failed": failed}, ensure_ascii=False))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
