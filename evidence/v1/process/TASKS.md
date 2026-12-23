# TASKS — AES v1.0.0 全棧施工（Main 維護）

| ID | 依賴 | 任務 | 狀態 | 證據 |
|---|---|---|---|---|
| T00 | — | 讀來源、建立 Goal/PLAN/TASKS | DONE | GOAL.md/PLAN.md/TASKS.md |
| T01 | T00 | 建施工分支與 workspace 證據目錄 | DONE | `research/aes-v1.0.0-fullstack-construction-2026-12-23/` |
| T02 | T00 | 掛載 AES/CKRS/Compiler/FDE 並記錄版本/工具鏈 | DONE | `AES/core/toolchains/r14-toolchain.json`, `AES/evidence/v1/tools/qualified-toolchain-consumption.json` |
| T03 | T01 | r12→r14 差異/RCA/施工缺口矩陣 | DONE | `AES/AMBP/TRACEABILITY.md`, `AES/evidence/v1/audits/` |
| T04 | T03 | 核心 runtime CR-01..06/09/15/18 修補 | DONE | `AES/src/aes/`, `AES/v1/tests/` |
| T05 | T03 | 能力面 CR-07/08/10..14/16/17/19/20 | DONE | `AES/src/aes/*_v1.py`, `AES/evidence/v1/` |
| T06 | T04,T05 | AMBP r14 全量落地與 bundle | DONE | `AES/AMBP/`, `AES/evidence/v1/bundle` |
| T07 | T06 | v1 exact tests + legacy regression + negatives | DONE | 51/51 full-scope PASS；full v1+legacy `332 passed, 2 skipped` |
| T08 | T07 | 13 類審查與 final-gate | DONE | `AES/evidence/v1/audits/summary.json`, `final-gate.json` |
| T09 | T08 | 打包/install/readback/rollback/manifest/secret scan | DONE | `AES/evidence/v1/delivery/`, `evidence/v1/security/secret-scan.json` |
| T10 | T09 | fresh independent review 與修補復審 | DONE | round1 REJECT（BF-01）→修補→round2 ACCEPT（0 blocking）`AES/evidence/v1/review/` |
| T11 | T10 | GitHub push/remote readback/CLOSEOUT/HANDOFF | DONE | branch `research/aes-v1.0.0-fullstack-2026-12-23`; `AES/evidence/v1/delivery/remote-readback.json`; workspace root CLOSEOUT/HANDOFF |
