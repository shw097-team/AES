# HANDOFF — 【卡21】AES P0~P2 完整結案入帳收尾

- **狀態**：完整結案成立（`TEST_ENV_ONLY`；same-model bounded 第二席複核收據見 `verification/SECOND-SEAT-REVIEW-RESULT.json`）。
- **宣稱上限**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`；`public_release=false`；`published=false`。
- **結案主體**：AES subject `21c079d2ea6a9ddeb6c5e5017e04cff9bce44311fe7dcc8576c618af904ae990`（1130 檔；開工 `34feeb09...`/1118 檔）。closure：`AES/evidence/p2/CARD21-BASELINE-PATCH-CLOSURE.json`；freeze：`AES/evidence/p2/CARD21-FREEZE-VERIFY.json`；單一入口 `CURRENT-STATUS.json`。

## 承接結果

- **211 列**：原始 ID 集合 SHA `6a980a52b31346381713716d8143e9221918cc2528e3ad59f26a08d6c1bf08cd`；`211 + 疑義 2（外計）`；9 列明文遷移皆有 rule_id；第二席 independent exact compare `ok=true`（`verification/SECOND-SEAT-211-EXACT-COMPARE.json`）。
- **最終桶數**：NONE_NO_GAP 52、EXPLICIT_NO_DO 20、RETIRE 3、PATCH_BASE 4、RESIDUAL_LEDGER 54、OWNER_TRUE_GATE 7、NEXT_STAGE_MAKER 66、SUPERSEDED_BY_REFRESH 5（合計 211）。
- **三佇列載體／簽收**：`queues/RESIDUAL-QUEUE.tsv` 61、`OWNER-TRUE-GATE-QUEUE.tsv` 7、`MAKER-INPUT-QUEUE.tsv` 67；另有 `FLEET-HANDOFF-QUEUE.tsv` 3、`NON-ENTRY-REGISTER.tsv` 76、`DOUBT-RESIDUALS.tsv` 2。消費者讀回 `queues/QUEUE-CONSUMER-SIGNIN.json` `ok=true`，digest `9378e20e127f14025ee554fae69fdd0eac6b556f714c1fe486a73881e252c4cc`。Owner 呈請包 `OWNER-PETITION-PACK.md/json`（只備不按），送達證據 `verification/OWNER-PETITION-DELIVERY-RECEIPT.json`。
- **PATCH_BASE 4 列**：HCS-S6-012/040（visibility）、HCS-S6-046（guardian）、HCS-S8-012（R1-A1）；負測 48 列、mutation 3/3、`PATCH_BASE-REPAIR/PATCH-RECEIPT.json`、`DELTA-REVALIDATION-RECEIPT.json`；第二席 forgery 紀錄 `verification/SECOND-SEAT-FORGERY-ATTEMPT.md`。
- **全量回歸**：`989 passed, 5 skipped, 0 failed`，exit 0（`verification/FULL-PYTEST-SUMMARY.json`）；15F 全綠。
- **Watcher**：task `AES-Card21-T11T12-Watch-20261229`；真排程 tick scheduled `2026-12-29T10:54:40Z`、actual `10:54:42Z`、result 0，未手動 Run；到期／subject 變更／心跳中斷 fail-closed；`AES/AMBP/governance/WATCHER-REGISTRY.json` 一筆與卡30去重；本票未推送、未提權、未公開 release。原 T11/T12 常設授權因 subject 變更已失效，不得沿用。
- **共用收據帳位置**：`AES/evidence/p2/U1-FETCH-RECEIPTS.jsonl` 第 3 行（seq=2，0 基底，最新；seq=1 為中間 subject 歷史收據並保留），摘要以 `【卡21】` 開頭；append 收據為 `SHARED-RECEIPT-APPEND-RECEIPT.json`（line_hash 與前綴 SHA 在檔內）；同 key 重跑回 duplicate=true。舊第 0 行前綴 bytes 未改。
- **封存讀回／還原**：`verification/SEAL-READBACK-AND-RESTORE-RECEIPT.json`；新 ZIP SHA `cd2530ea5cf30fa5fc407648d63eccc40846b706b409f665eda2f628293fb3ac`、tree `2a81e6d6c58611ac4d8a5f2a3b39c2e68827dee5049abec16335cab72e96ccad`（907 files）；full rollback manifest 67/67 AES changed paths＋temp-tree 還原模擬回開工 subject `34feeb09…`/1118；原始 31 筆 pre-write 備份 digest 全符。普查原件未改，只加 `research/aes-half-census-2026-12-29/SUPERSEDED-BY-CARD21.json`。
- **卡30/31**：開工與結束皆不存在，無衝突列；`CARD30-31-RECONCILIATION-START-END.json`。

## 未做／待 Owner

- MAKER 67 列只建輸入佇列，未施工；Owner 7 個真門只備呈請包，未代按；四轉換點／Wave5／active routing 未啟用；T11/T12 未實際推送或提權；public release 未做；刪 cache、代簽 owner_acceptance、花真錢、approve 下放皆未做。
- 安裝 drift 如實保留：active Codex cache／seat2 mount 仍 `p2-20261229`，PC 新交付為 `p2-20261229-c21`；VM 未達不可驗；未宣稱 parity。
- live workspace 無 pinned guardian verifier anchor，故 fail-closed；same-subject guardian receipt 非 single-use 與 TUNED 非預設 `require_independent_review=False` 路徑限制已明列於報告，非宣稱已修。
- 下一階段待 Owner 授權。

這次放掉的東西最壞會怎樣：把外部站或 Owner 真門誤當已授權會繞過邊界；目前以 fail-closed、subject 綁定失效、watcher 到期／中斷防線與 `TEST_ENV_ONLY` 宣稱上限擋住，未自動推送、提權或宣稱 production/public 完成。
