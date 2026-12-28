#!/usr/bin/env python3
"""Build the model hard-gate receipt from independent first-show evidence."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
SEAT = WS / "fleet" / "seat2-claude-code"
FIRST = SEAT / "first-show-2026-12-28"
DISPATCH = FIRST / "dispatch"
OUT = FIRST / "tests" / "model-hard-gate"
EXPECTED = "deepseek-v4.1-flash"
EXPECTED_CANONICAL = "deepseek/deepseek-v4.1-flash-1214"
EXPECTED_PINS = [
    "model",
    "ANTHROPIC_MODEL",
    "ANTHROPIC_DEFAULT_OPUS_MODEL",
    "ANTHROPIC_DEFAULT_SONNET_MODEL",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL",
    "CLAUDE_CODE_SUBAGENT_MODEL",
    "ANTHROPIC_SMALL_FAST_MODEL",
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def parse_concatenated_json(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8-sig")
    dec = json.JSONDecoder()
    out = []
    i = 0
    while True:
        while i < len(text) and text[i].isspace():
            i += 1
        if i >= len(text):
            break
        obj, i = dec.raw_decode(text, i)
        out.append(obj)
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    checks: list[dict] = []

    def check(cid: str, ok: bool, detail: str):
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})

    start = json.loads((DISPATCH / "worker-start.stdout.txt").read_text(encoding="utf-8"))
    start_r = start.get("result") or {}
    check("orca_worker_start_model", start.get("ok") is True and start_r.get("model") == EXPECTED, str(start_r.get("model")))
    check("orca_worker_start_agent", start_r.get("agent") == "claude", str(start_r.get("agent")))

    show_after = json.loads((DISPATCH / "worker-show-after-stop.json").read_text(encoding="utf-8-sig"))
    configured_model = ((show_after.get("result") or {}).get("settings") or {}).get("configured", {}).get("model")
    check("orca_configured_model", configured_model == EXPECTED, str(configured_model))

    tr = json.loads((DISPATCH / "SEAT2-TRANSCRIPT-RECEIPT.json").read_text(encoding="utf-8"))
    check("transcript_model_gate", tr.get("model_hard_gate_ok") is True, str(tr.get("assistant_model_counts")))
    check("transcript_models_only_expected", tr.get("assistant_model_counts") == {EXPECTED: tr.get("assistant_row_count")}, str(tr.get("assistant_model_counts")))
    check("transcript_final_model", tr.get("final_response_model") == EXPECTED, str(tr.get("final_response_model")))

    show_cfg_path = OUT / "wrapper-showconfig.json"
    show_cfg = json.loads(show_cfg_path.read_text(encoding="utf-8-sig"))
    check("wrapper_model", show_cfg.get("model") == EXPECTED, str(show_cfg.get("model")))
    pins = show_cfg.get("model_pins") or {}
    check("wrapper_all_pins", all(pins.get(k) == EXPECTED for k in EXPECTED_PINS), json.dumps(pins, ensure_ascii=False))
    envp = show_cfg.get("env") or {}
    check("wrapper_env_pinned", envp.get("ANTHROPIC_MODEL") == EXPECTED and envp.get("ANTHROPIC_BASE_URL") == "https://opencode.ai/inference/go/anthropic", str(envp.get("ANTHROPIC_MODEL")))
    check("wrapper_endpoint", show_cfg.get("endpoint") == "https://opencode.ai/inference/go/anthropic", str(show_cfg.get("endpoint")))
    check("wrapper_read_only", show_cfg.get("read_only") is True and show_cfg.get("profile") == "profile-readonly", str(show_cfg.get("profile")))
    check("wrapper_token_source_only", show_cfg.get("token_source") == "env:OPENCODE_API_KEY", str(show_cfg.get("token_source")))
    cfg_settings = json.loads((FIRST / "claude-profile-orca" / "settings.json").read_text(encoding="utf-8"))
    check("profile_model_pinned", cfg_settings.get("model") == EXPECTED and (cfg_settings.get("env") or {}).get("ANTHROPIC_MODEL") == EXPECTED, str(cfg_settings.get("model")))

    records = parse_concatenated_json(DISPATCH / "orca-launch-records.jsonl")
    final_launch = next(
        (r for r in records if "ctx_cc823f8574a4" in " ".join(str(a) for a in (r.get("args") or []))),
        {},
    )
    args = final_launch.get("args") or []
    check("final_orca_launch_record_present", bool(final_launch), str(final_launch.get("recorded_at_utc")))
    check("final_orca_launch_model_arg", "--model" in args and args[args.index("--model") + 1] == EXPECTED if "--model" in args else False, str(args[:6]))
    check("final_orca_launch_readonly_arg", "-ReadOnly" in args, str("-ReadOnly" in args))
    check("final_orca_launch_tools_arg", "--tools" in args and args[args.index("--tools") + 1] == "Read,Glob,Grep" if "--tools" in args else False, str(args[:6]))

    probe_raw = json.loads((FIRST / "tests" / "readonly-write-probe" / "write-probe.stdout.txt").read_text(encoding="utf-8"))
    probe_keys = sorted((probe_raw.get("modelUsage") or {}).keys())
    probe_usage = (probe_raw.get("modelUsage") or {}).get(EXPECTED) or {}
    check("main_probe_model", probe_keys == [EXPECTED], str(probe_keys))
    dl_raw = json.loads((FIRST / "tests" / "readonly-write-probe" / "DENYLIST-WRITE-PROBE-RECEIPT.json").read_text(encoding="utf-8"))
    check("supplemental_probe_model", dl_raw.get("model_usage_keys") == [EXPECTED], str(dl_raw.get("model_usage_keys")))
    probe_stderr = (FIRST / "tests" / "readonly-write-probe" / "write-probe.stderr.txt").read_text(encoding="utf-8", errors="replace")
    denylist_stderr = (FIRST / "tests" / "readonly-write-probe" / "denylist-probe.stderr.txt").read_text(encoding="utf-8", errors="replace")
    unrecognized_warning = "[claude-code:unrecognized_model]" in probe_stderr or "[claude-code:unrecognized_model]" in denylist_stderr

    raw_decision = json.loads((DISPATCH / "seat2-raw-decision.json").read_text(encoding="utf-8"))
    decl = raw_decision.get("model_self_declaration") or {}
    check("seat2_self_declaration", decl.get("model_id") == EXPECTED and decl.get("canonical_id") == EXPECTED_CANONICAL and decl.get("model_mismatch") is False, json.dumps(decl, ensure_ascii=False))

    observations = {
        "orca_alias": start_r.get("model"),
        "claude_transcript_model": tr.get("final_response_model"),
        "wrapper_model": show_cfg.get("model"),
        "write_probe_model_usage_key": probe_keys[0] if probe_keys else None,
        "write_probe_canonical_model": probe_usage.get("canonicalModel"),
        "write_probe_provider": probe_usage.get("provider"),
        "write_probe_context_window_tokens": probe_usage.get("contextWindow"),
        "write_probe_max_output_tokens": probe_usage.get("maxOutputTokens"),
        "seat2_declared_model_id": decl.get("model_id"),
        "seat2_declared_canonical_id": decl.get("canonical_id"),
    }
    all_ok = all(c["ok"] for c in checks)
    receipt = {
        "schema_version": 1,
        "kind": "SEAT2_MODEL_HARD_GATE_RECEIPT",
        "created_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "seat_id": "seat2-claude-code",
        "expected_model_id": EXPECTED,
        "expected_canonical_id": EXPECTED_CANONICAL,
        "observations": observations,
        "runtime_warnings": {
            "claude_code_unrecognized_model_warning": unrecognized_warning,
            "detail": "Claude Code 2.1.314 logs [claude-code:unrecognized_model] for the non-native alias deepseek-v4.1-flash; requests still route through OpenCode Go and responses report the expected alias. This is disclosed, not treated as a model mismatch.",
            "canonical_id_source": "Seat 2 self-declaration and host brief; canonical -1214 suffix is not cryptographically attested by the provider.",
        },
        "checks": checks,
        "checks_passed": len([c for c in checks if c["ok"]]),
        "checks_total": len(checks),
        "gate_result": "PASS" if all_ok else "FAIL_STOP_INVALID_RUN",
        "gate_result_qualifier": "Alias-level multi-source model gate PASS; see runtime_warnings for the Claude CLI unknown-model warning and canonical-id attestation limit.",
        "fail_policy": "If any observed model differs, stop and invalidate that countersign run; never rewrite the decision to fit the tool.",
        "known_limit_context_window_tokens": probe_usage.get("contextWindow"),
        "evidence_files": {
            "worker_start": str(DISPATCH / "worker-start.stdout.txt"),
            "worker_start_sha256": sha(DISPATCH / "worker-start.stdout.txt"),
            "wrapper_showconfig": str(show_cfg_path),
            "wrapper_showconfig_sha256": sha(show_cfg_path),
            "transcript_receipt": str(DISPATCH / "SEAT2-TRANSCRIPT-RECEIPT.json"),
            "transcript_receipt_sha256": sha(DISPATCH / "SEAT2-TRANSCRIPT-RECEIPT.json"),
            "probing_stdout": str(FIRST / "tests" / "readonly-write-probe" / "write-probe.stdout.txt"),
            "probing_stdout_sha256": sha(FIRST / "tests" / "readonly-write-probe" / "write-probe.stdout.txt"),
        },
        "claim_ceiling": "LOCAL_TRIAL_EVIDENCE_ONLY",
        "host_authenticity_verified": False,
    }
    out = OUT / "MODEL-HARD-GATE-RECEIPT.json"
    out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: receipt[k] for k in ("gate_result", "checks_passed", "checks_total", "observations", "known_limit_context_window_tokens")}, ensure_ascii=False, indent=2))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
