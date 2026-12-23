# PLAN — AES v1.0.0 全棧 AMBP 微重構升級

## 0. 狀態
- **狀態**：`CLOSED_ADMITTED_READY_FOR_IMPLEMENTATION`；所有 S0–S8 完成（S0–S6 自檢/修補/復審、S7 blueprint E2E drill、S8 交付與 readback）。

## 1. 控制設定

- 模式：`JIT orchestration + HARNESS + LOOP + 動態 DAG`
- 唯一 canonical writer：Main
- 最大並行唯讀子代理：3
- 最大 delivery rounds：3；同一根因最多 2 種策略；resume 不重置
- 影響判定：每個 effect 先驗 current subject/lease/plan；`UNKNOWN` 必須 reconcile
- 完成判定：不以文件字數或「有寫到」判定；以 schema/digest/coverage/negative tests/review 收據判定
- 前置基線：AES `0.11.0` / AMBP `2026.12.22-r12` / commit `6a11fa9870a674c336712f65616215bf11c6e196` / 現行來源唯讀
- 目標版本：AES `1.0.0` / AMBP `2026.12.23-r13`

## 2. 施工階段（皆屬同一完整施工 LOOP，不得縮小交付）

| Stage | 內容 | 主要輸出 | Gate |
|---|---|---|---|
| S0 | 掛載、來源盤點與 hash、Goal/Plan/Tasks、動態 DAG | inputs/source-index.json、PLAN/TASKS/GOAL | G00 |
| S1 | 六組研究收斂整合與需求反演 | 需求候選池、來源反向矩陣 | G01 |
| S2 | 架構、工作流、工具/選型、治理與完整範圍凍結 | 四 PACK 草稿、DAG、工具/能力 registry | G02 |
| S3 | 編譯完整 AMBP（REQ/DAG/AC/bundle/OpenSpec） | AMBP 全量 | G03 |
| S4 | 破壞性缺漏、來源反向、整合回歸、飄移、覆蓋、防降級、可行性、Owner、Native E2E、無人值守、衝突/阻斷/鏈路、治理過重檢查 | 審查 reports + 缺陷清單 | G04 |
| S5 | RCA、修補、重編與回歸 | repaired AMBP + diff/receipts | G05 |
| S6 | 獨立 fresh Reviewer（ABAR/FSAR 分層）審查與 rework | review receipt | G06 |
| S7 | 施工放行演練：Native Plan → grant/lease → effect → verify → E2E → 終態 | E2E receipt | G07 |
| S8 | 交接、manifest、secret scan、GitHub 交付與遠端 readback | delivery manifest + remote readback | G08 |

## 3. 動態 DAG 規則

- 節點按依賴 ready 即解鎖；不等待固定 barrier；主執行緒可隨時插入 discovery/RCA 節點。
- 每個節點必須有：`task_id`、依賴、owner、write_scope、輸入 refs、輸出 artifact、驗收 predicate、狀態、evidence。
- Gate 失敗時路由：`MISSING_EVIDENCE→研究/重讀`、`DESIGN_DEFECT→修補`、`AMBIGUITY→OIRP`、`CONFLICT→Authority 裁決`、`TOOL_GAP→SBB/TRC`、`HOST_LIMIT→降級為誠實邊界且列 CR`。
- 每個修補閉環固定：`Detect → Diagnose/RCA → Patch → Recompile → Negative + Regression → Recheck`。

## 4. 停止條件

停止並交付只有當：所有 G00–G08 通過；所有 blocking 缺陷關閉或被權威證據證明不適用；所有來源與需求雙向可追溯；bundle digest 驗證成功；最終 AMBP 可直接進入施工；交付已推送且有 readback。若遇權限/網路/外部凭證阻塞，先重試安全替代與記錄 blocker，不得偽造成功。


- **Late review closure**：依 `PLAN-LATE-REVIEW-CLOSURE.md` 完成；fresh review ACCEPT sha256 `73a44e7950092136aec0b38c91da50f9df914ad9fbe066883f7feb9897dac84e`；checker 4 負例已拒絕。
