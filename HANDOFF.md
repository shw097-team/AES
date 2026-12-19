# AES v0.3.0 — HANDOFF（2026-12-20）

## 1. 現況

- **AES v0.3.0（AMBP `2026.12.20-r3`）全域整合升級候選**。
- Owner 決策：**CKRS v0.5.0 唯一基線；v0.6.1／v0.6.2 僅失敗反例**。
- P-1 快照在工作區同層 `AES-PA-ASES`（main `8a9493e`）與 `AES-CKRS`（main `2ec7090`／v0.5.0）。
- 前版 AES v0.2.0 (`06da116…`) 保留 git 歷史。

## 2. 必讀順序

1. `AGENTS.md` → `README.md`
2. `AMBP/OWNER-AUTHORIZATION-2026-12-20-v03.md` → `AMBP/GOAL.md` §11
3. `AMBP/MASTER-BLUEPRINT.md` §11 → `core/AES.lock.json` → `core/profiles/aes-joint.json`
4. `AMBP/blueprint/01..04` 文末 v0.3.0 增量
5. `evidence/loop/LOOP-LOG-v0.3.0.md` → `evidence/review/` → `evidence/delivery/`

## 3. 指令

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONPATH = "$PWD\src"
python -B -m aes version
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m pytest -o addopts='' -q -p no:cacheprovider
python -B scripts\e2e_demo.py
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
python -B scripts\secret_scan.py
```

完整升級的 workspace run 在 `..\upgrade-2026.12.20-v03`（PLAN/TASKS/research/review/evidence/delivery）。

## 4. 未變與待後續

- `1+1>2`、品質／成本優勢 `NOT_PROVEN`；無真 CEE study。
- Native Plan E2E `LIMITED`（portable ExecPlan）。
- `host_authenticity_verified=false`；結構 receipts `TEST_ENV_ONLY`。
- PA-ASES `PRODUCT_HOLD`/J5 pending；CKRS/AES license `PENDING`；formal release `NOT_AUTHORIZED`。
- 後續：真 CEE（需 Owner 預算/資料/rank judge 核准）；若宿主提供 native Plan，再跑 AC08 真 worktree overlap/merge；任何上游改動只在各自 repo 新 CR。

## 5. 回滾

`git revert` v0.3.0 commits 或回 `06da116341f7e6dd59355208d877db016abba588`。不可安裝／回升 CKRS 0.6.1／0.6.2。

