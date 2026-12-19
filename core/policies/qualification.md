# AES 資格與聲明分級

| 級別 | 要求 | 本版可主張 |
|---|---|---|
| DESIGNED | 規格/藍圖/契約已寫 | 是（AMBP 2026.12.20-r3） |
| IMPLEMENTED | code/schema 存在且可執行 | 是（`python -m aes`） |
| TESTED | 本地 pytest 真跑並留 raw | 是（見 evidence/tests） |
| LOCAL_DEMO | 真 E2E 本機 run（含 CKRS v0.5.0 structural binding） | 是（`evidence/e2e`） |
| QUALIFIED | 獨立受保護 verifier/exact-set | **否**（未取得） |
| DELIVERED | 同 digest 安裝/入口/回復 | 僅 private candidate 的 wheel/install/restore drill；非正式交付資格 |

2026-12-20 Owner 決策：CKRS v0.5.0 是唯一整合基線；v0.6.1／v0.6.2 僅失敗版本反例。AES v0.3.0 是升級候選；v0.2.0 `MAIN_PRIMARY` 保留為前版歷史。此不改變下列資格邊界。

`1+1>2`、品質勝過原生、成本優勢：在真 CEE（telemetry＋盲目獨立評審 provenance）PASS 前一律 `NOT_PROVEN`；caller 自填欄位只是 local structural declaration。CKRS v0.5 binding = `LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`。PA-ASES 維持 `PRODUCT_HOLD`、J5 pending；CKRS/AES license `PENDING`。
