# PLAN — AES 全棧 1.0.0 LOOP

## 模式

`Native Goal + PLAN + 並行子代理 + JIT + LOOP + 動態 DAG`

- Main：唯一 canonical writer，負責高風險診斷、裁決、修補、整合與最終驗證。
- 子代理：4 個並行唯讀審查 lane，僅寫入本 session `lanes/<lane>/report.md` 與 raw。
- 同根因最多兩種修補策略；任何 fail 先重現、RCA、最小修補、同 Oracle 回歸。
- 每次狀態宣稱前執行 fresh command 並保留 raw；不得引用舊 PASS 冒充本次結果。

## 階段與 Gate

| Stage | 工作 | Gate |
|---|---|---|
| S0 | 建立 Goal/PLAN/TASKS/DAG、鎖定 baseline 與可寫範圍 | G00 文件與三 repo snapshot |
| S1 | 並行 lanes：需求/來源覆蓋、內鏈實質升級/wiring、破壞性與 fail-closed、營運/封裝/遠端 | G01 每個發現有 locator/重現 |
| S2 | Main 交叉裁決、複現全部 blocking、分類 P0/P1/advisory | G02 確認清單與 RCA |
| S3 | 修補 canonical owner、AES adapter/control plane、規格/封裝/腳本；先 RED 後 GREEN | G03 正反回歸 |
| S4 | 重建 lock/profile/release-pin/manifest/full-scope/ledger/anchor/review/E2E/package | G04 evidence chain 同 digest |
| S5 | fresh independent reviewer 審查，0 blocking 才通過；否則回 S3 | G05 ACCEPT |
| S6 | secret scan、GitHub push、remote readback、最終文件與結案 | G06 readback 對齊 |

## 第一批並行 lanes

| Lane | Write scope | 任務 |
|---|---|---|
| L1 requirements-sources | `lanes/requirements-sources/` | 反向追蹤 AMBP r14 REQ/DAG/AC/CR、全部 v1 微重構報告與藍圖到實際檔／測試／evidence；找未覆蓋、衝突、PLANNED/候選/runtime 缺口與單一 Owner 爭議 |
| L2 inner-chain | `lanes/inner-chain/` | 檢查 CKRS/Compiler/FDE canonical runtime 是否真被產品入口消費、ZIP 是否含 runtime、安裝後非 workspace 是否可跑、fallback 是否降級、是否有重複實作 |
| L3 fail-closed-ops | `lanes/fail-closed-ops/` | 設計並執行唯讀／隔離暫存破壞性測試：錯誤 bundle/digest、grant/lease 越界/過期、stale review、UNKNOWN effect、缺 child runtime、壞 ZIP、secret、fallback；保留 raw 與修補建議 |
| L4 release-remote | `lanes/release-remote/` | 檢查版本、git/tag/remote、Github Release、manifest、local plugin 同步、host cache drift、宣稱天花板；重現 loop status FAIL_CLOSED |
| L5 state-machine（追加） | `lanes/state-machine/` | 檢查 DAG 依賴死鎖、lease 不釋放、scope 大小寫／路徑正規化狀態機，要求隔離重現與反例 |

## 動態缺口節點

- D1：若 loop status 仍 FAIL_CLOSED，追查 anchor 過期來源並重建整條 evidence chain，不只改 digest。
- D2：若 child canonical v1 runtime 無入口 importer 或 PA plugin ZIP 不含 runtime，列 P0 並修 child build/CLI/tests 後同步 AES lock/binding。
- D3：若 fallback 選回舊 child，補 fail-closed 與正反測試，禁止靜默降級。
- D4：若 AMBP scope/CR/mirror/status 與實作矛盾，以 additive CR/治理同步收斂，保留歷史 bytes。
- D5：任何殘留 `PLANNED`／候選／runtime gap 若影響 active scope 即 blocking；純可選外部評測/J5/授權依 Owner 指示非阻斷但須明列。
- D6：追加要求：狀態機審查若確認 dependency deadlock、lease leak 或 scope case-sensitivity，立即列 blocking，修補並加入主回歸。

## 停止條件

三 repo fresh regression 全綠、所有已確認 blocking 修補且 fresh 回歸通過、全棧 evidence chain 同 digest 並重建完成、fresh independent review ACCEPT 0 blocking、manifest/secret scan 綠、GitHub push 與 remote readback 一致、TASKS 全部 DONE 或有證據之非阻斷項目。

