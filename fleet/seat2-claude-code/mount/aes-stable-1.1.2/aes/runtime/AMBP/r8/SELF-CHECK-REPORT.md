# AMBP r8 自檢與修補報告（Self-Check Report）

- 定案：AMBP `2026.12.21-r8`；AES `0.7.0`；runtime `V070_R2_P8_IMPLEMENTED_LOCAL_TESTED`；R2-P8 `IMPLEMENTED_LOCAL_TESTED`。
- Sources：21 turns／48 REQ／51 DAG／77 AC；acceptance 無待實作項目。
- P8 runtime：AC-60..68、72、74、75、77 全部 `PASS_TESTED`；doc cases `DOC_CONTRACT_TESTED`。

## 1. 破壞性缺漏測試
- 15 組負測全部通過（`AMBP/r8/DESTRUCTIVE-GAP-TESTS.json`）：OIRP 缺 role／AI 升格／反向閉合、AIKD 邊界、SBB 跳階／自動安裝、RCA oracle tamper、strict expected/raw、bundle cache skip、handoff unbound、strict_guard symlink、host spoof、dogfood reviewer。

## 2. 來源反向檢查
- sources → PA Blueprint Compiler → bundle/packs、dag、discovery → acceptance/OpenSpec；反向確認 REQ-AES-001..048、T01..T51、AC-AES-01..77 全數 mapped。

## 3. 整合／升級回歸
- AES 全量 pytest、PA 全量 pytest、CKRS 全量 pytest；dogfood 七類情境；fresh reviewer；manifest/secret scan；install/readback。

## 4. 飄移審查
- profile/lock/bundle/plugin versions 與 CKRS tree 同步；舊 tags／bytes 保留；沒有第四 plugin/runtime。

## 5. 需求覆蓋審查
- REQ-AES-037..048 對應 T39..T51、AC-AES-59..77；每條需求有實作落點與測試路徑（`BLUEPRINT-TRACEABILITY.tsv`）。

## 6. 工具鏈覆蓋與防降級
- 具名工具矩陣見 `TOOLCHAIN-COVERAGE.tsv`；PLANNED_RUNTIME_GAP=0；license／外部評測／J5／宿主簽章列 optional-todo，不阻斷；CEE 固定 DESCRIPTIVE_ONLY。

## 7. 可行性與治理
- 無第四 plugin/runtime/scheduler；Main 唯一 canonical writer；子代理互斥 scope；LOOP ≤5；三輪 delivery ≤3；治理未過重。

## 8. 單一 Owner／Native／無人值守
- 單一 Owner 授權（r10）；Native Codex 為宿主；bounded autonomous loop、early stop、UNKNOWN reconcile；本地證據為 TEST_ENV_ONLY、host_authenticity_verified=false。
