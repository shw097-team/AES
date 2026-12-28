# AMBP r10 自檢與修補報告（Self-Check Report，2026-12-21）

- 定案：AMBP `2026.12.21-r10`；AES `0.9.0`；runtime `V090_FULLSTACK_R10_IMPLEMENTED_LOCAL_TESTED`。
- Sources：28 turns／72 REQ（001..072）／83 DAG（T01..T83）／117 AC（01..117）；所有 acceptance 為 PASS_TESTED 或 DOC_CONTRACT_TESTED。
- 新增：AC-AES-98..117 全部具 exact test node + raw evidence。

## 1. 破壞性缺漏測試
- 12 組 r10 負測（`DESTRUCTIVE-GAP-TESTS.json`）＋ r9 16 組保留：D1 closure 錯 plan_revision/缺 contract_digest、D2 canonical DAG、qualification 失敗/版本不符、registry 非 ACTIVE、loop audit 缺件/tamper、JIT routing violation/orphan、EDL 非 IMPROVED、文件禁用詞、矩陣遺漏、bundle 漂移、zip 不同源、CI workflow 退化。

## 2. 來源反向檢查
- sources r10 → PA Blueprint Compiler 0.4.0 compile → bundle 四 PACK/dag/discovery → acceptance/OpenSpec；closure 投影確認 REQ-001..072、T01..83、AC-01..117 exact-set。
- U28 Owner 授權原文進入 sources；r9 與更早 turns/REQ/artifacts 保留。

## 3. 整合／升級回歸
- AES full pytest 全綠（含 r10 tests）、PA full pytest、CKRS plugin-dist tests；loop audit STRUCTURAL_PASS_ONLY；EDL Tier B real defects IMPROVED；PA/CKRS 未回退；CI validate 同 SHA success。

## 4. 飄移審查
- 版本 0.9.0/r10 全鏈一致；plugin-dist runtime/core/bundle/acceptance 與 repo bytes 相同；r9 evidence 與 v0.8.0 zip bytes 保留未改。

## 5. 需求覆蓋審查
- REQ-AES-061..072 全部具實作落點與 exact test node（`BLUEPRINT-TRACEABILITY.tsv`）；r8/r9 需求以全量回歸覆蓋。

## 6. 工具鏈覆蓋與防降級
- `TOOLCHAIN-COVERAGE.tsv` 具名列出所有工具/技術/選型/工作流/開源方法；必要工具 8 項 QUALIFIED_ACTIVE；條件工具 JIT_ON_DEMAND；外部評測 NONBLOCKING_OPTIONAL_ONLY；重複控制面框架 REJECTED_DUPLICATE_CORE；FOURTH_RUNTIME=0、NEW_RUNTIMES=0、NEW_SCHEDULERS=0、RUNTIME_GAP=0、CEE=DESCRIPTIVE_ONLY。

## 7. 可行性與治理
- 無第四 plugin/runtime/scheduler；Main 唯一 canonical writer；子代理互斥 scope；LOOP ≤5；三輪 delivery ≤3；DOP 非阻斷可選不再詢問；治理未過重。

## 8. 單一 Owner／Native／無人值守
- 單一 Owner 授權（r12）；Native Codex 為宿主；bounded autonomous loop；本地證據 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；外部資格不阻斷日常個人工程。
