# 卡28｜P2 安裝刷新收據（票63 索引）

**宣稱上限**：`TEST_ENV_ONLY`；未改產品版號／封存 bytes；未宣稱三地一致。

## 做了什麼／沒做什麼

- 上推卡28 P2 安裝刷新核心收據（81 entries manifest 驗過＋manifest 自身與 root receipt 文件，共 82 檔）；保留 `rollback/` 本地備份樹不上推。
- 原件沒有另立 `CLOSEOUT-REPORT.md`，入口為 `INSTALL-REFRESH-RECEIPT.md/.json` 與 `ACCEPTANCE.json`。
- 殘餘：原件的三地／VM 狀態與未綁項照帳；本包不宣稱 refresh 之外的授權。

## 證據 manifest 與重跑入口

- 原件 manifest SHA-256：`0beadf0298009318d6f247bb68336db657959a348a3de29e9ad4218ce9df96c4`（原檔如在本包內，以原件為準；未改 bytes）。
- 本次上推全樹逐檔 sha256 見 repo 根 `TICKET63-PUSH-MANIFEST.json`；fresh clone 可用同一表逐檔重算。
- 重跑入口：逐檔核 `RAW-RECEIPTS-MANIFEST.json` 與 repo 根 manifest；重跑命令見 `INSTALL-REFRESH-RECEIPT.md`。

## 原始對照與例外

`rollback/` 2,047 檔備份樹不推，故本包是 core subset；原件 manifest 的檔名與 SHA 已逐筆核對。
