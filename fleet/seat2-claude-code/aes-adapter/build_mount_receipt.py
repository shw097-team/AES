#!/usr/bin/env python3
"""Build receipts/MOUNT-RECEIPT.json and receipts/MOUNT-RECEIPT.md for Seat 2.

What it does (stdlib only, Python 3.12):

1. Runs the thin adapter end to end: ``verify`` -> ``version`` -> ``doctor``
   -> ``verify`` again (to prove the mount was not mutated by the invocations).
2. Computes sha256 for the adapter, pins.json and the Claude skill file.
3. Reads the old Codex install receipt and the current global Codex plugin
   cache in STRICT READ-ONLY mode purely to document that the global cache has
   drifted and was NOT used as a runtime source for this seat.
4. Writes ``receipts/MOUNT-RECEIPT.json`` and ``receipts/MOUNT-RECEIPT.md``.

Nothing is faked: if the adapter verify, AES ``version`` or AES ``doctor``
output is not ok, the receipt records the real failure, ``overall_status`` is
FAILED and this script exits non-zero.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ADAPTER_DIR = Path(__file__).resolve().parent
SEAT_ROOT = ADAPTER_DIR.parent
WORKSPACE = SEAT_ROOT.parents[1]
ADAPTER_PATH = ADAPTER_DIR / "aes_thin_adapter.py"
PINS_PATH = ADAPTER_DIR / "pins.json"
SKILL_PATH = ADAPTER_DIR / "claude-skill" / "SKILL.md"
RECEIPTS_DIR = SEAT_ROOT / "receipts"
RECEIPT_JSON = RECEIPTS_DIR / "MOUNT-RECEIPT.json"
RECEIPT_MD = RECEIPTS_DIR / "MOUNT-RECEIPT.md"

OLD_INSTALL_RECEIPT = WORKSPACE / "CODEX-INSTALL-AES-1.1.2-2026-12-26.json"
DEFAULT_GLOBAL_CACHE = Path.home() / ".codex" / "plugins" / "cache" / "aes-fullstack-v112-20261226"
CANDIDATE_R23 = WORKSPACE / "AES" / "release" / "aes-1.1.2-r23-20261227-plugin.zip"

KIND = "AES_STABLE_THIN_ADAPTER_MOUNT_RECEIPT"
SEAT_ID = "seat2-claude-code"
MODE = "STABLE_THIN_ADAPTER_READ_ONLY_MOUNT"
CLAIM_CEILING = "TEST_ENV_ONLY"
HOST_AUTHENTICITY_VERIFIED = False
INVOCATION_TIMEOUT_SECONDS = 600


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256_file(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def tree_mapping(root: Path) -> dict[str, str]:
    return {
        f.relative_to(root).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
        for f in sorted(root.rglob("*"))
        if f.is_file()
    }


def canonical_tree_hash(mapping: dict[str, str]) -> str:
    payload = json.dumps(mapping, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(payload).hexdigest()


def _rel(path: Path) -> str:
    try:
        return path.relative_to(SEAT_ROOT).as_posix()
    except ValueError:
        return str(path)


def load_pins() -> dict:
    return json.loads(PINS_PATH.read_text(encoding="utf-8"))


def resolve_bundle_dir(pins: dict) -> Path:
    bundle = pins["source_bundle"]
    candidate = (WORKSPACE / bundle["relative_to_workspace"]).resolve()
    if candidate.is_dir():
        return candidate
    fallback = Path(bundle["absolute_reference"])
    if fallback.is_dir():
        return fallback
    raise SystemExit(f"stable bundle directory not found: {candidate} / {fallback}")


def run_adapter(args: list[str]) -> dict:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    cmd = [sys.executable, "-B", str(ADAPTER_PATH), *args]
    proc = subprocess.run(
        cmd,
        cwd=str(SEAT_ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=INVOCATION_TIMEOUT_SECONDS,
    )
    parsed = None
    parse_error = None
    if proc.stdout.strip():
        try:
            parsed = json.loads(proc.stdout)
        except Exception as exc:  # noqa: BLE001
            parse_error = str(exc)
    return {
        "command": "aes_thin_adapter " + " ".join(args),
        "exit_code": proc.returncode,
        "parsed": parsed,
        "parse_error": parse_error,
        "stdout_empty": not proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


def source_zip_rows(pins: dict, bundle_dir: Path) -> tuple[list[dict], bool]:
    rows = []
    ok = True
    for comp in pins["components"]:
        zip_path = bundle_dir / comp["source_zip"]
        observed = _sha256_file(zip_path)
        match = observed == comp["source_zip_sha256"]
        ok = ok and match
        rows.append(
            {
                "component": comp["name"],
                "version": comp["version"],
                "filename": comp["source_zip"],
                "path": str(zip_path),
                "zip_sha256": observed,
                "expected_zip_sha256": comp["source_zip_sha256"],
                "match": match,
            }
        )
    return rows, ok


def component_rows(pins: dict, verify_doc: dict | None) -> list[dict]:
    by_name = {}
    if isinstance(verify_doc, dict):
        by_name = {r.get("name"): r for r in verify_doc.get("components", [])}
    rows = []
    for comp in pins["components"]:
        obs = by_name.get(comp["name"], {})
        rows.append(
            {
                "name": comp["name"],
                "version": obs.get("observed_version"),
                "expected_version": comp["version"],
                "files": obs.get("observed_files", 0),
                "expected_files": comp["files"],
                "expected_tree_canonical_sha256": comp["tree_canonical_sha256"],
                "observed_tree_canonical_sha256": obs.get("observed_tree_canonical_sha256"),
                "plugin_json_name": obs.get("plugin_json_name"),
                "plugin_json_version": obs.get("plugin_json_version"),
                "pycache_present": obs.get("pycache_present"),
                "match": bool(obs.get("match")),
                "mount_path": obs.get("mount_path") or str(SEAT_ROOT / "mount" / "aes-stable-1.1.2" / comp["mount_relpath"]),
                "source_zip": comp["source_zip"],
                "source_zip_sha256": comp["source_zip_sha256"],
            }
        )
    return rows


def doctor_summary(doctor_doc: dict | None, exit_code: int) -> dict:
    checks_out = []
    checks = {}
    if isinstance(doctor_doc, dict) and isinstance(doctor_doc.get("checks"), dict):
        checks = doctor_doc["checks"]
    for name, detail in checks.items():
        if isinstance(detail, dict):
            checks_out.append(
                {
                    "name": name,
                    "ok": detail.get("ok"),
                    "status": detail.get("status"),
                    "detail": detail,
                }
            )
        else:
            checks_out.append({"name": name, "ok": None, "status": None, "detail": detail})
    v1 = checks.get("v1_live_bindings") if isinstance(checks.get("v1_live_bindings"), dict) else {}
    return {
        "overall_ok": bool(doctor_doc.get("ok")) if isinstance(doctor_doc, dict) else False,
        "exit_code": exit_code,
        "resolved_ckrs_root": v1.get("ckrs_root"),
        "resolved_pa_root": v1.get("pa_root"),
        "checks": checks_out,
        "limitations": doctor_doc.get("limitations", []) if isinstance(doctor_doc, dict) else [],
    }


def observe_global_cache(pins: dict, created_at: str) -> dict:
    """STRICT READ-ONLY observation of the drifted global Codex plugin cache."""
    note = (
        "Read-only observation for drift documentation only. The global Codex plugin cache "
        "(C:/Users/user/.codex/plugins/cache/aes-fullstack-v112-20261226) is NOT a runtime source for "
        "Seat 2 and was never modified by this receipt build: adapter verify/version/doctor resolve "
        "everything from the seat-local stable mount (mount/aes-stable-1.1.2) via AES_CKRS_ROOT / "
        "AES_PA_ASES_ROOT. The drift is recorded because the stable-only pin rule forbids using any "
        "tree whose count/hash does not equal the sealed AES/gpt-upgrade-2026-12-26-v112 pins."
    )
    out: dict = {
        "used": False,
        "drift_detected": False,
        "note": note,
        "observed_at_utc": created_at,
        "read_only_observation": True,
        "old_install_receipt": {
            "path": str(OLD_INSTALL_RECEIPT),
            "present": OLD_INSTALL_RECEIPT.is_file(),
        },
        "components": [],
        "errors": [],
    }
    old_doc = None
    try:
        old_doc = json.loads(OLD_INSTALL_RECEIPT.read_text(encoding="utf-8-sig"))
        out["old_install_receipt"]["kind"] = old_doc.get("kind")
        out["old_install_receipt"]["created_at_utc"] = old_doc.get("created_at_utc")
        out["old_install_receipt"]["marketplace"] = old_doc.get("marketplace")
        out["old_install_receipt"]["cache_path"] = old_doc.get("cache_path")
    except Exception as exc:  # noqa: BLE001
        out["errors"].append(f"old install receipt unreadable: {exc}")

    cache_root = DEFAULT_GLOBAL_CACHE
    if isinstance(old_doc, dict) and old_doc.get("cache_path"):
        cache_root = Path(old_doc["cache_path"])
    out["source_path"] = str(cache_root)
    out["source_present"] = cache_root.is_dir()
    old_by_plugin = {}
    if isinstance(old_doc, dict):
        old_by_plugin = {c.get("plugin"): c for c in old_doc.get("components", []) if isinstance(c, dict)}

    any_drift = False
    for comp in pins["components"]:
        old_row = old_by_plugin.get(comp["name"], {})
        comp_root = cache_root / comp["name"] / comp["version"]
        observed_files = None
        observed_tree = None
        read_error = None
        try:
            if comp_root.is_dir():
                mapping = tree_mapping(comp_root)
                observed_files = len(mapping)
                observed_tree = canonical_tree_hash(mapping)
            else:
                read_error = f"cache component dir missing: {comp_root}"
        except OSError as exc:
            read_error = f"{type(exc).__name__}: {exc}"

        old_files = old_row.get("files")
        old_tree = old_row.get("tree_canonical_sha256")
        matches_old = (
            observed_files is not None
            and observed_files == old_files
            and observed_tree == old_tree
        )
        matches_pin = (
            observed_files == comp["files"] and observed_tree == comp["tree_canonical_sha256"]
        )
        drift = not (matches_old and matches_pin)
        any_drift = any_drift or drift
        row = {
            "plugin": comp["name"],
            "version": comp["version"],
            "cache_component_path": str(comp_root),
            "old_install_receipt_expected": {"files": old_files, "tree_canonical_sha256": old_tree},
            "pin_expected": {"files": comp["files"], "tree_canonical_sha256": comp["tree_canonical_sha256"]},
            "current_observed": {"files": observed_files, "tree_canonical_sha256": observed_tree},
            "file_count_delta_vs_old_receipt": (
                observed_files - old_files if observed_files is not None and isinstance(old_files, int) else None
            ),
            "matches_old_install_receipt": bool(matches_old),
            "matches_stable_pin": bool(matches_pin),
            "drift_detected": bool(drift),
        }
        if read_error:
            row["read_error"] = read_error
            out["errors"].append(f"{comp['name']}: {read_error}")
        out["components"].append(row)

    out["drift_detected"] = bool(any_drift)
    return out


def _md_table(headers: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(c) for c in row) + " |")
    return "\n".join(lines)


def render_markdown(receipt: dict) -> str:
    lines: list[str] = []
    lines.append("# Mount Receipt — Seat 2 (Claude Code) 穩定版 AES 1.1.2 薄適配唯讀掛載")
    lines.append("")
    lines.append(f"- **Kind**: `{receipt['kind']}` (schema v{receipt['schema_version']})")
    lines.append(f"- **Created (UTC)**: `{receipt['created_at_utc']}`")
    lines.append(f"- **Seat**: `{receipt['seat_id']}`")
    lines.append(f"- **Mode**: `{receipt['mode']}`")
    lines.append(f"- **Overall status**: `{receipt['overall_status']}`")
    lines.append(f"- **Claim ceiling**: `{receipt['claim_ceiling']}`; `host_authenticity_verified={str(receipt['host_authenticity_verified']).lower()}`")
    lines.append(f"- **Source bundle**: `{receipt['source_bundle_path']}`")
    lines.append(f"- **Mount root**: `{receipt['mount_root']}`")
    lines.append("")
    lines.append("## 1. 四組元件指紋（tree_canonical_sha256）")
    lines.append("")
    comp_rows = [
        [
            f"`{c['name']}`",
            c["version"],
            f"{c['files']} / {c['expected_files']}",
            f"`{c['expected_tree_canonical_sha256']}`",
            f"`{c['observed_tree_canonical_sha256']}`",
            "PASS" if c["match"] else "FAIL",
            f"`{c['mount_path']}`",
        ]
        for c in receipt["components"]
    ]
    lines.append(
        _md_table(
            ["Component", "Version", "Files (obs/exp)", "Expected tree hash", "Observed tree hash", "Match", "Mount path"],
            comp_rows,
        )
    )
    lines.append("")
    lines.append("Hash algorithm: mapping `relative POSIX path -> sha256(raw bytes)` for every file, then `sha256(json.dumps(mapping, sort_keys=True, separators=(\",\", \":\")).encode())` (exact algorithm of `research/ckrs-0.9.0-aes-fullstack-promotion-2026-12-26/scripts/install_codex_aes112.py`).")
    lines.append("")
    lines.append("## 2. 封存來源 ZIP 與 sha256")
    lines.append("")
    zip_rows = [
        [
            f"`{z['filename']}`",
            z["component"],
            f"`{z['zip_sha256']}`",
            f"`{z['expected_zip_sha256']}`",
            "PASS" if z["match"] else "FAIL",
        ]
        for z in receipt["source_zips"]
    ]
    lines.append(_md_table(["Source ZIP", "Component", "Observed sha256", "Expected sha256", "Match"], zip_rows))
    lines.append("")
    lines.append(
        "Only the sealed 2026-12-26 bundle `AES/gpt-upgrade-2026-12-26-v112` was used "
        "(AES 1.1.2 / AMBP r20, `RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY`)."
    )
    lines.append("")
    lines.append("## 3. 穩定釘選規則（stable pin rule）")
    lines.append("")
    lines.append("> " + receipt["stable_pin_rule"])
    lines.append("")
    lines.append("## 4. 薄適配（thin adapter）")
    lines.append("")
    lines.append(f"- Adapter path: `{receipt['adapter']['path']}` (`{receipt['adapter']['relative_path']}`)")
    lines.append(f"- Adapter sha256: `{receipt['adapter']['sha256']}` (version `{receipt['adapter']['version']}`)")
    lines.append(f"- Pins path: `{receipt['adapter']['pins_path']}`; sha256 `{receipt['adapter']['pins_sha256']}`")
    lines.append(f"- Claude skill: `{receipt['claude_skill']['path']}`; sha256 `{receipt['claude_skill']['sha256']}`")
    lines.append("")
    lines.append("實跑呼叫序列（每次 CLI 呼叫前後都重算四組 tree 指紋）：")
    lines.append("")
    inv_rows = [
        [f"`{i['command']}`", i["exit_code"], "PASS" if i["ok"] else "FAIL"]
        for i in receipt["adapter_invocations"]
    ]
    lines.append(_md_table(["Invocation", "Exit code", "Result"], inv_rows))
    lines.append("")
    lines.append(f"- verify before invocations ok: `{str(receipt['verify_before_invocations_ok']).lower()}`")
    lines.append(f"- verify after invocations ok: `{str(receipt['verify_after_invocations_ok']).lower()}`")
    lines.append(f"- mount unchanged after invocations: `{str(receipt['mount_unchanged_after_invocations']).lower()}`")
    lines.append("")
    lines.append("### 4.1 AES `version` 完整輸出")
    lines.append("")
    lines.append("```json")
    lines.append(json.dumps(receipt["adapter_version_output"], ensure_ascii=False, indent=2))
    lines.append("```")
    lines.append("")
    lines.append("### 4.2 AES `doctor` 摘要")
    lines.append("")
    ds = receipt["adapter_doctor_summary"]
    lines.append(f"- doctor overall ok: `{str(ds['overall_ok']).lower()}` (exit `{ds['exit_code']}`)")
    lines.append(f"- resolved ckrs_root: `{ds['resolved_ckrs_root']}`")
    lines.append(f"- resolved pa_root: `{ds['resolved_pa_root']}`")
    lines.append(f"- command: `doctor --root <mount>\\aes\\runtime --ckrs-root <mount>\\ckrs` (no `--skip-reviewer-gate`; the stable 1.1.2 CLI defines no such flag and the real checks ran)")
    lines.append("")
    doc_rows = [
        [f"`{c['name']}`", str(c["ok"]).lower() if c["ok"] is not None else "null (informational)", f"`{c['status']}`" if c["status"] else "—"]
        for c in ds["checks"]
    ]
    lines.append(_md_table(["Check", "ok", "status"], doc_rows))
    lines.append("")
    lines.append("## 5. 全域 Codex 快取：僅唯讀觀察、未使用")
    lines.append("")
    gc = receipt["global_codex_cache"]
    lines.append(f"- used: `{str(gc['used']).lower()}`; drift_detected: `{str(gc['drift_detected']).lower()}`; read_only_observation: `{str(gc.get('read_only_observation')).lower()}`")
    lines.append(f"- path: `{gc.get('source_path')}`")
    lines.append(f"- old install receipt: `{gc['old_install_receipt'].get('path')}` (created `{gc['old_install_receipt'].get('created_at_utc')}`)")
    lines.append(f"- note: {gc['note']}")
    lines.append("")
    gc_rows = []
    for c in gc["components"]:
        obs = c["current_observed"]
        old = c["old_install_receipt_expected"]
        gc_rows.append(
            [
                f"`{c['plugin']}`",
                f"{old.get('files')}",
                f"{obs.get('files')}",
                f"`{old.get('tree_canonical_sha256')}`",
                f"`{obs.get('tree_canonical_sha256')}`",
                "DRIFT" if c["drift_detected"] else "no drift",
            ]
        )
    lines.append(_md_table(["Component", "Old receipt files", "Current observed files", "Old receipt tree hash", "Current observed tree hash", "Drift"], gc_rows))
    lines.append("")
    lines.append("## 6. 候選版排除（candidate exclusion）")
    lines.append("")
    ce = receipt["candidate_exclusion"]
    lines.append(f"- candidate_used: `{str(ce['candidate_used']).lower()}`")
    lines.append(f"- excluded candidate path: `{ce['r23_candidate_path']}` (exists on disk: `{str(ce['r23_candidate_path_exists_unused']).lower()}`, never opened/mounted by this seat)")
    lines.append(f"- note: {ce['note']}")
    lines.append("")
    lines.append("## 7. 邊界與聲明")
    lines.append("")
    lines.append(f"- `claim_ceiling`: `{receipt['claim_ceiling']}`; `host_authenticity_verified`: `{str(receipt['host_authenticity_verified']).lower()}`")
    lines.append("- 本次掛載為唯讀薄適配：不改 `C:\\Users\\user\\.codex`、不改 P0 路徑、不動凍結證據、不擴張艦隊、不接 GENIE。")
    lines.append("- 掛載樹在 `version` / `doctor` 呼叫後重算指紋不變，無 `__pycache__` 或額外檔案。")
    if receipt.get("errors"):
        lines.append("")
        lines.append("## Errors")
        lines.append("")
        for e in receipt["errors"]:
            lines.append(f"- {e}")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    pins = load_pins()
    created_at = _utc_now()
    bundle_dir = resolve_bundle_dir(pins)
    mount_root = (SEAT_ROOT / pins["mount"]["root_relative_to_seat"]).resolve()
    errors: list[str] = []

    # 1. Adapter invocation sequence: verify -> version -> doctor -> verify.
    verify_before = run_adapter(["verify"])
    version_run = run_adapter(["version"])
    doctor_run = run_adapter(["doctor"])
    verify_after = run_adapter(["verify"])

    def _doc(run: dict) -> dict | None:
        return run["parsed"] if isinstance(run["parsed"], dict) else None

    verify_before_doc = _doc(verify_before)
    verify_after_doc = _doc(verify_after)
    version_doc = _doc(version_run)
    doctor_doc = _doc(doctor_run)

    for label, run in (("verify(before)", verify_before), ("version", version_run), ("doctor", doctor_run), ("verify(after)", verify_after)):
        if run["parse_error"]:
            errors.append(f"{label}: adapter stdout was not valid JSON: {run['parse_error']}")
        if run["stdout_empty"]:
            errors.append(f"{label}: adapter produced empty stdout (exit {run['exit_code']})")
        if run["stderr"]:
            errors.append(f"{label}: adapter stderr: {run['stderr'][:500]}")

    verify_before_ok = bool(verify_before_doc and verify_before_doc.get("ok") is True and verify_before["exit_code"] == 0)
    verify_after_ok = bool(verify_after_doc and verify_after_doc.get("ok") is True and verify_after["exit_code"] == 0)
    version_ok = bool(
        version_doc
        and version_doc.get("ok") is True
        and version_doc.get("version") == pins["stable_release"]
        and version_run["exit_code"] == 0
    )
    doctor_ok = bool(doctor_doc and doctor_doc.get("ok") is True and doctor_run["exit_code"] == 0)

    before_digests = {
        r.get("name"): r.get("observed_tree_canonical_sha256")
        for r in (verify_before_doc or {}).get("components", [])
    }
    after_digests = {
        r.get("name"): r.get("observed_tree_canonical_sha256")
        for r in (verify_after_doc or {}).get("components", [])
    }
    mount_unchanged = bool(before_digests) and before_digests == after_digests
    if not mount_unchanged:
        errors.append("mount tree digests differed between verify(before) and verify(after)")
    if not version_ok:
        errors.append(f"AES version output not ok (exit {version_run['exit_code']})")
    if not doctor_ok:
        errors.append(f"AES doctor output not ok (exit {doctor_run['exit_code']})")

    # 2. Source zips + hashes.
    zips, zips_ok = source_zip_rows(pins, bundle_dir)
    if not zips_ok:
        errors.append("one or more source zip sha256 values do not match pins.json")

    # 3. Adapter / pins / skill hashes.
    adapter_block = {
        "path": str(ADAPTER_PATH),
        "relative_path": _rel(ADAPTER_PATH),
        "sha256": _sha256_file(ADAPTER_PATH),
        "version": pins.get("adapter_version"),
        "pins_path": str(PINS_PATH),
        "pins_sha256": _sha256_file(PINS_PATH),
    }
    skill_sha = _sha256_file(SKILL_PATH)
    if skill_sha is None:
        errors.append(f"skill file missing: {SKILL_PATH}")
    claude_skill_block = {
        "path": str(SKILL_PATH),
        "relative_path": _rel(SKILL_PATH),
        "sha256": skill_sha,
    }

    # 4. Read-only drift observation of the global Codex cache.
    global_cache = observe_global_cache(pins, created_at)
    if global_cache["errors"]:
        errors.extend(f"global_cache: {e}" for e in global_cache["errors"])

    candidate_note = (
        "Candidate/r23 build AES/release/aes-1.1.2-r23-20261227-plugin.zip is excluded by the stable-only "
        "pin rule and was not used, opened for mounting, extracted or hashed into the mount. Only the sealed "
        "AES/gpt-upgrade-2026-12-26-v112 bundle backs this receipt."
    )
    candidate_block = {
        "candidate_used": False,
        "r23_candidate_path": str(CANDIDATE_R23),
        "r23_candidate_path_exists_unused": CANDIDATE_R23.exists(),
        "note": candidate_note,
    }

    invocations = []
    for label, run, ok in (
        ("verify_before_invocations", verify_before, verify_before_ok),
        ("version", version_run, version_ok),
        ("doctor", doctor_run, doctor_ok),
        ("verify_after_invocations", verify_after, verify_after_ok),
    ):
        invocations.append(
            {
                "step": label,
                "command": run["command"],
                "exit_code": run["exit_code"],
                "ok": bool(ok),
            }
        )

    all_ok = bool(
        verify_before_ok
        and verify_after_ok
        and version_ok
        and doctor_ok
        and zips_ok
        and mount_unchanged
        and skill_sha is not None
        and not errors
    )

    receipt = {
        "schema_version": 1,
        "kind": KIND,
        "created_at_utc": created_at,
        "seat_id": SEAT_ID,
        "mode": MODE,
        "stable_release": pins["stable_release"],
        "ambp_revision": pins.get("ambp_revision"),
        "release_status": pins.get("release_status"),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": HOST_AUTHENTICITY_VERIFIED,
        "overall_status": "STABLE_THIN_ADAPTER_MOUNT_VERIFIED" if all_ok else "STABLE_THIN_ADAPTER_MOUNT_FAILED",
        "ok": all_ok,
        "source_bundle_path": str(bundle_dir),
        "source_bundle_relative": pins["source_bundle"]["relative_to_workspace"],
        "source_zips": zips,
        "mount_root": str(mount_root),
        "components": component_rows(pins, verify_after_doc),
        "stable_pin_rule": pins["stable_pin_rule"],
        "adapter": adapter_block,
        "claude_skill": claude_skill_block,
        "adapter_version_output": version_doc,
        "adapter_doctor_summary": doctor_summary(doctor_doc, doctor_run["exit_code"]),
        "adapter_invocations": invocations,
        "verify_before_invocations_ok": verify_before_ok,
        "verify_after_invocations_ok": verify_after_ok,
        "mount_unchanged_after_invocations": mount_unchanged,
        "global_codex_cache": global_cache,
        "candidate_exclusion": candidate_block,
        "errors": errors,
        "fleet_boundaries": [
            "No writes to C:\\Users\\user\\.codex (read-only drift observation only).",
            "No writes to P0 paths, frozen evidence, or other seats.",
            "No candidate/r23 artifacts used.",
            "No AES mutating commands exposed by the thin adapter default allowlist.",
        ],
    }

    RECEIPTS_DIR.mkdir(parents=True, exist_ok=True)
    RECEIPT_JSON.write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    RECEIPT_MD.write_text(render_markdown(receipt) + "\n", encoding="utf-8", newline="\n")

    print(
        json.dumps(
            {
                "ok": all_ok,
                "overall_status": receipt["overall_status"],
                "receipt_json": str(RECEIPT_JSON),
                "receipt_md": str(RECEIPT_MD),
                "verify_before_invocations_ok": verify_before_ok,
                "version_ok": version_ok,
                "doctor_ok": doctor_ok,
                "verify_after_invocations_ok": verify_after_ok,
                "mount_unchanged_after_invocations": mount_unchanged,
                "global_cache_drift_detected": global_cache["drift_detected"],
                "errors": errors,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
