# 卡60｜CB01 安裝刷新收據（票63 索引）

**宣稱上限**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`public_release=false`；`published=false`。

## 做了什麼／沒做什麼

- 上推卡60 CB01 安裝刷新核心 147 檔（closeout、receipt、fresh-session smoke、cache／seat2 receipts、scripts、second-seat bounded review、raw receipts 等），並附 `CURRENT-STATUS.snapshot.json`（原件目前狀態快照）。
- 未推 `rollback/` 3,261 檔備份樹；未改版本、未重封存、未宣稱 VM Muse parity。
- 原件自列：VM Muse `UNREACHABLE_UNVERIFIED`、三地不同步、看板卡60/48 卡面 `UNVERIFIED_NOT_LOCATED`；T11/T12 舊常設授權已失效不可沿用。

## 證據 manifest 與重跑入口

- 原件 manifest SHA-256：`ca6f2f97e078b1539da256f50cf22d4adc85351db8d76c8f21fb69d6871e9d33`（原檔如在本包內，以原件為準；未改 bytes）。
- 本次上推全樹逐檔 sha256 見 repo 根 `TICKET63-PUSH-MANIFEST.json`；fresh clone 可用同一表逐檔重算。
- 重跑入口：核 `INSTALL-REFRESH-RECEIPT.json` 與 `RAW-RECEIPTS-MANIFEST.json`；重跑見 `scripts/` 與 `CLOSEOUT-REPORT.md`。

## 原始對照與例外

RAW manifest SHA-256：`a0c64cb06908475dff523dc19d82eda3057a8a12f233baa1b3c01ac534f4b799`；剪裁後本包不宣稱 RAW 3,407 檔全量重現，僅列 core subset。
