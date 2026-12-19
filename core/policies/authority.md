# AES 權威與邊界

1. **Single Owner / Single canonical writer**：Owner 下令與授權範圍最高；Main 是唯一 canonical writer／merge writer；子代理唯讀（`read_only=true`、`canonical_writer=false`）。
2. **PA-ASES 主權**：PA-ASES 的 AMBP、291/226 分母、expected/Oracle、trust-root、`PRODUCT_HOLD`、J5/promotion 不因 AES 而改變。
3. **CKRS 主權與獨立性**：CKRS 0.6.1 的知識研究與 gate 由 CKRS 自己裁決；AES 只能以 CLI/檔案 receipt 邊界調用，不 import CKRS 內部、不寫入 CKRS_Workspace、不要求 CKRS runtime 依賴 PA-ASES。
4. **AES 只是組合與路由契約**：3 個既有 plugin ＋1 薄 `aes-joint` profile＋`aes` 編排 CLI；不加第 4 個 plugin、不加 scheduler、不建第二 Goal/Plan/ledger。
5. **證據階梯**：STRUCTURAL（結構 receipt）≠ host authenticity；`TEST_ENV_ONLY` 不得寫成正式資格；`PRODUCT_HOLD`/J5 只由原權面裁決；AES v0.1.0 是 first usable candidate，不宣 formal release。
6. **新義務需 CR**：變更 profile 上限、強制 native Plan、修改 PA-ASES/CKRS 原始 Workspace、設 required checks、公開發佈均需 Owner CR。
