# AES AMBP — Agent-Ready Master Blueprint Package（2026.12.21-r9 / v0.8.0）

此目錄是 AES **v0.8.0** 的 AMBP **2026.12.21-r9 主用＋可執行施工定案**（Owner 2026-12-21、`OWNER-AUTHORIZATION-2026-12-21-r11.md`、`CR-AES-026`）。

## 現行狀態

- Governance：`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`
- Product release：`RELEASED_MAIN_PRIMARY_V0_8_0`；tag `v0.8.0`
- Runtime：`V080_FULLSTACK_FSC_IMPLEMENTED_LOCAL_TESTED`
- Plugins：Blueprint Compiler `0.4.0`、FDE Stack `0.2.0`、CKRS `0.6.0`
- CKRS tree：`6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1`
- 證據：`TEST_ENV_ONLY`、`host_authenticity_verified=false`
- 可選待辦：作品授權維持現狀、外部獨立評測、J5／宿主簽章（不阻斷全功能使用）

## 內容

1. [`GOAL.md`](GOAL.md)、[`MASTER-BLUEPRINT.md`](MASTER-BLUEPRINT.md)、Owner authorization [`OWNER-AUTHORIZATION-2026-12-21-r11.md`](OWNER-AUTHORIZATION-2026-12-21-r11.md)、`governance/CR-REGISTER.md`（CR-AES-001..026）。
2. 四 Blueprint：`blueprint/01-intent-outcomes.md`、`02-domain-requirements.md`、`03-architecture-contracts.md`、`04-implementation-verification.md`。
3. PA-ASES Blueprint Compiler bundle：`bundle/bundle.json`、`bundle/packs/*`、`bundle/dag.tsv`、`bundle/discovery.json`；來源 `sources.json`（27 turns、REQ-AES-001..060、T01..T69、AC-AES-01..97）。
4. OpenSpec：`openspec/changes/build-aes/`。
5. 驗收：`acceptance/cases.tsv`（97 案；AC-78..97 全數 `PASS_TESTED`，AC-93 為 `DOC_CONTRACT_TESTED`；無待實作項）。
6. r9 自檢：`AMBP/r9/`、`evidence/r9/`。
7. r8 歷史 artifact 保留於 `AMBP/r8/` 與 `evidence/r8/`（不改寫）。

## 驗證

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONPATH = "$PWD\src"
python -B -m aes version
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m aes closure project --out AMBP/r9/closure-contract.json
python -B -m aes capability registry
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
python -B -m pytest -o addopts='' -q -p no:cacheprovider
```
