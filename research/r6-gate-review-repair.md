# CKRS_AMBP r6 — 閘門分層、唯一 Owner 與獨立複審自動化修補研究

- 日期：2026-12-17T20:46:03+08:00
- 前版：r5 bundle `04a02a9e62cb3bdc2524cfe421c8457456f18ef8aeed8c001f19029cc6d05b06`
- r6 bundle：`6c85d6d0a84642dcd47069ab55c5246ad5b2f0e99afb56c0d9d7a89e0227c090`；subject：`5e70a3c7c528f818aa9cdf74fd8e048f5c0ce08ab7c69627c07b8ef51e47eda6`

## 研究發現

1. 外部 fresh reviewer／exact-set／live-scope 收據不是 r5 新加：r2–r4 規格、備份 gate 與產品 v0.2.2 baseline `4199fbf` 的 `delivery/verify_c10.py` 已含相同檢查。
2. 唯一自然人 Owner 為最終授權主體；fresh reviewer、exact-set 與 live-scope 收據只是證據閘門，不是第二 Owner。
3. 真正瑕疵是：gate 未區分 C01–C09 施工就緒與 C10 獨立驗收、術語「foreign」被誤讀為 Owner 手工簽收、live-scope 收據範圍與 C10 基本 exact-set 混淆、fresh reviewer receipt 缺自動化接縫。

## r6 原位修訂

- 原位修訂 REQ-CKRS-27／28／31／32 與 8 個 P/N scenario／case expected；維持 32 REQ／64 scenario／64 case／C01–C10。
- 明確 Owner 不需手工代簽；獨立 reviewer 可由 host-native `fresh_subagent` 新上下文產生（`reviewer_id != author_id`、behavior-set receipt、逐案 review-data、transcript、host rollout 綁定）；Maker 可組裝引用 receipt 但不得代寫 reviewer 證據或自簽。
- exact-set 64 receipt 由產品 `delivery/ckrs_exact_set.py` 本地產生；live-scope receipts 只對應其能力／G05–G08 宣稱。
- gate 增列 `c10_verification_policy`，C01–C09 施工就緒與 C10 驗收 HOLD 分層。

## 邊界

本修訂不修改 PA-ASES 本體、不自動升格正式 release 或 G05–G08；所有本地證據仍為 TEST_ENV_ONLY。
