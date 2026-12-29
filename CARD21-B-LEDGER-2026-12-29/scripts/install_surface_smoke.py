#!/usr/bin/env python3
"""Extract patched delivery artifact and run fresh-process install-surface smoke."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "AES/src"))
from ledger_lib import canonical_digest, sha256_file, utcnow, write_json  # noqa: E402
from aes.p2 import installed as inst  # noqa: E402

WS = Path(__file__).resolve().parents[2]
AES = WS / "AES"
CARD = WS / "CARD21-B-LEDGER-2026-12-29"
INSTALL = CARD / "install-surface"


def _safe_extract(zip_path: Path, dest: Path) -> None:
    with zipfile.ZipFile(zip_path) as zf:
        bad = zf.testzip()
        if bad:
            raise RuntimeError("ZIP_CRC_BAD:" + str(bad))
        for info in zf.infolist():
            if info.is_dir():
                continue
            rel = Path(info.filename)
            if rel.is_absolute() or ".." in rel.parts:
                raise RuntimeError("UNSAFE_ZIP_MEMBER:" + info.filename)
            target = (dest / rel).resolve()
            target.relative_to(dest.resolve())
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(info))


def _run(argv: list[str], *, cwd: Path, env: dict, timeout: int = 120) -> dict:
    cp = subprocess.run(
        argv, cwd=str(cwd), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout,
    )
    parsed = None
    try:
        parsed = json.loads(cp.stdout)
    except Exception:
        pass
    return {
        "argv": argv,
        "exit": cp.returncode,
        "stdout": cp.stdout[-8000:],
        "stderr": cp.stderr[-2000:],
        "parsed_ok": isinstance(parsed, dict),
        "parsed": parsed,
    }


def main() -> int:
    pin = json.loads((AES / "core/p2-delivery-pin.json").read_text(encoding="utf-8-sig"))
    zip_path = AES / pin["release_zip"]
    if not zip_path.is_file():
        raise SystemExit("DELIVERY_ZIP_MISSING:" + str(zip_path))
    if INSTALL.exists():
        shutil.rmtree(INSTALL)
    INSTALL.mkdir(parents=True)
    _safe_extract(zip_path, INSTALL)
    plugin = INSTALL / "aes"
    tree_check = inst.verify_installed_tree(plugin, pin)
    python = sys.executable
    env = dict(os.environ)
    env["PYTHONPATH"] = str(plugin / "runtime/src")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    env["AES_ROOT"] = str(plugin / "runtime")
    env["AES_CKRS_ROOT"] = str(WS / "AES-CKRS/plugin-dist/ckrs")
    env["AES_PA_ASES_ROOT"] = str(WS / "AES-PA-ASES/src")
    cli = plugin / "scripts/aes_cli.py"
    version = _run([python, "-B", str(cli), "version"], cwd=plugin, env=env)
    # facts intentionally self-claim private; no authoritative provider is
    # passed, so the patched policy must fail closed (not AUTO).
    facts_path = INSTALL / "push-facts-private-self-claim.json"
    write_json(facts_path, {
        "action_kind": "GIT_PUSH_BRANCH", "target_scope": "OWNER_BRANCH",
        "change_class": "CODE", "reversibility": "ROLLBACK_TESTED",
        "externality": "OUTBOUND_REVERSIBLE", "target_paths": ["src/example.py"],
        "sole_copy": False,
        "evidence": {"non_force": True, "not_main_branch": True,
                     "secret_scan_clean": True, "gate_receipt": True},
        "budget": {}, "egress_class": "PUBLIC", "audit_core_bypass": False,
        "push_variant": "branch", "visibility": "PRIVATE",
        "remote_owner": "OWNER", "audience": "OWNER_ONLY",
    })
    policy = _run(
        [python, "-B", str(cli), "policy", "explain", "--facts", str(facts_path),
         "--mission-id", "M-C21-INSTALL-SMOKE"],
        cwd=plugin, env=env,
    )
    gate_help = _run(
        [python, "-B", str(cli), "r23", "baseline-patch-gate", "--help"],
        cwd=plugin, env=env,
    )
    # doctor is run in a fresh process; reviewer gate absence is left visible
    doctor = _run(
        [python, "-B", str(cli), "doctor", "--root", str(plugin / "runtime")],
        cwd=plugin, env=env, timeout=180,
    )
    policy_ok = (
        policy["exit"] in (1, 3)
        and isinstance(policy["parsed"], dict)
        and policy["parsed"].get("allowed") is False
        and policy["parsed"].get("verdict") != "AUTO"
    )
    version_ok = (
        version["exit"] == 0 and isinstance(version["parsed"], dict)
        and version["parsed"].get("version") == "1.1.2"
    )
    # Active Codex cache read-only fingerprint (not modified by this ticket).
    home = Path(os.environ.get("USERPROFILE") or str(Path.home()))
    active_cache = home / ".codex/plugins/cache/aes-fullstack-v112-20261226"
    # Codex caches store component trees under <component>/<version>/.
    def _component_root(cache: Path) -> Path | None:
        for cand in (cache / "aes", *sorted((cache / "aes").glob("1.*"))):
            if (cand / "plugin.json").is_file():
                return cand
        return None
    if _component_root(active_cache) is None:
        alt = Path(r"C:\Users\user\.codex\plugins\cache\aes-fullstack-v112-20261226")
        if _component_root(alt) is not None:
            active_cache = alt
    active_fp = None
    active_component = _component_root(active_cache)
    if active_component is not None:
        try:
            m = inst.installed_tree_mapping(active_component)
            meta = json.loads((active_component / "plugin.json").read_text(encoding="utf-8-sig"))
            active_fp = {
                "path": str(active_component),
                "buildRevision": meta.get("buildRevision"),
                "version": meta.get("version"),
                "file_count": len(m),
                "tree_digest_files": inst.tree_digest_files(m),
                "matches_patched_pin": bool(
                    meta.get("buildRevision") == pin.get("build_revision")
                    and inst.tree_digest_files(m) == pin.get("plugin_tree_sha256")
                ),
            }
        except Exception as exc:  # noqa: BLE001
            active_fp = {"error": type(exc).__name__ + ":" + str(exc)}
    receipt = {
        "schema_version": 1,
        "kind": "CARD21_INSTALL_SURFACE_SMOKE",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "delivery_pin": pin,
        "zip_sha256": sha256_file(zip_path),
        "extracted_root": plugin.relative_to(WS).as_posix(),
        "tree_check": tree_check,
        "fresh_process_smoke": {
            "version": {k: version[k] for k in ("exit", "parsed_ok", "parsed", "stderr")},
            "policy_explain_self_claim_private_push": {
                **{k: policy[k] for k in ("exit", "parsed_ok", "parsed", "stderr")},
                "expected_not_auto": True,
                "ok": policy_ok,
            },
            "baseline_patch_gate_help_exit": gate_help["exit"],
            "doctor": {k: doctor[k] for k in ("exit", "parsed_ok", "parsed", "stderr")},
            "version_ok": version_ok,
            "policy_fail_closed_ok": policy_ok,
        },
        "active_codex_cache_readonly": active_fp,
        "active_cache_mutated_by_ticket": False,
        "note": (
            "Write boundary for card21 excludes codex-local-plugins/global cache; "
            "install-surface smoke is executed from a patched extracted artifact "
            "inside card21 own directory. Active cache readback is recorded read-only."
        ),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    receipt["receipt_digest"] = canonical_digest(receipt)
    write_json(CARD / "verification/INSTALL-SURFACE-SMOKE.json", receipt)
    print(json.dumps({
        "ok": bool(tree_check.get("ok") and version_ok and policy_ok),
        "tree_check_ok": tree_check.get("ok"),
        "version_exit": version["exit"],
        "policy_exit": policy["exit"],
        "policy_verdict": (policy["parsed"] or {}).get("verdict") if isinstance(policy["parsed"], dict) else None,
        "doctor_exit": doctor["exit"],
        "active_cache": active_fp,
    }, ensure_ascii=False, indent=2))
    return 0 if tree_check.get("ok") and version_ok and policy_ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
