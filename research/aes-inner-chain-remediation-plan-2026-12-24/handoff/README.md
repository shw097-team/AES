# AES 全棧內鏈修復 — 可執行 Handoff 包

這是一份給**新 Codex SESSION**直接施工的 package，不是產品已完成宣告。它把前兩輪 RCA 的所有剩餘缺口轉成 additive AMBP r15、16 個 change units、25 個 exact Oracle cases、可重跑 harness 與 runbook。

## Start here

1. 讀 `../deliverable/AES_INNER_CHAIN_REMEDIATION_SOLUTION.md`（總方案）。
2. 讀 `RUNBOOK.md`（clean baseline → active lock → preflight READY → 才 copy candidate/施工）。
3. 把 `NEW-SESSION-PROMPT.md` 內容貼給新 SESSION。

## 目錄

| 路徑 | 內容 |
|---|---|
| `remediation-plan.json` | 總 machine-readable plan：18 gaps→16 REQ→17 tasks→48 AC→25 Oracle cases→16 CUs→rollback |
| `ambp-r15/sources.json` | 完整 additive AMBP r15 candidate sources（146 REQ／225 DAG／276 AC） |
| `ambp-r15/bundle/` | 用 committed PA Blueprint Compiler 實際 compile 的 6-member candidate bundle |
| `ambp-r15/additive-requirements.json/tsv` | REQ-AES-131..146 |
| `ambp-r15/dag-additive.tsv` | T209..T225，含 owner/write_scope/expected/acceptance/rollback |
| `ambp-r15/acceptance-additive.tsv` | AC-AES-229..276（16×3 positive/negative/audit） |
| `ambp-r15/traceability-additive.tsv` | 無 orphan traceability |
| `ambp-r15/CR-INNER-CHAIN-CLOSURE-01.md` | Additive CR |
| `ambp-r15/OWNER-AUTHORIZATION-DRAFT.md` | 待 Owner 正式簽署/記錄的授權草案（簽署後須移除 DRAFT token、加入 AMBP_AUTHORIZED_FOR_CONSTRUCTION，存 repo 外 control dir） |
| `ambp-r15/openspec/changes/inner-chain-closure/` | 可讀 proposal/spec/tasks（由 lane spec 投影） |
| `implementation/implementation-blueprint.md` | 檔案級實作藍圖 |
| `implementation/change-units.json` | CU-01..16 machine-readable |
| `implementation/patch-outline.diff` | 程式碼骨架／patch outline |
| `implementation/rollback-plan.md` | release-train/rollback/LKG 規則 |
| `validation/oracle-remediation.json`、`exact-set.txt` | 25 個 required cases R-01..R-25（含 no-grant HOLD 語義） |
| `validation/scripts/` | preflight、verify、fixture/self-test、refresh baseline lock |
| `validation/RUNNING-HARNESS.md` | Harness 操作與 PA Assure 綁定 |
| `baseline/gap-register.json`、`baseline/report.md` | 18 個 gap 與 live WIP/loop1 drift |

## 目前狀態（研究交付／非產品完成）

- r15 candidate：保留 r14 130/208/228，additive 16 REQ／17 tasks／48 AC；compile exit 0、bundle-info exit 0、validate PASS；6 members；bundle `fac3badc26d912d6540c8b7bfd6351cddda8c28e9f359001628bae5c77bfdf43`、content `36566c2042dce0c0ab983dff66f4d36e20aea70e5e6b1143a76edbe2d7aa832a`。**狀態：`FROZEN_CANDIDATE_FOR_HANDOFF`**（見 `../CANDIDATE-FREEZE.md`；候選，不是 canonical，未套用任何產品 repo）。
- Harness：25 exact cases；pinned baseline RED；synthetic fixed fixture 25/25 PASS；explicit no-grant HOLD fixture 25/25 PASS；15 個 negative mutants 全部 FAIL；live workspace preflight STOP（dirty/HEAD drift，正確 fail-closed）。
- 已修正的契約：exclusive T209–T225 scopes + active root T138–T149 closure-only；r14 immutable snapshot vs active root/r15 parity；CR amendment 指向實際存在 child module/test/receipt；R-03/R-17 installed-cache-only；R-14/R-15 actual ref/asset verification + conditional HOLD；R-19/R-21 25-case PA consume + independent subject digest；R-16 四組 docs/VERSION 檢查。
- 待新 SESSION：Owner 授權、clean worktree／active lock、實作 CU-01..16、跑 post harness 全綠、fresh review、release grant（如要推送 child remote）、install/readback/rollback。
- 不得把現有 dirty/untracked WIP 或已觀察到的 child loop1 commits 自動當成已驗收；必須在 clean pinned baseline 重新驗證。
