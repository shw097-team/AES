#!/usr/bin/env python3
"""Build an exact pre-ticket rollback snapshot and prove it restores card21 subject."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOM = Path(__file__).resolve().parents[1]
WS = ROOM.parents[1]
AES = WS / "AES"
CARD21 = WS / "CARD21-B-LEDGER-2026-12-29"
OUT = ROOM / "evidence" / "rollback"
SNAP = OUT / "snapshot"
SIM = OUT / "_sim"

PRE_CARD21_SHA = "21c079d2ea6a9ddeb6c5e5017e04cff9bce44311fe7dcc8576c618af904ae990"
PRE_CARD21_COUNT = 1130


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def git_blob(path: str) -> bytes:
    cp = subprocess.run(
        [
            "git", "-c",
            "safe.directory=C:/Projects/Agent_Workspace/AES_Workspace/AES",
            "-C", str(AES), "show", f"HEAD:{path}",
        ],
        capture_output=True, check=True,
    )
    return cp.stdout


def reconstruct_card21_pins() -> dict[str, bytes]:
    pin = {
        "version": "1.1.2",
        "build_revision": "p2-20261229-c21",
        "plugin_tree_sha256": "2a81e6d6c58611ac4d8a5f2a3b39c2e68827dee5049abec16335cab72e96ccad",
        "release_zip": "release/aes-1.1.2-p2-20261229-c21-plugin.zip",
        "zip_sha256": "cd2530ea5cf30fa5fc407648d63eccc40846b706b409f665eda2f628293fb3ac",
        "zip_bytes": 6764510,
        "file_count": 907,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "formal_qualification": False,
        "production_release": False,
    }
    verifier = "3483a7c12344ac8d56d5769eae6deedc07aa366c86d1c6bb4e7e6c02038a34e3"
    p2 = {"schema_version": 1, "kind": "AES_P2_DELIVERY_PIN", **pin}
    p2["verifier_context_sha256"] = verifier
    p2_bytes = (json.dumps(p2, ensure_ascii=False, indent=2) + "\n").encode()
    if sha(p2_bytes) != "5b5b42d7d228dba20520f2b3265c8f8df249503c9a9010b8cd25e9866537d5fe":
        raise SystemExit("reconstructed card21 p2 pin hash mismatch")
    r23 = {
        "schema_version": 1,
        "kind": "AES_R23_DELIVERY_PIN",
        **pin,
        "note": "advanced additively to P2 build; historical r23/P1 zip bytes preserved",
    }
    r23["verifier_context_sha256"] = verifier
    r23_bytes = (json.dumps(r23, ensure_ascii=False, indent=2) + "\n").encode()
    return {
        "core/p2-delivery-pin.json": p2_bytes,
        "core/r23-delivery-pin.json": r23_bytes,
    }


def main() -> int:
    if SNAP.exists():
        shutil.rmtree(SNAP)
    if SIM.exists():
        shutil.rmtree(SIM)
    SNAP.mkdir(parents=True)
    actions = []

    # Existing source/test files that came from HEAD (not modified by card21).
    head_files = [
        "src/aes/p2/p1_wiring.py",
        "src/aes/p2/p2_cli.py",
        "src/aes/p2/cli_catalog.py",
        "tests/test_p2_p1_wiring.py",
    ]
    for rel in head_files:
        data = git_blob(rel)
        write_bytes(SNAP / "AES" / rel, data)
        actions.append({
            "action": "restore_from_snapshot",
            "path": "AES/" + rel,
            "source": str((SNAP / "AES" / rel).relative_to(WS).as_posix()),
            "target_sha256": sha(data),
            "origin": "git HEAD 5556779 (unchanged by card21)",
        })

    # Existing files modified by card21 whose final c21 bytes are in install-surface.
    surf = CARD21 / "install-surface" / "aes"
    card21_files = {
        "src/aes/p2/__init__.py": surf / "runtime/src/aes/p2/__init__.py",
        "src/aes/p2/entry_truth.py": surf / "runtime/src/aes/p2/entry_truth.py",
        "src/aes/loop_audit.py": surf / "runtime/src/aes/loop_audit.py",
        "src/aes/r23/baseline_patch_gate.py": surf / "runtime/src/aes/r23/baseline_patch_gate.py",
        "scripts/build_p2_release.py": surf / "scripts/build_p2_release.py",
    }
    for rel, srcp in card21_files.items():
        data = srcp.read_bytes()
        write_bytes(SNAP / "AES" / rel, data)
        actions.append({
            "action": "restore_from_snapshot",
            "path": "AES/" + rel,
            "source": str((SNAP / "AES" / rel).relative_to(WS).as_posix()),
            "target_sha256": sha(data),
            "origin": str(srcp.relative_to(WS).as_posix()),
        })

    # Deterministic card21 pin reconstruction.
    for rel, data in reconstruct_card21_pins().items():
        write_bytes(SNAP / "AES" / rel, data)
        actions.append({
            "action": "restore_from_snapshot",
            "path": "AES/" + rel,
            "source": str((SNAP / "AES" / rel).relative_to(WS).as_posix()),
            "target_sha256": sha(data),
            "origin": "deterministic reconstruction from card21 sealed values",
        })

    # New subject files added by CB01.
    new_subject = [
        "src/aes/p2/circuit_breaker.py",
        "src/aes/p2/repair_harness.py",
        "scripts/work_order_repair_harness.py",
        "tests/test_p2_circuit_breaker.py",
    ]
    for rel in new_subject:
        actions.append({
            "action": "delete_if_present",
            "path": "AES/" + rel,
            "origin": "new in CB01",
        })

    # Current plugin-dist diff against card21 install-surface.
    cur_pd = AES / "plugin-dist" / "aes"
    old_pd = surf
    cur_files = {
        p.relative_to(cur_pd).as_posix(): p
        for p in cur_pd.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
        and p.suffix not in (".pyc", ".pyo")
    }
    old_files = {
        p.relative_to(old_pd).as_posix(): p
        for p in old_pd.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
        and p.suffix not in (".pyc", ".pyo")
    }
    for rel in sorted(set(cur_files) - set(old_files)):
        actions.append({
            "action": "delete_if_present",
            "path": "AES/plugin-dist/aes/" + rel,
            "origin": "new in CB01",
        })
    for rel in sorted(set(old_files) - set(cur_files)):
        data = old_files[rel].read_bytes()
        write_bytes(SNAP / "AES" / "plugin-dist" / "aes" / rel, data)
        actions.append({
            "action": "restore_from_snapshot",
            "path": "AES/plugin-dist/aes/" + rel,
            "source": str(
                (SNAP / "AES" / "plugin-dist" / "aes" / rel)
                .relative_to(WS).as_posix()
            ),
            "target_sha256": sha(data),
            "origin": "card21 install-surface",
        })
    for rel in sorted(set(cur_files) & set(old_files)):
        if cur_files[rel].read_bytes() != old_files[rel].read_bytes():
            data = old_files[rel].read_bytes()
            write_bytes(SNAP / "AES" / "plugin-dist" / "aes" / rel, data)
            actions.append({
                "action": "restore_from_snapshot",
                "path": "AES/plugin-dist/aes/" + rel,
                "source": str(
                    (SNAP / "AES" / "plugin-dist" / "aes" / rel)
                    .relative_to(WS).as_posix()
                ),
                "target_sha256": sha(data),
                "origin": "card21 install-surface",
            })

    actions.append({
        "action": "delete_if_present",
        "path": "AES/release/aes-1.1.2-p2-20261229-cb01-plugin.zip",
        "origin": "new in CB01",
    })
    for rel in (
        "evidence/p2/CB01-FREEZE-SELF-CHECK.json",
        "evidence/p2/CB01-FREEZE-VERIFY.json",
        "evidence/p2/CB01-CLOSURE.json",
    ):
        actions.append({
            "action": "delete_if_present",
            "path": "AES/" + rel,
            "origin": "new CB01 evidence (excluded from subject)",
        })
    actions.append({
        "action": "leave_non_subject_telemetry",
        "path": "AES/evidence/p2/RESEAL-METRICS.json",
        "origin": "non-subject reseal counter updated by build; excluded from subject LKG",
    })

    # Simulate rollback on a full temporary copy of AES.
    shutil.copytree(
        AES, SIM / "AES",
        ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", "*.pyo"),
    )
    sim_aes = SIM / "AES"
    for action in actions:
        p = sim_aes / action["path"].removeprefix("AES/")
        if action["action"] == "restore_from_snapshot":
            src = WS / action["source"]
            write_bytes(p, src.read_bytes())
        elif action["action"] == "delete_if_present" and p.exists():
            if p.is_dir():
                shutil.rmtree(p)
            else:
                p.unlink()
    sys.path.insert(0, str(AES / "src"))
    from aes import full_scope

    sim_subject, sim_count = full_scope._subject_from_root(sim_aes)
    sim_ok = (
        sim_subject == PRE_CARD21_SHA and sim_count == PRE_CARD21_COUNT
    )
    manifest = {
        "schema_version": 1,
        "kind": "AES_CB01_ROLLBACK_MANIFEST",
        "created_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ticket": "AES-CB01-2026-12-29",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "lkg_target_subject_digest": PRE_CARD21_SHA,
        "lkg_target_file_count": PRE_CARD21_COUNT,
        "lkg_target_kind": "CARD21_BASELINE_PATCH_CLOSED_TEST_ENV_ONLY",
        "actions": actions,
        "counts": {
            "restore": sum(1 for a in actions if a["action"] == "restore_from_snapshot"),
            "delete": sum(1 for a in actions if a["action"] == "delete_if_present"),
            "telemetry": sum(1 for a in actions if a["action"] == "leave_non_subject_telemetry"),
        },
        "simulation": {
            "expected_subject_digest": PRE_CARD21_SHA,
            "expected_file_count": PRE_CARD21_COUNT,
            "simulated_subject_digest": sim_subject,
            "simulated_file_count": sim_count,
            "matches_lkg": sim_ok,
        },
        "ok": sim_ok,
    }
    manifest["manifest_digest"] = sha(
        json.dumps(
            manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
    )
    (OUT / "ROLLBACK-MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    (OUT / "ROLLBACK-VERIFY.json").write_text(
        json.dumps(manifest["simulation"] | {
            "schema_version": 1,
            "kind": "AES_CB01_ROLLBACK_VERIFY",
            "ticket": "AES-CB01-2026-12-29",
            "ok": sim_ok,
            "manifest_ref": "evidence/rollback/ROLLBACK-MANIFEST.json",
            "claim_ceiling": "TEST_ENV_ONLY",
        }, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    shutil.rmtree(SIM)
    print(json.dumps({
        "ok": sim_ok,
        "simulated_subject_digest": sim_subject,
        "simulated_file_count": sim_count,
        "actions": manifest["counts"],
    }, ensure_ascii=False, indent=2))
    return 0 if sim_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
