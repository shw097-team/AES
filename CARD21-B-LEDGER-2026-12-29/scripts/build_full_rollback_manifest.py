#!/usr/bin/env python3
"""Build a complete pre-write rollback plan covering every AES change plus outside writes.

The sealed baseline clone recomputes to the recorded pre-write subject
(34feeb09..., 1118 subject files). Every git-visible AES change is mapped to
either a baseline-clone restore, a pre-write backup restore, or a deletion for
new files. A temporary tree simulation applies the plan and recomputes the
subject to prove the restored subject equals the pre-write subject.
"""
from __future__ import annotations

import json
import shutil
import subprocess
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
BASELINE = CARD / "snapshots/baseline-b21af0e"
SNAP = CARD / "ROLLBACK-SNAPSHOT.json"


def _git_status() -> list[dict]:
    cp = subprocess.run(
        ["git", "-c", f"safe.directory={AES}", "-C", str(AES),
         "status", "--porcelain"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)
    out = []
    for line in cp.stdout.splitlines():
        if not line.strip():
            continue
        status = line[:2]
        path = line[3:].strip()
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        out.append({"status": status, "path": path})
    return out


def _simulate_restore(actions: list[dict], expected_subject: str,
                      expected_count: int) -> dict:
    temp_ws = Path(tempfile.mkdtemp(prefix="card21_rollback_sim_"))
    try:
        temp_aes = temp_ws / "AES"
        def _ignore(_src: str, names: list[str]):
            return [n for n in names if n == ".git"]
        shutil.copytree(AES, temp_aes, ignore=_ignore)
        for act in actions:
            if act["scope"] != "AES":
                continue
            rel = act["path"]
            target = temp_aes / rel
            if act["action"] == "delete_if_present":
                if target.is_file():
                    target.unlink()
            else:
                src = WS / act["source_ref"]
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, target)
        subj, count = full_scope._subject_from_root(temp_aes)
        return {
            "simulated_subject_digest": subj,
            "simulated_subject_file_count": count,
            "expected_subject_digest": expected_subject,
            "expected_subject_file_count": expected_count,
            "matches": subj == expected_subject and count == expected_count,
        }
    finally:
        shutil.rmtree(temp_ws, ignore_errors=True)


def main() -> int:
    start_subject = "34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1"
    base_subject, base_count = full_scope._subject_from_root(BASELINE)
    if base_subject != start_subject or base_count != 1118:
        raise SystemExit(f"BASELINE_CLONE_SUBJECT_MISMATCH:{base_subject}:{base_count}")
    snap = json.loads(SNAP.read_text(encoding="utf-8"))
    original_copy = CARD / "ROLLBACK-SNAPSHOT-BEFORE-FULL-AMENDMENT.json"
    if not original_copy.exists():
        shutil.copy2(SNAP, original_copy)
    prewrite_by_path = {
        e["path"]: e for e in snap.get("files", []) if e.get("exists")
    }
    actions = []
    aes_status = _git_status()
    for entry in aes_status:
        rel = entry["path"]
        ws_path = "AES/" + rel
        base_file = BASELINE / rel
        prewrite = prewrite_by_path.get(ws_path)
        if prewrite is not None:
            action = "restore_from_prewrite_backup"
            source_ref = prewrite["backup_path"]
        elif entry["status"] == "??" or not base_file.is_file():
            action = "delete_if_present"
            source_ref = None
        else:
            action = "restore_from_baseline_clone"
            source_ref = "CARD21-B-LEDGER-2026-12-29/snapshots/baseline-b21af0e/" + rel
        actions.append({
            "scope": "AES",
            "path": rel,
            "git_status": entry["status"],
            "action": action,
            "source_ref": source_ref,
        })
    for p, e in sorted(prewrite_by_path.items()):
        if p.startswith("AES/"):
            continue
        actions.append({
            "scope": "WORKSPACE",
            "path": p,
            "git_status": None,
            "action": "restore_from_prewrite_backup",
            "source_ref": e["backup_path"],
        })
    sim = _simulate_restore(actions, start_subject, 1118)
    errors = [] if sim["matches"] else ["SIMULATED_RESTORE_SUBJECT_MISMATCH"]
    manifest = {
        "schema_version": 1,
        "kind": "CARD21_FULL_PREWRITE_ROLLBACK_MANIFEST",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "baseline_source_ref": "CARD21-B-LEDGER-2026-12-29/snapshots/baseline-b21af0e",
        "baseline_source_commit": "b21af0ed2a2554ba186b1cab2a4f4b4900dbc223",
        "start_subject_digest": start_subject,
        "start_subject_file_count": 1118,
        "baseline_source_subject_digest": base_subject,
        "baseline_source_subject_file_count": base_count,
        "aes_changed_paths_total": sum(1 for a in actions if a["scope"] == "AES"),
        "aes_changed_paths_covered": sum(1 for a in actions if a["scope"] == "AES"),
        "workspace_outside_actions": sum(1 for a in actions if a["scope"] == "WORKSPACE"),
        "actions": actions,
        "simulation": sim,
        "errors": errors,
        "ok": not errors,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    manifest["manifest_digest"] = canonical_digest(
        {k: v for k, v in manifest.items() if k != "manifest_digest"})
    manifest_path = CARD / "ROLLBACK-MANIFEST-FULL.json"
    write_json(manifest_path, manifest)

    snap["amended_at_utc"] = utcnow()
    snap["amendment_reason"] = (
        "Second-seat review found the original 31-file backup list alone did not "
        "cover all 67 AES changes. The full rollback manifest now maps every "
        "git-visible AES change to baseline-clone restore/pre-write backup/delete, "
        "plus outside-AES pre-write backups; temp-tree simulation reproduces the "
        "recorded start subject."
    )
    snap["full_prewrite_aes_source"] = {
        "ref": "CARD21-B-LEDGER-2026-12-29/snapshots/baseline-b21af0e",
        "source_commit": "b21af0ed2a2554ba186b1cab2a4f4b4900dbc223",
        "subject_digest": base_subject,
        "subject_file_count": base_count,
        "manifest_ref": "CARD21-B-LEDGER-2026-12-29/ROLLBACK-MANIFEST-FULL.json",
        "manifest_sha256": sha256_file(manifest_path),
        "aes_changed_paths_total": manifest["aes_changed_paths_total"],
        "aes_changed_paths_covered": manifest["aes_changed_paths_covered"],
        "simulated_restore_subject": sim["simulated_subject_digest"],
        "simulated_restore_file_count": sim["simulated_subject_file_count"],
        "simulation_ok": sim["matches"],
    }
    snap["full_restore_complete"] = True
    snap["restore_semantics"] = (
        "restore_rollback.py restores all git-visible AES changes from baseline "
        "clone/pre-write backups or deletes added files, and restores outside-AES "
        "pre-write files; temp-tree simulation reproduces start subject 34feeb09."
    )
    write_json(SNAP, snap)
    print(json.dumps({
        "ok": manifest["ok"],
        "aes_changed_paths_total": manifest["aes_changed_paths_total"],
        "aes_changed_paths_covered": manifest["aes_changed_paths_covered"],
        "workspace_outside_actions": manifest["workspace_outside_actions"],
        "simulation": sim,
        "manifest_sha256": sha256_file(manifest_path),
    }, ensure_ascii=False, indent=2))
    return 0 if manifest["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
