# AES 工程收斂與鏈路優化研究（2026-12-26）

**狀態**：`RESEARCH_DELIVERED_AND_REVIEWED`（fresh independent review ACCEPT 0 blocking；manifest／遠端 readback 收據見本目錄；研究交付後即停）  
**Goal**：`G-AES-CONVERGENCE-LINK-OPT-20261226`｜**Plan**：`P-AES-CL-20261226-R1`  
**Claim ceiling**：`RESEARCH_AND_PLANNING_ONLY` / `TEST_ENV_ONLY`；不是 production release，不是 AES runtime grant。

## 先讀哪個

1. [research-report.md](research-report.md) — canonical 主報告（Summary／Evidence／RCA／Recommendation／Limitations）。
2. [deliverables/OWNER_DECISIONS.md](deliverables/OWNER_DECISIONS.md) — 五項待 Owner 裁決。
3. [deliverables/ROADMAP.md](deliverables/ROADMAP.md) — G0→G5 施工順序、KPI、停止條件。
4. [deliverables/ARCHITECTURE_CONTRACT.md](deliverables/ARCHITECTURE_CONTRACT.md) — 資料模型、cache key、分級 gate、不變量。

## 主要交付

| 類別 | 路徑 |
|---|---|
| RCA | `deliverables/RCA.md`, `deliverables/RCA_MATRIX.json` |
| 三方交叉 | `deliverables/TRIANGULATION.md`, `deliverables/SOURCES.json` |
| 升級 backlog / DAG | `deliverables/UPGRADE_BACKLOG.json`（25 WPs）, `deliverables/EXECUTION_DAG.json` |
| 路線／決策 | `deliverables/ROADMAP.md`, `deliverables/OWNER_DECISIONS.md` |
| Session 實況 | `lanes/L1-session/REPORT.md`, `lanes/L1-session/metrics.json` |
| 源碼鏈路 | `lanes/L2-codebase/REPORT.md`, `lanes/L2-codebase/source_map.json` |
| 紅隊反查 | `lanes/L3-audit-recheck/REPORT.md`, `lanes/L3-audit-recheck/claim_audit.json` |
| 外部新鮮資料 | `lanes/L4-external/REPORT.md`, `lanes/L4-external/sources.json`（33 篇 2026-12-01～26） |
| JIT 三要素增補 | `deliverables/JIT_CONVERGENCE_ADDENDUM.md`, `deliverables/JIT_SOURCES.json`（78 筆 per-lane entries，2026-11-01～12-26） |
| JIT lanes | `lanes/J1-dynamic-harness/`, `lanes/J2-runtime-feedback/`, `lanes/J3-stopping-rules/`, `lanes/J4-local-gap/` |
| 可執行 HARNESS | `scripts/convergence_harness.py`, `scripts/test_convergence_harness.py`, `evidence/harness/receipt.json`（16 tests PASS） |
| 工具鏈／JIT | `evidence/toolchain/`, `brief.json`, `jit-state.json`, `report-audit.json` |
| 獨立審查 | `evidence/review/`（fresh-context） |
| 完整度／密鑰 | `evidence/verification/self-check.json` |

## 核心結論

- **方向正確**：保留 FSAR、digest、finding register；把「整棵 subject 全價重跑」改成有護欄的 evidence economics。
- **先修強制力，再談省時**：目前 CI 只收 300/557 tests；release gate 不直接驗 r20 full-scope/FSAR/anchor；`validate_r20_negative.py` 會覆寫封存收據。先 G0。
- **Shadow first**：affected-only/cache 先只量不跳；high-severity false-negative=0、歷史洞 replay 100%、Owner 批准後才啟用。
- **拒絕原案三件事**：active writer 時搬 root；把 tracked ZIP 內容去重；未 A/B 就砍 router。
- **JIT 三要素增補**：Dynamic Harness、Runtime Feedback Loop、Stopping Rules 以 `WP-JH-01 / WP-JF-01 / WP-JS-01` 併入 G0–G4；不建新 runtime/scheduler。**研究交付後即停，不自動展開施工。**

## 證據邊界

本研究沒有修改 `AES/`、`AES-CKRS/`、`AES-PA-ASES/` 或並行 AMBP 目標；r20 收據是封存檔重讀，不是本次重跑 87-case。所有 live 數字標時間，active session 數字是下限。來源細節與工作量測見各 lane 的限制章節。

