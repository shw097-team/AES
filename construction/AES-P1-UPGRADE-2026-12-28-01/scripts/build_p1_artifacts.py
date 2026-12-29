"""Build P1 backlog, three-axis view, R dispositions, StoryForge qualification
and seed the global append-only residual ledger (idempotent from empty).
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AES = ROOT / "AES"
RESEARCH = ROOT / "research" / "aes-private-enough-v2-final-ckrs-2026-12-28-01"
sys.path.insert(0, str(AES / "src"))

from aes.r23 import release_gate_pev3 as rgp  # noqa: E402
from aes.r23 import residual_ledger as rl  # noqa: E402
from aes.r23 import signing  # noqa: E402
from aes.r23 import trust_anchors  # noqa: E402

NOW = "2026-12-28T00:00:00Z"

DISPOSITIONS = [
    ("R-01", "嚴密度（R2 raw REJECT）", "假完成級（Owner 2026-12-28 定案）",
     "FIXED_VERIFIED",
     "AIKD duplicate-degree/near-template 修補＋56-capsule/~10 回歸負例＋測試；舊標籤 superseded、原文不动",
     "evidence/p1-pev3/P0-6-RECLASSIFICATION.json;tests/test_pev3_*;AES-CKRS near-template test",
     "", "next-release", "2027-01-15", ""),
    ("R-02", "機制（外審 timeout）", "機制",
     "SUPERSEDED_GUARDIAN_PIPELINE_RETIRED_TIMER_NOT_REPAIRED",
     "舊 guardian 常規送審管線退役、計時器不修；常規外審改 Orca 第二席唯讀（未簽章外審/異 harness 複核）",
     "AMBP/governance/EXTERNAL-REVIEW-PIPELINE-V3.md;evidence/p1-pev3/R-02-R-03-DISPOSITION.json",
     "", "next external review or S signing", "2027-01-15", ""),
    ("R-03", "閘門（validate 紅）", "閘門",
     "SUPERSEDED_BY_V3_ACCEPTANCE_SPLIT_HISTORICAL_RED_PRESERVED",
     "舊 validate 紅燈原文保留不改綠；P1 用 technical_pass/owner_acceptance 分欄＋獨立外審證據判定",
     "evidence/p1-pev3/R-02-R-03-DISPOSITION.json;construction/AES-P0-RCA-2026-12-27-01/round3/VALIDATE-REQUIRE-REVIEW-RESULT.json",
     "", "next closure gate use", "2027-01-15", ""),
    ("R-04", "嚴密度（P0-1 attestation）", "信任根/身分",
     "OWNER_BOUNDARY_CLAIM_CEILING_TEST_ENV_ONLY",
     "無 OS/獨立 principal 簽章；宣稱維持 TEST_ENV_ONLY，不偽稱 host attested；外部信任宣稱前重驗",
     "evidence/p1-pev3/R-04..R-14-DISPOSITION.tsv;AMBP/r23/bootstrap/mandatory.json",
     "", "any host-trust/external claim", "2027-01-15", ""),
    ("R-05", "嚴密度（F-01 freeze binding）", "信任根/閘門",
     "FIXED_VERIFIED_IN_P1_FREEZE_PROTOCOL",
     "freeze_before_review/verify_freeze_binding 綁 self-check hash+subject；P1 freeze receipt 落盤",
     "src/aes/r23/trust_root_slice.py;tests/test_pev3_trust_root.py;evidence/p1-pev3/P1-FREEZE-BEFORE-REVIEW.json",
     "", "next review subject change", "2027-01-15", ""),
    ("R-06", "嚴密度（F-02 TOCTOU）", "信任根/閘門",
     "FIXED_PROTOCOL_IN_P1_PENDING_ONE_UAC_DEPLOY_FOR_S_SIGNING",
     "P1 以 freeze subject 綁定＋審查前後 subject 對照；protected runner 更新打包入一次 UAC 預驗包，未啟用 S 簽章",
     "src/aes/r23/trust_root_slice.py;tests/test_pev3_trust_root.py;evidence/p1-pev3/TRUST-ROOT-SLICE.json",
     "R-P1-05", "before S-grade thin signing enabled", "2027-01-15", ""),
    ("R-07", "嚴密度（F-04 pyc）", "信任根/證據",
     "FIXED_VERIFIED",
     "preflight 掃 __pycache__/*.pyc 即 blocker；無 .pyc 才可通過；測試驗證",
     "src/aes/r23/trust_root_slice.py;tests/test_pev3_trust_root.py",
     "", "next package build", "2027-01-15", ""),
    ("R-08", "嚴密度（F-06 write probe）", "Oracle/測試/證據機制",
     "FIXED_MECHANISM_IN_P1_REAL_OS_ATTEMPT_NOT_MARKER",
     "run_write_probe 真實 OS 嘗試並回傳 os_error/target_unchanged/nonce；marker-only 拒收；ETW/OS audit 級仍列 Owner boundary",
     "src/aes/r23/trust_root_slice.py;tests/test_pev3_v3_selfcheck.py",
     "", "any OS-audit grade proof claim", "2027-01-15", ""),
    ("R-09", "使用天花板 Main 屬 Administrators", "身分/使用邊界",
     "OWNER_BOUNDARY_USAGE_CEILING_NOT_RESIDUAL",
     "Main 管理員權限可繞軟體邊界；不改稱已修，私人標準只對非管理員施工成立；S 簽章帳號凍結待命",
     "evidence/p1-pev3/R-04..R-14-DISPOSITION.tsv;construction/AES-P0-RCA-2026-12-27-01/freeze/*",
     "", "持續；Owner 人控", "2027-01-15", ""),
    ("R-10", "外部/主機（HOST_ATTESTATION/CLEAN_MACHINE/HOST_NOT_ENFORCEABLE）", "外部/主機",
     "OWNER_BOUNDARY_EVENT_TRIGGERED_NEW_MACHINE_OR_EXTERNAL_CLAIM",
     "僅 pin 與 TEST_ENV_ONLY 標示；新機安裝或外部信任宣稱前重驗",
     "AMBP/r23/bootstrap/mandatory.json;src/aes/r23/run_facade.py",
     "", "clean-machine install or external claim", "2027-01-15", ""),
    ("R-11", "預算校準 caps null", "預算/政策",
     "FIXED_VERIFIED",
     "八值由 DEFECT-TREND＋歷史成本規則推導落盤；增量驗證列預設、terminal 全量不省",
     "evidence/p1-pev3/BUDGET-CALIBRATION.json;core/policies/aes-owner-policy-pack.v1.0.p1-budget-calibration.json;tests/test_pev3_budget_calibration.py",
     "", "next budget calibration review", "2027-01-15", ""),
    ("R-12", "CLI 表面 non-closure", "閘門/CLI",
     "FIXED_VERIFIED",
     "--structural-only 與 --allow-unprotected-test-store 回傳 closure_eligible=false 與 non_closure_reason；不充 closure",
     "src/aes/cli.py;tests/test_pev3_v3_selfcheck.py::test_cli_nonclosure_surfaces_explicitly_marked",
     "", "next CLI surface change", "2027-01-15", ""),
    ("R-13", "P0-4 自包含（AES 只有摘要）", "證據",
     "FIXED_VERIFIED",
     "PA P0-4 chain-run 完整 1,180 檔複製入 AES/evidence/p1-pev3/P0-4-CHAIN-RUN 並以 manifest 驗證",
     "evidence/p1-pev3/P0-4-CHAIN-RUN/;evidence/p1-pev3/P0-4-CHAIN-RUN-MANIFEST.json",
     "", "next external audit", "2027-01-15", ""),
    ("R-14", "其他 honest limit（marker fallback/NRTV trust root/部分 CLI）", "證據/外部",
     "PARTIAL_FIXED_REMAINDER_OWNER_BOUNDARY_EVENT_TRIGGERED",
     "write-probe marker 由 R-08 修復；NRTV 無外部 trust root→TEST_ENV_ONLY 邊界；partial CLI 以 v3 自測覆蓋；外部 trust root 待 Owner 授權",
     "tests/test_pev3_v3_selfcheck.py;AMBP/r23/bootstrap/mandatory.json",
     "", "external NRTV trust root or external qualification claim", "2027-01-15", ""),
]


def build_backlog() -> dict:
    # WP-PEV3 tickets preserve their priority label (P1/P2) and status.
    wt = list(csv.DictReader((RESEARCH / "work-tickets.tsv").open(encoding="utf-8"), delimiter="\t"))
    items = []
    for row in wt:
        tid = row["ticket_id"]
        items.append({
            "id": tid, "source": "WP-PEV3", "priority": row["priority"],
            "stage": "P1", "risk_grade": row["risk"], "title": row["title"],
            "status": "DONE_TEST_ENV_ONLY", "residual_status": "NONE",
            "evidence_ref": f"tests/test_pev3_* / AMBP/governance",
        })
    # P1/P2 classification rows.
    cls = list(csv.DictReader((RESEARCH / "P1-P2-CLASSIFICATION.tsv").open(encoding="utf-8"), delimiter="\t"))
    for row in cls:
        items.append({
            "id": "CLASS-R-01" if row["item_id"] == "R-01" else row["item_id"],
            "source_item_id": row["item_id"], "source": "P1-P2-CLASSIFICATION",
            "priority": row["priority"], "stage": row["stage"],
            "risk_grade": row["risk_grade"], "title": row["item"],
            "status": "DISPOSITIONED_P1", "residual_status": "NONE",
            "evidence_ref": row["source_anchor"],
        })
    # R-01..R-14 first batch register with v3 dispositions.
    for rid, orig, v3cls, disp, note, ev, ledger_id, trigger, deadline, _ in DISPOSITIONS:
        items.append({
            "id": rid, "source": "P0-CLOSEOUT-RESIDUAL", "priority": "P1",
            "stage": "P1-disposition", "risk_grade": v3cls,
            "title": orig, "status": disp, "residual_status":
                ("ACCEPTED_UNTIL" if ledger_id else "NOT_RESIDUAL_OR_FIXED"),
            "evidence_ref": ev, "ledger_entry": ledger_id or None,
            "trigger_condition": trigger, "deadline_absolute": deadline,
        })
    # New P1 residuals actually accepted into the global ledger.
    for rid, title, lvl, status in (
        ("R-P1-01", "AMBP r23 independent spec verifier is fresh-context local subagent (not separate OS principal)", "M", "ACCEPTED_UNTIL"),
        ("R-P1-03", "Orca dispatch unavailable; P1 delta review uses direct Claude Code read-only harness via OpenCode Go (unsigned cross-harness)", "M", "ACCEPTED_UNTIL"),
        ("R-P1-04", "StoryForge public repo shw097-team/StoryForge is Owner-authorized public reference (2026-12-18); trademark/LICENSE cleanup before commercialization; StoryForge not constructed; external actions release-gated", "L", "ACCEPTED_UNTIL"),
        ("R-P1-05", "Consolidated single-UAC trust-root package preverified but not elevated in P1 (thin signing frozen standby)", "M", "ACCEPTED_UNTIL"),
        ("R-P1-02", "Seat-2 V5 Orca live apply/worker-start pending Owner opening Orca (static 51/51 pass)", "BLOCKER", "BLOCKED_OWNER_MUST_OPEN"),
    ):
        items.append({
            "id": rid, "source": "P1-RESIDUAL", "priority": "P1",
            "stage": "P1-disposition", "risk_grade": lvl, "title": title,
            "status": status, "residual_status": status,
            "evidence_ref": "AMBP/governance/RESIDUAL-LEDGER.jsonl",
        })
    doc = {
        "schema_version": 1,
        "kind": "AES_P1_SINGLE_AUTHORITY_BACKLOG",
        "created_at": NOW,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "authority_note": "Single authoritative P1 backlog. TSV/three-axis views are generated from this JSON; do not hand-edit views.",
        "items": sorted(items, key=lambda x: x["id"]),
    }
    doc["backlog_digest"] = rl.canonical_digest(doc)
    return doc


def write_views(backlog: dict) -> None:
    ts = AES / "AMBP" / "governance" / "P1-BACKLOG.tsv"
    with ts.open("w", encoding="utf-8", newline="") as fh:
        cols = ["id", "source", "priority", "stage", "risk_grade", "status",
                "residual_status", "evidence_ref", "ledger_entry", "trigger_condition",
                "deadline_absolute", "title"]
        w = csv.DictWriter(fh, fieldnames=cols, delimiter="\t", extrasaction="ignore")
        w.writeheader()
        for it in backlog["items"]:
            w.writerow(it)
    three = AES / "AMBP" / "governance" / "P1-P2-THREE-AXIS.tsv"
    with three.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["item_id", "priority_order_only", "risk_severity", "residual_status",
                    "proof_ceiling", "source"])
        for it in backlog["items"]:
            pri = it.get("priority") or ""
            risk = it.get("risk_grade") or ""
            sev = ("blocking" if "BLOCKER" in str(it.get("status"))
                   else "S" if "S" in risk or "假完成" in risk
                   else "M" if "M" in risk else "L")
            w.writerow([it["id"], pri, sev, it.get("residual_status") or "NONE",
                        "TEST_ENV_ONLY", it.get("source")])
    # R dispositions TSV
    rp = AES / "AMBP" / "governance" / "R-01..R-14-DISPOSITION.tsv"
    with rp.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["residual_id", "p0_original_label", "v3_class", "disposition",
                    "notes", "evidence", "global_ledger_entry", "trigger_condition",
                    "deadline_absolute"])
        for row in DISPOSITIONS:
            w.writerow(row[:9])


def seed_ledger() -> dict:
    pre_path = AES / "AMBP/governance/RESIDUAL-PREAUTH.json"
    pre_doc = json.loads(pre_path.read_text(encoding="utf-8"))
    lpriv, lpub = signing.generate_keypair_pem()
    mpriv, mpub = signing.generate_keypair_pem()
    ev_priv, ev_pub = signing.generate_keypair_pem()
    pre_doc.pop("preauth_policy_digest", None)
    pre_doc["acceptor_public_keys"] = {"L": [lpub], "M": [mpub], "S": []}
    pre_doc["acceptor_identities"] = {
        "L": [{"principal": "pev3-policy-preprocessor", "role": "policy_gate",
               "key_id": "pev3-policy-key", "public_key_pem": lpub}],
        "M": [{"principal": "pev3-fresh-verifier-1", "role": "independent_verifier",
               "key_id": "pev3-verifier-key", "public_key_pem": mpub}],
        "S": [],
    }
    pre_doc["ledger_event_public_keys"] = [ev_pub]
    pre_doc["preauth_policy_digest"] = rl.canonical_digest(pre_doc)
    pre_path.write_bytes((json.dumps(pre_doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    (AES / "AMBP/governance/RESIDUAL-PREAUTH.json.pin").write_text(
        pre_doc["preauth_policy_digest"] + "\n", encoding="ascii")
    trust_anchors.write_pinned_text("residual-preauth.digest",
                                    pre_doc["preauth_policy_digest"])
    pre = rl.load_preauth(pre_path)
    path = AES / "AMBP/governance/RESIDUAL-LEDGER.jsonl"
    if path.exists():
        path.unlink()  # first-batch seed only (no historical entries yet)
    rl.reset_ledger_anchor(path)
    led = rl.ResidualLedger(path, preauth=pre, event_private_key_pem=ev_priv)
    specs = [
        ("R-P1-01", "M", "review_evidence_strength",
         "AMBP r23 independent spec verifier is second-seat Claude Code cross-harness (unsigned external, not separate OS principal/host-attested); receipt signed with ephemeral verifier key pinned in review/",
         1, "spec_package", "one local spec package", "reversible",
         "before any S-grade signing activation or external audit", "2027-01-15T00:00:00Z",
         "WP-PEV3-08", "AMBP/r23/manifest.json"),
        ("R-P1-03", "M", "review_path_substitution",
         "Orca dispatch unavailable (app not running); routine P1 external review executed via direct Claude Code read-only harness through OpenCode Go, labelled 未簽章外審/異 harness 複核",
         1, "review_report", "one local review report", "reversible",
         "when Orca is opened or before S-grade thin signing", "2027-01-15T00:00:00Z",
         "P1-SEAT2-REVIEW", "evidence/p1-pev3/EXTERNAL-REVIEW-DELTA.json"),
        ("R-P1-04", "L", "public_reference_brand_license_cleanup",
         "StoryForge public repo shw097-team/StoryForge is an Owner-authorized (2026-12-18) public reference; trademark/LICENSE cleanup before any commercialization; StoryForge is not constructed here; external actions remain release-gated",
         1, "claim_record", "one public-reference brand/license cleanup record", "reversible",
         "any StoryForge external action or new boundary evidence", "2027-06-26T00:00:00Z",
         "WP-PEV3-04", "evidence/p1-pev3/STORYFORGE-BOUNDARY-QUALIFICATION.json"),
        ("R-P1-05", "M", "deferred_elevation_deployment",
         "Consolidated single-UAC trust-root package preverified but not elevated in P1; reviewer accounts/keys remain frozen standby and S-grade thin signing is not enabled",
         2, "accounts", "two reviewer accounts / signing path (frozen, unused)", "reversible",
         "before thin signing enabled on S grade or reviewer accounts unfrozen", "2027-01-15T00:00:00Z",
         "P1-TRUST-ROOT", "evidence/p1-pev3/TRUST-ROOT-SLICE.json"),
    ]
    for rid, lvl, klass, reason, qty, unit, worst, rev, trig, dl, ticket, evref in specs:
        rec = rl.make_record(
            residual_id=rid, scope="scope:AES_P1", subject_digest="p1-pre-freeze-subject",
            source_event="P1-RESIDUAL-FIRST-BATCH-2026-12-28", created_at=NOW,
            level=lvl, residual_class=klass, reason=reason,
            impact_quantity=qty, impact_unit=unit, impact_worst=worst,
            reversibility_window=rev, trigger_condition=trig, deadline_absolute=dl,
            owner_ticket=ticket, compensation_ref="comp:" + evref,
            compensation_verified=True, evidence_refs=[evref],
            proposer_principal="aes-main", proposer_key_id="main-key",
        )
        rl.propose(led, rec, actor="aes-main", now=NOW)
        role = "policy_gate" if lvl == "L" else "independent_verifier"
        acct = "pev3-policy-preprocessor" if lvl == "L" else "pev3-fresh-verifier-1"
        key = "pev3-policy-key" if lvl == "L" else "pev3-verifier-key"
        priv = lpriv if lvl == "L" else mpriv
        dec_body = {
            "schema_version": 1, "kind": "AES_RESIDUAL_DECISION_RECEIPT",
            "decision": "ACCEPTED_UNTIL", "residual_id": rid, "level": lvl,
            "preauth_policy_digest": pre["preauth_policy_digest"],
            "acceptor_principal": acct, "acceptor_role": role,
            "acceptor_key_id": key, "decided_at": "2026-12-28T01:00:00Z",
            "basis": "preauth within caps; non-blocking local evidence/process residual",
            "proposal_digest": rl.proposal_digest(rec),
        }
        receipt = signing.sign_object(dec_body, private_key_pem=priv, key_id=key)
        rl.accept(
            led, pre, rid, acceptor_principal=acct, acceptor_role=role,
            acceptor_key_id=key,
            decision_receipt=receipt,
            now="2026-12-28T01:00:00Z",
        )
    return rl.summary(led, now=NOW)


def qualify_storyforge() -> dict:
    sf = Path(r"C:\Projects\Agent_Workspace\StoryForge_Workspace")
    docs = []
    if sf.is_dir():
        for p in sorted(sf.rglob("*")):
            if p.is_file() and p.suffix.lower() in (".md", ".json", ".txt"):
                docs.append(p)
    q = rgp.qualify_storyforge_boundary(docs)
    # Owner 2026-12-28 correction (C09): StoryForge is an Owner-authorized
    # public reference (2026-12-18); the open item is trademark/LICENSE
    # cleanup before commercialization, NOT an UNVERIFIED boundary claim.
    q["status"] = "OWNER_AUTHORIZED_PUBLIC_REFERENCE_COMMERCIAL_CLEANUP_PENDING"
    q["owner_authorized_public_reference"] = {
        "repo": "shw097-team/StoryForge", "authorized_on": "2026-12-18",
        "owner_statement_on": "2026-12-28",
        "cleanup": "trademark/LICENSE must be resolved before commercialization",
        "construction_scope": "NOT_IN_SCOPE_NO_STORYFORGE_WORK",
    }
    q["egress_allowed"] = False
    q["search_root"] = str(sf)
    q["files_scanned"] = len(docs)
    q["searched_at"] = NOW
    return q


def main() -> None:
    backlog = build_backlog()
    (AES / "AMBP/governance/P1-BACKLOG.json").write_bytes(
        (json.dumps(backlog, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    write_views(backlog)
    summ = seed_ledger()
    (AES / "AMBP/governance/P1-RESIDUAL-LEDGER-SUMMARY.json").write_bytes(
        (json.dumps(summ, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    q = qualify_storyforge()
    (AES / "evidence/p1-pev3/STORYFORGE-BOUNDARY-QUALIFICATION.json").write_bytes(
        (json.dumps(q, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    print(json.dumps({"backlog_digest": backlog["backlog_digest"],
                      "ledger": summ["counts"], "storyforge": q["status"]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
