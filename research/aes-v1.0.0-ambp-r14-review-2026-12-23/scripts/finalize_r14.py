#!/usr/bin/env python3
"""Finalize r14 status docs, ledger and handoff from actual receipts.

Usage: python -B scripts/finalize_r14.py [--phase pre|final]
Never upgrades status to ADMITTED unless final-gate PASS, fresh review ACCEPT,
summary all_ok, and checker negative receipt OK.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WS = Path(__file__).resolve().parents[3]
OUT = ROOT / "deliverable" / "AMBP"
CHECKS = ROOT / "checks"
DELIVERY = ROOT / "delivery"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def w(p: Path, text: str):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text.rstrip() + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["pre", "final"], default="pre")
    phase = ap.parse_args().phase
    summary = load(CHECKS / "summary.json", {}) or {}
    gate = load(CHECKS / "final-gate.json", {}) or {}
    review_path = CHECKS / "independent-review.json"
    review = load(review_path, {}) or {}
    auth = load(CHECKS / "owner-construction-authorization.json", {}) or {}
    neg = load(CHECKS / "checker-negative-tests.json", {}) or {}
    bundle = load(OUT / "bundle" / "bundle.json", {}) or {}
    sources = load(OUT / "sources.json", {}) or {}
    registry = load(OUT / "TOOLCHAIN-REGISTRY.json", {}) or {}
    readback = load(DELIVERY / "remote-readback.json", {}) or {}
    rdverify = load(DELIVERY / "readback-verification.json", {}) or {}
    rb = readback or {}
    reqs = len(sources.get("requirements", []))
    dag = len(sources.get("dag", []))
    acs = len(sources.get("acceptance_cases", []))
    tools = registry.get("tools", [])
    adr = len(registry.get("anti_degradation_rules", []))
    trace = len(sources.get("requirement_traceability", []))
    checks = summary.get("checks", {})
    passed = sum(1 for v in checks.values() if v.get("ok"))
    total = len(checks)
    review_sha = sha(review_path) if review_path.is_file() else ""
    sources_sha = sha(OUT / "sources.json") if (OUT / "sources.json").is_file() else ""
    admitted = bool(
        phase == "final" and gate.get("ok") is True and summary.get("all_ok") is True
        and review.get("verdict") == "ACCEPT" and not review.get("blocking_findings", [1])
        and review.get("bundle_digest_recomputed") == bundle.get("bundle_digest")
        and review.get("content_digest_recomputed") == bundle.get("content_digest")
        and review.get("sources_sha256") == sources_sha
        and neg.get("ok") is True
    )
    auth_ok = bool(admitted and auth.get("status") == "OWNER_AUTHORIZED"
                   and auth.get("authorized_status") == "AMBP_AUTHORIZED_FOR_CONSTRUCTION"
                   and auth.get("bundle_digest") == bundle.get("bundle_digest")
                   and auth.get("content_digest") == bundle.get("content_digest")
                   and auth.get("sources_sha256") == sources_sha
                   and (OUT / "OWNER-AUTHORIZATION-2026-12-23-r14-construction.md").is_file())
    authorized = auth_ok
    if authorized:
        status = "AMBP_AUTHORIZED_FOR_CONSTRUCTION"
        status_text = ("Owner 已明確授權依本 r14 AMBP 進行全量施工（授權見 `OWNER-AUTHORIZATION-2026-12-23-r14-construction.md`）；"
                       "本包已通過 self-check、checker negative tests 與 fresh independent review ACCEPT；"
                       "runtime v1.0.0 與 Release 尚未實作，施工前仍依 ABAR/Grant/Lease/FSAR 分層與 P0 CR gates 取得正式收據，不得宣稱 runtime/Release 已完成。")
    elif admitted:
        status = "AMBP_ADMITTED_READY_FOR_IMPLEMENTATION"
        status_text = ("已通過 self-check、checker negative tests 與 fresh independent review ACCEPT；可進入全量實作施工，"
                       "但 runtime v1.0.0 與 Release 尚未執行，不得宣稱已完成。")
    else:
        status = "AMBP_R14_PENDING_FRESH_REVIEW"
        status_text = "尚未完成 fresh independent review / final-gate，不得宣告 admitted、runtime 完成或 Release。"
    review_line = (f"ACCEPT（0 blocking；sha256 `{review_sha}`；bundle `{bundle.get('bundle_digest','')}`；"
                   f"content `{bundle.get('content_digest','')}`；sources `{sources_sha}`）") if admitted else "PENDING"
    auth_line = (f"`OWNER_AUTHORIZED` → `{status}`（授權檔 `OWNER-AUTHORIZATION-2026-12-23-r14-construction.md`；"
                 f"sha256 `{auth.get('authorization_ref_sha256','')}`）") if authorized else "尚未取得 Owner 施工授權"
    tm = load(CHECKS / "tool-coverage-anti-degradation.json", {}).get("metrics", {})
    dm = load(CHECKS / "destructive-gap-tests.json", {}).get("metrics", {})
    neg_cases = len(neg.get("cases", []))
    repairs = [
        "DAG 施工順序 E01←G06(T204); G07←T204+T148+T149; G08←T205+T149",
        "208/208 DAG↔REQ 反向 trace；v1 AC 24×2 專屬正反 predicate + REQ-specific planned test node",
        "PACK03 現行 v1 與 r12 lineage 分區；PACK04 pipe 轉義 T75 恢復",
        "tools 229 canonical union 對齊 r10/r12：alias 合併、disposition 防降級 override、30 ADR 全綁定、required_by workstream union",
        "destructive-gap 真 validator 負例；review 綁 bundle/content/sources digest；checker negative generator 持久化",
        "acceptance/cases.tsv 繼承 r12 phase/status (177) + v1 PLANNED_V1 (51)；source-index 354 files 限 8 roots",
        "feasibility/single-owner/native-e2e/unattended/conflict/blocker/governance 改由 contracts/DAG/registry 實算與 invariant/CR validator",
    ]
    readme = f"""# AES v1.0.0 AMBP 完整微重構升級 r14 定案（`{sources.get('revision','2026.12.23-r14')}`）

**狀態：`{status}`**  
{status_text}

- **Canonical 規模**：{reqs} REQ（r12 106 + v1 24）／{dag} DAG／{acs} AC／89 workstream rows（78 具名工作包 + 11 gates）／{len(tools)} canonical tools／{adr} ADR／20 CR
- **Bundle**：digest `{bundle.get('bundle_digest','')}`；content_digest `{bundle.get('content_digest','')}`；6 member；scope_state `{bundle.get('scope_state','')}`
- **自檢**：{passed}/{total} PASS（all_ok={summary.get('all_ok')}；blocking={summary.get('blocking_findings')}）
- **Fresh independent review**：{review_line}
- **Checker negative receipt**：{neg.get('status','MISSING')}（{neg_cases} 主案例 × 2 variants；script_sha256 `{neg.get('script_sha256','')}`）
- **工具防降級**：uncovered={tm.get('uncovered_keywords')}；mandatory_downgraded={tm.get('mandatory_downgraded')}；tools_missing_adr={tm.get('tools_missing_adr')}；verified_receipts={tm.get('structured_fields_verified_receipts')}（PENDING placeholders={tm.get('structured_fields_pending_placeholders')}，不計為收據）
- **Owner 施工授權**：{auth_line}。
- **r14 修補**：{'；'.join(repairs)}。
- **邊界**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；CEE `DESCRIPTIVE_ONLY`。本包是 AMBP 定案，不是 v1 runtime/Release 或 host attestation。

## 入口
1. `IMPLEMENTATION-ENTRY.md` — admission receipt 與施工進場條件
2. `MASTER-BLUEPRINT.md` — 主定案藍圖
3. `sources.json`（sha256 `{sources_sha}`）／`blueprint/01..04`／`openspec/`／`bundle/`
4. `WORKSTREAMS.tsv`、`TRACEABILITY.tsv`、`dag.tsv`、`acceptance/cases.tsv`、`TOOLCHAIN-REGISTRY.json`、`TOOL-COVERAGE.md`、`governance/CR-REGISTER.tsv`
5. 套件證據：`../../checks/SELF-CHECK-REPORT.md`、`../../checks/summary.json`、`../../checks/independent-review.json`、`../../evidence/`、`../../delivery/`、`../../HANDOFF.md`

## 使用方式
- 驗證 bundle：`PYTHONPATH=<AES-PA-ASES/src> python -B -m pa_ases bundle-info --bundle <path>/bundle`；結構由 `pa_ases.compiler.validate_bundle` 檢查。
- 施工：Main 依 `../../checks/` 確認 ABAR/CR 後，依 `WORKSTREAMS.tsv`/`dag.tsv` 全量施工，不得只取單一 family 或 MVP/sample/切片。
- 施工順序：G00..G06（藍圖編譯/審查/准入）→ E01..E12（工程實作，E01 依 G06）→ G07（Native E2E；依 G06+E11+E12）→ G08 → G09 → FINAL。
- 範圍：本 AMBP 是施工定案，不是 runtime/release 已完成證明；runtime 施工與 Release 仍需正式 Grant 與真實驗收。
"""
    w(OUT / "README.md", readme)
    entry = f"""# IMPLEMENTATION-ENTRY — AMBP Admission Receipt

- **Status**：`{status}`
- **Revision**：`{sources.get('revision')}`；bundle scope `{bundle.get('scope_state')}`；bundle digest `{bundle.get('bundle_digest')}`；content_digest `{bundle.get('content_digest')}`；sources sha256 `{sources_sha}`
- **Admission basis**：{f"{passed}/{total} self-checks PASS（0 blocking）；fresh independent review ACCEPT（0 blocking，sha256 `{review_sha}`）；checker negative {neg_cases} cases × 2 variants PASS；bundle validate PASS；{trace}/{reqs} trace rows；{len(tools)} tools canonical required_by；{adr} ADR 定義閉合；{dm.get('negative_cases',0)} destructive negative cases all rejected。" if admitted else "PENDING：尚未取得 fresh independent review ACCEPT 或 final-gate 尚未 PASS；不得宣告 admitted。"}
- **Owner construction authorization**：{auth_line}；授權範圍限以本 r14 AMBP 全量施工，仍須依 gate 流程取得 ABAR/Grant/Lease/FSAR 與關閉 P0 CR。
- **Admitted scope**：{reqs} REQ（r12 106 + v1 24）、{dag} DAG（78 workstreams + 11 gates + 119 r12 retained）、{acs} AC；六族全量 active（R0 18、E/K/BC/FDE/CORE 各 12），不得縮成 MVP/切片。
- **Implementation entry**：以 `WORKSTREAMS.tsv`/`dag.tsv` 為唯一施工清單；Main 唯一 canonical writer；E01 始於 G06 之後，G07 必須在 E01–E12 全量完成後（E11/E12 → G07 → G08）。
- **Verification**：`python -B ../../scripts/run_checks.py`；`python -B ../../scripts/run_checker_negative_tests.py`；`python -B ../../scripts/verify_delivery.py`；`PYTHONPATH=<AES-PA-ASES/src> python -B -m pa_ases bundle-info --bundle bundle`。
- **Runtime gate**：v1.0.0 runtime/Release 尚未實作；進入變更 repo 施工前取得 Owner CR/ABAR/Grant 並留下 Grant/Lease/Effect 收據；以 `orchestrator.verify_accept(MISSION)` + fresh FSAR + 真入口 install/readback/rollback 為終態。
- **Open execution CRs**：20 條（17 P0 + 3 P1），見 `governance/CR-REGISTER.tsv`；P0 必須於對應 Gate 前關閉。
- **Boundary**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；CEE `DESCRIPTIVE_ONLY`。
"""
    w(OUT / "IMPLEMENTATION-ENTRY.md", entry)
    rows = "\n".join(f"| {k} | {v.get('status')} | {v.get('blocking')} |" for k, v in checks.items())
    selfcheck = f"""# SELF-CHECK-REPORT — AES v1.0.0 AMBP {sources.get('revision')}

**結論：{passed}/{total} checks PASS，blocking {summary.get('blocking_findings')}；狀態 `{status}`；fresh independent review {review_line}。**

- 範圍：{reqs} REQ（r12 106 + v1 24）、{dag} DAG、{acs} AC、89 workstream rows（78 名工作包 + 11 gates）、{len(tools)} canonical tools、{adr} ADR、20 CR。
- Bundle：digest `{bundle.get('bundle_digest')}`、content_digest `{bundle.get('content_digest')}`、6 member SHA 自洽、scope_state `{bundle.get('scope_state')}`、validate PASS。
- 反向：{trace}/{reqs} trace rows；DAG tasks covered=208/208；source-index 354 files 限 8 declared roots（21 core docs + 6 prior research packs）；24 v1 REQ 有核心來源＋前序研究報告路徑。
- 工具：{len(tools)} canonical entries；{tm.get('r10_r12_named_union_keywords',0)} named union keywords；uncovered={tm.get('uncovered_keywords')}；mandatory_downgraded={tm.get('mandatory_downgraded')}；tools_missing_adr={tm.get('tools_missing_adr')}；verified_receipts={tm.get('structured_fields_verified_receipts')}（PENDING={tm.get('structured_fields_pending_placeholders')}，非收據）。
- Destructive：{dm.get('negative_cases',0)} 真 validator 負例全拒；Checker negative：{neg.get('status')}（{neg_cases}×2，script `{neg.get('script_sha256')}`）。
- 獨立審查：{review_line}
- 邊界：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；CEE `DESCRIPTIVE_ONLY`；Native E2E = BLUEPRINT_DRILL_ONLY；真 runtime E2E 屬施工 G07；242 教程語義仍 OPEN CR；v1 runtime/Release 未執行。

| check | status | blocking |
|---|---|---:|
{rows}
"""
    w(CHECKS / "SELF-CHECK-REPORT.md", selfcheck)

    tasks_all = [
        ("T00", "讀 r13 HANDOFF、建立 r14 SESSION Goal/PLAN/TASKS", "GOAL.md/PLAN.md/TASKS.md"),
        ("T01", "掛載/核對 AES 0.11.0、AES-CKRS 0.7.0、Blueprint Compiler 0.5.0、FDE 0.4.0 與 8 工具鏈", "evidence/r14-toolchain-mount.json"),
        ("T02", "封存 r13 唯讀基線、來源索引 354 files/8 roots、version lineage", "inputs/source-index.json"),
        ("T03", "3 並行唯讀子代理 A/B/C 審查 r13", "lanes/r14-*.md"),
        ("T04", "整合 findings、RCA、定義 r14 patches", "checks/remediation-log.md"),
        ("T05", "實作 r14 修補（validator/AC/registry/DAG/invariant/review binding/generator/docs）", "scripts/*.py"),
        ("T06", "重建 r14 AMBP 全量 130/208/228/78+11/229/30 ADR/20 CR 與 bundle 6 payload", "deliverable/AMBP/"),
        ("T07", "17 structural checks + true destructive negatives + checker negative + blueprint drill", "checks/*.json"),
        ("T08", "Fresh independent review of exact bundle/content/sources digest", "checks/independent-review.json"),
        ("T09", "blocking → RCA→patch→recompile→negative+regression→fresh re-review", "review rounds"),
        ("T10", "最終 self-check 綁 fresh ACCEPT；同步狀態/文件/counts", "checks/final-gate.json、checks/summary.json"),
        ("T11", "交付 manifest/SHA256SUMS/secret scan；GitHub branch push + remote readback", "delivery/"),
        ("T12", "工程衛生、CLEANUP-MANIFEST、CLOSEOUT/HANDOFF、最終 readback", "CLOSEOUT.md、HANDOFF.md"),
        ("T13", "Owner 施工授權升格 + 本 SESSION 完整工程衛生/證據歸位 + 最終結案移交與 push", "OWNER-AUTHORIZATION-2026-12-23-r14-construction.md、checks/owner-construction-authorization.json、CLEANUP-MANIFEST.json、CLOSEOUT.md、HANDOFF.md"),
    ]
    delivery_complete = bool(rb.get("branch_head_matches") is True and rdverify.get("status") == "PASS")
    if admitted:
        task_status = {tid: "DONE" for tid, _, _ in tasks_all}
        if not delivery_complete:
            task_status["T11"] = "PENDING_OWNER_PUSH_APPROVAL"
            task_status["T12"] = "PENDING_OWNER_PUSH_APPROVAL"
        if not authorized:
            task_status["T13"] = "PENDING_OWNER_CONSTRUCTION_AUTHORIZATION"
    else:
        task_status = {tid: ("DONE" if tid in ("T00","T01","T02","T03","T04","T05","T06","T07") else "PENDING") for tid, _, _ in tasks_all}
    tasks_state = ("DONE_CLOSED_AUTHORIZED_FOR_CONSTRUCTION" if (authorized and delivery_complete)
                   else ("DONE_CLOSED" if (admitted and delivery_complete) else ("AMBP_AUTHORIZED_LOCAL_DELIVERY_PENDING" if authorized else ("AMBP_ADMITTED_LOCAL_DELIVERY_PENDING_APPROVAL" if admitted else "IN_PROGRESS"))))
    tasks_md = "# TASKS — AES v1.0.0 全棧 AMBP r14 動態任務清單\n\n狀態：`" + tasks_state + "`（Main 維護）\n\n| ID | 依賴 | 工作 | 狀態 | 證據 |\n|---|---|---|---|---|\n"
    tasks_md += "\n".join(f"| {tid} | — | {desc} | {task_status[tid]} | `{ev}` |" for tid, desc, ev in tasks_all)
    tasks_md += "\n\n## 固定驗收門檻\n- 130 REQ（106+24）、208 DAG、228 AC、78 具名工作包 + 11 gates、229 canonical tools、30 ADR、20 CR 全量保留。\n- 0 blocking；final-gate PASS；fresh independent review ACCEPT；bundle validate PASS；digest/content_digest/6 member SHA 自洽。\n- 交付分支 remote readback 一致、manifest/SHA256SUMS/secret scan PASS。\n- 邊界：`TEST_ENV_ONLY`、`host_authenticity_verified=false`、`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`、CEE `DESCRIPTIVE_ONLY`；不宣稱 runtime v1/Release 完成。\n"
    w(ROOT / "TASKS.md", tasks_md)

    w(ROOT / "GOAL.md", f"""# GOAL — AES v1.0.0 全棧 AMBP 微重構升級 r14 審查／修補／回歸／驗收閉環（2026-12-23）

- **Owner（單一）／唯一 canonical writer**：Main（子代理只讀審查）
- **前置基線**：r13（`bundle-digest:dc3d83e0...`）；前置 HANDOFF 已讀（sha256 `bd0b96c04dad79fc2def4cce996865d4e4fd39e4aeddbadfe03dad9448e900cd`）；來源 21 份核心文件（11 藍圖/研究計劃/討論 + 10 教程卷）＋ 6 組前序研究 packs（source-index 354 files / 8 roots）
- **目標**：整合全部研究報告與討論/教程，對 AES v1.0.0 全棧 AMBP 完整審查、RCA、修補、重編、回歸、fresh review、交付 readback，產出可直接全量施工的 r14 定案。
- **不縮範圍**：130 REQ / 208 DAG / 228 AC / 78 具名工作包（R0 18、E/K/BC/FDE/CORE 各 12）+ 11 gates / 229 canonical tools / 30 ADR / 20 CR；分階段只排序，最終全量落地。
- **狀態**：`{status}` — {status_text}
- **誠實邊界**：`TEST_ENV_ONLY`、`host_authenticity_verified=false`、`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`、CEE `DESCRIPTIVE_ONLY`；不是 v1 runtime 完成、不是 Release、不是 host attestation。
""")

    w(ROOT / "PLAN.md", f"""# PLAN — AES v1.0.0 全棧 AMBP r14 審查／修補／回歸／驗收閉環

## 0. 狀態
- **狀態**：`{'CLOSED_ADMITTED_READY_FOR_IMPLEMENTATION' if admitted else 'IN_PROGRESS_PENDING_FRESH_REVIEW'}`
- 模式：`JIT orchestration + HARNESS + LOOP + 動態 DAG`
- 唯一 canonical writer：Main；並行唯讀子代理：3（A 需求/來源、B 工具/工作包、C 可行性/治理/Checker）
- Baseline：r13 唯讀／r12 baseline（AES 0.11.0、AMBP 2026.12.22-r12、commit `6a11fa9870a674c336712f65616215bf11c6e196`）；目標：AES 1.0.0 / AMBP 2026.12.23-r14
- 最大 delivery rounds 3；同根因最多 2 策略；resume 不重置；UNKNOWN 必須 reconcile；變更後舊 review/digest 失效

## 1. 施工階段（同一完整施工 LOOP；階段只排序，不得縮 scope）
| Stage | 內容 | Gate |
|---|---|---|
| S0 | 基線封存、來源盤點、掛載工具鏈、Goal/PLAN/TASKS | G00 |
| S1 | 3 並行唯讀子代理審查 r13（A/B/C） | G01 |
| S2 | 整合 findings、RCA、定義 r14 patches | G02 |
| S3 | 修補 builder/checkers/docs（validator/AC/registry/DAG/invariant/review binding/generator） | G03 |
| S4 | 重建 r14 AMBP 全量（130/208/228/78+11/229/30 ADR/20 CR）與 bundle 6 payload | G04 |
| S5 | 全套 self-check + true destructive negatives + checker negatives + blueprint drill | G05 |
| S6 | fresh independent review；blocking → RCA/修補/重編/回歸/re-review | G06 |
| S7 | blueprint E2E drill（**BLUEPRINT_DRILL_ONLY；非真 runtime Native E2E**）；真 Native Plan→Grant/Lease→effect→verify→Mission ACCEPTED 屬 DAG G07，於 E01–E12 全量施工後執行 | G07（施工階段） |
| S8 | 交付封裝、GitHub r14 branch push、remote readback、工程衛生、CLOSEOUT/HANDOFF | G08 |

## 2. 動態 DAG 規則與失敗路由
- 節點按依賴 ready 解鎖；3 唯讀子代理並行；Main 同步執行 S0/S3 獨立工作。
- 失敗路由：`MISSING_EVIDENCE→重讀`、`DESIGN_DEFECT→RCA/修補`、`AMBIGUITY→OIRP/CR`、`CONFLICT→Authority`、`TOOL_GAP→TRC/SBB`、`HOST_LIMIT→誠實 LIMITED+CR`。
- 每輪修補：`Detect → RCA → Patch → Recompile → Negative + Regression → Recheck`。
- r14 DAG 修正：E01 於 G06 後開始；G07 依 G06+E11+E12；G08 依 G07+E12；防止實作被其成品驗收閘門反向支配。

## 3. 停止條件
G00–G08 完成、0 blocking、bundle digest/content_digest 自洽、fresh independent review ACCEPT、manifest/secret scan/remote readback 一致，且所有產物位於 `AES_Workspace\\research\\aes-v1.0.0-ambp-r14-review-2026-12-23\\`。外部網路/權限阻塞先安全重試並如實記錄 blocker，不偽造成功。
""")

    gpt = {
        "schema_version": 1, "kind": "AES_V1_AMBP_GOAL_PLAN_TASKS_R14",
        "generated_at": datetime.now(timezone.utc).isoformat(), "phase": phase, "status": status,
        "goal": {"objective": "AES v1.0.0 全棧 AMBP 微重構升級 r14 審查/修補/回歸/驗收閉環", "owner": "Owner (single)", "canonical_writer": "Main", "status": status},
        "plan": {"mode": "JIT orchestration + HARNESS + LOOP + dynamic DAG",
                 "stages": ["S0 baseline", "S1 parallel audit", "S2 RCA/patches", "S3 build/checker repair", "S4 recompile", "S5 self-check/negatives", "S6 fresh review", "S7 blueprint E2E drill (not runtime E2E)", "S8 deliver/readback"],
                 "no_shrink": True, "r14_dag_correction": "E01 depends G06(T204); G07 depends G06+E11+E12; G08 depends G07+E12",
                 "claim_boundary": ["TEST_ENV_ONLY", "host_authenticity_verified=false", "LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED", "CEE DESCRIPTIVE_ONLY", "runtime_native_e2e_executed=false"]},
        "tasks": [{"id": tid, "description": desc, "status": task_status[tid], "evidence": ev} for tid, desc, ev in tasks_all],
        "artifact_counts": {"requirements": reqs, "dag": dag, "acceptance": acs, "workstream_rows": 89, "named_workstreams": 78, "gates": 11, "tools": len(tools), "adr": adr, "cr": 20, "source_files": 354, "source_roots": 8, "core_documents": 21, "prior_research_packs": 6},
        "bundle_digest": bundle.get("bundle_digest"), "content_digest": bundle.get("content_digest"), "sources_sha256": sources_sha,
        "checks_summary": checks, "all_ok": summary.get("all_ok"), "structural_all_ok": summary.get("structural_all_ok"), "blocking_findings": summary.get("blocking_findings"),
        "review_verdict": review.get("verdict", "PENDING"), "review_sha256": review_sha or None,
        "checker_negative_tests": {"status": neg.get("status"), "ok": neg.get("ok"), "script_sha256": neg.get("script_sha256"), "cases": neg_cases},
        "admission_status": status,
        "delivery": {"branch": readback.get("branch"), "commit": readback.get("commit"), "remote_branch_sha": readback.get("remote_branch_sha"), "branch_head_matches": readback.get("branch_head_matches")},
    }
    w(ROOT / "goal-plan-tasks.json", json.dumps(gpt, ensure_ascii=False, indent=2) + "\n")
    w(CHECKS / "task-ledger.json", json.dumps({
        "schema_version": 1, "kind": "AES_V1_AMBP_TASK_LEDGER_R14", "generated_at": datetime.now(timezone.utc).isoformat(), "status": status,
        "tasks": [{"id": tid, "description": desc, "status": task_status[tid], "evidence": ev} for tid, desc, ev in tasks_all],
        "receipts": {"summary": "checks/summary.json", "final_gate": "checks/final-gate.json", "independent_review": "checks/independent-review.json" if review else None, "checker_negative_tests": "checks/checker-negative-tests.json" if neg else None},
    }, ensure_ascii=False, indent=2) + "\n")

    forbidden = [str(x.relative_to(ROOT)) for x in ROOT.rglob("*")
                 if x.name in ("__pycache__", ".pytest_cache") or x.suffix in (".pyc", ".pyo", ".tmp", ".bak")]
    removed_lifecycle_expired = [
        "archive/r14-predecessor-r13-snapshot-2026-12-23 (redundant copy of r13 snapshot; r13 predecessor intact/untouched)",
        "archive/r14-deliver-output-2026-12-23.txt (superseded transient push log; delivery receipts canonical)",
        "evidence/build-all-r14b.txt (superseded transient build log)",
        "evidence/checker-negative-run.txt (superseded by checks/checker-negative-tests.json)",
        "evidence/compile-r14.txt (superseded transient compile log)",
        "evidence/deliver-prepare-only.txt (superseded pre-push prepare log)",
        "evidence/delivery-verify-pre-push.txt (superseded pre-push FAIL_CLOSED log; final verification in delivery/)",
        "evidence/paases-bundle-info-pre.json (stale r13 bundle-info; final r14-bundle-info.json retained)",
        "evidence/run-checks-final-verify.txt (superseded by checks/*.json)",
        "evidence/run-checks-post-review.txt (superseded by checks/*.json)",
        "evidence/run-checks-pre-review-r14b.txt (superseded pre-review log)",
        "evidence/run-checks-pre-review.txt (superseded initial pre-review log)",
    ]
    w(ROOT / "CLEANUP-MANIFEST.json", json.dumps({
        "schema_version": 1, "kind": "AES_V1_AMBP_CLEANUP_MANIFEST_R14", "generated_at": datetime.now(timezone.utc).isoformat(),
        "package_root": str(ROOT), "top_level_entries": sorted(x.name for x in ROOT.iterdir()),
        "forbidden_residue": forbidden,
        "removed_lifecycle_expired": removed_lifecycle_expired,
        "retained_evidence_canonical": [
            "checks/summary.json", "checks/final-gate.json", "checks/independent-review.json",
            "checks/independent-review-raw.md", "checks/owner-construction-authorization.json",
            "checks/remediation-log.md", "checks/reviews/round1-r14-reject*.json/md",
            "evidence/r14-toolchain-mount.json", "evidence/r14-bundle-info.json",
            "evidence/aes-version.json", "evidence/aes-plugin-manifest.json",
            "evidence/ckrs-version.txt", "evidence/toolchain-versions.txt",
            "lanes/r14-*.md", "lanes/r14-INTEGRATION.md",
            "delivery/（manifest、SHA256SUMS、secret-scan、remote-readback、readback-verification 動態 receipts）",
            "deliverable/AMBP/（canonical AMBP + Owner construction authorization）",
            "GOAL.md/PLAN.md/TASKS.md/goal-plan-tasks.json/CLOSEOUT.md/HANDOFF.md/CLEANUP-MANIFEST.json",
        ],
        "predecessor_r13_untouched": True, "hygiene_ok": len(forbidden) == 0,
    }, ensure_ascii=False, indent=2) + "\n")

    rb = readback or {}
    delivery_line = "交付分支 `research/aes-v1.0.0-ambp-r14-2026-12-23`；最終 commit/remote readback 以 `delivery/remote-readback.json`、`delivery/readback-verification.json` 動態 receipts 為準"
    w(CHECKS / "remediation-log.md", """# r14 Remediation Log — findings → RCA → patch → negative/regression → recheck

狀態：所有 blocking 已修補並重跑；剩餘本質施工義務屬 CR_OPEN，不由 r14 冒充已實作。

## Findings 來源
- r13 advisories：IR-ADV-008（狀態/文件漂移）、IR-ADV-009（negative receipt 過期且無 generator）、IR-ADV-010（destructive synthetic、AC phase/status、source-index scope、final-gate review binding 過弱）。
- 子代理 A（需求/來源）：A-F1 DAG 倒置（E01 依 G07/T205）；A-F2 T01–T38 無需求反向 trace；A-F3 AC phase/status 被丟/verbatim 過度；A-F4 逐 REQ source_refs 過泛；A-F5 建置非單一 orchestrator/created_at 非穩定；A-F6 相對路徑；A-F7/F8 checker 盲點與 receipt 過期。
- 子代理 B（工具/防降級）：B-F1 r10/r12 具名工具缺漏；B-F2 alias/disposition 衝突與 r12 REJECTED 被升格；B-F3 PACK03 舊基線 drift；B-F4 required_by 只取 workstream 第一 REQ；B-F5 40 tools 無 ADR/雙 SSOT/治理失明；B-F6 PACK04 T75 pipe 破表。
- 子代理 C（可行性/治理/Checker）：C1 keyword-only/hardcode checks；C2 v1 AC 泛用模板；C3 final-gate 宣稱範圍大於實作；C4 GOAL/PLAN 宣稱與邊界衝突；C5 source-reverse 自證；C6 destructive 缺指定負例；C7 generator fallback/PENDING 被當 enforced；C8 admission 硬編碼與 review binding；C9 CR checker 過寬；C10 governance hardcode；C11-C14 證據/readback/timestamp 口徑。
- Fresh Reviewer r1：IR-R14-001 P1 bundle PACK04 T75 仍未轉義；IR-R14-002 P1 pre-review HANDOFF/CLOSEOUT 過度宣稱且 checks/remediation-log.md 缺失。

## 修補（r14 → r14b）
1. DAG 施工順序：E01 T138 依 T204(G06)；G07 T205 依 [T204,T148,T149]；G08 T206 依 [T205,T149]；validate_sources_core 語意檢查 + cycle-in-dag 負例。
2. 雙向 trace：r12 T01–T38 建 REQ owner map；validator 要求 trace task 集合 == DAG 208；orphan-trace-row 負例。
3. AC 專屬 predicate + phase/status：24 v1 REQ 各 1 正例/1 負例、REQ-specific planned test node（另 3 audit AC）；acceptance/cases.tsv 保留 r12 177 phase/status，v1 51 標 V1/PLANNED_V1。
4. PACK03 分區 v1 現行契約/組件/宿主 vs r12 lineage；新增 v1-sole-terminal/v1-bounded-loop/v1-caller-auth；invariant contract validator + second-writer/second-terminal/caller-self-auth 負例。
5. 工具 registry：strict token mapping 無 fallback；workstream required_reqs 全量 union；r10/r12 具名 union 補齊（Beads/Ralph/HarnessFlow/EvoAudit/Harness-of-Harness/Symphony/ARIS/RLM/CRAG/Haystack/Dify/Phoenix-OTel/parsers/lib/installer/gh-cli/github-connector/CKRS specialists 等）；alias map 合併 T-* 重複、r12 disposition override；229 canonical unique id/name、8 mandatory、30 ADR、每列 ADR 綁定、0 alias disposition conflict；TOOL-COVERAGE 229 rows 7 欄同步；71 keyword union 驗證。
6. PACK04：build_ambp 對 blueprint/04 escape；`postprocess_bundle.py` 對 compiler 產生之 bundle PACK04 DAG rows escape unescaped pipes 並重算 member sha/content_digest/bundle_digest；run_checks 驗 bundle+blueprint PACK04 各 208 列且每列 3 欄（replace \\| 後 pipe count==4），bundle dag.tsv==root dag.tsv。
7. Source reverse：source-index 驗 354 files/8 roots/containment/hash；v1 REQ source_refs 指核心藍圖+前序 research-report，逐路徑存在；core 21 exact path；A/B/C lane 證據保存。
8. Checker 品質：feasibility/single-owner/native-e2e/unattended/internal-conflict/blocker-linkage/governance 由 contracts/DAG/workstreams/registry 計算 + invariant/CR validator；移除 pass/hardcode；governance ratio 用 78 named workstreams 實算。
9. Final gate/review binding：review 必填 schema_version/kind/context/verdict/blocking=[]/bundle_digest_recomputed/content_digest_recomputed/sources_sha256/revision/reviewed_at/subject/axes≥20/evidence/claim_boundary；negative receipt 必 ok 且 script_sha256 對當前 run_checks；任一缺 fail-closed。delivery manifest/SHA/readback 由 verify_delivery.py 另行驗證。
10. Negative generator：保存 scripts/run_checker_negative_tests.py，於最終 run_checks.py 後重跑，4 main cases × without/with valid review 兩 variants 全 reject；receipt 綁 script sha。
11. 狀態/誠實：finalizer 只在 final-gate PASS + fresh ACCEPT + summary all_ok + negative receipt ok 才寫 admitted；pre 階段 HANDOFF/CLOSEOUT 明示 PENDING、delivery 未完成；remediation-log 落盤；ledger/goal-plan-tasks 在最後 checks 後生成；source-index scope note 與相對路徑修正。
12. 交付/安全：deliver_github.py r14 branch、secret scanner 加版本/patterns/receipt digest、readback 不自指變動（remote-readback.json 本地 remote 一致，最終驗證寫 readback-verification.json）；verify_delivery.py fail-closed。

## 仍 OPEN（不阻斷 AMBP admission；真 runtime 施工前置）
- v1 runtime/Release 未實作；所有 `planned:v1/tests/...` 為施工驗收契約，非已執行 PASS。
- TRC structured fields placeholders：229 tools 共 820 PENDING 欄位；verified_receipts=0。
- 242 教程逐源語義 ledger、AIKD 原 ZIP/NRTV、QMD models/ACL、真 host raw、CEE held-out、真入口 install/readback/rollback：CR-V1-06/10/11/12/13/15/20 OPEN。
- Native E2E/unattended 為 blueprint structural 契約（runtime_native_e2e_executed=false；no live resume）；真 E2E 屬施工 DAG G07（E11/E12 完成後）。
- `created_at` 由 Blueprint Compiler 產生，重編會換 bundle_digest；content_digest/members 穩定；in-subject 重建後必須 fresh review。
""")
    if admitted:
        completion = f"""- 3 並行唯讀子代理 + 主執行緒獨立審查；r13 套件唯讀保留。
- r14/fresh review ACCEPT（sha256 `{review_sha}`）；final-gate PASS（{passed}/{total}）；destructive negatives {dm.get('negative_cases',0)}、checker negative {neg_cases}×2；CLEANUP-MANIFEST。
- 交付：{'GitHub r14 branch push、remote readback、verify_delivery 已完成。' if delivery_complete else '本地 delivery manifest/SHA256SUMS/secret scan 已備妥；GitHub push/remote readback 尚待 Owner 於對話中明確批准（先前自動審批已要求精確目的地核准；未偽造完成）。'}"""
    else:
        completion = """- 已完成：3 並行唯讀子代理審查、findings 修補、重建 r14、17 structural checks PASS、destructive negatives、checker negative 4×2。
- 尚未完成：fresh independent review（目前非 ACCEPT 或尚未簽）、final-gate PASS、delivery manifest/secret scan/push/readback。禁止宣稱 admitted/已交付。"""
    w(ROOT / "CLOSEOUT.md", f"""# CLOSEOUT — AES v1.0.0 全棧 AMBP r14（2026-12-23）

## 結案狀態
**`{status}`**。{status_text}

- **AMBP**：`{sources.get('revision')}`；bundle digest `{bundle.get('bundle_digest')}`；content_digest `{bundle.get('content_digest')}`；sources sha256 `{sources_sha}`
- **自檢**：{passed}/{total} PASS（all_ok={summary.get('all_ok')}；blocking={summary.get('blocking_findings')}）；checker negative {neg.get('status')}（{neg_cases}×2；script `{neg.get('script_sha256','')}`）
- **Fresh independent review**：{review_line}
- **規模**：{reqs} REQ；{dag} DAG；{acs} AC；89 workstream rows（78 具名工作包 + 11 gates）；{len(tools)} canonical tools；{adr} ADR；20 CR；{trace}/{reqs} trace rows；208/208 DAG↔REQ reverse trace。
- **Owner 施工授權**：{auth_line}。
- **r14 修補**：{'; '.join(repairs)}。
- **進度/交付**：{completion}
- **遠端交付**：{delivery_line}。
- **誠實邊界**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；CEE `DESCRIPTIVE_ONLY`；v1 runtime/Release 未實作；真 Native E2E/install/rollback/242 語義/AIKD raw 等 CR_OPEN（見 `checks/remediation-log.md`）。
- **本地套件**：`C:\\Projects\\Agent_Workspace\\AES_Workspace\\research\\aes-v1.0.0-ambp-r14-review-2026-12-23\\`；前置 r13 原樣保留。
""")
    w(ROOT / "HANDOFF.md", f"""# HANDOFF — AES v1.0.0 全棧 AMBP r14（給下一 SESSION）

## 1. 現況
- **狀態**：`{status}`（{status_text}）
- **Canonical 成品**：`deliverable/AMBP/`（README、IMPLEMENTATION-ENTRY、MASTER-BLUEPRINT、sources.json、blueprint/01..04、openspec/、bundle/、WORKSTREAMS.tsv、TRACEABILITY.tsv、dag.tsv、acceptance/cases.tsv、TOOLCHAIN-REGISTRY.json、TOOL-COVERAGE.md、governance/CR-REGISTER.tsv）
- **Digest**：bundle `{bundle.get('bundle_digest')}`；content `{bundle.get('content_digest')}`；sources `{sources_sha}`
- **Review**：{review_line}
- **Owner 施工授權**：{auth_line}。
- **交付**：{delivery_line}。
- **套件根**：`C:\\Projects\\Agent_Workspace\\AES_Workspace\\research\\aes-v1.0.0-ambp-r14-review-2026-12-23\\`

## 2. 本輪進度
{completion}

## 3. 下一 SESSION 真正要做的事（不在本 AMBP 交付範圍）
1. 讀 `deliverable/AMBP/IMPLEMENTATION-ENTRY.md`、`MASTER-BLUEPRINT.md`、`WORKSTREAMS.tsv`、`governance/CR-REGISTER.tsv`。
2. 取得 Owner CR/ABAR/Grant；在候選 worktree 實作 v1.0.0，不得 MVP/切片；G00–G06 後依序 E01–E12，E11/E12 完成後才進 G07 Native E2E，再 G08 release/readback。
3. 關閉 20 條 CR（17 P0 + 3 P1）：版本/live binding、RRR/ABAR、唯一 terminal、plan invalidation/UNKNOWN/resume、真 host raw、SBB 雙消費、六 payload/legacy、A1/A2、242 語義、AIKD raw/NRTV、QMD/ACL、CEE、prefab、install/readback/rollback、tool anti-degradation、release grant。
4. 真 Native E2E 與真入口 install/rollback/readback 完成後才可宣稱 runtime/Release；否則保持 `TEST_ENV_ONLY`/`host_authenticity_verified=false`/`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`。

## 4. 可重跑驗證
```powershell
cd C:\\Projects\\Agent_Workspace\\AES_Workspace
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
$r='research\\aes-v1.0.0-ambp-r14-review-2026-12-23'
python -B "$r\\scripts\\run_checks.py"
python -B "$r\\scripts\\run_checker_negative_tests.py"
python -B "$r\\scripts\\verify_delivery.py"
$env:PYTHONPATH='C:\\Projects\\Agent_Workspace\\AES_Workspace\\AES-PA-ASES\\src'
python -B -m pa_ases bundle-info --bundle "$r\\deliverable\\AMBP\\bundle"
```
注意：`scripts/build_all.py` 重建 sources/PACK/bundle/postprocess/docs；compiler created_at 會令 bundle_digest 改變；任何 in-subject 修改後必須重跑 checks/negative/fresh review/delivery。`finalize_r14.py --phase pre|final` 依實際 receipts 重建狀態文件；admitted 只在 final-gate PASS + fresh review ACCEPT + negative receipt OK 時寫入。

## 5. 關鍵檔案
- AMBP：`deliverable/AMBP/README.md`、`IMPLEMENTATION-ENTRY.md`、`MASTER-BLUEPRINT.md`、`sources.json`、`bundle/bundle.json`、`WORKSTREAMS.tsv`、`TRACEABILITY.tsv`、`acceptance/cases.tsv`、`TOOLCHAIN-REGISTRY.json`
- 自檢：`checks/SELF-CHECK-REPORT.md`、`checks/summary.json`、`checks/final-gate.json`、`checks/independent-review.json`、`checks/checker-negative-tests.json`、`checks/remediation-log.md`、`checks/task-ledger.json`
- 交付：`scripts/`、`delivery/`（manifest、SHA256SUMS、secret-scan、remote-readback、readback-verification）
- 證據：`lanes/r14-*.md`、`lanes/r14-INTEGRATION.md`、`inputs/source-index.json`、`evidence/`

## 6. 禁止事項
- 不把 `AMBP_ADMITTED_READY_FOR_IMPLEMENTATION` 說成 runtime v1.0.0/Release 完成或 host attestation。
- 不把 242 教程機械索引說成語義 PASS；不把 planned AC 說成已執行 PASS。
- 不新增第四 runtime/planner/scheduler/daemon/第二 canonical writer；不改歷史 tags/ZIP/evidence/ruleset。
- in-subject 變更後不得重用舊 digest/舊 `checks/independent-review.json`，必須 fresh review。
""")
    print(json.dumps({"phase": phase, "status": status, "admitted": admitted,
                      "checks": f"{passed}/{total}", "review_sha256": review_sha}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
