# AES 資格與聲明分級

| 級別 | 要求 | 本版可主張 |
|---|---|---|
| DESIGNED | 規格/藍圖/契約已寫 | 是（AMBP 2026.12.19-r2） |
| IMPLEMENTED | code/schema 存在且可執行 | 是（`python -m aes`） |
| TESTED | 本地 pytest 真跑並留 raw | 是（見 evidence/tests） |
| LOCAL_DEMO | 真 E2E 本機 run（含 CKRS 0.6.1 gate） | 是（`evidence/e2e`） |
| QUALIFIED | 獨立受保護 verifier/exact-set | **否**（未取得） |
| DELIVERED | 同 digest 安裝/入口/回復 | **否**（僅 private repo 主用交付 `MAIN_PRIMARY`；未做受保護安裝/回復資格） |

2026-12-19 Owner 已將 AES v0.2.0 由候選升格為主用（`MAIN_PRIMARY`）並併入 main；此為使用狀態/交付決策，不改變下列資格邊界。

`1+1>2`、品質勝過原生、成本優勢：在 CEE 實跑 PASS 前一律 `NOT_PROVEN`。CKRS gate `--local-test-env-only` 成功 = `STRUCTURAL_ONLY_LOCAL_TEST`、`host_authenticity_verified=false`。PA-ASES 維持 `PRODUCT_HOLD`、J5 pending；CKRS 維持 v0.6.1 既定 release 身分與 license PENDING。
