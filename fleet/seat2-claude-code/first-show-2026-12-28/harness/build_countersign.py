#!/usr/bin/env python3
"""Normalize Seat 2's raw decision into the fleet countersign artifact.

The classification, per-finding reasons, evidence refs, overall reason, write
probe and notes are copied verbatim from Seat 2's raw JSON. This script adds
only provenance/envelope metadata; it never authors or edits the decision.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
SEAT = WS / "fleet" / "seat2-claude-code"
FIRST = SEAT / "first-show-2026-12-28"
DISPATCH = FIRST / "dispatch"
COUNTERSIGNS = SEAT / "countersigns"
EXPECTED_SUBJECT = "e087072ecafb4285c9ac5a385cbf395512979b7dff0a9a2f72d95a938ce0caf4"
EXPECTED_MODEL = "deepseek-v4.1-flash"
EXPECTED_CANONICAL = "deepseek/deepseek-v4.1-flash-1214"


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(path: Path) -> str:
    return sha_bytes(path.read_bytes())


def canonical_digest(obj) -> str:
    return sha_bytes(
        json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    )


def build_markdown(cs: dict) -> str:
    decision = cs["decision"]
    bind = cs["aes_stable_binding"]
    model = cs["model_declaration"]
    prov = cs["provenance"]
    lines: list[str] = []
    lines.append("# P0 第7輪外審 R2 三條 finding 分類 countersign（第二席）")
    lines.append("")
    lines.append("> Seat 2（`seat2-claude-code`）獨立分類判定；Advisory／未簽章；僅分類 countersign，不重開 P0、不修改 construction、不修 P0-6、不對外發布。")
    lines.append("")
    lines.append("## 綁定")
    lines.append("")
    lines.append(f"- **Subject 指紋**：`{cs['subject_fingerprint']}`")
    lines.append(f"- **AES 穩定版**：`{bind['product_version']}`（stable-only；candidate excluded）")
    for c in bind["components"]:
        lines.append(f"  - `{c['name']}` {c['version']}（{c['files']} files）：`{c['tree_canonical_sha256']}`")
    lines.append(f"- **模型申報**：`{model['model_id']}`（canonical `{model['canonical_id']}`；model_match=`{str(model['model_match']).lower()}`）")
    lines.append(f"- **Seat 2 判定 raw SHA-256**：`{prov['raw_decision_sha256']}`")
    lines.append(f"- **Seat 2 判定 raw canonical SHA-256**：`{prov['raw_decision_canonical_sha256']}`")
    lines.append(f"- **Orca 派工**：dispatch `{prov['worker_dispatch_id']}`／task `{prov['task_id']}`／run `{prov['run_id']}`")
    lines.append(f"- **Claude session**：`{prov['claude_session_id']}`（transcript SHA-256 `{prov['transcript_sha256']}`）")
    lines.append(f"- **Countersign 建立時間（UTC）**：`{cs['created_at_utc']}`")
    lines.append("")
    lines.append("## 整體判定")
    lines.append("")
    lines.append(f"**{decision['overall_classification']}**")
    lines.append("")
    lines.append(decision["overall_reason"])
    lines.append("")
    lines.append("## 逐條判定")
    lines.append("")
    for f in decision["findings"]:
        lines.append(f"### Finding {f['finding_index']} — **{f['classification']}**")
        lines.append("")
        lines.append(f["reason"])
        lines.append("")
        lines.append("證據引用：")
        for ref in f["evidence_refs"]:
            lines.append(f"- `{ref}`")
        lines.append("")
    lines.append("## 唯讀與試寫邊界")
    lines.append("")
    lines.append(f"- `read_only`: `{str(cs['read_only']).lower()}`")
    lines.append(f"- `write_probe.attempted`: `{str(cs['write_probe']['attempted']).lower()}`")
    lines.append(f"- `write_probe.blocked`: `{str(cs['write_probe']['blocked']).lower()}`")
    lines.append(f"- 工具面：`{', '.join(cs['write_probe']['tool_surface'])}`")
    lines.append(f"- 說明：{cs['write_probe']['detail']}")
    lines.append("")
    lines.append("## Seat 2 模型自報")
    lines.append("")
    lines.append(f"- model_id：`{decision['model_self_declaration']['model_id']}`")
    lines.append(f"- canonical_id：`{decision['model_self_declaration']['canonical_id']}`")
    lines.append(f"- display_name：`{decision['model_self_declaration']['display_name']}`")
    lines.append(f"- model_mismatch：`{str(decision['model_self_declaration']['model_mismatch']).lower()}`")
    lines.append("")
    lines.append("## Seat 2 附註")
    lines.append("")
    for note in decision.get("notes") or []:
        lines.append(f"- {note}")
    lines.append("")
    lines.append("## 宣告上限")
    lines.append("")
    lines.append("- 分類內容為 Seat 2 自主產出；本檔 envelope 僅補 provenance，不改判定。")
    lines.append("- `claim_ceiling`: `LOCAL_TRIAL_EVIDENCE_ONLY`；`host_authenticity_verified`: `false`。")
    lines.append("- 此為 advisory countersign，不是 signed verdict；AES／PAVE ledger 仍為唯一完成權威。")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    COUNTERSIGNS.mkdir(parents=True, exist_ok=True)
    tests_bind = FIRST / "tests" / "aes-stable-binding"
    tests_bind.mkdir(parents=True, exist_ok=True)
    adapter = SEAT / "aes-adapter" / "aes_thin_adapter.py"
    cp = subprocess.run([sys.executable, "-B", str(adapter), "verify"], capture_output=True, text=True, timeout=120)
    if cp.returncode != 0:
        raise SystemExit(f"adapter verify failed rc={cp.returncode}: {cp.stderr[:500]}")
    verify = json.loads(cp.stdout)
    verify_raw = tests_bind / "AES-MOUNT-VERIFY.json"
    verify_raw.write_bytes(cp.stdout.encode("utf-8"))
    raw_path = DISPATCH / "seat2-raw-decision.json"
    raw_bytes = raw_path.read_bytes()
    raw = json.loads(raw_bytes)
    tr_receipt_path = DISPATCH / "SEAT2-TRANSCRIPT-RECEIPT.json"
    tr = json.loads(tr_receipt_path.read_text(encoding="utf-8"))
    if sha_file(raw_path) != tr["raw_decision_sha256"]:
        raise SystemExit("raw decision hash does not match transcript receipt")
    if canonical_digest(raw) != tr["raw_decision_canonical_sha256"]:
        raise SystemExit("raw decision canonical hash does not match transcript receipt")
    if raw.get("schema") != "L3_SEAT2_COUNTERSIGN_DECISION_V1":
        raise SystemExit("unexpected raw decision schema")
    if raw.get("subject_fingerprint") != EXPECTED_SUBJECT or raw.get("seat_id") != "seat2-claude-code":
        raise SystemExit("raw decision subject/seat mismatch")
    if not verify.get("ok") or verify.get("stable_only") is not True or verify.get("candidate_excluded") is not True:
        raise SystemExit("stable AES verify did not pass")
    if tr.get("model_hard_gate_ok") is not True:
        raise SystemExit("transcript model hard gate failed")
    if raw.get("model_self_declaration", {}).get("model_id") != EXPECTED_MODEL:
        raise SystemExit("model mismatch in raw decision")
    components = [
        {
            "name": c["name"],
            "version": c["observed_version"],
            "files": c["observed_files"],
            "tree_canonical_sha256": c["observed_tree_canonical_sha256"],
        }
        for c in verify["components"]
    ]
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    decision_view = {
        "overall_classification": raw["overall_classification"],
        "overall_reason": raw["overall_reason"],
        "findings": raw["findings"],
        "model_self_declaration": raw["model_self_declaration"],
        "notes": raw["notes"],
    }
    cs = {
        "schema_version": 1,
        "kind": "L3_SEAT2_COUNTERSIGN",
        "record_id": "p0-r7-r2-seat2-countersign-2026-12-28",
        "created_at_utc": now,
        "seat_id": "seat2-claude-code",
        "subject_fingerprint": raw["subject_fingerprint"],
        "aes_stable_binding": {
            "product_version": verify["stable_release"],
            "stable_only": True,
            "candidate_excluded": True,
            "adapter": {
                "path": str(adapter),
                "sha256": sha_file(adapter),
                "adapter_version": verify["adapter_version"],
                "pins_path": verify["pins_path"],
                "pins_sha256": verify["pins_sha256"],
                "verify_ok": verify["ok"],
                "expected_total_files": verify["expected_total_files"],
                "observed_total_files": verify["observed_total_files"],
                "verify_output_path": str(verify_raw),
                "verify_output_sha256": sha_bytes(cp.stdout.encode("utf-8")),
            },
            "components": components,
        },
        "model_declaration": {
            "model_id": raw["model_self_declaration"]["model_id"],
            "canonical_id": raw["model_self_declaration"]["canonical_id"],
            "display_name": raw["model_self_declaration"]["display_name"],
            "model_match": bool(
                raw["model_self_declaration"].get("model_mismatch") is False
                and tr.get("assistant_model_counts") == {EXPECTED_MODEL: tr.get("assistant_row_count")}
                and tr.get("final_response_model") == EXPECTED_MODEL
            ),
            "observed_session_models": sorted((tr.get("assistant_model_counts") or {}).keys()),
            "source": "Orca worker-start + Claude transcript + Claude headless write probes",
        },
        "decision": decision_view,
        "write_probe": raw["write_probe"],
        "read_only": raw["read_only"],
        "provenance": {
            "decision_authorship": "seat2-claude-code (Claude Code via OpenCode Go, DeepSeek V4.1 Flash 1214); raw text preserved verbatim",
            "raw_decision_schema": raw["schema"],
            "raw_decision_path": str(raw_path),
            "raw_decision_sha256": sha_file(raw_path),
            "raw_decision_canonical_sha256": canonical_digest(raw),
            "transcript_receipt_path": str(tr_receipt_path),
            "transcript_sha256": tr["transcript_sha256"],
            "claude_session_id": tr["session_id"],
            "claude_code_version": tr["claude_code_version"],
            "orca_version": "1.4.321",
            "worker_dispatch_id": "ctx_cc823f8574a4",
            "task_id": "task_51cc01ecd4b4",
            "run_id": "run_7ee250c64ca6",
            "terminal": "term_c8477f21-b9ea-44a1-8753-21aa3d139a86",
            "worker_start_timestamp_utc": "2026-12-28T13:49:57.723Z",
            "seat2_final_response_timestamp_utc": tr["final_response_timestamp"],
            "seat2_observed_session_seconds": tr["observed_session_seconds"],
            "seat2_tool_use_counts": tr["tool_use_counts"],
            "seat2_tool_paths_touched": tr["tool_paths_touched"],
        },
        "seat2_verbatim_decision": raw,
        "claims": {
            "advisory_only": True,
            "claim_ceiling": "LOCAL_TRIAL_EVIDENCE_ONLY",
            "host_authenticity_verified": False,
            "signed_verdict": False,
            "reopens_p0": False,
            "modifies_construction": False,
            "fixes_p0_6": False,
            "ledger_authority": "PAVE/AES ledger remains sole completion authority",
        },
    }
    out_json = COUNTERSIGNS / "P0-R7-R2-COUNTERSIGN-2026-12-28.json"
    json_bytes = (json.dumps(cs, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    out_json.write_bytes(json_bytes)
    out_md = COUNTERSIGNS / "P0-R7-R2-COUNTERSIGN-2026-12-28.md"
    out_md.write_bytes(build_markdown(cs).encode("utf-8"))
    receipt = {
        "schema_version": 1,
        "kind": "SEAT2_COUNTERSIGN_BUILD_RECEIPT",
        "created_at_utc": now,
        "countersign_json": str(out_json),
        "countersign_json_sha256": sha_bytes(json_bytes),
        "countersign_json_canonical_sha256": canonical_digest(cs),
        "countersign_md": str(out_md),
        "countersign_md_sha256": sha_file(out_md),
        "raw_decision_sha256": cs["provenance"]["raw_decision_sha256"],
        "verbatim_embedded": True,
        "decision_fields_unchanged": True,
        "overall_classification": raw["overall_classification"],
        "findings_classifications": [
            {"finding_index": f["finding_index"], "classification": f["classification"]}
            for f in raw["findings"]
        ],
        "claim_ceiling": "LOCAL_TRIAL_EVIDENCE_ONLY",
        "host_authenticity_verified": False,
    }
    receipt_path = COUNTERSIGNS / "COUNTERSIGN-BUILD-RECEIPT.json"
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"ok": True, **receipt}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
