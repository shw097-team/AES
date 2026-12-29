"""Ticket 60 acceptance (d)(e): installed-cache doctor/version, fresh-session smoke,
and installed-path repair harness synthetic admit-repair trip proof."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    CACHE, CB01, CLAIM_CEILING, HOST_AUTHENTICITY_VERIFIED, ROOM, WS, ZIP_CB01,
    component_fingerprint, read_json, sha256_file, utc_now, write_json, zip_mapping,
)

SMOKE = ROOM / "fresh-session-smoke"
DV = ROOM / "aes-doctor-version"
AES_CACHE = CACHE / "aes" / "1.1.2"
AES_CLI = AES_CACHE / "scripts" / "aes_cli.py"
HARNESS = AES_CACHE / "scripts" / "work_order_repair_harness.py"
RUNTIME_SRC = AES_CACHE / "runtime" / "src"
CKRS_ROOT = CACHE / "ckrs" / "0.9.0"
PA_ROOT = CACHE / "pa-ases-blueprint-compiler" / "0.6.1" / "src"


def _env_cache_only() -> dict:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    env.pop("PYTHONPATH", None)
    for k in ("CKRS_PLUGIN_ROOT", "CKRS_HOME", "PA_ASES_ROOT", "PA_ASES_HOME"):
        env.pop(k, None)
    env["AES_CKRS_ROOT"] = str(CKRS_ROOT)
    env["AES_PA_ASES_ROOT"] = str(PA_ROOT)
    return env


def _env_harness_cache_pythonpath() -> dict:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    env["PYTHONPATH"] = str(RUNTIME_SRC)
    for k in ("CKRS_PLUGIN_ROOT", "CKRS_HOME", "PA_ASES_ROOT", "PA_ASES_HOME"):
        env.pop(k, None)
    return env


def _run(argv: list[str], cwd: Path, env: dict, out: Path, err: Path, exitf: Path) -> int:
    proc = subprocess.run(argv, cwd=str(cwd), env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=600)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(proc.stdout, encoding="utf-8", newline="\n")
    err.write_text(proc.stderr, encoding="utf-8", newline="\n")
    exitf.write_text(str(proc.returncode), encoding="ascii")
    return proc.returncode


def _rm_room_child(path: Path) -> None:
    resolved = path.resolve()
    room = ROOM.resolve()
    if resolved != room and room not in resolved.parents:
        raise SystemExit("unsafe path " + str(resolved))
    if resolved.exists():
        shutil.rmtree(resolved)


def main() -> int:
    errors: list[str] = []
    created = utc_now()
    py = sys.executable

    # ---------- (d) installed cache AES CLI version/doctor ----------
    env = _env_cache_only()
    rc_ver = _run([py, "-B", str(AES_CLI), "version"], WS, env,
                  DV / "version.stdout.txt", DV / "version.stderr.txt", DV / "version.exit.txt")
    ver = read_json(DV / "version.stdout.txt")
    rc_doc = _run([py, "-B", str(AES_CLI), "doctor", "--root", str(AES_CACHE / "runtime"),
                   "--ckrs-root", str(CKRS_ROOT)], WS, env,
                  DV / "doctor.stdout.txt", DV / "doctor.stderr.txt", DV / "doctor.exit.txt")
    doc = read_json(DV / "doctor.stdout.txt")
    v1 = doc.get("checks", {}).get("v1_live_bindings", {})
    doc_ok = (
        rc_doc == 0 and doc.get("ok") is True
        and doc.get("checks", {}).get("ckrs_live_binding", {}).get("ok") is True
        and v1.get("ok") is True
        and str(v1.get("ckrs_root", "")).lower().startswith(str(CACHE).lower())
        and str(v1.get("pa_root", "")).lower().startswith(str(CACHE).lower())
    )
    ver_ok = rc_ver == 0 and ver.get("ok") is True and str(ver.get("version")) == "1.1.2"
    if not ver_ok:
        errors.append("INSTALLED_AES_VERSION_NOT_OK")
    if not doc_ok:
        errors.append("INSTALLED_AES_DOCTOR_NOT_OK")

    # installed-cache read-only p2 examples
    rc_ex = _run([py, "-B", str(AES_CLI), "p2", "examples", "--format", "json"], WS, env,
                 SMOKE / "aes-p2-examples.stdout.txt", SMOKE / "aes-p2-examples.stderr.txt",
                 SMOKE / "aes-p2-examples.exit.txt")
    ex_doc = read_json(SMOKE / "aes-p2-examples.stdout.txt")
    examples_ok = rc_ex == 0 and ex_doc.get("ok") is True
    if not examples_ok:
        errors.append("INSTALLED_AES_P2_EXAMPLES_NOT_OK")

    # ---------- (e) fresh-session (new process) codex checks ----------
    codex_env = dict(os.environ)
    codex_env["PYTHONDONTWRITEBYTECODE"] = "1"
    rc_pl = _run(["codex", "plugin", "list", "--json", "--marketplace", "aes-fullstack-v112-20261226"],
                 WS, codex_env, SMOKE / "codex-plugin-list.stdout.txt",
                 SMOKE / "codex-plugin-list.stderr.txt", SMOKE / "codex-plugin-list.exit.txt")
    pl = read_json(SMOKE / "codex-plugin-list.stdout.txt")
    pl_ok = rc_pl == 0 and all(
        any(p.get("name") == n and p.get("installed") is True and p.get("enabled") is True
            for p in pl.get("installed", []))
        for n in ("aes", "ckrs", "pa-ases-blueprint-compiler", "pa-ases-fde-stack")
    )
    if not pl_ok:
        errors.append("FRESH_CODEX_PLUGIN_LIST_NOT_ALL_INSTALLED_ENABLED")

    rc_pi = _run(["codex", "debug", "prompt-input"], WS, codex_env,
                 SMOKE / "codex-debug-prompt-input.stdout.txt",
                 SMOKE / "codex-debug-prompt-input.stderr.txt",
                 SMOKE / "codex-debug-prompt-input.exit.txt")
    pi_text = (SMOKE / "codex-debug-prompt-input.stdout.txt").read_text(encoding="utf-8", errors="replace")
    markers = {
        "aes_workflow_skill": "aes:aes-workflow" in pi_text,
        "aes_skill_path_under_cache": ("aes-fullstack-v112-20261226" in pi_text and "aes-workflow" in pi_text),
        "ckrs_knowledge_search": "ckrs:knowledge-search" in pi_text,
        "ckrs_path_under_cache": ("ckrs/0.9.0/skills" in pi_text or "ckrs\\0.9.0\\skills" in pi_text),
        "pa_ases_blueprint_compiler_skill": "pa-ases-blueprint-compiler:blueprint-compile" in pi_text,
        "pa_ases_fde_stack_skill": "pa-ases-fde-stack:fde-assure" in pi_text,
        "plugin_cache_root_present": "cache/aes-fullstack-v112-20261226" in pi_text
                                      or "cache\\aes-fullstack-v112-20261226" in pi_text,
    }
    prompt_input_ok = rc_pi == 0 and all(markers.values())
    if not prompt_input_ok:
        errors.append("FRESH_PROMPT_INPUT_PLUGIN_MARKERS_INCOMPLETE")

    # ---------- (e) installed-path repair harness synthetic trip proof ----------
    smoke_wo_root = SMOKE / "installed-repair-harness"
    wo = smoke_wo_root / "wo-synthetic-installed-cb01"
    _rm_room_child(smoke_wo_root)
    (wo / "findings").mkdir(parents=True)
    (wo / "rounds").mkdir(parents=True)
    (wo / "applied").mkdir(parents=True)
    (wo / "admission-results").mkdir(parents=True)

    harness_sha = sha256_file(HARNESS)
    zip_map = zip_mapping(ZIP_CB01, "aes/")
    harness_sha_in_zip = zip_map.get("scripts/work_order_repair_harness.py")
    harness_is_installed_tree = (
        str(HARNESS.resolve()).lower().startswith(str(CACHE.resolve()).lower())
        and harness_sha == harness_sha_in_zip
    )
    if not harness_is_installed_tree:
        errors.append("HARNESS_NOT_INSTALLED_TREE")

    # Module resolution probe: prove imported aes package is the installed cache tree.
    probe_code = (
        "import json, aes, aes.p2.circuit_breaker as cb, aes.p2.repair_harness as h;"
        "print(json.dumps({'aes_file': aes.__file__, 'circuit_breaker_file': cb.__file__,"
        " 'repair_harness_file': h.__file__}))"
    )
    rc_probe = _run([py, "-B", "-c", probe_code], wo, _env_harness_cache_pythonpath(),
                    smoke_wo_root / "installed-module-probe.json",
                    smoke_wo_root / "installed-module-probe.stderr.txt",
                    smoke_wo_root / "installed-module-probe.exit.txt")
    probe = read_json(smoke_wo_root / "installed-module-probe.json")
    probe_ok = rc_probe == 0 and all(
        str(v).lower().startswith(str(RUNTIME_SRC.resolve()).lower()) and
        str(v).lower().startswith(str(CACHE.resolve()).lower())
        for k, v in probe.items()
    )
    if not probe_ok:
        errors.append("INSTALLED_MODULE_PROBE_NOT_CACHE_TREE")

    (wo / "WORK-ORDER.json").write_text(json.dumps({
        "schema_version": 1,
        "kind": "AES_INSTALL_REFRESH_SYNTHETIC_WORK_ORDER",
        "work_order": "WO-T60-INSTALLED-SMOKE-001",
        "ticket": "AES-INSTALL-REFRESH-2026-12-30-CB01",
        "purpose": "prove cb01 circuit-breaker checkpoint exists and trips from the INSTALLED cache harness",
        "claim_ceiling": "TEST_ENV_ONLY",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    finding = {
        "blocking_id": "B-05",
        "invariant_id": "INV-T60-INSTALLED-TRIP-SMOKE",
        "rule_id": "RULE-T60-INSTALLED-TRIP-SMOKE",
        "control_point": "claim_gate.validate_claim",
        "failure_mode": "FAIL_OPEN_TARGET_DETECTION",
        "family_name": "t60-installed-cb01-synthetic-family",
        "mechanism_root_cause_named": False,
        "message": "synthetic finding for installed circuit-breaker checkpoint proof (wording ignored)",
    }
    finding_file = wo / "findings" / "f1.json"
    finding_file.write_text(json.dumps(finding, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    def harness(step: str, *args: str) -> tuple[int, dict | None, Path]:
        log_dir = smoke_wo_root / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        out = log_dir / f"{step}.stdout.txt"
        err = log_dir / f"{step}.stderr.txt"
        exf = log_dir / f"{step}.exit.txt"
        rc = _run([py, "-B", str(HARNESS), *args], wo, _env_harness_cache_pythonpath(), out, err, exf)
        try:
            parsed = json.loads(out.read_text(encoding="utf-8"))
        except Exception:
            parsed = None
        return rc, parsed, out

    env_harness = _env_harness_cache_pythonpath()

    def record_round(round_id: str, kind: str) -> dict:
        rp = wo / "rounds" / f"{round_id}.json"
        rp.write_text(json.dumps({
            "blocking_findings": [finding], "blocking_total": 1, "repair_kind_before": kind,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        rc, doc, out = harness(
            f"record-{round_id}", "record-round",
            "--work-order-dir", str(wo), "--round-id", round_id,
            "--work-order-id", "WO-T60-INSTALLED-SMOKE-001",
            "--ticket-id", "AES-INSTALL-REFRESH-2026-12-30-CB01",
            "--findings", str(rp),
        )
        return {"round_id": round_id, "exit": rc, "ok": bool(doc and doc.get("ok")), "log": str(out)}

    rounds = []
    rounds.append(record_round("R1", "INITIAL"))

    # First INSTANCE admission at 1 round: expected allowed (healthy baseline).
    rc_allow, allow_doc, allow_log = harness(
        "admit-allow-1", "admit-repair",
        "--work-order-dir", str(wo), "--blocking-id", "B-05",
        "--finding", str(finding_file), "--strategy-class", "INSTANCE",
        "--action-id", "smoke-instance-allow-1",
        "--repair-target", "applied/allow-1.txt", "--repair-content", "allowed synthetic patch",
        "--out", "admission-results/allow-1.json",
    )
    allow_ok = (
        rc_allow == 0 and allow_doc is not None and allow_doc.get("admission_allowed") is True
        and allow_doc.get("action_executed") is True
        and (wo / "applied" / "allow-1.txt").is_file()
    )
    if not allow_ok:
        errors.append("INSTALLED_HARNESS_ALLOW_PATH_NOT_OK")

    # Add rounds R2 and R3 (same blocking + same family) then request INSTANCE repair: must trip.
    rounds.append(record_round("R2", "INSTANCE"))
    rounds.append(record_round("R3", "INSTANCE"))
    rc_deny, deny_doc, deny_log = harness(
        "admit-deny-trip", "admit-repair",
        "--work-order-dir", str(wo), "--blocking-id", "B-05",
        "--finding", str(finding_file), "--strategy-class", "INSTANCE",
        "--action-id", "smoke-instance-deny-trip",
        "--repair-target", "applied/should-not-be-written.txt",
        "--repair-content", "SHOULD NOT BE APPLIED",
        "--out", "admission-results/deny-trip.json",
    )
    adm = (deny_doc or {}).get("admission", {})
    trip_rel = adm.get("trip_event_path")
    trip_abs = wo / trip_rel if trip_rel else None
    trip_doc = read_json(trip_abs) if trip_abs and trip_abs.is_file() else None
    ev_rel = adm.get("evidence_bundle_path")
    ev_abs = wo / ev_rel if ev_rel else None
    deny_ok = (
        rc_deny == 3 and deny_doc is not None and deny_doc.get("ok") is False
        and deny_doc.get("admission_allowed") is False
        and deny_doc.get("action_executed") is False
        and adm.get("code") == "CIRCUIT_BREAKER_TRIPPED"
        and adm.get("state_mode") == "TRIPPED"
        and adm.get("instance_repair_frozen") is True
        and "SAME_BLOCKING_ID_GE_3_ROUNDS" in (adm.get("reasons") or [])
        and not (wo / "applied" / "should-not-be-written.txt").exists()
        and bool(trip_abs and trip_abs.is_file())
        and bool(ev_abs and ev_abs.is_file())
    )
    if not deny_ok:
        errors.append("INSTALLED_HARNESS_TRIP_PATH_NOT_OK")

    rc_ins, ins_doc, ins_log = harness("inspect-after-trip", "inspect", "--work-order-dir", str(wo))
    state_file = wo / "circuit-breaker" / "state.json"
    state_doc = read_json(state_file) if state_file.is_file() else {}

    # Cache tree must be unchanged after all installed invocations (no pycache writes).
    fp_after = component_fingerprint(AES_CACHE)
    cache_unchanged = (
        fp_after["files"] == CB01["files"]
        and fp_after["tree_digest_files"] == CB01["sealed_tree_sha256"]
        and fp_after["plugin_json_buildRevision"] == CB01["build_revision"]
        and not fp_after["has_bytecode_or_cache"]
    )
    if not cache_unchanged:
        errors.append("INSTALLED_CACHE_CHANGED_AFTER_SMOKE")

    trip_receipt = {
        "schema_version": 1,
        "kind": "AES_INSTALL_REFRESH_CB01_INSTALLED_CIRCUIT_BREAKER_TRIP",
        "ticket": "AES-INSTALL-REFRESH-2026-12-30-CB01",
        "created_at_utc": created,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": HOST_AUTHENTICITY_VERIFIED,
        "ok": bool(harness_is_installed_tree and probe_ok and allow_ok and deny_ok),
        "installed_harness_path": str(HARNESS),
        "installed_harness_sha256": harness_sha,
        "zip_member_scripts_work_order_repair_harness_sha256": harness_sha_in_zip,
        "harness_is_installed_tree_not_workspace": harness_is_installed_tree,
        "module_probe": probe,
        "module_probe_ok": probe_ok,
        "work_order_dir": str(wo),
        "rounds": rounds,
        "allow_path": {
            "exit": rc_allow,
            "admission_allowed": (allow_doc or {}).get("admission_allowed"),
            "action_executed": (allow_doc or {}).get("action_executed"),
            "ok": allow_ok,
            "log": str(allow_log),
        },
        "trip_path": {
            "exit": rc_deny,
            "admission_allowed": (deny_doc or {}).get("admission_allowed"),
            "action_executed": (deny_doc or {}).get("action_executed"),
            "code": adm.get("code"),
            "state_mode": adm.get("state_mode"),
            "instance_repair_frozen": adm.get("instance_repair_frozen"),
            "reasons": adm.get("reasons"),
            "counts": adm.get("counts"),
            "trip_event_path": str(trip_abs) if trip_abs else None,
            "trip_event_sha256": sha256_file(trip_abs) if trip_abs and trip_abs.is_file() else None,
            "trip_event": trip_doc,
            "evidence_bundle_path": str(ev_abs) if ev_abs else None,
            "evidence_bundle_sha256": sha256_file(ev_abs) if ev_abs and ev_abs.is_file() else None,
            "blocked_action_marker_exists": (wo / "applied" / "should-not-be-written.txt").exists(),
            "ok": deny_ok,
            "log": str(deny_log),
        },
        "inspect_exit": rc_ins,
        "inspect_ok": bool(ins_doc and ins_doc.get("ok") is not False),
        "state_mode_after": state_doc.get("mode"),
        "state_sha256": sha256_file(state_file) if state_file.is_file() else None,
        "installed_cache_unchanged_after_smoke": cache_unchanged,
    }
    write_json(ROOM / "INSTALLED-CIRCUIT-BREAKER-TRIP.json", trip_receipt)

    smoke = {
        "schema_version": 1,
        "kind": "AES_INSTALL_REFRESH_CB01_FRESH_SESSION_SMOKE",
        "ticket": "AES-INSTALL-REFRESH-2026-12-30-CB01",
        "created_at_utc": created,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": HOST_AUTHENTICITY_VERIFIED,
        "ok": not errors,
        "errors": errors,
        "installed_aes_cli": str(AES_CLI),
        "installed_cache_aes": str(AES_CACHE),
        "aes_version": {"exit": rc_ver, "ok": ver_ok, "output": ver},
        "aes_doctor": {
            "exit": rc_doc, "ok": doc_ok, "overall_ok": doc.get("ok"),
            "checks_ok": {k: (v or {}).get("ok") for k, v in doc.get("checks", {}).items()},
            "v1_live_bindings": v1,
        },
        "aes_p2_examples": {"exit": rc_ex, "ok": examples_ok},
        "codex_plugin_list_fresh": {"exit": rc_pl, "ok": pl_ok},
        "codex_debug_prompt_input": {
            "exit": rc_pi, "ok": prompt_input_ok, "markers": markers,
            "note": "new process; codex debug prompt-input renders model-visible prompt input as JSON without calling a model API",
        },
        "installed_repair_harness_trip_ref": "evidence/install-refresh-2026-12-30-cb01/INSTALLED-CIRCUIT-BREAKER-TRIP.json",
        "installed_repair_harness_trip_ok": trip_receipt["ok"],
        "installed_cache_unchanged_after_smoke": cache_unchanged,
    }
    write_json(ROOM / "FRESH-SESSION-SMOKE.json", smoke)
    # clean probe files created during exploration (not part of receipt chain)
    for stale in ("probe-prompt-input.out", "probe-prompt-input.err"):
        p = SMOKE / stale
        if p.exists():
            p.unlink()
    print("SMOKE_OK=" + str(smoke["ok"]) + " TRIP_OK=" + str(trip_receipt["ok"]) + " errors=" + ",".join(errors))
    print("aes_version_ok=" + str(ver_ok) + " aes_doctor_ok=" + str(doc_ok) + " examples_ok=" + str(examples_ok))
    print("codex_plugin_list_ok=" + str(pl_ok) + " prompt_input_ok=" + str(prompt_input_ok) + " markers=" + json.dumps(markers))
    print("harness_installed_tree=" + str(harness_is_installed_tree) + " probe_ok=" + str(probe_ok) + " allow_ok=" + str(allow_ok) + " deny_ok=" + str(deny_ok))
    print("deny_exit=" + str(rc_deny) + " code=" + str(adm.get("code")) + " reasons=" + str(adm.get("reasons")) + " state_mode=" + str(adm.get("state_mode")))
    print("cache_unchanged_after_smoke=" + str(cache_unchanged))
    return 0 if smoke["ok"] and trip_receipt["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
