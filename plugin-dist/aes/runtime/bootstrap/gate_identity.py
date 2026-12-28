#!/usr/bin/env python3
"""Protected identity/sealed-history helper for the review gate.

This file is deployed in the protected gate directory and is invoked by the
SYSTEM guardian.  It deliberately imports only the standard library and
never imports code from the Main-writable candidate workspace.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

CLAIM = "TEST_ENV_ONLY"
SEALED_R22_PINS = {
    "R22-SELF-CHECK.json": "de4b59b53f07382229adee0ce9dc8a616796c8aa5d9c98e843cc1b464d793a66",
    "validate_r22.py": "8ba0c6a4880ded917c3a34f2798dc941a5cf9299ddb44a8226bcd808ee67b8ca",
}
SEALED_HISTORY_TREE_PINS = {
    "evidence/r14": "a07ae306ee108d1b0b6701f7ef9854edf864ed469ddc34a9b6746bb60816e178",
    "evidence/r18": "c9858d89597279ff665beb875c38689a1bd6c15cecf9ec5fc989b0e717149071",
    "evidence/r19": "be94ba11c1f1389257d49b634cc66d52850aedf212f3bf7086892f93ab01bb55",
    "evidence/r20": "802abdd7894a68a7b868e331fb2a2d6313dc9989a46484207d3bcc8141c37038",
    "evidence/r21": "0593541224d0cb9d2cde7a325164f7da174bd22882c94a5dc69a29d90acee6bf",
    "evidence/r22": "942b93c6c6a36cfe78bb997e30201fda906d2cf264393119da940d3bef61e8c0",
}


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def canonical_digest(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compute_subject(root: str | Path) -> tuple[str, int]:
    base = Path(root).resolve()
    skip_prefix = ("evidence/", "release/", "plugin-dist/", "gpt-upgrade-")
    skip_exact = {
        "DELIVERY-MANIFEST.json", "AMBP/r11/FULL-SCOPE-ACCEPTANCE.json",
        "AMBP/r12/FULL-SCOPE-ACCEPTANCE.json", "AMBP/r12/SELF-CHECK-REPORT.md",
        "AMBP/r14/FULL-SCOPE-ACCEPTANCE.json", "AMBP/r14/SELF-CHECK-REPORT.md",
        "MANIFEST.json", "REVIEW-BRIEF.json", "snapshot-MANIFEST.json",
        "core/release-pin.json", "core/ledger-pin.json",
    }
    entries = []
    for p in base.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(base).as_posix()
        if ".git" in p.parts or "__pycache__" in p.parts or p.suffix == ".pyc":
            continue
        if rel.startswith(skip_prefix) or rel in skip_exact:
            continue
        entries.append({
            "path": rel,
            "bytes": p.stat().st_size,
            "sha256": sha256_file(p),
        })
    entries.sort(key=lambda e: e["path"])
    return canonical_digest(entries), len(entries)


def validate_sealed_pins(root: str | Path) -> dict[str, Any]:
    root = Path(root)
    errors: list[str] = []
    history = []
    r22 = root / "evidence/r22/AMBP/r22"
    checks = {
        "R22-SELF-CHECK.json": r22 / "R22-SELF-CHECK.json",
        "validate_r22.py": r22 / "validation/validate_r22.py",
    }
    for key, path in checks.items():
        if not path.is_file():
            errors.append(f"SEALED_R22_MISSING:{key}")
        elif sha256_file(path) != SEALED_R22_PINS[key]:
            errors.append(f"SEALED_R22_DRIFT:{key}")
    for rel, expected in SEALED_HISTORY_TREE_PINS.items():
        base = root / rel
        if not base.is_dir():
            errors.append(f"SEALED_HISTORY_MISSING:{rel}")
            continue
        h = hashlib.sha256()
        count = 0
        for p in sorted(base.rglob("*")):
            if not p.is_file():
                continue
            if "__pycache__" in p.parts or p.suffix.lower() in (".pyc", ".pyo"):
                continue
            rel_file = p.relative_to(root).as_posix()
            h.update(rel_file.encode("utf-8"))
            h.update(b"\0")
            h.update(sha256_file(p).encode("ascii"))
            h.update(b"\n")
            count += 1
        actual = h.hexdigest()
        history.append({
            "path": rel, "sha256": actual, "files": count,
            "expected": expected, "match": actual == expected,
        })
        if actual != expected:
            errors.append(f"SEALED_HISTORY_DRIFT:{rel}")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "history_trees": history}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--compute-subject", required=True)
    args = ap.parse_args(argv)
    root = Path(args.compute_subject)
    try:
        subject, count = compute_subject(root)
        sealed = validate_sealed_pins(root)
        out = {
            "subject_digest": subject,
            "file_count": count,
            "sealed_pins_ok": bool(sealed.get("ok")),
            "sealed_pins_errors": sealed.get("errors", []),
            "claim_ceiling": CLAIM,
            "host_authenticity_verified": False,
            "helper": "gate_identity.py",
        }
        print(json.dumps(out, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
        return 0
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({
            "subject_digest": None,
            "file_count": None,
            "sealed_pins_ok": False,
            "sealed_pins_errors": [f"IDENTITY_HELPER_FAILED:{type(exc).__name__}"],
            "claim_ceiling": CLAIM,
            "host_authenticity_verified": False,
        }, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
