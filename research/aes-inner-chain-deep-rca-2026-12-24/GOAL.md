# GOAL — AES 全棧內鏈版本實質內容深度 RCA（第二輪）

## 主目標

延續 `research/aes-ckrs-loop-rca-2026-12-24/` 的第一輪結果，跨越歷史所有關鍵版本，直接比較 `AES-CKRS`、`AES-PA-ASES Blueprint Compiler`、`AES-PA-ASES FDE Stack` 的 commits、tags、ZIP、runtime modules、tests 與 release receipts，回答：

1. 各歷史版本對三個 child 套件是否有對應且真實的實質內容升級，或只是版本號／重封／白名單？
2. 多少比例與哪些能力被窄化並實作在 AES 主體？
3. 原始意圖／需求／痛點／選型／目標／要求與實際版本內容的 coverage 為何？
4. 已發生的 v1.0.0 後續 ownership 修補是否真正關閉根因，或仍有殘留缺口？
5. 事件完整根因、促成因素與可執行修補方案。

## 範圍與快照

- 前輪證據：`research/aes-ckrs-loop-rca-2026-12-24/`（RCA 第一輪，snapshot T01 與 2026-12-24T01:33Z cutoff）。
- 本輪 current snapshot：2026-12-24T02:15Z 左右；AES main `6d38d96`、tag `v1.0.0`；AES-CKRS tag `v0.7.0` commit `7104d26`；AES-PA-ASES tags Compiler 0.5.0 / FDE 0.4.0 commit `6333584`。
- 必須分開兩個 v1.0.0 視圖：
  - **S0 原始 v1.0.0 交付前／第一輪 snapshot**：`328e0e7`，child 為未提交版本字串／窄 WIP。
  - **S1 後續 ownership 修補後的 v1.0.0 release**：`a02ddca`/`6d38d96` + child tags，需獨立驗證實質內容，不可用 S1 反推 S0 已完成。
- 唯讀原歷史文件／sessions／產品，不修改產品 repo；研究寫作僅限本目錄。
- 掛載並消費 current release：AES 1.0.0 / CKRS 0.7.0 / Compiler 0.5.0 / FDE 0.4.0（`aes-current-v100-20261224`）。

## 必要輸出

- 每個 child 的版本—commit—diff—feature—test—release 證據矩陣。
- 每版本「實質升級 / 窄相容修補 / 純版本重標 / 缺失」判級與量化（files、LOC、modules、tests、artifact hash）。
- AES 主體 vs child 的能力落點矩陣（S0 與 S1）。
- 歷史意圖與 AMBP session（含 01:33Z 後新增 release/session）交叉證據。
- RCA 根因樹、反證、殘留缺口與 P0/P1 解決方案。
- fresh adversarial review、JSON/secret scan、manifest、GitHub push/readback。
