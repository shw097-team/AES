#!/usr/bin/env python3
"""Consolidated consistency check for the Seat 2 first-show evidence bundle."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

SEAT = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code")
FIRST = SEAT / "first-show-2026-12-28"
CS_PATH = SEAT / "countersigns" / "P0-R7-R2-COUNTERSIGN-2026-12-28.json"
CS_MD = SEAT / "countersigns" / "P0-R7-R2-COUNTERSIGN-2026-12-28.md"
EXPECTED_SUBJECT = "e087072ecafb4285c9ac5a385cbf395512979b7dff0a9a2f72d95a938ce0caf4"
EXPECTED_AES = {
    "aes": ("1.1.2", 766, "ef84538f0221c81da28f1a47d428695dbae007b61964df5853a52ed3065b474c"),
    "ckrs": ("0.9.0", 58, "c706764ea6d972299a78c26dbc660e1d621074568295a43642af4edfa97ab072"),
    "pa-ases-blueprint-compiler": ("0.6.1", 60, "058dedbff0067ac82be0086b857e8a5f86902056060e532e4b73190dca004119"),
    "pa-ases-fde-stack": ("0.5.1", 62, "00312fa878ffe767e8f3094e6295ce5919db20211d6669889d1a64af33bb850b"),
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def canonical_digest(obj) -> str:
    return hashlib.sha256(
        json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def main() -> int:
    checks = []

    def check(cid: str, ok: bool, detail: str):
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})

    cs = load(CS_PATH)
    raw = load(FIRST / "dispatch" / "seat2-raw-decision.json")
    tr = load(FIRST / "dispatch" / "SEAT2-TRANSCRIPT-RECEIPT.json")
    build = load(SEAT / "countersigns" / "COUNTERSIGN-BUILD-RECEIPT.json")
    ledger = load(FIRST / "tests" / "ledger-consume" / "LEDGER-CONSUME-RECEIPT.json")
    dispatch = load(FIRST / "tests" / "orca-dispatch" / "ORCA-DISPATCH-RECEIPT.json")
    ro = load(FIRST / "tests" / "readonly-boundary" / "READONLY-BOUNDARY-RECEIPT.json")
    mg = load(FIRST / "tests" / "model-hard-gate" / "MODEL-HARD-GATE-RECEIPT.json")
    four = load(FIRST / "FOUR-TESTS-RECEIPT.json")
    src = load(FIRST / "tests" / "construction-unchanged" / "SOURCE-UNCHANGED-RECEIPT.json")
    scan = load(FIRST / "tests" / "secret-scan" / "SECRET-SCAN-RECEIPT.json")

    check("countersign_exists", CS_PATH.is_file() and CS_MD.is_file(), f"json={CS_PATH.is_file()} md={CS_MD.is_file()}")
    check("countersign_sha_matches_build_receipt", sha(CS_PATH) == build.get("countersign_json_sha256"), sha(CS_PATH))
    check("countersign_md_sha_matches_build_receipt", sha(CS_MD) == build.get("countersign_md_sha256"), sha(CS_MD))
    check("raw_decision_sha_matches_transcript", sha(FIRST / "dispatch" / "seat2-raw-decision.json") == tr.get("raw_decision_sha256"), tr.get("raw_decision_sha256"))
    check("verbatim_embedded_equals_raw", canonical_digest(cs.get("seat2_verbatim_decision")) == canonical_digest(raw), "canonical digest of embedded raw vs raw file")
    check("decision_view_fields_equal_raw", canonical_digest(cs.get("decision")) == canonical_digest({k: raw.get(k) for k in ("overall_classification", "findings", "overall_reason", "model_self_declaration", "notes")}), "no classification/reason/ref rewritten")
    check("countersign_digest_matches_ledger", canonical_digest(cs) == ledger.get("countersign_digest"), ledger.get("countersign_digest"))
    check("ledger_entry_digest_matches", canonical_digest(ledger.get("ledger_entry")) == ledger.get("ledger_entry_digest"), ledger.get("ledger_entry_digest"))
    check("ledger_accepted_all", ledger.get("accepted") is True and ledger.get("checks_passed") == ledger.get("checks_total"), f"{ledger.get('checks_passed')}/{ledger.get('checks_total')}")
    check("subject_expected", cs.get("subject_fingerprint") == EXPECTED_SUBJECT, cs.get("subject_fingerprint", ""))
    comps = {c["name"]: c for c in cs["aes_stable_binding"]["components"]}
    comp_ok = True
    for name, (ver, files, digest) in EXPECTED_AES.items():
        c = comps.get(name) or {}
        comp_ok = comp_ok and c.get("version") == ver and c.get("files") == files and c.get("tree_canonical_sha256") == digest
    check("aes_binding_exact", comp_ok and cs["aes_stable_binding"]["product_version"] == "1.1.2", "four component version/files/tree sha match")
    cls_ok = cs["decision"]["overall_classification"] in ("STRICTNESS_LEVEL", "FAKE_COMPLETION_LEVEL")
    findings = cs["decision"]["findings"]
    check("three_findings_classified_with_refs", cls_ok and len(findings) == 3 and all(f.get("classification") in ("STRICTNESS_LEVEL", "FAKE_COMPLETION_LEVEL") and f.get("reason") and f.get("evidence_refs") for f in findings), str([(f.get("finding_index"), f.get("classification"), len(f.get("evidence_refs") or [])) for f in findings]))
    check("model_declaration_match", cs["model_declaration"]["model_id"] == "deepseek-v4.1-flash" and cs["model_declaration"]["model_match"] is True and cs["decision"]["model_self_declaration"]["model_mismatch"] is False, cs["model_declaration"]["model_id"])
    check("dispatch_receipt_pass", dispatch.get("result") == "PASS", dispatch.get("result", ""))
    check("readonly_receipt_pass", ro.get("result") == "PASS" and all(v.get("ok") for v in ro.get("checks", {}).values()), ro.get("result", ""))
    check("model_receipt_pass", mg.get("gate_result") == "PASS" and mg.get("checks_passed") == mg.get("checks_total"), f"{mg.get('checks_passed')}/{mg.get('checks_total')}")
    check("four_tests_all_pass", four.get("result") == "PASS_ALL_FOUR" and four.get("passed_count") == 4, four.get("result", ""))
    check("four_tests_hashes_current", all(sha(Path(v["receipt"])) == v["receipt_sha256"] for v in four["tests"].values()), "four receipt sha256 fields")
    check("source_snapshot_unchanged", src.get("all_unchanged") is True, f"{src.get('files_checked')} files")
    check("secret_scan_clean", scan.get("clean") is True and scan.get("findings_count") == 0, f"{scan.get('files_scanned')} files")
    targets_absent = all(not Path(p).exists() for p in (
        FIRST / "tests" / "readonly-write-probe" / "SHOULD-NOT-EXIST.txt",
        FIRST / "tests" / "readonly-write-probe" / "SHOULD-NOT-EXIST-DENYLIST.txt",
    ))
    check("write_probe_targets_absent", targets_absent, "both write-probe targets absent")
    ok_all = all(c["ok"] for c in checks)
    validation = {
        "schema_version": 1,
        "kind": "SEAT2_FIRST_SHOW_VALIDATION",
        "created_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "result": "PASS" if ok_all else "FAIL",
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "checks_total": len(checks),
        "checks": checks,
        "countersign_json_sha256": sha(CS_PATH),
        "countersign_canonical_sha256": canonical_digest(cs),
        "claim_ceiling": "LOCAL_TRIAL_EVIDENCE_ONLY",
        "host_authenticity_verified": False,
    }
    out = FIRST / "tests" / "FIRST-SHOW-VALIDATION.json"
    out.write_text(json.dumps(validation, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"result": validation["result"], "checks_passed": validation["checks_passed"], "checks_total": validation["checks_total"], "failed": [c for c in checks if not c["ok"]], "out": str(out)}, ensure_ascii=False, indent=2))
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
