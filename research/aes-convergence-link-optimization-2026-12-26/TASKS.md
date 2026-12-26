# TASKS｜AES 工程收斂與鏈路優化研究

| ID | 任務 | 初始狀態 | 證據 |
|---|---|---|---|
| T00 | 建立 Goal/PLAN/TASKS 與動態 DAG | DONE | `GOAL.md`, `PLAN.md`, `TASKS.md`, `control/dag.json` |
| T01 | 掛載 AES 1.1.2 / CKRS 0.9.0 / PA 0.6.1 / FDE 0.5.1；doctor 與 CLI 探測 | DONE | `evidence/toolchain/` |
| T02 | 快照審計主題、插件版本、subrepo HEAD、active writer | DONE | `evidence/toolchain/toolchain-and-snapshot.json` |
| T03 | L1：CODEX SESSION rollout 實況量化與方法誤差 | DONE | `lanes/L1-session/` |
| T04 | L2：AES/PA/CKRS 現版實作地圖與鏈路缺口 | DONE | `lanes/L2-codebase/` |
| T05 | L3：鑑定報告 12 問題、7 鏈、Wave 0–5 逐項反查 | DONE | `lanes/L3-audit-recheck/` |
| T06 | L4：2026-12-01 後外部研究、標準、社群與工具資料 | DONE | `lanes/L4-external/` |
| T07 | 主代理核對關鍵數字與證據等級 | DONE | `evidence/verification/self-check.json` |
| T08 | RCA 矩陣與根因分析 | DONE | `deliverables/RCA_MATRIX.json`, `deliverables/RCA.md` |
| T09 | 三方交叉鑑定與來源登錄 | DONE | `deliverables/TRIANGULATION.md`, `deliverables/SOURCES.json` |
| T10 | 升級工作包、契約、驗收與延後項 | DONE | `deliverables/UPGRADE_BACKLOG.json`, `deliverables/ARCHITECTURE_CONTRACT.md` |
| T11 | 可執行 DAG、成本效益、風險、stop/recovery | DONE | `deliverables/EXECUTION_DAG.json`, `deliverables/ROADMAP.md` |
| T12 | 可執行 HARNESS 原型與契約／唯讀性／回放模擬 | DONE | `scripts/`, `evidence/harness/` |
| T13 | Fresh 子代理獨立審查、blocking 修補與回歸 | DONE | `evidence/review/second-reviewer-verdict.json`（ACCEPT 0 blocking） |
| T14 | 整合主報告、來源與決策摘要 | DONE | `research-report.md`, `deliverables/OWNER_DECISIONS.md` |
| T15 | Manifest、secret scan、完成度驗證 | DONE | `deliverables/MANIFEST.json`, `evidence/verification/` |
| T16 | 非 force 推送專屬分支、遠端 readback、handoff/closeout | DONE | `deliverables/REMOTE_READBACK.json`, `HANDOFF.md`, `CLOSEOUT.md` |
| T17 | JIT 三要素外部研究（Dynamic Harness / Runtime Feedback Loop / Stopping Rules；2026-11-01 後） | DONE | `lanes/J1-dynamic-harness/`, `lanes/J2-runtime-feedback/`, `lanes/J3-stopping-rules/` |
| T18 | JIT 三要素 AES 本地 gap map 與 additive 接入點 | DONE | `lanes/J4-local-gap/{REPORT.md,gap_map.json}` |
| T19 | 三 WP 併入 G0–G4 映射；研究交付後即停、不加 runtime/scheduler | DONE | `deliverables/JIT_CONVERGENCE_ADDENDUM.md`, `deliverables/UPGRADE_BACKLOG.json`, `deliverables/ROADMAP.md`, `deliverables/EXECUTION_DAG.json` |
| T20 | Blocking 4 項修正與 fresh 再審查 | DONE | `evidence/review/second-*` |

> 狀態只依實際檔證更新；`READY` 不代表已執行，`DONE` 必須有可重跑命令或 digest 支撐。

