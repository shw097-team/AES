# AES AMBP — Agent-Ready Master Blueprint Package（2026.12.21-r10 / v0.9.0）

此目錄是 AES **v0.9.0** 的 AMBP **2026.12.21-r10 主用＋可執行施工定案**（Owner 2026-12-21、`OWNER-AUTHORIZATION-2026-12-21-r12.md`、`CR-AES-027`）。

## 現行狀態

- Governance：`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`；Product release：`RELEASED_MAIN_PRIMARY_V0_9_0`（tag `v0.9.0`）。
- Runtime：`V090_FULLSTACK_R10_IMPLEMENTED_LOCAL_TESTED`；Plugins：Blueprint Compiler `0.4.0`、FDE Stack `0.2.0`、CKRS `0.6.0`。
- 工具鏈：OpenSpec `2.4.1`、mise `2026.12.14`、REA `7.2.0`、zizmor `1.33.1`、Node `24.24.0`、Python `3.11.9`、pytest、Git 全部 QUALIFIED_ACTIVE（`core/toolchains/r10-toolchain.json`）。
- r10 新增：TRC executable qualification、RCC strict identity（D1）、canonical DAG 修補（D2）、`aes loop audit|status`、JIT decisions、real-defect EDL、r10 工具矩陣。
- 本地證據：`TEST_ENV_ONLY`、`host_authenticity_verified=false`。
- 非阻斷可選待辦：作品授權選擇、外部獨立評測、J5/宿主簽章（不影響全功能，不提醒）。

## 內容

1. `GOAL.md`、`MASTER-BLUEPRINT.md`、Owner authorization r12、`governance/CR-REGISTER.md`（CR-AES-001..027）。
2. 四 Blueprint：`blueprint/01-intent-outcomes.md`、`02-domain-requirements.md`、`03-architecture-contracts.md`、`04-implementation-verification.md`。
3. PA-ASES Blueprint Compiler bundle：`bundle/bundle.json`、`bundle/packs/*`、`bundle/dag.tsv`、`bundle/discovery.json`；來源 `sources.json`（28 turns、REQ-AES-001..072、T01..T83、AC-AES-01..117）。
4. OpenSpec：`openspec/changes/build-aes/`；驗收：`acceptance/cases.tsv`（117 案，全部 PASS_TESTED/DOC_CONTRACT_TESTED）。
5. r10 自檢：`AMBP/r10/`、`evidence/r10/`；r9/r8 歷史 artifact 保留不改寫。

## 驗證

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONPATH = "$PWD\src"
python -B -m aes version
python -B -m aes loop audit --out evidence/r10/loop-audit.json
python -B -m aes loop status
python -B -m pytest -o addopts='' -q -p no:cacheprovider
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```
