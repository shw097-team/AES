# AES AMBP — Agent-Ready Master Blueprint Package（2026.12.20-r4 / v0.4.0）

此目錄是 AES（Agentic Engineering Stack）**v0.4.0** 的 AMBP 現行版本。Owner 2026-12-20 決策：CKRS `v0.5.0` 是唯一整合基線，`v0.6.1`／`v0.6.2` 只作失敗反例；Owner 並撤回前版相對優勢比較需求與原意，CEE 僅保留描述性比較。若歷史文件與現行條文衝突，以 `OWNER-AUTHORIZATION-2026-12-20-v04.md`、`sources.json` r4、OpenSpec `REQ-AES-001..025` 與 `MASTER-BLUEPRINT.md` 為準。

## 內容

1. **意圖與目標**：[`GOAL.md`](GOAL.md)、Owner 授權 [`OWNER-AUTHORIZATION-2026-12-20-v04.md`](OWNER-AUTHORIZATION-2026-12-20-v04.md)、總藍圖 [`MASTER-BLUEPRINT.md`](MASTER-BLUEPRINT.md)。v0.3.0 與更早授權檔保留為歷史。
2. **四份 Blueprint**：
   - `blueprint/01-intent-outcomes.md` — 原意、設計原則、痛點、成功條件與邊界
   - `blueprint/02-domain-requirements.md` — 詞彙與 REQ-AES-001..025
   - `blueprint/03-architecture-contracts.md` — 架構、契約、狀態機、CEE 描述性模型、bridges
   - `blueprint/04-implementation-verification.md` — 階段、AC 對照、LOOP、回滾與證據
3. **PA-ASES Blueprint Compiler 可驗證 bundle**：`bundle/bundle.json`、`bundle/packs/*`、`bundle/dag.tsv`、`bundle/discovery.json`
   - 來源：`sources.json`（mission `AES`、revision `2026.12.20-r4`、15 turns、REQ-AES-001..025、T01–T27 DAG、AC-AES-01..36）
   - 由 PA-ASES Blueprint Compiler runtime 唯讀編譯；重建指令見 `../scripts/build_ambp.sh`
4. **OpenSpec active change**：`openspec/changes/build-aes/`（proposal／design／tasks／specs/aes/spec.md）
5. **驗收**：`acceptance/cases.tsv`（AC-AES-01..36；不取代 PA-ASES 291/226 分母）
6. **治理**：`governance/CR-REGISTER.md`（CR-AES-001..018；CR-AES-018 為本次 v0.4.0 需求撤回）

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

- 此 AMBP 是 v0.4.0／`2026.12.20-r4`；v0.3.0 及更早版本保留於 git 歷史與舊 evidence。
- v0.4.0 仍是 `TEST_ENV_ONLY` 候選交付，不是正式 OSS release、formal qualification 或 J5。
- `bundle.json` 的 `scope_state=OPEN` 只表示來源沒有 missing 阻斷；不代表所有主張已 `VERIFIED`。
- CEE 的 `claim_scope` 固定 `DESCRIPTIVE_ONLY`；legacy verdict／G0–G2 欄位僅為描述性觀測值，不構成相對優勢主張或需求。
- PA-ASES `PRODUCT_HOLD`／J5 pending、CKRS `v0.5.0` 與 license `PENDING`、AES LICENSE 待 Owner 決定，均不因本升級改變；`v0.6.1`／`v0.6.2` 只作失敗反例。
