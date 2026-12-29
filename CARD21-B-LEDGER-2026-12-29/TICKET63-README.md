# 卡21 B ledger（票63 索引）

**宣稱上限**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`。

## 做了什麼／沒做什麼

- 上推卡21核心 ledger（211 列逐列 map、三佇列、PATCH_BASE 修補收據、第二席 bounded 複核、watcher、驗證收據、scripts）與 c21 release ZIP。
- 未推 `snapshots/`（整棵舊 baseline 重複樹）與 `install-surface/`（重複交付面）；未改任何原件 bytes 或結論；不改看板／Owner 簽署。
- 「卡29 211 列普查」對帳：`211-ROW-MAP.tsv/.jsonl` 與 `INPUT-FREEZE-ROWS.tsv` 均為 211 列；原卡號標籤未在原件出現，照實記為 Owner 票面映射。
- 殘餘：RESIDUAL 61、OWNER_TRUE_GATE 7、MAKER 輸入 67、疑義 2 外計；承接相應卡與 Owner gates，不宣稱殘餘清零。

## 證據 manifest 與重跑入口

- 原件 manifest SHA-256：`508118def77e335dbda6c14b0b6108ac3433cb01e92fde44dbc38a9d44550e82`（原檔如在本包內，以原件為準；未改 bytes）。
- 本次上推全樹逐檔 sha256 見 repo 根 `TICKET63-PUSH-MANIFEST.json`；fresh clone 可用同一表逐檔重算。
- 重跑入口：以 `scripts/validate_ledgers.py` 或 `verification/BASELINE-PATCH-GATE-RECEIPT.json` 重驗；逐檔比對 repo 根 `TICKET63-PUSH-MANIFEST.json`。

## 原始對照與例外

原件無全包 manifest；已核 `INPUT-FREEZE.json`（`508118def77e335dbda6c14b0b6108ac3433cb01e92fde44dbc38a9d44550e82`）、`ROLLBACK-MANIFEST-FULL.json`（`05d3a71128d6b27fd6e34652fbeef2b67a20fd32ba60c170f79d02c2701342e0`）、`queues/QUEUE-CONSUMER-SIGNIN.json`（`85067eca574edc4f669a92dc0173d3b4cf99258dabd96f44c49a21233737ab53`）；其餘核心檔以原件 bytes sha256 逐檔列帳。
