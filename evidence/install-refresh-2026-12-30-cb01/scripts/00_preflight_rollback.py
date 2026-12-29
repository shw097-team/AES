"""Ticket 60 preflight + rollback point creation (run BEFORE any refresh)."""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    CACHE, CB01, CLAIM_CEILING, CONFIG, HOST_AUTHENTICITY_VERIFIED, MOUNT, OTHER_PINS,
    PINS, PRE_P2_AES_PIN, ROOM, SEAT2, STAGING, WS, ZIP_CB01, canonical_tree_hash,
    component_dirs, component_fingerprint, read_json, root_fingerprint, sha256_file,
    tree_digest_files, tree_mapping, utc_now, write_json, zip_mapping,
)

ROLLBACK = ROOM / "rollback"


def _rm_inside_room(path: Path) -> None:
    resolved = path.resolve()
    room = ROOM.resolve()
    if room != resolved and room not in resolved.parents:
        raise SystemExit(f"refusing to remove outside room: {resolved}")
    if resolved.exists():
        shutil.rmtree(resolved)


def _copy_tree(src: Path, dst: Path) -> None:
    _rm_inside_room(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, dst)


def git_snapshot(repo: Path) -> dict:
    if not (repo / ".git").exists() and not (repo / ".git").is_file():
        return {"path": str(repo), "present": False}
    safe = "safe.directory=" + repo.as_posix()
    head = subprocess.run(["git", "-c", safe, "-C", str(repo), "rev-parse", "HEAD"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    status = subprocess.run(["git", "-c", safe, "-C", str(repo), "status", "--porcelain"],
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
    return {
        "path": str(repo), "present": True,
        "head": head.stdout.strip(), "head_rc": head.returncode,
        "status_porcelain": status.stdout,
        "status_rc": status.returncode,
        "worktree_clean": status.returncode == 0 and status.stdout.strip() == "",
    }


def _same_tree_fp(a: dict, b: dict) -> bool:
    """Compare tree fingerprints ignoring the absolute path field."""
    keys = ("total_files", "full_file_map_sha256", "full_tree_digest_files")
    return all(a.get(k) == b.get(k) for k in keys)


def main() -> int:
    errors: list[str] = []
    created = utc_now()

    # 1. ZIP pin re-verify (gate: mismatch => stop).
    zip_sha = sha256_file(ZIP_CB01)
    zip_bytes = ZIP_CB01.stat().st_size
    zmap = zip_mapping(ZIP_CB01, "aes/")
    ztree = tree_digest_files(zmap)
    zcanon = canonical_tree_hash(zmap)
    zip_check = {
        "path": str(ZIP_CB01),
        "bytes": zip_bytes,
        "sha256": zip_sha,
        "files": len(zmap),
        "tree_digest_files": ztree,
        "canonical_tree_hash": zcanon,
        "matches_pin": (
            zip_bytes == CB01["zip_bytes"] and zip_sha == CB01["zip_sha256"]
            and len(zmap) == CB01["files"] and ztree == CB01["sealed_tree_sha256"]
        ),
    }
    if not zip_check["matches_pin"]:
        write_json(ROOM / "ZIP-PIN-CHECK.json", zip_check)
        print("ZIP_PIN_MISMATCH_STOP", zip_check)
        return 2
    write_json(ROOM / "ZIP-PIN-CHECK.json", zip_check)

    # 2. Backup cache (4 components), staging, seat2 mount, pins, config.
    rollback_cache = ROLLBACK / "cache-p2-20261229"
    rollback_staging = ROLLBACK / "staging-p2-20261229"
    rollback_mount = ROLLBACK / "seat2-mount-p2-20261229"
    rollback_pins = ROLLBACK / "seat2-pins.before-cb01.json"
    rollback_config = ROLLBACK / "config.toml.before-cb01"

    _copy_tree(CACHE, rollback_cache)
    _copy_tree(STAGING, rollback_staging)
    _copy_tree(MOUNT, rollback_mount)
    rollback_pins.write_bytes(PINS.read_bytes())
    rollback_config.write_bytes(CONFIG.read_bytes())

    # 3. live_before fingerprints.
    def fp_of(root: Path, layout: str) -> dict:
        comps = component_dirs(root)
        return {
            "root": str(root),
            "layout": layout,
            "root_fingerprint": root_fingerprint(root),
            "components": {name: component_fingerprint(p) for name, p in comps.items()},
        }

    live_before_cache = fp_of(CACHE, "codex_plugin_cache")
    live_before_staging = fp_of(STAGING, "marketplace_staging")
    live_before_mount = fp_of(MOUNT, "seat2_mount")
    backup_cache_fp = fp_of(rollback_cache, "rollback_cache")
    backup_staging_fp = fp_of(rollback_staging, "rollback_staging")
    backup_mount_fp = fp_of(rollback_mount, "rollback_mount")

    backup_verified = {
        "cache_matches_live_before": _same_tree_fp(backup_cache_fp["root_fingerprint"], live_before_cache["root_fingerprint"]),
        "staging_matches_live_before": _same_tree_fp(backup_staging_fp["root_fingerprint"], live_before_staging["root_fingerprint"]),
        "seat2_mount_matches_live_before": _same_tree_fp(backup_mount_fp["root_fingerprint"], live_before_mount["root_fingerprint"]),
        "config_matches_live_before": sha256_file(rollback_config) == sha256_file(CONFIG),
        "pins_matches_live_before": sha256_file(rollback_pins) == sha256_file(PINS),
    }
    if not all(backup_verified.values()):
        errors.append("BACKUP_VERIFY_FAILED")

    # 4. Restore drill (pre-refresh, isolated): copy rollback cache + mount to workspace tmp, verify, remove.
    drill_root = WS / "tmp" / "t60_restore_drill_pre"
    _rm_inside_room(drill_root) if ROOM.resolve() in drill_root.resolve().parents else None
    if drill_root.exists():
        shutil.rmtree(drill_root)
    shutil.copytree(rollback_cache, drill_root / "cache")
    shutil.copytree(rollback_mount, drill_root / "mount")
    drill_cache_fp = root_fingerprint(drill_root / "cache")
    drill_mount_fp = root_fingerprint(drill_root / "mount")
    drill_ok = (
        drill_cache_fp["full_file_map_sha256"] == live_before_cache["root_fingerprint"]["full_file_map_sha256"]
        and drill_cache_fp["full_tree_digest_files"] == live_before_cache["root_fingerprint"]["full_tree_digest_files"]
        and drill_mount_fp["full_file_map_sha256"] == live_before_mount["root_fingerprint"]["full_file_map_sha256"]
        and drill_mount_fp["full_tree_digest_files"] == live_before_mount["root_fingerprint"]["full_tree_digest_files"]
        and len(component_dirs(drill_root / "cache")) == 4
    )
    live_cache_untouched = _same_tree_fp(root_fingerprint(CACHE), live_before_cache["root_fingerprint"])
    shutil.rmtree(drill_root)
    if not drill_ok or not live_cache_untouched:
        errors.append("PRE_REFRESH_RESTORE_DRILL_FAILED")

    # 5. Git / sealed baseline snapshot.
    git_snap = {
        "aes": git_snapshot(WS / "AES"),
        "aes_ckrs": git_snapshot(WS / "AES-CKRS"),
        "aes_pa_ases": git_snapshot(WS / "AES-PA-ASES"),
    }
    anchors = {
        "zip_cb01_sha256": zip_sha,
        "cb01_closure": sha256_file(WS / "AES/evidence/p2/CB01-CLOSURE.json"),
        "cb01_freeze_verify": sha256_file(WS / "AES/evidence/p2/CB01-FREEZE-VERIFY.json"),
        "seal_readback": sha256_file(WS / "construction/AES-CB01-2026-12-29/evidence/seal/LOCAL-SEALED-READBACK.json"),
        "closeout_report": sha256_file(WS / "construction/AES-CB01-2026-12-29/CLOSEOUT-REPORT.md"),
        "current_status_before": sha256_file(WS / "CURRENT-STATUS.json"),
    }

    rollback_doc = {
        "schema_version": 1,
        "kind": "AES_INSTALL_REFRESH_CB01_ROLLBACK_POINT",
        "ticket": "AES-INSTALL-REFRESH-2026-12-30-CB01",
        "created_at_utc": created,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": HOST_AUTHENTICITY_VERIFIED,
        "ok": not errors,
        "errors": errors,
        "source_state": "installed p2-20261229 (aes 901/99b32550; ckrs 59; compiler 62; fde 64); staging aes p2-20261229; seat2 mount p2-20261229",
        "live_before": {
            "cache": live_before_cache,
            "staging": live_before_staging,
            "seat2_mount": live_before_mount,
            "config_sha256": sha256_file(CONFIG),
            "pins_sha256": sha256_file(PINS),
        },
        "backup_paths": {
            "cache": str(rollback_cache),
            "staging": str(rollback_staging),
            "seat2_mount": str(rollback_mount),
            "pins": str(rollback_pins),
            "config": str(rollback_config),
            "plugin_list_before": str(ROOM / "plugin-list-before.json"),
        },
        "backup_verified": backup_verified,
        "restore_drill_pre_refresh": {
            "ok": drill_ok,
            "live_untouched": live_cache_untouched,
            "method": "copytree(rollback cache & mount -> workspace tmp/t60_restore_drill_pre) then full file-map + tree digest compare to live_before, then temp removed",
            "drill_cache_fingerprint": drill_cache_fp,
            "drill_mount_fingerprint": drill_mount_fp,
        },
        "rollback_procedure": [
            "codex plugin remove aes@aes-fullstack-v112-20261226 (and ckrs / pa-ases-blueprint-compiler / pa-ases-fde-stack, skip if absent)",
            "restore staging: replace codex-local-plugins/fullstack-v112-20261226 with rollback/staging-p2-20261229",
            "official reinstall: codex plugin add <name>@aes-fullstack-v112-20261226 (x4); if official add cannot run, copy rollback/cache-p2-20261229 -> C:/Users/user/.codex/plugins/cache/aes-fullstack-v112-20261226",
            "seat2: restore pins from rollback/seat2-pins.before-cb01.json and mount from rollback/seat2-mount-p2-20261229, rebuild MOUNT-RECEIPT",
            "restore config.toml from rollback/config.toml.before-cb01 if config changed unexpectedly",
            "verify p2-20261229 fingerprints against live_before in this receipt",
        ],
        "sealed_baseline_snapshot": {"git": git_snap, "anchors": anchors},
    }
    write_json(ROOM / "ROLLBACK-POINT.json", rollback_doc)
    print("ROLLBACK_POINT_OK=" + str(not errors))
    print("ZIP_MATCH=" + str(zip_check["matches_pin"]) + " files=" + str(len(zmap)) + " tree=" + ztree)
    for name, comp in live_before_cache["components"].items():
        print(f"cache_before {name}: files={comp['files']} build={comp['plugin_json_buildRevision']} tree={comp['tree_digest_files']}")
    for name, comp in live_before_mount["components"].items():
        print(f"mount_before {name}: files={comp['files']} build={comp['plugin_json_buildRevision']} tree={comp['tree_digest_files']}")
    print("backup_verified=" + str(backup_verified))
    print("restore_drill_pre=" + str(drill_ok) + " live_untouched=" + str(live_cache_untouched))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
