# AMBP r9 自檢與修補報告（Self-Check Report，2026-12-21）

- 定案：AMBP `2026.12.21-r9`；AES `0.8.0`；runtime `V080_FULLSTACK_FSC_IMPLEMENTED_LOCAL_TESTED`；R2-P8 維持 `IMPLEMENTED_LOCAL_TESTED`。
- Sources：27 turns／60 REQ（001..060）／69 DAG（T01..T69）／97 AC（01..97）；`PLANNED`＝0。
- 新 acceptance：AC-AES-78..97 全部 `PASS_TESTED`（AC-93 `DOC_CONTRACT_TESTED`）；舊 AC-01..77 保留 `PASS_TESTED`/`DOC_CONTRACT_TESTED`。

## 1. 破壞性缺漏測試
- 16 組負測（`DESTRUCTIVE-GAP-TESTS.json`）：purpose 竄改、安全仍阻、RCC orphan/cycle/stale/缺 raw/unmet dep/unexpected case、TRC 未解析 pin/unqualified/未消費/非 deadline edge、JIT triggered 未調用/orphan/未考慮、EDL no-fix REJECTED、CI missing-codex 仍 BLOCKED、preflight 四負測、summary 缺值不補 0、矩陣防降級、bundle/zip 漂移、歷史 bytes 保留。

## 2. 來源反向檢查
- `AMBP/sources.json` → PA-ASES Blueprint Compiler 0.4.0 compile → `AMBP/bundle`（四 PACK/dag/discovery/bundle.json）→ acceptance/OpenSpec；反向以 closure 投影確認 REQ-001..060、T01..69、AC-01..97 全數 mapped，r9 cohort 全具 task+case。
- Owner U22–U27 原文/授權入 sources；P8 歷史 r8 sources/artifacts 保留不改寫。

## 3. 整合／升級回歸
- AES 全量 pytest（含新增 r9 tests）、PA 全量 pytest、CKRS plugin-dist tests（45 passed）；Tier A dogfood 7/7 保留；EDL Tier B before 紅→修補→after 綠 IMPROVED；closure preflight 正負測；manifest/secret scan；release ZIP v0.8.0 install/readback。

## 4. 飄移審查
- profile/lock/bundle/plugin-dist/acceptance/release ZIP 以 script 同步並測試比對；version 0.8.0/r9 全鏈一致；舊 tags/ZIP bytes/r8 evidence 不改寫。

## 5. 需求覆蓋審查
- REQ-AES-049..060 各有實作落點與 exact test node（`BLUEPRINT-TRACEABILITY.tsv`）；r8 001..048 以全量回歸 VERIFIED_SAME_OUTCOME。

## 6. 工具鏈覆蓋與防降級
- `TOOLCHAIN-COVERAGE.tsv` 具名 Native/OpenSpec/mise/REA/zizmor/外部評測 suites/重複框架；PLANNED_RUNTIME_GAP=0；FOURTH_RUNTIME=0；CEE=DESCRIPTIVE_ONLY；外部評測 SKIPPED_BY_OWNER；未安裝候選不宣稱 Qualified。

## 7. 可行性與治理
- 無第四 plugin/runtime/scheduler；Main 唯一 canonical writer；子代理互斥 scope；LOOP ≤5；三輪 delivery ≤3；DOP 將非阻斷 optional 降為 ADVISORY，安全/授權仍 scoped BLOCK；治理未過重。

## 8. 單一 Owner／Native／無人值守
- 單一 Owner 一次授權（authorization r11）；Native Codex 為宿主；bounded autonomous loop、early stop、UNKNOWN reconcile；本地證據 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；不用外部資格阻斷日常個人工程。
