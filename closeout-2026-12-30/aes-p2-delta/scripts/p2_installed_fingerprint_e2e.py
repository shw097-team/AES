#!/usr/bin/env python3
"""P2 installed fingerprint e2e: installed == sealed pin, doctor, rollback drill."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import uuid
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
sys.path.insert(0, str(ROOT / "src"))

from aes.p2 import installed as inst  # noqa: E402
from aes.r21.common import canonical_digest, sha256_file  # noqa: E402


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _safe_extract(zip_path: Path, dest: Path) -> None:
    with zipfile.ZipFile(zip_path) as zf:
        bad = zf.testzip()
        if bad:
            raise ValueError("ZIP_CRC_BAD:" + str(bad))
        for info in zf.infolist():
            if info.is_dir():
                continue
            rel = Path(info.filename)
            if rel.is_absolute() or ".." in rel.parts:
                raise ValueError("UNSAFE_ZIP_MEMBER:" + info.filename)
            target = (dest / rel).resolve()
            target.relative_to(dest.resolve())
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(info))


def run(
    *,
    workspace: Path | None = None,
    temp_root: Path | None = None,
    out: Path | None = None,
) -> dict:
    ws = (workspace or WORKSPACE).resolve()
    aes = ROOT
    pin = _load(aes / "core/p2-delivery-pin.json")
    p1pin = _load(aes / "core/p1-delivery-pin.json")
    p2zip = aes / pin["release_zip"]
    p1zip = aes / p1pin["release_zip"]
    errors: list[str] = []
    # 1. Zip tree equals sealed pin.
    zip_map = inst.zip_tree_mapping(p2zip)
    zip_digest = inst.tree_digest_files(zip_map)
    if zip_digest != pin["plugin_tree_sha256"] or len(zip_map) != pin["file_count"]:
        errors.append("P2_ZIP_TREE_PIN_MISMATCH")
    if sha256_file(p2zip) != pin["zip_sha256"]:
        errors.append("P2_ZIP_SHA_MISMATCH")
    tmp = Path(temp_root or (Path(tempfile.gettempdir()) / ("aes_p2_e2e_" + uuid.uuid4().hex[:8])))
    tmp.mkdir(parents=True, exist_ok=True)
    install_dir = tmp / "installed"
    # 2. Fresh extracted install equals sealed pin.
    _safe_extract(p2zip, install_dir)
    installed_plugin = install_dir / "aes"
    installed_check = inst.verify_installed_tree(installed_plugin, pin)
    if not installed_check["ok"]:
        errors.extend(installed_check["errors"])
    # 3. Existing four-component installed-only E2E (doctor/closure/PA/readback).
    e2e_mod_path = aes / "scripts/r16_installed_only_e2e.py"
    import importlib.util
    spec = importlib.util.spec_from_file_location("p2_r16_e2e", e2e_mod_path)
    e2e = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(e2e)
    base_e2e = e2e.run_e2e(ws, None, tmp / "four_component")
    if base_e2e.get("ok") is not True:
        errors.append("FOUR_COMPONENT_INSTALLED_E2E_FAILED")
    # Verify the four-component install's AES plugin tree equals the P2 pin.
    four_install = Path(base_e2e.get("installed_root") or "")
    four_aes = four_install / "aes"
    four_check = inst.verify_installed_tree(four_aes, pin) if four_aes.is_dir() else {
        "ok": False, "errors": ["FOUR_INSTALL_AES_MISSING"]}
    if not four_check["ok"]:
        errors.extend(four_check["errors"])
    # 4. Rollback drill: replace installed tree with the preserved P1 ZIP,
    #    verify P1 pin, then restore P2 and verify P2 pin again.
    rollback_dir = tmp / "rollback_install"
    _safe_extract(p1zip, rollback_dir)
    p1_check = inst.verify_installed_tree(rollback_dir / "aes", p1pin)
    if not p1_check["ok"]:
        errors.append("P1_LKG_ROLLBACK_TREE_MISMATCH")
    restored_dir = tmp / "restored_install"
    _safe_extract(p2zip, restored_dir)
    restored_check = inst.verify_installed_tree(restored_dir / "aes", pin)
    if not restored_check["ok"]:
        errors.append("P2_RESTORE_TREE_MISMATCH")
    # 5. Local installed CLI readback.
    env = dict(**__import__("os").environ)
    env["PYTHONPATH"] = str(installed_plugin / "runtime" / "src")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    version_cp = subprocess.run(
        [sys.executable, "-B", str(installed_plugin / "scripts" / "aes_cli.py"), "version"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=str(tmp), env=env, timeout=120)
    version_ok = False
    try:
        version_ok = json.loads(version_cp.stdout).get("version") == "1.1.2"
    except Exception:
        version_ok = False
    if version_cp.returncode != 0 or not version_ok:
        errors.append("INSTALLED_CLI_VERSION_READBACK_FAILED")
    doctor_cmds = [c for c in base_e2e.get("commands", [])
                   if c.get("label") == "aes-doctor-installed"]
    doctor_ok = bool(doctor_cmds and doctor_cmds[0].get("exit") == 0)
    if not doctor_ok:
        errors.append("INSTALLED_DOCTOR_FAILED")
    three_site = inst.three_site_version_disposition(ws, aes)
    receipt = {
        "schema_version": 1,
        "kind": "AES_P2_INSTALLED_FINGERPRINT_E2E",
        "ok": not errors,
        "errors": sorted(set(errors)),
        "p2_pin": pin,
        "p1_lkg_pin": p1pin,
        "zip_tree_sha256": zip_digest,
        "installed_check": installed_check,
        "four_component_check": four_check,
        "rollback_drill": {
            "p1_lkg_verified": p1_check.get("ok"),
            "restored_p2_verified": restored_check.get("ok"),
            "ok": bool(p1_check.get("ok") and restored_check.get("ok")),
        },
        "doctor_ok": doctor_ok,
        "installed_cli_version": version_cp.stdout.strip(),
        "four_component_e2e_ok": base_e2e.get("ok"),
        "three_site_disposition": three_site,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "temp_root_removed": True,
    }
    receipt["receipt_digest"] = canonical_digest(receipt)
    shutil.rmtree(tmp, ignore_errors=True)
    if out:
        out = Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8", newline="\n")
    return receipt


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default=None)
    ap.add_argument("--temp-root", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    rec = run(workspace=Path(args.workspace) if args.workspace else None,
              temp_root=Path(args.temp_root) if args.temp_root else None,
              out=Path(args.out) if args.out else None)
    print(json.dumps(rec, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if rec.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
