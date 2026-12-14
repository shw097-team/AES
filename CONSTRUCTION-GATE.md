# CONSTRUCTION GATE — HOLD

## 為何需要這一層

PA-ASES native compiler 的 `scope_state` 只表示「機械編譯是否有 blocking missing」。
本次沒有 blocking missing，所以 Bundle 是 `OPEN`；但這**不是**產品施工授權。
為避免 downstream 只讀 `bundle.json` 就執行 C01–C10，本檔是獨立的施工閘門。

| 欄位 | 值 |
|---|---|
| status | **HOLD** |
| execute_allowed | **false** |
| bundle scope_state | `OPEN`（機械編譯；不得當授權） |
| bundle_digest | `9d746a446440a6bf35c4557212d385ecc72d9fab7bb7849b0734598b89d3589a` |

## 未關的施工前提

| 前提 | CR | 現況 |
|---|---|---|
| Owner 採納 build-ckrs 與凍結 exact set | CR03 | change 已物化、strict valid；**採納 pending** |
| CKRS 產品 repo／target commit | CR03 | 未建立；目前 target 只是交付 baseline |
| license / NOTICE | CR11 | PENDING；未由 Codex 選定 |
| U1 與 hosted search／MCP／POST 的差量 | CR05 | 保留 U1；未證通道 SKIPPED |
| 真 Loader／manifest 格式 | CR01/11 | 只有工具基線，無 CKRS plugin 安裝 |
| 正式發布權面 | CR12 | 無；維持 PRIVATE_CANDIDATE |

## 解除條件

1. Owner 以書面採納 `openspec/changes/build-ckrs/` 與 64 案，指定產品 target 與 scope。
2. CR11 license/NOTICE 由有權者決定；CR05 的安全差量有明確批准。
3. 建立產品 checkout 與真 Loader；凍結 subject digest。
4. 依 C01→C10 READY 執行；每一切片真測、raw、fresh review。
5. 未達上述任一項：**不得** `pa_ases execute`、不得安裝、不得宣 PASS。

## 對 downstream 的硬規則

- 看到 `bundle/scope_state=OPEN` 時，仍必須讀本檔；`execute_allowed=false` 優先。
- `evidence/candidate-import/current.json` 的 `formal=false` 是事實，不是待升級的旗標。
- 不得手改本檔或 `construction-gate.json` 來繞過；變更須有新的批准與證據。
