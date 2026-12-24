# HANDOFF — AES v1.0.0 loop1 / AMBP 2026.12.23-r14

## 完成狀態（以 repo 實測收據為準）
- Build：`loop1-20261224`；AES `1.0.0`、PA Blueprint Compiler `0.5.0`、PA FDE Stack `0.4.0`、CKRS `0.7.0`（tree `266f35a8d579ba48bb667f7e7101d6f627ef1852d0e895259edb031995924f7b`）。歷史 `v1.0.0` ZIP／tags／bytes 保留不動。
- v1 runtime 與內鏈：24 條新增需求 `REQ-AES-107..130` 對應 executable modules、正反測試節點與 child canonical runtime；PA plugin 內建 canonical runtime 與 product CLI（`oirp-v1`／`compiler-v1`／`sbb-v1`／`fde-v1`／`delivery-v1`／`assure-v1`）；CKRS 新增 `knowledge-v1` CLI；AES adapter 透過 fail-closed `child_runtime.py` 解析 pinned child。
- AMBP r14 canonical：130 REQ／208 DAG／228 AC／89 workstream evidence rows／229 tools／30 ADR／20 CR；bundle digest `4e0ae29859211e2defa45867e18bfd9ad203f78dac995849845e756d6dfbac9b`；content digest `97ba39a8522bbbd99a2ac5f449518a1df80bdf99fc28ef55f746e3e36e8ad93c`；sources sha256 `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1`。
- 狀態機與 fail-closed 修補：DAG 拓撲排序、到期 ticket/grant/lease reaping 與 merge 出口、MISSION ACCEPTED 原子釋放、effect scope／attempt grant 綁定、plan scope 集合正規化與 revise 撤銷；`final_gate` 強制驗證 sealed FSAR receipt；bundle gate 檢查 scope/payload；secret scan 加入 bearer/JWT/generic secret 與 ZIP member 掃描。
- 驗證入口：`v1/tests/`（51 AC）、`evidence/v1/audits/`（13 類 + summary + final-gate）、`evidence/v1/review/review.json`（fresh independent review 收據，verdict 以 current digest 收據為準）、`evidence/r14/full-scope/`（FSOC／Oracle／ledger／binding／FSAR／acceptance／E2E）、`trust-store/r14-anchor.json`。
- 封裝交付：`release/aes-1.0.0-loop1-20261224-plugin.zip`；`gpt-upgrade-2026-12-24-v100-loop1/`；`evidence/v1/delivery/`（install／readback／LKG rollback）；`evidence/v1/security/secret-scan.json`；`DELIVERY-MANIFEST.json`；remote readback 以 `evidence/v1/delivery/remote-readback.json` 為準。
- 過程資料：workspace `research/aes-fullstack-1.0.0-operational-loop-2026-12-24/`（GOAL／PLAN／TASKS／DAG、lane 報告、重建腳本與 evidence）。
- Split-LF 修補交付：`binding_v1.py` 的 CKRS raw/LF manifest+tree 雙 pin 檢查、`trust_anchors.py` 的出貨 ZIP TCB/plugin-dist raw+LF pins、`anchor_digest` 與對照 ZIP 的 TCB pin 驗證及 whole-tree 驗證；證據在 `evidence/loop1-lf-fix-2026-12-24/`、workspace `research/aes-fullstack-1.0.0-split-lf-loop-2026-12-24/`；additive release 規劃 tag `v1.0.0-loop1-20261224-r2` 與新 Release（發布狀態以 remote-readback 收據為準），不改舊 loop1 tag/Release bytes。

## 新 SESSION 先讀
1. `README.md` → `AGENTS.md` → `HANDOFF.md` → `RELEASE-v1.0.0.md`
2. `AMBP/README.md`、`AMBP/IMPLEMENTATION-ENTRY.md`、`AMBP/governance/CR-REGISTER.tsv`
3. `core/release-pin.json`、`evidence/v1/audits/summary.json`、`evidence/v1/audits/final-gate.json`、`evidence/v1/review/review.json`、`evidence/r14/full-scope/acceptance-result.json`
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
