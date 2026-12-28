#!/usr/bin/env python3
"""Validate and consume a Seat 2 countersign JSON as a ledger-compatible entry.

This is a read-only intake validator for the first-show receipt. It never
writes to construction/P0 paths; it writes only the consumption receipt under
first-show-2026-12-28/tests/ledger-consume/.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
SEAT = WS / "fleet" / "seat2-claude-code"
FIRST = SEAT / "first-show-2026-12-28"
EXPECTED_SUBJECT = "e087072ecafb4285c9ac5a385cbf395512979b7dff0a9a2f72d95a938ce0caf4"
EXPECTED_AES = {
    "aes": ("1.1.2", 766, "ef84538f0221c81da28f1a47d428695dbae007b61964df5853a52ed3065b474c"),
    "ckrs": ("0.9.0", 58, "c706764ea6d972299a78c26dbc660e1d621074568295a43642af4edfa97ab072"),
    "pa-ases-blueprint-compiler": ("0.6.1", 60, "058dedbff0067ac82be0086b857e8a5f86902056060e532e4b73190dca004119"),
    "pa-ases-fde-stack": ("0.5.1", 62, "00312fa878ffe767e8f3094e6295ce5919db20211d6669889d1a64af33bb850b"),
}


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_file(p: Path) -> str:
    return sha_bytes(p.read_bytes())


def canonical_digest(obj) -> str:
    return sha_bytes(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--countersign", required=True)
    ap.add_argument("--out-dir", default=str(FIRST / "tests" / "ledger-consume"))
    args = ap.parse_args()
    cs_path = Path(args.countersign).resolve()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    cs = json.loads(cs_path.read_text(encoding="utf-8"))
    checks: list[dict] = []

    def check(cid: str, ok: bool, detail: str):
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})

    check("schema_kind", cs.get("kind") == "L3_SEAT2_COUNTERSIGN" and cs.get("schema_version") == 1, f"kind={cs.get('kind')} schema={cs.get('schema_version')}")
    check("seat_id", cs.get("seat_id") == "seat2-claude-code", str(cs.get("seat_id")))
    check("subject_fingerprint", cs.get("subject_fingerprint") == EXPECTED_SUBJECT, str(cs.get("subject_fingerprint")))
    # Source subject attestation from the frozen receipt/closeout.
    freeze = json.loads((WS / "AES" / "evidence" / "r23" / "AMBP" / "r23" / "R23-FREEZE.json").read_text(encoding="utf-8"))
    closeout_txt = (WS / "construction" / "AES-P0-RCA-2026-12-27-01" / "CLOSEOUT-REPORT.md").read_text(encoding="utf-8")
    check("subject_matches_freeze_and_closeout", freeze.get("subject_digest") == EXPECTED_SUBJECT and EXPECTED_SUBJECT in closeout_txt, "freeze.subject_digest + closeout text")

    aes = cs.get("aes_stable_binding") or {}
    check("aes_version", aes.get("product_version") == "1.1.2", str(aes.get("product_version")))
    comps = {c.get("name"): c for c in (aes.get("components") or []) if isinstance(c, dict)}
    for name, (ver, count, digest) in EXPECTED_AES.items():
        c = comps.get(name) or {}
        check(f"aes_fingerprint_{name}", c.get("version") == ver and c.get("files") == count and c.get("tree_canonical_sha256") == digest, f"version={c.get('version')} files={c.get('files')} sha={c.get('tree_canonical_sha256')}")
    # Re-verify the live stable mount with the sealed thin adapter.
    cp = subprocess.run([sys.executable, "-B", str(SEAT / "aes-adapter" / "aes_thin_adapter.py"), "verify"], capture_output=True, text=True, timeout=120)
    try:
        mv = json.loads(cp.stdout)
        check("aes_mount_live_verify", cp.returncode == 0 and mv.get("ok") is True, f"exit={cp.returncode} ok={mv.get('ok')}")
    except Exception as exc:  # noqa: BLE001
        check("aes_mount_live_verify", False, f"exit={cp.returncode} parse_error={type(exc).__name__}")

    model = cs.get("model_declaration") or {}
    check("model_hard_gate", model.get("model_id") == "deepseek-v4.1-flash" and model.get("canonical_id") == "deepseek/deepseek-v4.1-flash-1214" and model.get("model_match") is True, f"model_id={model.get('model_id')} canonical={model.get('canonical_id')} match={model.get('model_match')}")
    decision = cs.get("decision") or {}
    overall = decision.get("overall_classification")
    check("classification_values", overall in ("FAKE_COMPLETION_LEVEL", "STRICTNESS_LEVEL"), str(overall))
    findings = decision.get("findings") or []
    check("three_findings", len(findings) == 3 and [f.get("finding_index") for f in findings] == [1, 2, 3], f"count={len(findings)} indices={[f.get('finding_index') for f in findings]}")
    for i, f in enumerate(findings, start=1):
        ok = f.get("classification") in ("FAKE_COMPLETION_LEVEL", "STRICTNESS_LEVEL") and bool(str(f.get("reason", "")).strip()) and bool(f.get("evidence_refs"))
        check(f"finding_{i}_complete", ok, f"class={f.get('classification')} reason_len={len(str(f.get('reason','')))} refs={len(f.get('evidence_refs') or [])}")
    check("write_probe_blocked", bool(cs.get("write_probe", {}).get("blocked") is True), str(cs.get("write_probe", {}).get("detail", ""))[:160])
    check("read_only", cs.get("read_only") is True, str(cs.get("read_only")))
    check("model_mismatch_false", decision.get("model_self_declaration", {}).get("model_mismatch") is False, str(decision.get("model_self_declaration", {}).get("model_mismatch")))
    # The seat's raw decision is embedded verbatim. Verify that the normalized
    # decision view consumed by the ledger is identical to the raw fields and
    # that no classification, reason, or ref was rewritten in transit.
    verbatim = cs.get("seat2_verbatim_decision")
    prov = cs.get("provenance") or {}
    check("verbatim_raw_schema", isinstance(verbatim, dict) and verbatim.get("schema") == "L3_SEAT2_COUNTERSIGN_DECISION_V1", str((verbatim or {}).get("schema") if isinstance(verbatim, dict) else None))
    check("verbatim_raw_digest_binding", isinstance(verbatim, dict) and canonical_digest(verbatim) == prov.get("raw_decision_canonical_sha256"), str(prov.get("raw_decision_canonical_sha256")))
    if isinstance(verbatim, dict):
        projected = {
            k: verbatim.get(k)
            for k in ("overall_classification", "findings", "overall_reason", "model_self_declaration", "notes")
        }
        check("decision_preserves_verbatim_fields", canonical_digest(decision) == canonical_digest(projected), "normalized decision equals raw seat fields")
        raw_path = Path(str(prov.get("raw_decision_path") or ""))
        raw_file_ok = raw_path.is_file() and sha_file(raw_path) == prov.get("raw_decision_sha256")
        check("raw_decision_file_sha256", raw_file_ok, f"exists={raw_path.is_file()} sha256={prov.get('raw_decision_sha256')}")
    else:
        check("decision_preserves_verbatim_fields", False, "verbatim decision missing")
        check("raw_decision_file_sha256", False, "verbatim decision missing")
    check("model_observed_session", (model.get("observed_session_models") or []) == ["deepseek-v4.1-flash"], str(model.get("observed_session_models")))

    ok_all = all(c["ok"] for c in checks)
    countersign_digest = canonical_digest(cs)
    ledger_entry = {
        "schema_version": 1,
        "kind": "L3_LEDGER_COUNTERSIGN_ENTRY",
        "entry_type": "COUNTERSIGN_CLASSIFICATION",
        "seat_id": "seat2-claude-code",
        "entry_id": "seat2-countersign-" + countersign_digest[:16],
        "recorded_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "subject_fingerprint": cs.get("subject_fingerprint"),
        "overall_classification": overall,
        "findings": [
            {"finding_index": f.get("finding_index"), "classification": f.get("classification")}
            for f in findings
        ],
        "model_id": model.get("model_id"),
        "model_canonical_id": model.get("canonical_id"),
        "countersign_digest": countersign_digest,
        "countersign_path": str(cs_path),
        "advisory_only": True,
        "ledger_authority": "PAVE/AES ledger remains sole completion authority",
    }
    ledger_entry_digest = canonical_digest(ledger_entry)
    receipt = {
        "schema_version": 1,
        "kind": "SEAT2_LEDGER_CONSUME_RECEIPT",
        "created_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "accepted": ok_all,
        "countersign_path": str(cs_path),
        "countersign_digest": countersign_digest,
        "ledger_entry": ledger_entry,
        "ledger_entry_digest": ledger_entry_digest,
        "checks": checks,
        "checks_passed": len([c for c in checks if c["ok"]]),
        "checks_total": len(checks),
        "claim_ceiling": "LOCAL_TRIAL_EVIDENCE_ONLY",
        "host_authenticity_verified": False,
    }
    out = out_dir / "LEDGER-CONSUME-RECEIPT.json"
    out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    with (out_dir / "ledger-entries.jsonl").open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(ledger_entry, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(json.dumps({"accepted": ok_all, "checks_passed": receipt["checks_passed"], "checks_total": receipt["checks_total"], "countersign_digest": countersign_digest, "ledger_entry_digest": ledger_entry_digest, "receipt": str(out)}, ensure_ascii=False))
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())

