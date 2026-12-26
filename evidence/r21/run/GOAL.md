# GOAL｜AES AMBP r21 全棧工程收斂、鏈路優化、政策包升級與可施工定案

- **Goal ID**：`G-AES-AMBP-R21-FULLSTACK-UPGRADE-20261227`
- **Mission ID**：`aes-ambp-r21-fullstack-upgrade-20261227`
- **Revision**：`2026.12.27-r21-fullstack-convergence-owner-policy-construction`
- **Profile**：`JIT-ORCHESTRATION + HARNESS + LOOP + DYNAMIC-DAG + NATIVE E2E`
- **Owner authority**：使用者 2026-12-26／27 直接指示；最新指示為「讀取兩個 SESSION HANDOFF、整合研究與報告、依現況/原始意圖/設計原意/需求/痛點/目標，對 AES 全棧 AMBP 完成原意保真、工程收斂、鏈路優化、政策包升級、自檢修補與獨立審查，產出可直接施工的全量新版可執行 AMBP，上推授權 GitHub REPO，獨立審查無阻塞後結案」。
- **Direct promotion authority**：使用者預授權新版 AMBP 經自檢修補後直接升格為「主用 + 可執行施工」，不產生待 Owner 裁決清單；依政策包與工程共識代為裁決。
- **Inputs**：
  1. `research/aes-owner-policy-pack-2026-12-26/`（HANDOFF、research-report、policy_pack.v0.2、UPGRADE_BACKLOG、INTEGRATION_MAP、review）
  2. `research/aes-convergence-link-optimization-2026-12-26/`（HANDOFF、research-report、RCA_MATRIX/RCA、UPGRADE_BACKLOG、ARCHITECTURE_CONTRACT、EXECUTION_DAG、JIT addendum、review）
  3. `AES/AMBP/r20`（immutable baseline，159 REQ / 238 DAG / 315 AC）
  4. 現行 AES 1.1.2 / CKRS 0.9.0 / PA Blueprint Compiler 0.6.1 / PA FDE Stack 0.5.1。
- **Claim ceiling**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`。
- **Target**：`shw097-team/AES`；本地 canonical workspace 為 `C:\Projects\Agent_Workspace\AES_Workspace`。

## 成功條件

1. 建立並持續更新 Goal、PLAN、TASKS、JIT 動態 DAG、HARNESS 與 LOOP 證據。
2. 並行子代理讀取兩個來源 SESSION，完成來源、工具、需求、衝突、阻斷、治理重量、可行性與反降級審查。
3. 將 29 個工程收斂 WP（含 3 個 JIT 增補）與 14 個政策包 WP 完整整合入 additive `AES/evidence/r21/AMBP/r21`，43/43 均有具名 owner、DAG、AC、證據、回滾與反降級規則。
4. r21 保留 r20 全部 159 REQ / 238 DAG / 315 AC；新增 24 REQ / 50 DAG / 126 AC、43 個具名 CR/WP、政策包 v1.0、全量施工契約、來源義務與收斂成效 metric contract，形成 183 REQ / 288 DAG / 441 AC 的完整施工基底。
5. 明確禁止 MVP/sample/P0-only/切片縮範圍；施工可在同一 LOOP 分 G0–G5 階段，但結案必須 43/43 WP 全部實作、測試、驗收與交付。
6. 新 AMBP 自有 validator、破壞性負測、原意保真、來源反查、回歸、政策包 schema/digest、工具 registry 全綠。
7. Fresh-context 獨立審查對最終 subject digest 回報 ACCEPT、0 blocking；修補至 0 blocking 才結案。
8. 非 force 推送 additive r21 與全部證據至授權 GitHub REPO，遠端 readback 相符；祕密掃描 0 findings。
9. 歷史 r14–r20、r20 evidence/release ZIP/tag 保持 byte-identical；AES runtime 版本保持 1.1.2，不虛稱 WP 已實作或 runtime 已升版。

## 不可跨越邊界

- 不新增第四 plugin/runtime、第二 scheduler/daemon/registry/intent ledger/canonical writer。
- 不改寫 r14–r20 或歷史 tags/ZIP/evidence；r21 一律 additive。
- 不在本次直接實作 43 個 WP；本次交付是可直接進入全量施工的 admitted AMBP。完成狀態只按證據寫 `ADMITTED_FOR_CONSTRUCTION` / `NOT_STARTED`。
- 不把 `TEST_ENV_ONLY`、本地獨立審查或 digest 當 J5、宿主簽章、正式 qualification 或 production release。
- 憑證僅在必要 push 時由授權檔案讀入記憶體，不寫入 argv、log、artifact 或模型輸出。
- 不虛構預算／門檻數字；未量測值保持 `null` 並由 G0 evidence 校準。
