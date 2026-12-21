# AES AMBP — Agent-Ready Master Blueprint Package（2026.12.21-r8 / v0.7.0）

此目錄是 AES **v0.7.0** 的 AMBP **2026.12.21-r8 主用＋可執行施工定案**（Owner 2026-12-21、`OWNER-AUTHORIZATION-2026-12-21-r10.md`、`CR-AES-025`）。

## 現行狀態

- Governance：`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`
- Product release：`RELEASED_MAIN_PRIMARY_V0_7_0`；tag `v0.7.0`
- Runtime：`V070_R2_P8_IMPLEMENTED_LOCAL_TESTED`
- R2-P8：`IMPLEMENTED_LOCAL_TESTED`；OIRP／AIKD／CEE／SBB／RCA／strict gate／handoff／host／dogfood 全部可執行。
- Plugins：Blueprint Compiler `0.4.0`、FDE Stack `0.2.0`、CKRS `0.6.0`
- CKRS tree：`6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1`
- 證據：`TEST_ENV_ONLY`、`host_authenticity_verified=false`
- 可選待辦：作品授權維持現狀、外部獨立評測、J5／宿主簽章（不阻斷全功能使用）

## 內容

1. [`GOAL.md`](GOAL.md)、[`MASTER-BLUEPRINT.md`](MASTER-BLUEPRINT.md)、Owner authorization [`OWNER-AUTHORIZATION-2026-12-21-r10.md`](OWNER-AUTHORIZATION-2026-12-21-r10.md)。
2. 四 Blueprint：`blueprint/01-intent-outcomes.md`、`02-domain-requirements.md`、`03-architecture-contracts.md`、`04-implementation-verification.md`。
3. PA-ASES Blueprint Compiler bundle：`bundle/bundle.json`、`bundle/packs/*`、`bundle/dag.tsv`、`bundle/discovery.json`；來源 `sources.json`（21 turns、REQ-AES-001..048、T01..T51、AC-AES-01..77）。
4. OpenSpec：`openspec/changes/build-aes/`。
5. 驗收：`acceptance/cases.tsv`（77 案；P8 runtime AC 全數 `PASS_TESTED`，文件契約 `DOC_CONTRACT_TESTED`，無待實作項目）。
6. 治理：`governance/CR-REGISTER.md`（CR-AES-001..025）。
7. r8 自檢：`AMBP/r8/`、`evidence/r8/`。

## 驗證

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONPATH = "$PWD\src"
python -B -m aes version
python -B -m aes doctor
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m pytest -o addopts='' -q -p no:cacheprovider
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```

歷史 r7／r6／r5 文件保留於 `AMBP/r7/`、git tags 與歷史 evidence，不改寫。
