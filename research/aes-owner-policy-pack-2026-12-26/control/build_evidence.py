"""Build deliverable evidence indices (SOURCES.json, claims.json) and run-dir DAG state."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

RUN = Path(__file__).resolve().parents[1]
WS = RUN.parents[1]
DELIV = WS / "deliverables" / "aes-owner-policy-pack-2026-12-26"
TZ = timezone(timedelta(hours=8))
NOW = datetime.now(TZ).isoformat(timespec="seconds")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_sources() -> None:
    l3 = json.loads((RUN / "lanes" / "L3-external" / "sources.json").read_text(encoding="utf-8"))
    local = [
        {"id": "L01", "title": "AES_Owner政策包_研究與規劃_CKRS鑑定_2026-12-26.md", "kind": "local_primary_subject", "path": "source/AES_Owner政策包_研究與規劃_CKRS鑑定_2026-12-26.md", "sha256": "e27d61c3fd48bf3f926f9171aa42205e98b78215ebee6318b6c39ed1b123d299"},
        {"id": "L02", "title": "AES convergence research HANDOFF", "kind": "local_prior_session_handoff", "path": "deliverables/aes-convergence-link-optimization-2026-12-26/HANDOFF.md", "sha256": "7978ecdc94581067787f4319d9ecf619b63c0112a6e9087cce8d40c30563b30e"},
        {"id": "L03", "title": "AES convergence research report", "kind": "local_prior_session_report", "path": "deliverables/aes-convergence-link-optimization-2026-12-26/research/research-report.md", "sha256": "c7d512f7f8cf0dc4d4355e6d7c91b35f74ca6b7af8941e67e14dbbad4d10129b"},
        {"id": "L04", "title": "FORMAL-BASIS.json (FB-AES-CONVERGENCE-2026-12-26)", "kind": "local_prior_formal_basis", "path": "deliverables/aes-convergence-link-optimization-2026-12-26/FORMAL-BASIS.json", "sha256": "416277cd09c7c71398dab79365eb5b23664bb1f98f2c22decdde21575fa7c0cd"},
        {"id": "L05", "title": "JIT_CONVERGENCE_ADDENDUM.md", "kind": "local_prior_session_addendum", "path": "deliverables/aes-convergence-link-optimization-2026-12-26/research/JIT_CONVERGENCE_ADDENDUM.md", "sha256": "304624141947bdb90baf0b5635ddfcf6b9c7cae59163bf098e425f43d841201b"},
        {"id": "L06", "title": "AES 1.1.2 / AMBP r20 git HEAD", "kind": "local_git", "repo": "C:/Projects/Agent_Workspace/AES_Workspace/AES", "commit": "037a561499bea62a4024773ab6c2d337cf3d64bd"},
        {"id": "L07", "title": "CKRS 0.9.0 git HEAD", "kind": "local_git", "repo": "C:/Projects/Agent_Workspace/AES_Workspace/AES-CKRS", "commit": "b6f53da941b82692c575b07dedb6aedbc71a3414"},
        {"id": "L08", "title": "PA-ASES git HEAD", "kind": "local_git", "repo": "C:/Projects/Agent_Workspace/AES_Workspace/AES-PA-ASES", "commit": "fa3b4639fa5e8c3c11da0d9e24f5ee2f2ddbafe2"},
        {"id": "L09", "title": "Lane L1 AES codebase policy-surface map", "kind": "lane_report", "path": "research/aes-owner-policy-pack-2026-12-26/lanes/L1-codebase/REPORT.md"},
        {"id": "L10", "title": "Lane L2 convergence integration mapping", "kind": "lane_report", "path": "research/aes-owner-policy-pack-2026-12-26/lanes/L2-convergence/REPORT.md"},
        {"id": "L11", "title": "Lane L4 owner policy content draft", "kind": "lane_report", "path": "research/aes-owner-policy-pack-2026-12-26/lanes/L4-owner-policy/REPORT.md"},
        {"id": "L12", "title": "r21 candidate not admitted status", "kind": "local_candidate_status", "path": "research/aes-convergence-ambp-r21-promotion-2026-12-26/candidate/r21-not-admitted/CANDIDATE-STATUS.json"},
    ]
    write(DELIV / "SOURCES.json", {
        "schema_version": 1,
        "kind": "AES_POLICY_PACK_SOURCES",
        "generated_at": NOW,
        "note_zh": "外部來源（S01–S62）由 L3 子代理以唯讀公開 GET/API 實讀（web_search 額度受限）；本地來源為此次被鑑輸入與前 SESSION 正式依據。external entries copied from lanes/L3-external/sources.json。",
        "external_count": len(l3),
        "external_sources": l3,
        "local_sources": local,
    })


CLAIMS = [
    ("CL-01", "Owner 政策包可行且形狀由成熟實務定死：三層天花板（pack⊇AMBP⊇grant）、默認拒絕、三態/四路由、否決 LLM 授權閘", "VERIFIED_DIRECTION", ["L01 §一–二", "S22,S23,S10 支援分級/deny-overrides/獨立 checker", "arXiv:2610.16426 AuthGateBench"]),
    ("CL-02", "LLM 分類器不能當自動批准閘；AuthGateBench 有 1,400 實例、5 失效模式、決策不穩定", "VERIFIED_SINGLE_BENCHMARK", ["S01 (2026-10-12, arXiv:2610.16426)", "L3 REPORT A1"]),
    ("CL-03", "原文說 AuthGateBench 是 2026-11 且引 Sphere 晉升門檻 ≥30 次/接受率>90%/回滾實測", "CONTRADICTED", ["S01 date=2026-10-12", "S22 Sphere full page: thresholds NOT FOUND"]),
    ("CL-04", "Cedar 引擎 4.12.x；Cedar 只回 allow/deny、skip-on-error、無原生義務/三態；escalate 為外部合成", "CONTRADICTED_VERSION / VERIFIED_SEMANTICS", ["S07,S08 (Cedar v4.16.0 2026-12-16; cedarpy 4.12.3 2026-12-21)", "S09,S10"]),
    ("CL-05", "OPA v1.23.3 (2026-12-16) 決策日誌欄位可用；官方文件無 Python in-process SDK（只有 Go/REST/Wasm/IR）", "VERIFIED", ["S13,S14,S15,S16"]),
    ("CL-06", "不裝 OPA/Cedar 當 runtime，改封閉 schema JSON + stdlib 確定性查表 PDP + hash 鏈收據；外部引擎只 CI/shadow 差異核對", "QUALIFIED_DESIGN_JUDGMENT", ["L01 §二 問2", "S07-S16", "prototype/pdp_reference.py", "evidence/prototype-unittest.log"]),
    ("CL-07", "Refusal Loop (2026-12-01) 支持只指認越界參數不揭露替代值；130 故障、83 vs 1 次錯誤執行", "VERIFIED", ["S02 arXiv:2612.01151"]),
    ("CL-08", "ACaC (2026-12-02) 支持單一版本化宣告 lower 到多個強制點；分散副本會 authority drift", "VERIFIED", ["S03 arXiv:2612.03493"]),
    ("CL-09", "Pre-tool hooks 會 fail-open：8 harness/1,608 runs；subprocess hook 崩潰後 60/60 允許寫入；guard 腳本 16% fail-open-prone；parser 掉呼叫可繞過整回合授權", "VERIFIED (EXTERNAL PREPRINTS)", ["S27 arXiv:2612.16477", "S28 arXiv:2612.22175", "S29 arXiv:2612.17987"]),
    ("CL-10", "AES 1.1.2/r20 沒有任何政策引擎、hash 鏈、宿主 hook；policy_ref 只是自由字串 5 處；record_result 只收非空 JSON；verify_grant 二元 ALLOW/DENY；預算 tasks_max/wall_seconds_max 只驗形狀未強制", "VERIFIED_CODE_STATIC (read-only)", ["L1 REPORT §1–4", "affordances.json 252 anchors", "orchestrator.py:597-708,831-911", "jit_v1.py:277,295,296,749,750", "aes-joint.json:69-70"]),
    ("CL-11", "收斂研究 SESSION 正式依據只到研究報告；D2–D6 全部 PENDING；r21 候選 NOT ADMITTED；AES main 037a5614… clean", "VERIFIED", ["headers FORMAL-BASIS.json", "HANDOFF.md", "CANDIDATE-STATUS.json", "git rev-parse HEAD"]),
    ("CL-12", "政策包與收斂研究 29 WP 可映射：25 EXTEND、4 KEEP；D4 含 04A–04E+05B+06A；三個真衝突（tracked dedupe、D2/D3 閘門語意、五件待決 vs 修正 Owner 現況）已裁方向", "QUALIFIED_ANALYSIS (no construction)", ["L2 REPORT §2–6", "mapping.json wps=29 conflicts=16"]),
    ("CL-13", "原鑑定「五件內容層待 Owner 定版」與修正後 Owner 現況衝突；本 SESSION 改為 AI 依共識採用預設（policy_pack.v0.2.draft.json），不產生待裁決清單", "QUALIFIED_OWNER_DIRECTIVE", ["control/owner-correction-2026-12-26.md", "POLICY_PACK_DRAFT.md §10", "OWNER_SUMMARY.md"]),
    ("CL-14", "全遞迴封閉 schema（additionalProperties:false 每層）＋參考 PDP 在 38 unittest、10 步驟 hash 鏈與負向檢查（竄改收據、未知欄位、缺事實、壞預算形狀、amendment 沉默/預先委派不變量）下 fail-closed/deny-overrides/可重放", "VERIFIED_PROTOTYPE (not runtime)", ["evidence/prototype-unittest.log", "evidence/prototype-receipt.json", "prototype/pdp_reference.py", "policy_pack.schema.json"]),
    ("CL-15", "門檻數字（30 次、90%、15%、900s、配額 3、pass^5）與預算刻度", "INSUFFICIENT", ["L01 §六自評", "S22 thresholds not found", "policy_pack.v0.2.draft.json budget hard_caps=null", "calibration=PENDING_G0_CONVERGENCE_RECEIPT"]),
    ("CL-16", "把 D1–D6 當歷史裁決回放（原鑑定 §四）", "NOT_ADOPTED; REPLACED_BY_PP_GS_SEED_CASES", ["L01 §四 自評 INSUFFICIENT", "convergence OWNER_DECISIONS.md D1-D6 = pending owner decisions"]),
    ("CL-17", "宿主 PreToolUse hooks 存在（Codex CLI/Claude/Gemini 文件）→ 可作為 PEP 攔截點；但不證明 fail-closed，需自行驗證", "VERIFIED_EXISTENCE / NOT_TESTED_ON_THIS_HOST", ["S48,S49,S50", "L1 §3 插件包無 hooks.json", "arXiv:2612.16477"]),
    ("CL-18", "G0 前：政策包 v0.2 僅 AI 預設草案（未核准/未生效/未准入）；無任何 runtime 變更；無 r21 編制；不裁決 D2–D6", "VERIFIED_SESSION_BOUNDARY", ["policy_pack.v0.2.draft.json effective=false status=AI_ADOPTED_DEFAULT_DRAFT_NOT_ADMITTED", "git -C AES status --porcelain (empty)", "FORMAL-BASIS/HANDOFF"]),
    ("CL-19", "2026-12-01 後外部證據：主要來自 arXiv 預印本、vendor/practitioner 文章、GitHub/PyPI release metadata；非標準組織強共識；效果量不可直接外推 AES", "LIMITATION_DISCLOSED", ["L3 REPORT §E", "SOURCES.json"]),
]


def build_claims() -> None:
    write(DELIV / "evidence" / "verification" / "claims.json", {
        "schema_version": 1,
        "kind": "AES_POLICY_PACK_CLAIMS_LEDGER",
        "generated_at": NOW,
        "claim_ceiling": "TEST_ENV_ONLY",
        "grading_vocabulary": ["VERIFIED", "VERIFIED_DIRECTION", "VERIFIED_SINGLE_BENCHMARK", "VERIFIED_SEMANTICS", "CONTRADICTED", "QUALIFIED_DESIGN_JUDGMENT", "QUALIFIED_ANALYSIS", "QUALIFIED_OWNER_DIRECTIVE", "VERIFIED_PROTOTYPE", "INSUFFICIENT", "NOT_ADOPTED", "LIMITATION_DISCLOSED"],
        "external_verification_method": "L3 read-only public GET/arXiv API/GitHub API/PyPI JSON; web_search quota reached after 3 queries with no usable text",
        "claims": [{"id": i, "claim": c, "grade": g, "evidence": e} for i, c, g, e in CLAIMS],
    })


def build_dag() -> None:
    nodes = [
        ("T00", "Goal/PLAN/TASKS + authorized scope + DAG", [], "DONE", "GOAL.md,PLAN.md,TASKS.md,control/authorized-scope.json,control/dag.json"),
        ("T01", "Mount and run AES 1.1.2 / CKRS 0.9.0 toolchain", ["T00"], "DONE", "evidence/toolchain/*.json"),
        ("T02", "Snapshot input digests, git heads, convergence session status", ["T00"], "DONE", "evidence/snapshot/inputs.json"),
        ("T03", "L1 codebase policy-surface map (parallel lane)", ["T02"], "DONE", "lanes/L1-codebase/{REPORT.md,affordances.json}"),
        ("T04", "L2 convergence research integration & conflict analysis (parallel lane)", ["T02"], "DONE", "lanes/L2-convergence/{REPORT.md,mapping.json}"),
        ("T05", "L3 post-2026-12-01 external research & claim verification (parallel lane)", ["T02"], "DONE", "lanes/L3-external/{REPORT.md,sources.json}"),
        ("T06", "L4 owner-facing content layer defaults (parallel lane)", ["T02"], "DONE", "lanes/L4-owner-policy/{REPORT.md,decision_classes.draft.json}"),
        ("T07", "Main-agent cross-check, grading, claim ledger", ["T03", "T04", "T05", "T06"], "DONE", "evidence/verification/claims.json, SOURCES.json"),
        ("T08", "Policy pack v0.2 draft (JSON + schema + human-readable)", ["T07"], "DONE", "deliverables/.../policy_pack.v0.2.draft.json, policy_pack.schema.json, POLICY_PACK_DRAFT.md"),
        ("T09", "Reference PDP prototype + tests + scenario chain", ["T08"], "DONE", "prototype/*, evidence/prototype-unittest.log, evidence/prototype-receipt.json"),
        ("T10", "Integration blueprint (AES surfaces, r21 interface, WP mapping, backlog)", ["T07", "T08", "T09"], "DONE", "INTEGRATION_MAP.md, UPGRADE_BACKLOG.json"),
        ("T11", "Main report, plain-language Owner summary, sources, limitations", ["T08", "T09", "T10"], "DONE", "research-report.md, OWNER_SUMMARY.md, SOURCES.json"),
        ("T12", "Fresh independent reviewer + blocking remediation", ["T11"], "PENDING", "evidence/review/*"),
        ("T13", "Manifest, secret scan, non-force push, remote readback, closeout/handoff", ["T12"], "PENDING", "MANIFEST.json, SECRET-SCAN.json, REMOTE-READBACK.json, CLOSEOUT.md, HANDOFF.md"),
    ]
    write(RUN / "control" / "dag.json", {
        "schema_version": 1,
        "kind": "RESEARCH_EXECUTION_DAG",
        "goal": "G-AES-OWNER-POLICY-PACK-20261226",
        "plan": "P-AES-PP-20261226-R1",
        "updated_at": NOW,
        "nodes": [{"id": i, "task": t, "depends_on": d, "status": s, "evidence": e} for i, t, d, s, e in nodes],
    })
    write(RUN / "evidence" / "jit-orchestration-state.json", {
        "schema_version": 1,
        "kind": "JIT_ORCHESTRATION_STATE",
        "goal": "G-AES-OWNER-POLICY-PACK-20261226",
        "plan": "P-AES-PP-20261226-R1",
        "updated_at": NOW,
        "orchestration_profile": "JIT-ORCHESTRATION+HARNESS+LOOP+DYNAMIC-DAG",
        "ckrs_jit_state_ref": "jit-state.json",
        "nodes": [{"id": i, "status": s, "depends_on": d} for i, t, d, s, e in nodes],
        "parallel_lanes": ["T03", "T04", "T05", "T06"],
        "loop": {"max_rounds": 3, "family_limit": 2, "current_round": 1},
    })


if __name__ == "__main__":
    build_sources()
    build_claims()
    build_dag()
    print("built")
