"""Ticket 60: verify Codex plugin cache four components after official plugin flow."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    CACHE, CB01, CLAIM_CEILING, CONFIG, HOST_AUTHENTICITY_VERIFIED, OTHER_PINS, ROOM,
    STAGING, component_fingerprint, read_json, sha256_file, tree_mapping, utc_now,
    write_json,
)

RC = ROOM / "codex-plugin-cli-receipts"
PLUGINS = ["aes", "ckrs", "pa-ases-blueprint-compiler", "pa-ases-fde-stack"]


def main() -> int:
    errors: list[str] = []
    created = utc_now()

    zcanon = read_json(ROOM / "ZIP-PIN-CHECK.json")["canonical_tree_hash"]
    pins = {
        "aes": {
            "name": "aes", "version": CB01["version"], "build_revision": CB01["build_revision"],
            "files": CB01["files"], "tree_digest_files": CB01["sealed_tree_sha256"],
            "canonical_tree_hash": zcanon,
            "cache_path": str(CACHE / "aes" / "1.1.2"),
        },
    }
    for p in OTHER_PINS:
        pins[p["name"]] = {
            "name": p["name"], "version": p["version"], "build_revision": p["build_revision"],
            "files": p["files"], "tree_digest_files": p["tree_digest_files"],
            "canonical_tree_hash": p["canonical_tree_sha256"],
            "cache_path": str(
                CACHE / p["name"] / p["version"]
            ),
        }

    rows = []
    any_mismatch = False
    for name in PLUGINS:
        pin = pins[name]
        cache_dir = Path(pin["cache_path"])
        staging_dir = STAGING / name
        fp = component_fingerprint(cache_dir) if cache_dir.is_dir() else None
        sfp = component_fingerprint(staging_dir)
        if fp is None:
            errors.append("CACHE_COMPONENT_MISSING:" + name)
            rows.append({"name": name, "match": False, "error": "missing"})
            any_mismatch = True
            continue
        cache_map = tree_mapping(cache_dir)
        staging_map = tree_mapping(staging_dir)
        checks = {
            "files_eq": fp["files"] == pin["files"],
            "tree_digest_eq": fp["tree_digest_files"] == pin["tree_digest_files"],
            "canonical_tree_eq": fp["canonical_tree_hash"] == pin["canonical_tree_hash"],
            "name_eq": fp["plugin_json_name"] == name,
            "version_eq": fp["plugin_json_version"] == pin["version"],
            "buildRevision_eq": fp["plugin_json_buildRevision"] == pin["build_revision"],
            "dot_codex_plugin_buildRevision_eq": (
                (name != "aes") or fp["dot_codex_plugin_buildRevision"] == pin["build_revision"]
            ),
            "no_bytecode_or_extra": not fp["has_bytecode_or_cache"],
            "cache_equals_staging": cache_map == staging_map,
        }
        match = all(checks.values())
        if not match:
            any_mismatch = True
            errors.append("CACHE_COMPONENT_MISMATCH:" + name + ":" + ",".join(k for k, v in checks.items() if not v))
        rows.append({
            "name": name,
            "cache_path": str(cache_dir),
            "staging_path": str(staging_dir),
            "files": fp["files"], "expected_files": pin["files"],
            "tree_digest_files": fp["tree_digest_files"],
            "expected_tree_digest_files": pin["tree_digest_files"],
            "canonical_tree_hash": fp["canonical_tree_hash"],
            "expected_canonical_tree_hash": pin["canonical_tree_hash"],
            "plugin_json_name": fp["plugin_json_name"],
            "plugin_json_version": fp["plugin_json_version"],
            "plugin_json_buildRevision": fp["plugin_json_buildRevision"],
            "expected_build_revision": pin["build_revision"],
            "dot_codex_plugin_buildRevision": fp["dot_codex_plugin_buildRevision"],
            "checks": checks,
            "match": match,
        })

    # plugin-list-after.json check
    pl = read_json(ROOM / "plugin-list-after.json")
    installed = {p.get("name"): p for p in pl.get("installed", [])}
    pl_rows = []
    pl_ok = True
    for name in PLUGINS:
        row = installed.get(name, {})
        ok = bool(row.get("installed") is True and row.get("enabled") is True
                  and row.get("marketplaceName") == "aes-fullstack-v112-20261226"
                  and row.get("pluginId") == name + "@aes-fullstack-v112-20261226")
        pl_ok = pl_ok and ok
        pl_rows.append({
            "pluginId": row.get("pluginId"), "name": name,
            "version": row.get("version"),
            "installed": row.get("installed"), "enabled": row.get("enabled"),
            "marketplaceName": row.get("marketplaceName"),
            "ok": ok,
        })
    if not pl_ok:
        errors.append("PLUGIN_LIST_AFTER_NOT_ALL_INSTALLED_ENABLED")

    # receipt exit codes
    cli_exits = {}
    for p in sorted(RC.glob('*.exit.txt')):
        cli_exits[p.name] = p.read_text(encoding='ascii').strip()
    bad_exits = {k: v for k, v in cli_exits.items() if v != '0'}
    if bad_exits:
        errors.append("CLI_RECEIPT_NONZERO_EXIT:" + ",".join(bad_exits))

    # config before/after
    cfg_before = sha256_file(ROOM / "raw" / "config.before.toml")
    cfg_after = sha256_file(ROOM / "raw" / "config.after.toml")
    cfg_now = sha256_file(CONFIG)
    cfg_text = (ROOM / "raw" / "config.after.toml").read_text(encoding="utf-8")
    config_plugins = []
    for name in PLUGINS:
        sec = f'[plugins."{name}@aes-fullstack-v112-20261226"]'
        idx = cfg_text.find(sec)
        enabled = False
        if idx >= 0:
            tail = cfg_text[idx:idx + len(sec) + 80]
            enabled = "enabled = true" in tail
        config_plugins.append({"plugin": name, "section_present": idx >= 0, "enabled": enabled})
    marketplace_present = "[marketplaces.aes-fullstack-v112-20261226]" in cfg_text
    config_ok = (
        cfg_before == cfg_after == cfg_now
        and all(c["section_present"] and c["enabled"] for c in config_plugins)
        and marketplace_present
    )
    if not config_ok:
        errors.append("CONFIG_CHECK_FAILED")

    out = {
        "schema_version": 1,
        "kind": "AES_INSTALL_REFRESH_CB01_CACHE_VERIFY",
        "ticket": "AES-INSTALL-REFRESH-2026-12-30-CB01",
        "created_at_utc": created,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": HOST_AUTHENTICITY_VERIFIED,
        "ok": not errors,
        "errors": errors,
        "cache_root": str(CACHE),
        "staging_root": str(STAGING),
        "components": rows,
        "plugin_list": {
            "source": str(ROOM / "plugin-list-after.json"),
            "marketplace_filter": "aes-fullstack-v112-20261226",
            "all_installed_enabled": pl_ok,
            "plugins": pl_rows,
        },
        "cli_receipt_exits": cli_exits,
        "config": {
            "path": str(CONFIG),
            "sha256_before": cfg_before,
            "sha256_after": cfg_after,
            "sha256_now": cfg_now,
            "unchanged": cfg_before == cfg_after == cfg_now,
            "marketplace_present": marketplace_present,
            "plugins": config_plugins,
        },
    }
    write_json(ROOM / "CACHE-FINGERPRINT-VERIFY.json", out)
    print("CACHE_VERIFY_OK=" + str(out["ok"]) + " errors=" + ",".join(errors))
    for r in rows:
        print(f"cache_after {r['name']}: files={r.get('files')} build={r.get('plugin_json_buildRevision')} tree={r.get('tree_digest_files')} match={r.get('match')}")
    print("plugin_list_all_installed_enabled=" + str(pl_ok))
    print("config_unchanged=" + str(cfg_before == cfg_after == cfg_now))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
