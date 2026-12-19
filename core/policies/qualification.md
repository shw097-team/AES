# AES 資格與聲明分級

| 級別 | 要求 | 本版可主張 |
|---|---|---|
| DESIGNED | 規格／藍圖／契約已寫 | 是（AMBP 2026.12.20-r4） |
| IMPLEMENTED | code／schema 存在且可執行 | 是（`python -m aes`） |
| TESTED | 本地 pytest 真跑並留 raw | 是（見 `evidence/tests`） |
| LOCAL_DEMO | 真 E2E 本機 run（含 CKRS v0.5.0 structural binding） | 是（`evidence/e2e`） |
| QUALIFIED | 獨立受保護 verifier／exact-set | **否**（未取得） |
| DELIVERED | 同 digest 安裝／入口／回復 | 僅 private candidate 的 wheel／install／restore drill；非正式交付資格 |

2026-12-20 Owner 決策：CKRS v0.5.0 是唯一整合基線；v0.6.1／v0.6.2 僅失敗版本反例。Owner 同日撤回前版相對優勢比較需求與原意；AES v0.4.0 不追求、不驗收、不宣稱該目標。CEE 僅保留描述性比較，所有 evaluate 結果固定 `claim_scope="DESCRIPTIVE_ONLY"`。

CKRS v0.5 binding 為 `LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`；caller 自填 provenance 僅為本地結構聲明。PA-ASES 維持 `PRODUCT_HOLD`、J5 pending；CKRS/AES license `PENDING`；formal release `NOT_AUTHORIZED`；native Plan E2E `LIMITED`。
