# CKRS 正式評測 v2（方案 C）Exec Plan

- 原生 Goal：已建立 active goal（執行 CKRS 正式評測 v2／Plan C，直至完成裁決與證據推送）。
- 本檔為輕量施工清單；規則的唯一權威為 `PREREGISTRATION.md`、`judge-protocol-v2.md` 與 `FREEZE.json`。不重複貼上 rubric/治理內容。

## 工作清單（狀態）

| ID | 工作 | 狀態 | 證據 |
|---|---|---|---|
| P01 | 建立 Goal、Exec Plan、CKRS brief、預先登錄與 judge 協定 | DONE | `ckrs-brief.json`、`PREREGISTRATION.md`、`judge-protocol-v2.md`、`FREEZE.json`（digest `07b81cb2...`） |
| P02 | 重評 native/current：4 bundles × 3 judges = 12 judge 檔 | DONE | `judging/results/V2-N{1,2}-J{1,2,3}.json`、`V2-C{1,2}-J{1,2,3}.json` |
| P03 | 聚合 baseline、score、凍結 target v2、verify | DONE | `judging/baseline-evaluation-v2.json`、`target-v2/frozen/upgrade_target.json`（digest `d39af11c...`）、verify PASS |
| P04 | Dev split（8 題 repeat-1）候選生成 → 3 judges → 收斂檢查 | DONE（通過） | `dev/dev-prompt.txt`、`dev/answers/upgrade/repeat-1`、`judging/dev-evaluation-v2.json`（upgrade 全 1.0000、CE=0；cost mean 1.19x、max 2.306x） |
| P05 | 凍結正式候選 prompt/commit | DONE | `candidate-freeze.json`、`formal-prompts/upgrade/repeat-{1,2}/S{1..4}.txt` |
| P06 | 正式 upgrade 候選生成一次：8 batches（48×2=96 答） | DONE | `answers/upgrade/repeat-{1,2}`、`protocol/ledger-formal.jsonl`（96/96；citation 0 errors） |
| P07 | 候選 citation 驗證、遥測邊界計算、prepare formal bundles（V2-U1/U2） | DONE | `protocol/telemetry-upgrade-formal.json`（96/96 traceable）、`judging/bundle-map-formal.json` |
| P08 | 正式盲評：2 bundles × 3 judges = 6 judge 檔（同一凍結協定） | DONE | `judging/results/V2-U{1,2}-J{1,2,3}.json`（6/6 自檢 PASS） |
| P09 | 正式聚合、score、compare、v2 decision、RCA/驗收 | DONE | `result-bundle-v2.json`、`candidate-evaluation-v2.json`、`comparison-v2.json`（`UPGRADE_EFFECTIVE`，digest `b39a7f89...`）、`v2-decision.json` |
| P10 | 報告、證據打包、GitHub 公開 repo 推送與 readback | DONE | `report/EVALUATION_V2_REPORT.md`、`repo-export/`、`repo-push-readback.json`；remote branches `research/eval-v2-2026.12.18`、`research/eval-v2-product-2026.12.18` |

## 執行順序與最小化規則

1. 先凍結協定再評分；baseline target 先於候選結果；dev 只收斂候選，不跑正式矩陣多次。
2. 正式候選生成一次：8 個 12-task strata batch（3 個併行槽位，分 3 wave），每題單獨寫檔、嚴格順序、6-call 上限、5–7 citations、確定性逐字引文。
3. 正式 judge 一律 3 位 fresh blind judges / bundle，prompt 與協定已凍結；不依分數挑 judge。
4. 成本 gate 依 v2：mean ≤2.5x、p90 ≤3.0x；max 為 diagnostic，僅在 ≤2 筆可追溯 outlier 時依 v2 outlier policy 裁決，且必須同時報告官方 `research_eval.py compare` verdict。
5. 所有命令以 hidden Python（PYTHONPATH 指向 `work/ckrs-upgrade-r5-impl-2026.12.17/hidden`、`PYTHONDONTWRITEBYTECODE=1`、`python -B`）執行，不彈命令列視窗。
6. 驗收：正式 bundle 完整 48×2×3、3 judges 全數有效、raw_refs/hash 驗證、score/compare/v2-decision 完成、報告與 repo readback 完成。若結果為 REGRESSION，如實報告並停止，不重跑相同設定。
