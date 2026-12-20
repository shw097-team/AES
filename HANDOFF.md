# AES v0.5.0 — HANDOFF

## 1. 現況

- **AES v0.5.0（AMBP `2026.12.20-r5`）**：AMBP 已由 Owner 預授權標為 `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`。
- Runtime `V040_RUNTIME_BASELINE_R2_TARGET_PLANNED`：R2-P0..P8／P7-PG 全 PLANNED；現行可執行能力為 v0.4 baseline。
- CKRS `v0.5.0` 唯一基線；`v0.6.1`／`v0.6.2` 只失敗反例；CEE 僅描述性 `DESCRIPTIVE_ONLY`。
- P-1 私有副本：`AES-PA-ASES`（PA main 8a9493e）與 `AES-CKRS`（CKRS main 2ec7090／v0.5.0）；baseline 保留，候選升級須另開 branch/version。

## 2. 必讀順序

1. `AGENTS.md` → `README.md`
2. `AMBP/OWNER-AUTHORIZATION-2026-12-20-v05.md` → `AMBP/GOAL.md` → `AMBP/governance/CR-REGISTER.md`
3. `AMBP/MASTER-BLUEPRINT.md` → `core/AES.lock.json` → `core/profiles/aes-joint.json`
4. `AMBP/blueprint/01..04` → `AMBP/openspec/changes/build-aes/specs/aes/spec.md`（REQ-001..036）
5. `AMBP/acceptance/cases.tsv`（58 AC；48–58 PLANNED）
6. `evidence/loop/LOOP-LOG-v0.5.0.md` → v0.5 review → v0.5 delivery evidence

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

- 先處理 r2 §8 Open Owner Decisions（runtime 啟動／候選 branch 命名／預算、native direct hook、Promotion Gate、P8、真 E2E 任務）。
- R2-P0→P7 依 AMBP `04-implementation-verification.md` 與 REQ-026..036 施工；P7-PG 另需 Owner 明示；P8 各自 CR。
- 不可把 PLANNED AC-48..58 轉 PASS，除非有真實 code、test node、raw、commit 與正確 evidence class。

## 5. 邊界與回滾

- `TEST_ENV_ONLY`、`host_authenticity_verified=false`；PA PRODUCT_HOLD／J5 pending；CKRS/AES license PENDING；formal release NOT_AUTHORIZED。
- Rollback：回 v0.4 baseline commit `009bf89be447af50240e22fbbbff6a9341a5a9f1`；不回退 CKRS 0.6.x。
