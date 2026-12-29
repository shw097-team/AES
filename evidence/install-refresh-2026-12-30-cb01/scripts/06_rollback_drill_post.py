"""Ticket 60 acceptance (f): isolated restore drill of the p2-20261229 rollback point,
functional verification of restored copy, and confirmation the rollback point is retained."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    CACHE, CB01, CLAIM_CEILING, HOST_AUTHENTICITY_VERIFIED, MOUNT, OTHER_PINS, PRE_P2_AES_PIN,
    ROOM, WS, component_dirs, component_fingerprint, read_json, root_fingerprint, sha256_file,
    utc_now, write_json,
)

ROLLBACK = ROOM / "rollback"
DRILL = WS / "tmp" / "t60_restore_drill_post"


def _same_tree(keys: dict, expected: dict) -> bool:
    return all(keys.get(k) == expected.get(k) for k in ("total_files", "full_file_map_sha256", "full_tree_digest_files"))


def main() -> int:
    errors: list[str] = []
    created = utc_now()
    py = sys.executable
    rp = read_json(ROOM / "ROLLBACK-POINT.json")

    rb_cache = ROLLBACK / "cache-p2-20261229"
    rb_mount = ROLLBACK / "seat2-mount-p2-20261229"
    rb_staging = ROLLBACK / "staging-p2-20261229"

    # 1. Rollback point retained & still equal to live_before pre-refresh state.
    rb_cache_fp = root_fingerprint(rb_cache)
    rb_mount_fp = root_fingerprint(rb_mount)
    rb_staging_fp = root_fingerprint(rb_staging)
    retained = {
        "cache_matches_live_before": _same_tree(rb_cache_fp, rp["live_before"]["cache"]["root_fingerprint"]),
        "mount_matches_live_before": _same_tree(rb_mount_fp, rp["live_before"]["seat2_mount"]["root_fingerprint"]),
        "staging_matches_live_before": _same_tree(rb_staging_fp, rp["live_before"]["staging"]["root_fingerprint"]),
    }
    if not all(retained.values()):
        errors.append("ROLLBACK_POINT_RETAINED_CHECK_FAILED")

    # 2. Isolated restore into workspace tmp (never touches live cache/mount).
    if DRILL.exists():
        resolved = DRILL.resolve()
        if WS.resolve() not in resolved.parents:
            raise SystemExit("unsafe drill path")
        shutil.rmtree(DRILL)
    DRILL.mkdir(parents=True)
    shutil.copytree(rb_cache, DRILL / "cache")
    shutil.copytree(rb_mount, DRILL / "mount")

    det_cache_fp = root_fingerprint(DRILL / "cache")
    det_mount_fp = root_fingerprint(DRILL / "mount")
    det_components = {}
    for name, p in component_dirs(DRILL / "cache").items():
        det_components[name] = component_fingerprint(p)
    det_aes = det_components["aes"]
    det_ckrs = det_components["ckrs"]
    det_pa = det_components["pa-ases-blueprint-compiler"]

    restore_tree_ok = (
        _same_tree(det_cache_fp, rp["live_before"]["cache"]["root_fingerprint"])
        and _same_tree(det_mount_fp, rp["live_before"]["seat2_mount"]["root_fingerprint"])
        and det_aes["files"] == PRE_P2_AES_PIN["files"]
        and det_aes["tree_digest_files"] == PRE_P2_AES_PIN["tree_digest_files"]
        and det_aes["canonical_tree_hash"] == PRE_P2_AES_PIN["canonical_tree_sha256"]
        and det_aes["plugin_json_buildRevision"] == PRE_P2_AES_PIN["build_revision"]
        and det_ckrs["tree_digest_files"] == OTHER_PINS[0]["tree_digest_files"]
        and det_pa["tree_digest_files"] == OTHER_PINS[1]["tree_digest_files"]
        and det_components["pa-ases-fde-stack"]["tree_digest_files"] == OTHER_PINS[2]["tree_digest_files"]
        and len(det_components) == 4
    )
    if not restore_tree_ok:
        errors.append("ISOLATED_RESTORE_TREE_MISMATCH")

    # 3. Functional check of the restored isolated copy: run its AES CLI version + doctor.
    restored_aes = DRILL / "cache" / "aes" / "1.1.2"
    cli = restored_aes / "scripts" / "aes_cli.py"
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    env.pop("PYTHONPATH", None)
    env["AES_CKRS_ROOT"] = str(DRILL / "cache" / "ckrs" / "0.9.0")
    env["AES_PA_ASES_ROOT"] = str(DRILL / "cache" / "pa-ases-blueprint-compiler" / "0.6.1" / "src")
    func = {}
    for cmd, args in (
        ("version", ["version"]),
        ("doctor", ["doctor", "--root", str(restored_aes / "runtime"),
                    "--ckrs-root", str(DRILL / "cache" / "ckrs" / "0.9.0")]),
    ):
        proc = subprocess.run([py, "-B", str(cli), *args], cwd=str(WS), env=env,
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
        try:
            doc = json.loads(proc.stdout)
        except Exception:
            doc = None
        func[cmd] = {
            "exit": proc.returncode,
            "ok": bool(doc and doc.get("ok") is True),
            "buildRevision_of_restored_copy": det_aes["plugin_json_buildRevision"],
            "output_summary": {"ok": (doc or {}).get("ok"), "version": (doc or {}).get("version")},
        }
    restore_functional_ok = func["version"]["ok"] and func["doctor"]["ok"]
    if not restore_functional_ok:
        errors.append("ISOLATED_RESTORE_FUNCTIONAL_CHECK_FAILED")

    # 4. Cleanup drill copy; confirm live cache/mount still cb01 and rollback unchanged/retained.
    shutil.rmtree(DRILL)
    live_cache_aes = component_fingerprint(CACHE / "aes" / "1.1.2")
    live_mount_aes = component_fingerprint(MOUNT / "aes")
    live_not_reverted = (
        live_cache_aes["files"] == CB01["files"]
        and live_cache_aes["tree_digest_files"] == CB01["sealed_tree_sha256"]
        and live_cache_aes["plugin_json_buildRevision"] == CB01["build_revision"]
        and live_mount_aes["files"] == CB01["files"]
        and live_mount_aes["tree_digest_files"] == CB01["sealed_tree_sha256"]
        and live_mount_aes["plugin_json_buildRevision"] == CB01["build_revision"]
    )
    if not live_not_reverted:
        errors.append("LIVE_NOT_AT_CB01_AFTER_DRILL")
    rb_cache_fp_after = root_fingerprint(rb_cache)
    rollback_retained_after = _same_tree(rb_cache_fp_after, rp["live_before"]["cache"]["root_fingerprint"])
    if not rollback_retained_after:
        errors.append("ROLLBACK_POINT_CHANGED_BY_DRILL")
    drill_removed = not DRILL.exists()
    if not drill_removed:
        errors.append("DRILL_TEMP_NOT_REMOVED")

    out = {
        "schema_version": 1,
        "kind": "AES_INSTALL_REFRESH_CB01_ROLLBACK_RESTORE_DRILL",
        "ticket": "AES-INSTALL-REFRESH-2026-12-30-CB01",
        "created_at_utc": created,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": HOST_AUTHENTICITY_VERIFIED,
        "ok": not errors,
        "errors": errors,
        "rollback_point_ref": str(ROOM / "ROLLBACK-POINT.json"),
        "rollback_paths": {
            "cache": str(rb_cache),
            "staging": str(rb_staging),
            "seat2_mount": str(rb_mount),
            "pins": str(ROLLBACK / "seat2-pins.before-cb01.json"),
            "config": str(ROLLBACK / "config.toml.before-cb01"),
        },
        "rollback_point_retained": {
            "before_drill": retained,
            "after_drill_cache_matches_live_before": rollback_retained_after,
            "rollback_cache_fingerprint": rb_cache_fp_after,
            "rollback_mount_fingerprint": rb_mount_fp,
        },
        "isolated_restore": {
            "method": "copytree(rollback cache & mount -> workspace tmp/t60_restore_drill_post) + full fingerprints + restored AES CLI version/doctor, then temp removed",
            "pre_state": "p2-20261229 (aes 901 / 99b32550…; ckrs 59; compiler 62; fde 64)",
            "drill_cache_fingerprint": det_cache_fp,
            "drill_mount_fingerprint": det_mount_fp,
            "drill_aes_component": det_aes,
            "tree_matches_live_before": restore_tree_ok,
            "functional": func,
            "functional_ok": restore_functional_ok,
            "temp_removed": drill_removed,
        },
        "live_after_drill": {
            "cache_aes": {
                "files": live_cache_aes["files"],
                "tree_digest_files": live_cache_aes["tree_digest_files"],
                "build_revision": live_cache_aes["plugin_json_buildRevision"],
            },
            "mount_aes": {
                "files": live_mount_aes["files"],
                "tree_digest_files": live_mount_aes["tree_digest_files"],
                "build_revision": live_mount_aes["plugin_json_buildRevision"],
            },
            "live_not_reverted_still_cb01": live_not_reverted,
        },
    }
    write_json(ROOM / "ROLLBACK-RESTORE-DRILL.json", out)
    print("ROLLBACK_DRILL_OK=" + str(out["ok"]) + " errors=" + ",".join(errors))
    print("retained_cache=" + str(retained["cache_matches_live_before"]) + " retained_mount=" + str(retained["mount_matches_live_before"]))
    print("restore_tree_ok=" + str(restore_tree_ok) + " functional_ok=" + str(restore_functional_ok) + " temp_removed=" + str(drill_removed))
    print("live_still_cb01=" + str(live_not_reverted) + " rollback_retained_after=" + str(rollback_retained_after))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
