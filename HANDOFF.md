# AES v0.4.0 — HANDOFF

## 1. 現況

- **AES v0.4.0（AMBP `2026.12.20-r4`）全域整合升級候選**。
- Owner 決策：CKRS `v0.5.0` 唯一基線；`v0.6.1`／`v0.6.2` 僅失敗反例。
- Owner 2026-12-20 撤回前版相對優勢比較需求與原意；CEE 僅描述性比較，所有 evaluate `claim_scope="DESCRIPTIVE_ONLY"`。
- P-1 快照：`AES-PA-ASES`（PA main 8a9493e）與 `AES-CKRS`（CKRS main 2ec7090／v0.5.0）。

## 2. 必讀順序

1. `AGENTS.md` → `README.md`
2. `AMBP/OWNER-AUTHORIZATION-2026-12-20-v04.md` → `AMBP/GOAL.md`
3. `AMBP/MASTER-BLUEPRINT.md` → `core/AES.lock.json` → `core/profiles/aes-joint.json`
4. `AMBP/blueprint/01..04` → `AMBP/openspec/changes/build-aes/specs/aes/spec.md`
5. `evidence/loop/LOOP-LOG-v0.4.0.md` → `evidence/review/` → `evidence/delivery/`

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

完整升級 workspace：`C:\Projects\Agent_Workspace\AES_Workspace\upgrade-2026.12.20-v04`。

## 4. 未變與後續

- 保留邊界：Native Plan `LIMITED`、`host_authenticity_verified=false`、PA-ASES `PRODUCT_HOLD`／J5 pending、CKRS/AES license `PENDING`、formal release `NOT_AUTHORIZED`。
- 後續不得重新引入 Owner 已撤回的相對優勢比較需求；若需其他功能，另立 CR。
- true CEE 研究、native host plan、上游 CKRS/PA-ASES 改動均需各自 Owner 另行授權。

## 5. 回滾

`git revert` v0.4.0 commits 或回 `fcf73f6cc510acc05e3bec4a52c5c6f202471603`；不可回升 CKRS 0.6.x。
