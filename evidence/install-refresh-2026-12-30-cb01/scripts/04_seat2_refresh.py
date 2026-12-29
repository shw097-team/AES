"""Ticket 60: refresh seat2 stable mount (pins.json + mount + adapter + MOUNT-RECEIPT) to cb01."""
from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    CB01, CLAIM_CEILING, HOST_AUTHENTICITY_VERIFIED, MOUNT, OTHER_PINS, PINS, PRE_P2_AES_PIN,
    ROOM, SEAT2, STAGING, WS, component_fingerprint, read_json, root_fingerprint,
    sha256_file, utc_now, write_json,
)

SEAT2_DIR = ROOM / "seat2"
ADAPTER = SEAT2 / "aes-adapter" / "aes_thin_adapter.py"
MOUNT_STABLE = SEAT2 / "aes-adapter" / "mount_stable.py"
BUILD_RECEIPT = SEAT2 / "aes-adapter" / "build_mount_receipt.py"


def _run(args: list[str], out_file: Path, err_file: Path, exit_file: Path, cwd: Path) -> int:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    proc = subprocess.run(args, cwd=str(cwd), env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=1200)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(proc.stdout, encoding="utf-8", newline="\n")
    err_file.write_text(proc.stderr, encoding="utf-8", newline="\n")
    exit_file.write_text(str(proc.returncode), encoding="ascii")
    return proc.returncode


def main() -> int:
    errors: list[str] = []
    created = utc_now()
    py = sys.executable
    rp = read_json(ROOM / "ROLLBACK-POINT.json")
    zcanon = read_json(ROOM / "ZIP-PIN-CHECK.json")["canonical_tree_hash"]

    pins_before = read_json(PINS)
    pins_before_sha = sha256_file(PINS)
    mount_before_fp = component_fingerprint(MOUNT / "aes")
    expected_before = rp["live_before"]["seat2_mount"]["components"]["aes"]

    # 0. Adapter verify BEFORE refresh (old pins, old mount).
    rc_vb = _run([py, "-B", str(ADAPTER), "verify"], SEAT2_DIR / "verify-before.json",
                 SEAT2_DIR / "verify-before.stderr.txt", SEAT2_DIR / "verify-before.exit.txt", SEAT2)
    vb = read_json(SEAT2_DIR / "verify-before.json")
    if rc_vb != 0 or vb.get("ok") is not True:
        errors.append("ADAPTER_VERIFY_BEFORE_FAILED")

    # 1. Update pins.json for cb01 (aes component + totals + pin rule).
    pins = copy.deepcopy(pins_before)
    aes_comp = next(c for c in pins["components"] if c["name"] == "aes")
    if not (
        aes_comp["files"] == PRE_P2_AES_PIN["files"]
        and aes_comp["sealed_tree_sha256"] == PRE_P2_AES_PIN["tree_digest_files"]
        and aes_comp["build_revision"] == PRE_P2_AES_PIN["build_revision"]
        and pins.get("build_revision") == PRE_P2_AES_PIN["build_revision"]
    ):
        errors.append("PINS_NOT_AT_EXPECTED_PRE_STATE")
    aes_comp["files"] = CB01["files"]
    aes_comp["tree_canonical_sha256"] = zcanon
    aes_comp["source_zip"] = "aes-1.1.2-p2-20261229-cb01-plugin.zip"
    aes_comp["source_zip_sha256"] = CB01["zip_sha256"]
    aes_comp["build_revision"] = CB01["build_revision"]
    aes_comp["sealed_tree_sha256"] = CB01["sealed_tree_sha256"]
    aes_comp["source_zip_relpath"] = CB01["zip_relpath"]
    aes_comp["source_zip_absolute_reference"] = str(WS / "AES" / "release" / "aes-1.1.2-p2-20261229-cb01-plugin.zip")
    pins["build_revision"] = CB01["build_revision"]
    pins["cb01_baseline_patch"] = "FAKE_COMPLETION_FAMILY_BREAKER_CHECKPOINT"
    pins["cb01_seal_readback_reference"] = "construction/AES-CB01-2026-12-29/evidence/seal/LOCAL-SEALED-READBACK.json"
    pins["total_files"] = sum(int(c["files"]) for c in pins["components"])
    pins["stable_pin_rule"] = (
        "Only the four sealed local artifacts of AES v1.1.2 p2 baseline + CB01 baseline patch "
        "(baseline tag v1.1.2-p2-20261229, sealed P2 commit b21af0ed2a2554ba186b1cab2a4f4b4900dbc223, "
        "CB01 subject 70486e493cbfcb84087a0db85100fd3677da2b47b4758d2ef73f4fcdabe3c837, build p2-20261229-cb01; "
        "Owner accepted ticket 48 closure 2026-12-30 00:20 per Owner ticket 60 statement) may be mounted: "
        "AES 1.1.2 p2-20261229-cb01 (AES/release/aes-1.1.2-p2-20261229-cb01-plugin.zip, zip sha256 "
        "77036bef70549846a2c599da952fec54b3cf3a3d8ee50ead978992011e621119, 911 files, sealed tree "
        "5f601f94cebe6c37e74df7481aff36a1cf9cad8112701ff0a72e4f5ddb518dd6), "
        "CKRS 0.9.0 p1-20261228 (AES-CKRS/releases/p1-20261228/ckrs-0.9.0-skills-plugin.zip, 59 files), "
        "PA-ASES Blueprint Compiler 0.6.1 r23-20261227 (62 files), "
        "PA-ASES FDE Stack 0.5.1 r23-20261227 (64 files). "
        "The per-component tree_canonical_sha256, sealed_tree_sha256, buildRevision and file counts in this file "
        "are the pin; any extra, missing or modified file fails closed. The global Codex plugin cache "
        "(C:/Users/user/.codex/plugins/cache) is read-only observation only and is never a runtime source for this "
        "seat. The superseded AES r23 candidate zip AES/release/aes-1.1.2-r23-20261227-plugin.zip and the "
        "superseded r20/r19 bundles are excluded and must never be mounted by this adapter. "
        "claim_ceiling=TEST_ENV_ONLY; host_authenticity_verified=false."
    )
    sb = pins.get("source_bundle", {})
    sb["cb01_seal_reference"] = "construction/AES-CB01-2026-12-29/evidence/seal/LOCAL-SEALED-READBACK.json"
    sb["note"] = (
        "Four per-component sealed ZIPs at the workspace-relative paths in components[].source_zip_relpath; "
        "AES component swapped to the CB01 sealed ZIP (p2-20261229-cb01) per Owner ticket 60; see also "
        "OWNER-ACCEPTANCE-2026-12-29.json (P2 baseline, tag v1.1.2-p2-20261229, sealed commit b21af0e) and "
        "LOCAL-SEALED-READBACK.json (CB01)."
    )
    pins["source_bundle"] = sb

    if not errors:
        PINS.write_text(json.dumps(pins, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    pins_after_sha = sha256_file(PINS)
    shutil.copy2(PINS, SEAT2_DIR / "pins.after-cb01.json")

    # 2. Re-extract mount from pins (official seat2 tooling).
    rc_ext = _run([py, "-B", str(MOUNT_STABLE), "--force"], SEAT2_DIR / "mount-extract.json",
                  SEAT2_DIR / "mount-extract.stderr.txt", SEAT2_DIR / "mount-extract.exit.txt", WS)
    ext = read_json(SEAT2_DIR / "mount-extract.json")
    if rc_ext != 0 or ext.get("ok") is not True:
        errors.append("MOUNT_EXTRACT_FAILED")

    # 3. Adapter verify/version/doctor AFTER refresh.
    rc_va = _run([py, "-B", str(ADAPTER), "verify"], SEAT2_DIR / "verify-after.json",
                 SEAT2_DIR / "verify-after.stderr.txt", SEAT2_DIR / "verify-after.exit.txt", SEAT2)
    va = read_json(SEAT2_DIR / "verify-after.json")
    if rc_va != 0 or va.get("ok") is not True:
        errors.append("ADAPTER_VERIFY_AFTER_FAILED")
    rc_ver = _run([py, "-B", str(ADAPTER), "version"], SEAT2_DIR / "version.json",
                  SEAT2_DIR / "version.stderr.txt", SEAT2_DIR / "version.exit.txt", SEAT2)
    ver = read_json(SEAT2_DIR / "version.json")
    if rc_ver != 0 or ver.get("ok") is not True or str(ver.get("version")) != "1.1.2":
        errors.append("ADAPTER_VERSION_FAILED")
    rc_doc = _run([py, "-B", str(ADAPTER), "doctor"], SEAT2_DIR / "doctor.json",
                  SEAT2_DIR / "doctor.stderr.txt", SEAT2_DIR / "doctor.exit.txt", SEAT2)
    doc = read_json(SEAT2_DIR / "doctor.json")
    if rc_doc != 0 or doc.get("ok") is not True:
        errors.append("ADAPTER_DOCTOR_FAILED")

    # 4. Rebuild MOUNT-RECEIPT.json/.md.
    rc_br = _run([py, "-B", str(BUILD_RECEIPT)], SEAT2_DIR / "build-receipt.stdout.json",
                 SEAT2_DIR / "build-receipt.stderr.txt", SEAT2_DIR / "build-receipt.exit.txt", WS)
    br = read_json(SEAT2_DIR / "build-receipt.stdout.json")
    if rc_br != 0 or br.get("ok") is not True:
        errors.append("BUILD_MOUNT_RECEIPT_FAILED")
    mount_receipt = read_json(SEAT2 / "receipts" / "MOUNT-RECEIPT.json")
    if mount_receipt.get("ok") is not True or mount_receipt.get("overall_status") != "STABLE_THIN_ADAPTER_MOUNT_VERIFIED":
        errors.append("MOUNT_RECEIPT_NOT_VERIFIED")

    # 5. Independent fingerprint check of mount after.
    after_rows = {}
    for name in ("aes", "ckrs", "pa-ases-blueprint-compiler", "pa-ases-fde-stack"):
        fp = component_fingerprint(MOUNT / name)
        after_rows[name] = fp
    aes_after = after_rows["aes"]
    others_ok = True
    for p in OTHER_PINS:
        fp = after_rows[p["name"]]
        ok = (
            fp["files"] == p["files"] and fp["tree_digest_files"] == p["tree_digest_files"]
            and fp["canonical_tree_hash"] == p["canonical_tree_sha256"]
            and fp["plugin_json_buildRevision"] == p["build_revision"]
        )
        others_ok = others_ok and ok
    aes_ok = (
        aes_after["files"] == CB01["files"]
        and aes_after["tree_digest_files"] == CB01["sealed_tree_sha256"]
        and aes_after["canonical_tree_hash"] == zcanon
        and aes_after["plugin_json_buildRevision"] == CB01["build_revision"]
        and aes_after["plugin_json_version"] == CB01["version"]
        and not aes_after["has_bytecode_or_cache"]
    )
    total_files = sum(r["files"] for r in after_rows.values())
    if not aes_ok:
        errors.append("SEAT2_MOUNT_AES_AFTER_MISMATCH")
    if not others_ok:
        errors.append("SEAT2_MOUNT_OTHER_COMPONENT_MISMATCH")
    if total_files != 1096:
        errors.append("SEAT2_MOUNT_TOTAL_FILES_NOT_1096")
    if mount_receipt.get("global_codex_cache", {}).get("drift_detected"):
        errors.append("MOUNT_RECEIPT_GLOBAL_CACHE_DRIFT")

    out = {
        "schema_version": 1,
        "kind": "AES_INSTALL_REFRESH_CB01_SEAT2_MOUNT_REFRESH",
        "ticket": "AES-INSTALL-REFRESH-2026-12-30-CB01",
        "created_at_utc": created,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": HOST_AUTHENTICITY_VERIFIED,
        "ok": not errors,
        "errors": errors,
        "mount_root": str(MOUNT),
        "pins_path": str(PINS),
        "pins_sha256_before": pins_before_sha,
        "pins_sha256_after": pins_after_sha,
        "before": {
            "aes": {
                "build_revision": expected_before["plugin_json_buildRevision"],
                "files": expected_before["files"],
                "sealed_tree_sha256": expected_before["tree_digest_files"],
                "tree_canonical_sha256": expected_before["canonical_tree_hash"],
            },
            "mount_fingerprint": rp["live_before"]["seat2_mount"]["root_fingerprint"],
        },
        "after": {
            "aes": {
                "build_revision": aes_after["plugin_json_buildRevision"],
                "files": aes_after["files"],
                "sealed_tree_sha256": aes_after["tree_digest_files"],
                "tree_canonical_sha256": aes_after["canonical_tree_hash"],
            },
            "components": after_rows,
            "total_files": total_files,
            "mount_fingerprint": root_fingerprint(MOUNT),
        },
        "adapter": {
            "verify_before_ok": vb.get("ok"),
            "verify_after_ok": va.get("ok"),
            "version_ok": ver.get("ok"),
            "doctor_ok": doc.get("ok"),
            "version_output": ver,
        },
        "mount_extract_ok": ext.get("ok"),
        "mount_receipt": {
            "path": str(SEAT2 / "receipts" / "MOUNT-RECEIPT.json"),
            "md_path": str(SEAT2 / "receipts" / "MOUNT-RECEIPT.md"),
            "overall_status": mount_receipt.get("overall_status"),
            "ok": mount_receipt.get("ok"),
            "build_revision": mount_receipt.get("build_revision"),
            "verify_before_invocations_ok": mount_receipt.get("verify_before_invocations_ok"),
            "verify_after_invocations_ok": mount_receipt.get("verify_after_invocations_ok"),
            "mount_unchanged_after_invocations": mount_receipt.get("mount_unchanged_after_invocations"),
            "global_codex_cache_drift_detected": mount_receipt.get("global_codex_cache", {}).get("drift_detected"),
            "components": [
                {
                    "name": c.get("name"), "observed_build_revision": c.get("observed_build_revision"),
                    "files": c.get("files"), "expected_files": c.get("expected_files"),
                    "observed_sealed_tree_sha256": c.get("observed_sealed_tree_sha256"),
                    "match": c.get("match"),
                }
                for c in mount_receipt.get("components", [])
            ],
        },
        "old_mount_rollback_path": str(ROOM / "rollback" / "seat2-mount-p2-20261229"),
        "pins_before_ref": str(ROOM / "rollback" / "seat2-pins.before-cb01.json"),
    }
    write_json(ROOM / "SEAT2-MOUNT-REFRESH.json", out)
    print("SEAT2_OK=" + str(out["ok"]) + " errors=" + ",".join(errors))
    print(f"aes_after files={aes_after['files']} build={aes_after['plugin_json_buildRevision']} tree={aes_after['tree_digest_files']}")
    print(f"total_files={total_files} verify_after={va.get('ok')} version={ver.get('ok')} doctor={doc.get('ok')}")
    print("mount_receipt=" + str(mount_receipt.get("overall_status")) + " ok=" + str(mount_receipt.get("ok")))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
