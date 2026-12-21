# AES AMBP — Agent-Ready Master Blueprint Package（2026.12.21-r7 / v0.5.0）

此目錄是 AES **v0.5.0** 的 AMBP **2026.12.21-r7 主用＋可執行施工定案**（Owner 2026-12-21 預授權／`OWNER-AUTHORIZATION-2026-12-21-r7.md`／`CR-AES-022`）。狀態分離：AMBP governance `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`（r7 主用可施工）；v0.5.0 package release 仍 `MAIN_PRIMARY_RELEASED_V0_5_0`（Owner v07／CR-AES-021）；runtime `V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED`；R2-P0..R2-P7 已實作並本地測試（TEST_ENV_ONLY）；R2-P7-PG 已 released；R2-P8 `AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED`（runtime 未實作仍 PLANNED）；不宣稱 host attestation 或無限制 Native Plan E2E。最新權威優先序：Owner 最新直接指令 > `OWNER-AUTHORIZATION-2026-12-21-r7.md` > `OWNER-AUTHORIZATION-2026-12-20-v07.md` > `v05`／`v06` > `sources.json` r7（REQ-001..047） > `MASTER-BLUEPRINT.md` > 其他文件。

## 內容

1. **意圖與目標**：[`GOAL.md`](GOAL.md)、Owner 授權 [`OWNER-AUTHORIZATION-2026-12-20-v05.md`](OWNER-AUTHORIZATION-2026-12-20-v05.md)／[`v06`](OWNER-AUTHORIZATION-2026-12-20-v06.md)、總藍圖 [`MASTER-BLUEPRINT.md`](MASTER-BLUEPRINT.md)。v0.3/v0.4 授權與歷史保留。
2. **四份 Blueprint**：
   - `blueprint/01-intent-outcomes.md` — 原意、設計原則、痛點、成功條件、防降級
   - `blueprint/02-domain-requirements.md` — 詞彙、邊界與 REQ-AES-001..047
   - `blueprint/03-architecture-contracts.md` — 責任權威、完整 vNext 契約、命令、enforcement、phase gates
   - `blueprint/04-implementation-verification.md` — 現行 vs PLANNED、檔案落點、AC 對照、LOOP、回滾與證據
3. **PA-ASES Blueprint Compiler bundle**：`bundle/bundle.json`、`bundle/packs/*`、`bundle/dag.tsv`、`bundle/discovery.json`
   - 來源：`sources.json`（mission `AES`、revision `2026.12.21-r7`、20 turns、REQ-AES-001..047、T01–T50 DAG、AC-AES-01..76）
   - 由 PA-ASES Blueprint Compiler runtime 唯讀編譯；重建見 `../scripts/build_ambp.sh` 與 `docs/`。
4. **OpenSpec active change**：`openspec/changes/build-aes/`（proposal／design／tasks／specs/aes/spec.md）
5. **驗收**：`acceptance/cases.tsv`（76 案：AC-01..36 v0.5 重跑、AC-37..47 `DOC_CONTRACT_TESTED`、AC-48..56 本地 `PASS_TESTED`（TEST_ENV_ONLY）、AC-57..58 `PLANNED`、AC-59..76 r7 新增：6 DOC_CONTRACT_TESTED＋12 PLANNED；不取代 PA-ASES 291/226 分母）
6. **治理**：`governance/CR-REGISTER.md`（CR-AES-001..022；CR-019 r5 定案、CR-020 r6 runtime 實作、CR-021 v0.5.0 release、CR-AES-022 r7 全域升級主用可施工定案）

## 驗證方式

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONPATH = "$PWD\src"
python -B -m aes version
python -B -m aes doctor
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```

或呼叫 `aes.paases_bridge.verify_bundle(AMBP/bundle)`。

## 不要誤讀

- 此 AMBP 是 v0.5.0／`2026.12.21-r7`；v0.4/r5/r6 及更早保留於 git 歷史與舊 evidence，不改寫。
- `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION` 不等於 host attestation 或正式資格；R2-P0..R2-P7 已實作並本地測試（TEST_ENV_ONLY），R2-P7-PG 已 released；R2-P8 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime PLANNED）。
- `bundle.json` `scope_state=OPEN` 只表示來源無 blocking missing；不代表所有主張 `VERIFIED` 或 runtime `PASS_TESTED`。
- 固定 fixture 的 `plan_available=false` 不代表宿主永久無 Native Plan；strict native 只能真實 raw `HOST_RAW_VERIFIED_LOCAL`，caller 自填只 `COOPERATIVE_OBSERVATION`。
- `AES-PA-ASES`／`AES-CKRS` 是可另開 candidate branch/version 的私有副本；baseline commit/tree/tag/inventory 不動，原始上游唯讀。
- PA-ASES `PRODUCT_HOLD`／J5 pending、CKRS/AES license `PENDING`、formal release `NOT_AUTHORIZED`、`TEST_ENV_ONLY`、`host_authenticity_verified=false` 均不變。
- CEE `claim_scope` 固定 `DESCRIPTIVE_ONLY`；退役比較 claim 與相對優勢需求不得恢復。

## AMBP r7 升級註記（2026.12.21-r7；主用＋可執行施工）

- Owner 2026-12-21 預授權（`AMBP/OWNER-AUTHORIZATION-2026-12-21-r7.md`、`CR-AES-022`）：AMBP 由 `2026.12.21-r7` 升級為 `2026.12.21-r7`，governance 為 `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`（主用＋可執行施工）；既有 `v0.5.0` package release／tag `v0.5.0` 不變。
- R2-P8 狀態：`AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED`；OIRP／AIKD／完整 CEE（comparative-evaluation）／SBB（fde-sbb）／RCA Specialist（fde-rca）／strict-gate 加嚴等 runtime 尚未實作前仍 `PLANNED`，不得標 `PASS_TESTED`。
- 新需求 `REQ-AES-037..047`、新 DAG `T39–T50`、新驗收 `AC-AES-59..76`（DOC_CONTRACT_TESTED 與 PLANNED 分列）；sources 為 20 turns／47 REQ／50 DAG／76 AC；bundle 由 PA-ASES Blueprint Compiler 0.3.4 重建，lock/profile/plugin-dist runtime 同步。
- 保留邊界：`TEST_ENV_ONLY`、`host_authenticity_verified=false`、PA `PRODUCT_HOLD`／J5 pending、CKRS/AES license `PENDING`、CEE `DESCRIPTIVE_ONLY`、formal qualification 不變；撤回之相對優勢比較不再恢復；原始上游唯讀。
- 自檢與工具覆蓋見 `AMBP/r7/SELF-CHECK-REPORT.md`、`AMBP/r7/DRIFT-AND-COVERAGE-AUDIT.md`、`AMBP/r7/TOOLCHAIN-COVERAGE.tsv`、`AMBP/r7/BLUEPRINT-TRACEABILITY.tsv`、`AMBP/r7/DESTRUCTIVE-GAP-TESTS.json`、`evidence/r7/`。
