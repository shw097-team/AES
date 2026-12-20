# AES 權威與邊界（v0.5.0）

1. **Single Owner / Single canonical writer**：Owner 下令與授權範圍最高；Main 是唯一 canonical／merge writer；所有子代理 `canonical_writer=false`；researcher／reviewer／verifier_readonly 唯讀；Maker 只可在 Main 授權的專屬 disjoint worktree/write_scope 寫入。
2. **PA-ASES 主權**：PA-ASES 的 AMBP、291/226 分母、expected、Oracle、trust-root、`PRODUCT_HOLD`、J5／promotion 不因 AES 而改變；AES 只讀原始 PA-ASES_Workspace。
3. **CKRS 主權與獨立性**：CKRS `v0.5.0` 是唯一基線；`v0.6.1`／`v0.6.2` 僅歷史反例。AES 以 CLI／receipt 邊界調用，不 import CKRS 內部、不寫原始 CKRS_Workspace、不要求 CKRS runtime 依賴 PA-ASES。
4. **AES 是 thin execution control plane，不是第四 runtime**：3 個既有 plugin＋1 個 active `aes-joint` profile family＋1 CLI；不新增第四 plugin、scheduler、daemon、第三 agent loop、第二 Goal/Plan／ledger。必須有貼合式真實 adapter／contracts／gates／receipts，不能降成 passive validator。
5. **唯一權威分層**：AMBP/OpenSpec＝需求／規格／驗收；Native Goal/Plan＝執行視圖；AES plan_registry＝append-only 控制記錄（R2-P2 已實作並本地測試）；AES RoundGuard＝mission/activation/round/grant/lease/effect/acceptance 唯一決策權威；PA checkpoint／CKRS JIT＝從屬 run receipts。
6. **狀態分離**：`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION` 只指 AMBP 主用可施工；runtime 為 `V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED`；R2-P0..R2-P7 已實作並本地測試；R2-P7-PG／R2-P8 仍 PLANNED；不得把視圖或 local receipt 當正式完成。
7. **證據階梯**：STRUCTURAL／`HOST_RAW_VERIFIED_LOCAL` ≠ host authenticity；`TEST_ENV_ONLY` 不得寫成正式資格；`PRODUCT_HOLD`／J5 只由原權面裁決；formal release `NOT_AUTHORIZED`。
8. **副本／升級邊界**：原始 `PA-ASES_Workspace`、`CKRS_Workspace`、`source` 唯讀；`AES-PA-ASES`／`AES-CKRS` 保留 baseline commit/tree/tag/inventory，只可另開 candidate branch/version；P7-PG 需 Owner 明示。
9. **Enforcement 誠實**：AES／PA CLI 管理路徑 machine-enforced；Main 自願 native 工具呼叫 cooperative；native direct／shell 是 `UNENFORCED_NATIVE_DIRECT`，不宣無法繞過；新增 host hook 需 Owner CR。
10. **新義務需 CR**：變更 profile 上限、新增 hook、設 required checks、公開發佈、P8 方法、promotion 均需 Owner CR；不得代決 Open Owner Decisions。
