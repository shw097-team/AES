"""Ticket 60: update marketplace staging aes component to cb01 from sealed ZIP bytes."""
from __future__ import annotations

import shutil
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    CB01, CLAIM_CEILING, HOST_AUTHENTICITY_VERIFIED, OTHER_PINS, PRE_P2_AES_PIN, ROOM,
    STAGING, WS, ZIP_CB01, canonical_tree_hash, component_fingerprint, read_json,
    sha256_file, tree_digest_files, tree_mapping, utc_now, write_json, zip_mapping,
)

MARKETPLACE_MANIFEST = STAGING / ".agents" / "plugins" / "marketplace.json"
EXTRACT_TMP = WS / "tmp" / "t60_cb01_extract"


def _strip_aes_prefix(name: str) -> str:
    if not name.startswith("aes/"):
        raise ValueError("unexpected zip member without aes/ prefix: " + name)
    rel = name[len("aes/"):]
    parts = rel.split("/")
    if not rel or rel.startswith("/") or "\\" in name or ".." in parts or any(p in ("", ".") for p in parts):
        raise ValueError("unsafe zip member: " + name)
    return rel


def main() -> int:
    errors: list[str] = []
    created = utc_now()
    rp = read_json(ROOM / "ROLLBACK-POINT.json")
    if not rp.get("ok"):
        errors.append("ROLLBACK_POINT_NOT_OK")

    staging_aes = STAGING / "aes"
    before_fp = component_fingerprint(staging_aes)
    pre_p2 = (
        before_fp["files"] == PRE_P2_AES_PIN["files"]
        and before_fp["tree_digest_files"] == PRE_P2_AES_PIN["tree_digest_files"]
        and before_fp["canonical_tree_hash"] == PRE_P2_AES_PIN["canonical_tree_sha256"]
        and before_fp["plugin_json_buildRevision"] == PRE_P2_AES_PIN["build_revision"]
    )
    already_cb01 = (
        before_fp["files"] == CB01["files"]
        and before_fp["tree_digest_files"] == CB01["sealed_tree_sha256"]
        and before_fp["plugin_json_buildRevision"] == CB01["build_revision"]
        and before_fp["plugin_json_version"] == CB01["version"]
    )
    if not pre_p2 and not already_cb01:
        errors.append("STAGING_AES_NOT_AT_EXPECTED_PRE_STATE")
    manifest_sha_before = sha256_file(MARKETPLACE_MANIFEST)

    zip_sha = sha256_file(ZIP_CB01)
    if zip_sha != CB01["zip_sha256"]:
        errors.append("ZIP_SHA_MISMATCH")

    # Fresh extraction of sealed ZIP bytes into tmp, stripping the aes/ top prefix.
    # (If a previous run already swapped staging to cb01, verify without re-swapping.)
    if EXTRACT_TMP.exists():
        resolved = EXTRACT_TMP.resolve()
        ws = WS.resolve()
        if ws not in resolved.parents:
            raise SystemExit("unsafe extract tmp path")
        shutil.rmtree(EXTRACT_TMP)
    EXTRACT_TMP.mkdir(parents=True)
    extracted = 0
    with zipfile.ZipFile(ZIP_CB01) as zf:
        bad = zf.testzip()
        if bad:
            raise SystemExit("ZIP_CRC_BAD:" + str(bad))
        for info in zf.infolist():
            if info.is_dir():
                continue
            rel = _strip_aes_prefix(info.filename)
            target = EXTRACT_TMP.joinpath(*rel.split("/"))
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(info))
            extracted += 1

    ext_fp = component_fingerprint(EXTRACT_TMP)
    zmap = zip_mapping(ZIP_CB01, "aes/")
    ztree = tree_digest_files(zmap)
    zcanon = canonical_tree_hash(zmap)
    extracted_ok = (
        extracted == CB01["files"]
        and ext_fp["files"] == CB01["files"]
        and ext_fp["tree_digest_files"] == CB01["sealed_tree_sha256"]
        and ext_fp["tree_digest_files"] == ztree
        and ext_fp["canonical_tree_hash"] == zcanon
        and ext_fp["plugin_json_version"] == CB01["version"]
        and ext_fp["plugin_json_buildRevision"] == CB01["build_revision"]
        and ext_fp["dot_codex_plugin_buildRevision"] == CB01["build_revision"]
        and not ext_fp["has_bytecode_or_cache"]
    )
    if not extracted_ok:
        errors.append("EXTRACTED_CB01_TREE_VERIFY_FAILED")

    staged_swap = False
    if not errors and not already_cb01:
        # Swap staging/aes to verified cb01 bytes.
        if staging_aes.exists():
            shutil.rmtree(staging_aes)
        shutil.copytree(EXTRACT_TMP, staging_aes)
        # Remove the temporary extraction (staging now holds verified bytes).
        shutil.rmtree(EXTRACT_TMP)
        staged_swap = True
    elif not errors and already_cb01:
        shutil.rmtree(EXTRACT_TMP)

    manifest_sha_after = sha256_file(MARKETPLACE_MANIFEST)
    if manifest_sha_after != manifest_sha_before:
        errors.append("MARKETPLACE_MANIFEST_CHANGED")

    rows = []
    pins = [
        {
            "name": "aes", "version": CB01["version"], "build_revision": CB01["build_revision"],
            "files": CB01["files"], "tree_digest_files": CB01["sealed_tree_sha256"],
            "canonical_tree_hash": zcanon,
            "zip": CB01["zip_relpath"], "zip_sha256": CB01["zip_sha256"],
        },
        *[
            {
                **p,
                "canonical_tree_hash": p.get("canonical_tree_hash") or p.get("canonical_tree_sha256"),
            }
            for p in OTHER_PINS
        ],
    ]
    for pin in pins:
        fp = component_fingerprint(STAGING / pin["name"])
        match = (
            fp["files"] == pin["files"]
            and fp["tree_digest_files"] == pin["tree_digest_files"]
            and fp["canonical_tree_hash"] == pin["canonical_tree_hash"]
            and fp["plugin_json_version"] == pin["version"]
            and fp["plugin_json_buildRevision"] == pin["build_revision"]
        )
        if not match:
            errors.append("STAGING_MISMATCH:" + pin["name"])
        rows.append({
            "name": pin["name"], "version": pin["version"], "buildRevision": fp["plugin_json_buildRevision"],
            "expected_buildRevision": pin["build_revision"],
            "files": fp["files"], "expected_files": pin["files"],
            "tree_digest_files": fp["tree_digest_files"], "expected_tree_digest_files": pin["tree_digest_files"],
            "canonical_tree_hash": fp["canonical_tree_hash"], "expected_canonical_tree_hash": pin["canonical_tree_hash"],
            "match": match,
            "zip": pin["zip"], "zip_sha256": pin["zip_sha256"],
            "staging_path": str(STAGING / pin["name"]),
        })

    out = {
        "schema_version": 1,
        "kind": "AES_INSTALL_REFRESH_CB01_STAGING_VERIFY",
        "ticket": "AES-INSTALL-REFRESH-2026-12-30-CB01",
        "created_at_utc": created,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": HOST_AUTHENTICITY_VERIFIED,
        "ok": not errors,
        "errors": errors,
        "staging_root": str(STAGING),
        "marketplace_name": "aes-fullstack-v112-20261226",
        "marketplace_manifest": str(MARKETPLACE_MANIFEST),
        "marketplace_sha256_before": manifest_sha_before,
        "marketplace_sha256": manifest_sha_after,
        "marketplace_unchanged": manifest_sha_before == manifest_sha_after,
        "extract": {
            "zip": str(ZIP_CB01),
            "zip_sha256": zip_sha,
            "zip_bytes": ZIP_CB01.stat().st_size,
            "extracted_files": extracted,
            "zip_tree_digest_files": ztree,
            "zip_canonical_tree_hash": zcanon,
            "extracted_tree_digest_files": ext_fp["tree_digest_files"],
            "extracted_canonical_tree_hash": ext_fp["canonical_tree_hash"],
            "extracted_ok": extracted_ok,
        },
        "staging_aes_before": rp.get("live_before", {}).get("staging", {}).get("components", {}).get("aes", before_fp),
        "staging_aes_after": component_fingerprint(staging_aes),
        "already_cb01_before_run": already_cb01,
        "staged_swap": staged_swap,
        "components": rows,
    }
    write_json(ROOM / "STAGING-CB01-VERIFY.json", out)
    print("STAGING_OK=" + str(out["ok"]) + " errors=" + ",".join(errors))
    print("extracted_files=" + str(extracted) + " tree=" + ext_fp["tree_digest_files"])
    print("canonical=" + zcanon)
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
