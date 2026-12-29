#!/usr/bin/env python3
"""Restore the complete pre-write state from ROLLBACK-MANIFEST-FULL.json.

Default = dry-run verification only. --simulate copies the current AES tree to
a temp directory, applies the rollback actions there and recomputes the subject
to prove the pre-write subject 34feeb09... (1118 subject files) is reachable.
--confirm applies the same actions to the real workspace (explicit destructive
operation; not used during ticket closure).
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "AES/src"))
from ledger_lib import canonical_digest, sha256_file, utcnow, write_json  # noqa: E402
from aes import full_scope  # noqa: E402

WS = Path(__file__).resolve().parents[2]
AES = WS / "AES"
CARD = WS / "CARD21-B-LEDGER-2026-12-29"
MANIFEST = CARD / "ROLLBACK-MANIFEST-FULL.json"


def _apply_actions(actions: list[dict], aes_root: Path) -> list[str]:
    errors = []
    for act in actions:
        if act["scope"] != "AES":
            continue
        rel = act["path"]
        target = (aes_root / rel).resolve()
        try:
            target.relative_to(aes_root.resolve())
        except ValueError:
            errors.append("UNCONFINED_AES_PATH:" + rel)
            continue
        if act["action"] == "delete_if_present":
            if target.is_file():
                target.unlink()
        else:
            src = WS / act["source_ref"]
            if not src.is_file():
                errors.append("ROLLBACK_SOURCE_MISSING:" + act["source_ref"])
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, target)
    return errors


def _simulate(manifest: dict) -> dict:
    temp_ws = Path(tempfile.mkdtemp(prefix="card21_restore_"))
    try:
        temp_aes = temp_ws / "AES"
        def _ignore(_src: str, names: list[str]):
            return [n for n in names if n == ".git"]
        shutil.copytree(AES, temp_aes, ignore=_ignore)
        errors = _apply_actions(manifest.get("actions", []), temp_aes)
        subj, count = full_scope._subject_from_root(temp_aes)
        return {
            "simulated_subject_digest": subj,
            "simulated_subject_file_count": count,
            "expected_start_subject_digest": manifest.get("start_subject_digest"),
            "expected_start_subject_file_count": manifest.get("start_subject_file_count"),
            "matches_start": (
                subj == manifest.get("start_subject_digest")
                and count == manifest.get("start_subject_file_count")
            ),
            "errors": errors,
        }
    finally:
        shutil.rmtree(temp_ws, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--confirm", action="store_true")
    ap.add_argument("--simulate", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    errors: list[str] = []
    if not manifest.get("ok"):
        errors.extend(manifest.get("errors") or ["MANIFEST_NOT_OK"])
    actions = manifest.get("actions") or []
    if manifest.get("aes_changed_paths_total") != manifest.get("aes_changed_paths_covered"):
        errors.append("AES_CHANGE_COVERAGE_INCOMPLETE")
    checked = []
    for act in actions:
        if act["action"] == "delete_if_present":
            checked.append({"scope": act["scope"], "path": act["path"],
                            "action": act["action"], "source_exists": True})
            continue
        src = WS / act["source_ref"]
        ok = src.is_file()
        if not ok:
            errors.append("ROLLBACK_SOURCE_MISSING:" + act["source_ref"])
        checked.append({"scope": act["scope"], "path": act["path"],
                        "action": act["action"], "source_ref": act["source_ref"],
                        "source_exists": ok,
                        "source_sha256": sha256_file(src) if ok else None})
    # Always run the non-destructive temp simulation when asked or in dry-run.
    sim = _simulate(manifest) if (args.simulate or not args.confirm) else None
    if sim and (sim["errors"] or not sim["matches_start"]):
        errors.append("SIMULATED_RESTORE_DOES_NOT_MATCH_START_SUBJECT")
        errors.extend(sim["errors"])
    restored_count = 0
    if args.confirm and not errors:
        for act in actions:
            if act["scope"] == "AES":
                continue
            target = (WS / act["path"]).resolve()
            try:
                target.relative_to(WS.resolve())
            except ValueError:
                errors.append("UNCONFINED_WORKSPACE_PATH:" + act["path"])
                continue
            src = WS / act["source_ref"]
            if not src.is_file():
                errors.append("ROLLBACK_SOURCE_MISSING:" + act["source_ref"])
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, target)
            restored_count += 1
        aes_errors = _apply_actions(actions, AES)
        errors.extend(aes_errors)
        restored_count += sum(1 for a in actions if a["scope"] == "AES")
        subj, count = full_scope._subject_from_root(AES)
        if subj != manifest.get("start_subject_digest") or count != manifest.get("start_subject_file_count"):
            errors.append("REAL_RESTORE_SUBJECT_MISMATCH")
    elif not args.confirm:
        restored_count = 0
    out = {
        "schema_version": 1,
        "kind": "CARD21_ROLLBACK_RESTORE_RECEIPT",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "confirm": bool(args.confirm),
        "simulate": bool(args.simulate or not args.confirm),
        "dry_run": not args.confirm,
        "manifest_ref": MANIFEST.relative_to(WS).as_posix(),
        "manifest_sha256": sha256_file(MANIFEST),
        "checked_count": len(checked),
        "aes_changed_paths_total": manifest.get("aes_changed_paths_total"),
        "aes_changed_paths_covered": manifest.get("aes_changed_paths_covered"),
        "workspace_outside_actions": manifest.get("workspace_outside_actions"),
        "restored_count": restored_count,
        "checked": checked,
        "simulation": sim,
        "errors": sorted(set(errors)),
        "ok": not errors,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    out["receipt_digest"] = canonical_digest(out)
    if args.out:
        write_json(Path(args.out), out)
    print(json.dumps({
        "ok": out["ok"], "checked_count": out["checked_count"],
        "aes_changed_paths_covered": out["aes_changed_paths_covered"],
        "simulation": sim,
        "errors": out["errors"],
    }, ensure_ascii=False, indent=2))
    return 0 if out["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
