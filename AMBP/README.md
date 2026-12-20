# AES AMBP — Agent-Ready Master Blueprint Package（2026.12.20-r6 / v0.5.0）

此目錄是 AES **v0.5.0** 的 AMBP 主用可施工定案。狀態分離：`AMBP_MAIN_PRIMARY_RELEASED`（Owner 2026-12-20／Owner v07／CR-AES-021；原 `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`）；runtime 為 `V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED`，R2-P0..R2-P7 已實作並本地測試（TEST_ENV_ONLY），R2-P7-PG 已核准 promotion，R2-P8 仍 `PLANNED`；不宣稱 host attestation 或無限制 Native Plan E2E。最新權威優先序：Owner 最新直接指令 > `OWNER-AUTHORIZATION-2026-12-20-v07.md` > `v05`／`v06` > `sources.json` r6／OpenSpec REQ-001..036 > `MASTER-BLUEPRINT.md` > 其他文件。

## 內容

1. **意圖與目標**：[`GOAL.md`](GOAL.md)、Owner 授權 [`OWNER-AUTHORIZATION-2026-12-20-v05.md`](OWNER-AUTHORIZATION-2026-12-20-v05.md)／[`v06`](OWNER-AUTHORIZATION-2026-12-20-v06.md)、總藍圖 [`MASTER-BLUEPRINT.md`](MASTER-BLUEPRINT.md)。v0.3/v0.4 授權與歷史保留。
2. **四份 Blueprint**：
   - `blueprint/01-intent-outcomes.md` — 原意、設計原則、痛點、成功條件、防降級
   - `blueprint/02-domain-requirements.md` — 詞彙、邊界與 REQ-AES-001..036
   - `blueprint/03-architecture-contracts.md` — 責任權威、完整 vNext 契約、命令、enforcement、phase gates
   - `blueprint/04-implementation-verification.md` — 現行 vs PLANNED、檔案落點、AC 對照、LOOP、回滾與證據
3. **PA-ASES Blueprint Compiler bundle**：`bundle/bundle.json`、`bundle/packs/*`、`bundle/dag.tsv`、`bundle/discovery.json`
   - 來源：`sources.json`（mission `AES`、revision `2026.12.20-r6`、17 turns、REQ-AES-001..036、T01–T38 DAG、AC-AES-01..58）
   - 由 PA-ASES Blueprint Compiler runtime 唯讀編譯；重建見 `../scripts/build_ambp.sh` 與 `docs/`。
4. **OpenSpec active change**：`openspec/changes/build-aes/`（proposal／design／tasks／specs/aes/spec.md）
5. **驗收**：`acceptance/cases.tsv`（58 案：AC-01..36 v0.5 重跑、AC-37..47 `DOC_CONTRACT_TESTED`、AC-48..56 本地 `PASS_TESTED`（TEST_ENV_ONLY）、AC-57..58 `PLANNED`；不取代 PA-ASES 291/226 分母）
6. **治理**：`governance/CR-REGISTER.md`（CR-AES-001..020；CR-019 為 r5 AMBP 主用施工定案，CR-020 為 r6 runtime 實作施工）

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

- 此 AMBP 是 v0.5.0／`2026.12.20-r6`；v0.4/r5 及更早保留於 git 歷史與舊 evidence，不改寫。
- `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION` 不等於 host attestation 或正式資格；R2-P0..R2-P7 已實作並本地測試（TEST_ENV_ONLY），R2-P7-PG／R2-P8 仍 PLANNED。
- `bundle.json` `scope_state=OPEN` 只表示來源無 blocking missing；不代表所有主張 `VERIFIED` 或 runtime `PASS_TESTED`。
- 固定 fixture 的 `plan_available=false` 不代表宿主永久無 Native Plan；strict native 只能真實 raw `HOST_RAW_VERIFIED_LOCAL`，caller 自填只 `COOPERATIVE_OBSERVATION`。
- `AES-PA-ASES`／`AES-CKRS` 是可另開 candidate branch/version 的私有副本；baseline commit/tree/tag/inventory 不動，原始上游唯讀。
- PA-ASES `PRODUCT_HOLD`／J5 pending、CKRS/AES license `PENDING`、formal release `NOT_AUTHORIZED`、`TEST_ENV_ONLY`、`host_authenticity_verified=false` 均不變。
- CEE `claim_scope` 固定 `DESCRIPTIVE_ONLY`；退役比較 claim 與相對優勢需求不得恢復。
