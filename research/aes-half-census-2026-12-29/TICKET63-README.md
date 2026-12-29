# 卡29｜AES 全內鏈半套普查 211 列（票63 索引）

**宣稱上限**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`。

## 做了什麼／沒做什麼

- 上推 211 列普查核心（`census/`、`classification/`、`universe/`、`ckrs-run/`、receipts／report／控制面；共 192 檔），並保留 `SUPERSEDED-BY-CARD21.json` 指向卡21。
- 未推 `tmp/`、`ckrs-run-stale-duplicate-r20/`、`.qmd/` 快取與 `__pycache__`；原件 `ckrs-run/delivery-manifest.json` 含 `tmp/` entries，因此本包標為 **PRUNED MANIFEST**，不宣稱整包 manifest 全量重現。
- 原件沒有逐字「卡29」字樣；以「211 列」與 Owner 票面／卡21 211-ROW-MAP 對應，映射不在原件自證。
- 殘餘：原件研究報告列 `HALF_SET_HONEST=137`、`HALF_SET_MASQUERADING=22`、`UNVERIFIED=3`；後續修補／入帳交由卡21／MAKER／Owner gates。

## 證據 manifest 與重跑入口

- 原件 manifest SHA-256：`ecb9cb05ad84f4bbe0831a779d8caf1e7e6544b7e199b1f4b51b3072826c585c`（原檔如在本包內，以原件為準；未改 bytes）。
- 本次上推全樹逐檔 sha256 見 repo 根 `TICKET63-PUSH-MANIFEST.json`；fresh clone 可用同一表逐檔重算。
- 重跑入口：核 `census/CENSUS.tsv` 212 行（含表頭＝211 列）與 `census/CENSUS.jsonl` SHA-256；重跑見原 `research-report.md` 與 `TASKS.tsv`。

## 原始對照與例外

11 列未查與 stale CKRS cache 問題保留攤開，不因上推而關閉。
