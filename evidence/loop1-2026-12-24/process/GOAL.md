# GOAL — AES 全棧 1.0.0 完整審查、營運實測、修補與獨立驗收 LOOP

## 任務目標

以新版 AES 1.0.0、AES-CKRS 0.7.0、PA-ASES Blueprint Compiler 0.5.0、PA-ASES FDE Stack 0.4.0 為受測主體，整合：

1. `research/aes-v1.0.0-fullstack-construction-2026-12-23/` 施工紀錄；
2. `AES/HANDOFF.md`、workspace `HANDOFF.md`、`research/aes-v1.0.0-release-2026-12-24/`；
3. 全部 v1.0.0 微重構研究報告、雙核心協同藍圖與新版 AMBP r14；
4. 最新 `research/aes-inner-chain-deep-rca-2026-12-24/` 與 `research/aes-ckrs-loop-rca-2026-12-24/` 的反證線索。

對全棧進行完整審查、營運實測、破壞性缺漏測試、來源反向檢查、整合／升級回歸、飄移、需求覆蓋、工具與選型覆蓋、防降級、落地可行性、單一 Owner、衝突、阻斷、鏈路與殘留候選／PLANNED／runtime 缺口檢查。確認「實質內容升級」而非只有版本號或表面文件，並對每個已確認缺口完成 RCA、修補、回歸、證據重建、獨立審查與 GitHub 遠端交付。

## 不可妥協邊界

- Main 是唯一 canonical writer；並行子代理僅唯讀或寫入各自隔離 lane 目錄。
- 不新增第四 runtime、scheduler、daemon、第二 planner 或第二 Goal/Plan ledger。
- 子能力 canonical owner 留在 CKRS／PA-ASES；AES 僅薄 adapter 與控制面，不得回流重複實作。
- 歷史 tags、已發布 ZIP bytes、舊 evidence 不被改寫；新版本以 additive 變更與新證據重建。
- 全部本地證據維持 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；不冒充 J5、外部評測或宿主簽章。
- 憑證只在記憶體中用於 push，不進 repo、log、argv 或輸出；push 前 secret scan 0 findings。
- 獨立審查必須由 fresh-context reviewer 回傳 ACCEPT 且 0 blocking，才可宣告結案。

## 完成條件

1. Goal／PLAN／TASKS／DAG 建立並持續更新。
2. 三 repo 全量回歸、AES doctor、loop audit、full-scope、manifest、封裝 install/readback/LKG rollback 全部有本次 fresh raw。
3. 來源反向檢查、需求覆蓋、工具與技術選型覆蓋、防降級、單一 Owner、衝突與殘留 token 掃描有矩陣與 locators。
4. 內鏈實質升級與 wiring（含 CLI、plugin-dist、非 workspace 安裝、fallback 排序）有正反測試及修補。
5. 所有 blocking 缺口完成 RCA、修補、同 Oracle 回歸與證據重建；advisory 若可修則修，不冒稱 blocking 已自然消失。
6. fresh independent review ACCEPT、0 blocking；完整證據 manifest／secret scan 綠。
7. 交付已推送到 `shw097-team/AES`，並以 remote readback 對齊 commit、tree、artifact hashes。

