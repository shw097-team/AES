# HANDOFF — AES v1.0.0 / AMBP 2026.12.23-r14

## 完成狀態（以 repo 實測收據為準）
- v1 runtime 完整落地：24 條新增需求 `REQ-AES-107..130` 對應 executable modules、正反測試節點與證據。
- AMBP r14 canonical：130 REQ／208 DAG／228 AC／89 workstream rows／229 tools／30 ADR／20 CR；bundle digest `3bfb9bf05124b225904afa37799c16b7329733fbdec2563c053c5d0099d4dde4`。
- 驗證入口：`v1/tests/`（51 AC）、`evidence/v1/audits/`（13 類）、`evidence/v1/review/review.json`（fresh independent review 收據，verdict 以收據為準）、`evidence/r14/full-scope/`（FSOC/Oracle/ledger/FSAR/acceptance/E2E）。
- 封裝交付：`release/aes-1.0.0-plugin.zip`；`gpt-upgrade-2026-12-23-v100/`；`evidence/v1/delivery/`（install/readback/LKG rollback）；`DELIVERY-MANIFEST.json`。
- 過程資料：workspace `research/aes-v1.0.0-fullstack-construction-2026-12-23/`（PLAN/TASKS/腳本/各 lane/審查）。
- Git：施工分支 `research/aes-v1.0.0-fullstack-2026-12-23`；實際 commit／remote readback 以 `evidence/v1/delivery/remote-readback.json` 與 `research/.../delivery/` 為準。

## 新 SESSION 先讀
1. `README.md` → `AGENTS.md` → `HANDOFF.md` → `RELEASE-v1.0.0.md`
2. `AMBP/README.md`、`AMBP/IMPLEMENTATION-ENTRY.md`、`AMBP/governance/CR-REGISTER.tsv`
3. `evidence/v1/audits/summary.json`、`evidence/v1/review/review.json`、`evidence/r14/full-scope/acceptance-result.json`
4. 快速重驗：
```powershell
$env:PYTHONDONTWRITEBYTECODE="1"; $env:PYTHONUTF8="1"
$env:PYTHONPATH="C:\Projects\Agent_Workspace\AES_Workspace\AES\src"
Set-Location C:\Projects\Agent_Workspace\AES_Workspace\AES
python -B -m aes version
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m pytest -o addopts='' -q -p no:cacheprovider
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```
注意：任何 in-subject 變更都會使 review 與 ledger digest 失效；需重建 snapshot、fresh review、full-scope ledger、final gate、manifest，不得只改文件宣告完成。
