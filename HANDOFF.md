# AES v0.5.0 — HANDOFF

## 1. 現況

- **AES v0.5.0（AMBP `2026.12.20-r6`）**：Owner 2026-12-20 已升格為 `MAIN_PRIMARY_RELEASED_V0_5_0` 並併入 `main`（release tag `v0.5.0`、CR-AES-021、Owner v07）。
- Runtime `V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED`：R2-P0..R2-P7 已實作並本地測試（TEST_ENV_ONLY）；R2-P7-PG 已核准 promotion；R2-P8 仍 PLANNED；v0.4 baseline 功能保留。
- CKRS `v0.5.0` 唯一基線；`v0.6.1`／`v0.6.2` 只失敗反例；CEE 僅描述性 `DESCRIPTIVE_ONLY`。
- P-1 私有副本：`AES-PA-ASES`（PA main 8a9493e）與 `AES-CKRS`（CKRS main 2ec7090／v0.5.0）；baseline 保留，候選升級須另開 branch/version。

## 2. 必讀順序

1. `AGENTS.md` → `README.md`
2. `AMBP/OWNER-AUTHORIZATION-2026-12-20-v05.md`／`v06` → `AMBP/GOAL.md` → `AMBP/governance/CR-REGISTER.md`
3. `AMBP/MASTER-BLUEPRINT.md` → `core/AES.lock.json` → `core/profiles/aes-joint.json`
4. `AMBP/blueprint/01..04` → `AMBP/openspec/changes/build-aes/specs/aes/spec.md`（REQ-001..036）
5. `AMBP/acceptance/cases.tsv`（58 AC；48–56 PASS_TESTED（TEST_ENV_ONLY）、57–58 PLANNED）
6. `evidence/loop/LOOP-LOG-v0.5.0-r6.md` → r6 review → r6 delivery evidence

## 3. 指令

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONPATH = "$PWD\src"
python -B -m aes version
python -B -m aes doctor --root . --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m pytest -o addopts='' -q -p no:cacheprovider
python -B scripts\e2e_demo.py
python -B scripts\secret_scan.py
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```

完整升級 workspace：`C:\Projects\Agent_Workspace\AES_Workspace\upgrade-2026.12.20-v05`。

## 4. 後續施工入口

- 後續 Open Owner Decisions：R2-P7-PG Promotion Gate、R2-P8 範圍、native direct hook、host-attested E2E 任務與預算。
- R2-P0..R2-P7 已於 v0.5.0/r6 實作並本地測試；P7-PG 另需 Owner 明示；P8 各自 CR；host-attested Native Plan E2E 未完成。
- 不可把 AC-57..58 轉 PASS，除非完成該另案 CR／Owner gate 與真實 run；AC-48..56 僅 local TEST_ENV_ONLY PASS_TESTED，不得冒充正式資格或 host attestation。

## 5. 邊界與回滾

- `TEST_ENV_ONLY`、`host_authenticity_verified=false`；PA PRODUCT_HOLD／J5 pending；CKRS/AES license PENDING；formal release NOT_AUTHORIZED。
- Rollback：回 v0.4 baseline commit `009bf89be447af50240e22fbbbff6a9341a5a9f1`；不回退 CKRS 0.6.x。
