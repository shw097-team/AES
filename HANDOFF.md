# HANDOFF — AES 全棧 v0.8.0 / AMBP r9（2026-12-21）

## 0. 一句話狀態

本 SESSION 完成 FSC-2026.12.21-r1 全棧閉環升級：DOP／RCC／TRC／EDL／JIT 投影、CI 修補、closure preflight、EDL Tier B、AMBP r9、版本化 v0.8.0 與 GitHub 推送。**不要重做 promotion 或改寫 r8 及更早的 tags／ZIP bytes／歷史 evidence。**

## 1. 新 SESSION 先讀（順序）

1. `CLOSEOUT.md`
2. `README.md` → `AGENTS.md` → `AMBP/README.md` → `AMBP/GOAL.md` → `AMBP/MASTER-BLUEPRINT.md`
3. `AMBP/r9/SELF-CHECK-REPORT.md`、`AMBP/r9/TOOLCHAIN-COVERAGE.tsv`、`AMBP/r9/DESTRUCTIVE-GAP-TESTS.json`
4. `evidence/r9/RELEASE-RECEIPT.json`、`evidence/r9/SELF-CHECK.json`、`evidence/r9/install-probe.json`、`research/aes-fullstack-fsc-r9-2026-12-21/delivery-evidence/remote-readback.json`
5. `AMBP/governance/CR-REGISTER.md`（CR-AES-026）、`AMBP/OWNER-AUTHORIZATION-2026-12-21-r11.md`

## 2. 現行版本與位置

- AES `0.8.0`（AMBP `2026.12.21-r9`）：tag `v0.8.0`。
- AES-CKRS `0.6.0`（樹 `6ec12a4d…`）；AES-PA-ASES Blueprint Compiler `0.4.0`／FDE Stack `0.2.0`（本輪未改動其 repo）。
- Release ZIP：`release/aes-0.8.0-plugin.zip`（199,031 bytes；SHA-256 `c22a945eff772072f714f8cbfcf007aaa2dbb0e4c3689d2c782dd6d8d05c0f0c`）。
- AMBP digest：bundle `35d7241c…`；content `ab1fde9a…`。
- 歷史 r8 artifacts 與 v0.5.0/v0.6.0/v0.6.1/v0.7.0 ZIP bytes 保留。

## 3. 開工驗證（唯讀）

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONUTF8 = "1"
$env:PYTHONPATH = "C:\Projects\Agent_Workspace\AES_Workspace\AES\src"
python -B -m aes version
python -B -m aes doctor --ckrs-root "C:\Projects\Agent_Workspace\AES_Workspace\AES-CKRS\plugin-dist\ckrs"
python -B -m aes closure project --out AMBP/r9/closure-contract.json
python -B -m pytest -o addopts='' -q -p no:cacheprovider
codex plugin list --json
```

- 新 SESSION 看新 skill 需由新對話重新載入已安裝 plugin；本 SESSION 已載入之舊 skill 快取不代表未安裝新版本。

## 4. 未完成／可選待辦（不阻斷）

- 作品授權維持現狀（全部權利保留）。
- 外部獨立評測不執行（Owner 已裁定）。
- J5／宿主簽章維持待簽（不阻斷本地全功能）。
- GitHub ruleset／required check 未改；TCP 4.1/2.2 外部候選（OpenSpec/mise/REA）未安裝，屬 candidate 狀態。
- GPT 平台重新上傳 `release/aes-0.8.0-plugin.zip` 由使用者於平台操作。

## 5. 紅線

- 不改寫已發布 tags／ZIP bytes／歷史 evidence（含 r8）；舊版本保留於 git 歷史與 `archive/`。
- 原始上游 `PA-ASES_Workspace`／`CKRS_Workspace`／`AES_Workspace/source` 唯讀。
- 憑證只經本機 helper／環境在記憶體讀取，不進 repo/log/argv/artifact。
- 本地證據 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；不得冒充宿主簽章、J5 或 formal qualification；CEE 固定 `DESCRIPTIVE_ONLY`。
