# PLAN — AES v1.0.0 全棧 AMBP r14 審查／修補／回歸／驗收閉環

## 0. 狀態
- **狀態**：`CLOSED_ADMITTED_READY_FOR_IMPLEMENTATION`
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
G00–G08 完成、0 blocking、bundle digest/content_digest 自洽、fresh independent review ACCEPT、manifest/secret scan/remote readback 一致，且所有產物位於 `AES_Workspace\research\aes-v1.0.0-ambp-r14-review-2026-12-23\`。外部網路/權限阻塞先安全重試並如實記錄 blocker，不偽造成功。
