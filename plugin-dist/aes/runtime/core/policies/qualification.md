# AES 資格與聲明分級（v0.5.0）

| 級別 | 要求 | 本版可主張 |
|---|---|---|
| DESIGNED | AMBP 規範／契約／施工計畫已成文 | 是（`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`，AMBP 2026.12.20-r6） |
| R2 RUNTIME | 新 adapter／registry／grant gate／native delegation／handoff／paases evidence 真實存在 | 是（R2-P0..R2-P7 已於 v0.5.0/r7 實作並本地測試；TEST_ENV_ONLY；P7-PG released／P8 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime PLANNED）） |
| IMPLEMENTED | v0.4 baseline＋v0.5.0/r7 local runtime code 存在且可執行 | 是（`python -m aes`，套件識別 0.5.0；TEST_ENV_ONLY） |
| TESTED | 本地 pytest 真跑並留 raw | 是（見 `evidence/tests/pytest-v06.txt`／receipt；r5/v0.4 歷史保留） |
| LOCAL_DEMO | 現行 CLI／bundle／CKRS binding 本機 run | 是（`evidence/vnext/e2e`、r5 `evidence/v05/e2e` 歷史）；非 host-attested 完整 E2E |
| QUALIFIED | 獨立受保護 verifier／exact-set／正式 J5 | **否**（未取得，AES 不自簽） |
| DELIVERED | 同 digest 私 candidate 安裝／入口／回復 | 僅 private candidate wheel／install／rollback drill；非正式交付資格 |

2026-12-20 Owner 決策：CKRS v0.5.0 唯一基線；v0.6.1／v0.6.2 失敗反例；撤回前版相對優勢比較需求與原意。CEE 僅描述性，所有 evaluate 結果固定 `claim_scope="DESCRIPTIVE_ONLY"`；退役 claim key 拒。

CKRS v0.5 binding 為 `LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`；`HOST_RAW_VERIFIED_LOCAL` 仍只是本機 `TEST_ENV_ONLY`，非 host attestation。PA-ASES `PRODUCT_HOLD`、J5 pending；CKRS/AES license `PENDING`；formal release `NOT_AUTHORIZED`；native Plan E2E `LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION`（R2-P2 本機 raw adapter 已實作，仍非 host attestation，不是由 fixture 推論宿主無能力）。

DoR／防降級檢查見 `AMBP/blueprint/04-implementation-verification.md` 與 REQ-AES-036；任何把 PLANNED 宣 PASS、把文件測試宣 runtime 完成、或把 fixture 宣宿主能力事實者均 HOLD。
