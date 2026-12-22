# HANDOFF — AES 全棧 v0.11.0 / AMBP 2026.12.22-r12（2026-12-22）

## 0. 一句話狀態

第二輪 AES 全棧 LOOP 已完成：以 SBB-FSOC-FSAR 藍圖、AMBP r11 與討論文件反查 ac29948 的真實缺口，完成 r12 trust hardening／strict receipts／EDL paired manifests／文件漂移修補，交付 AES `0.11.0` / AMBP `2026.12.22-r12`。**不要改寫 r11 及更早的 tags／ZIP bytes／歷史 evidence。**

## 1. 新 SESSION 先讀（順序）

1. `CLOSEOUT.md` → `README.md` → `AGENTS.md` → `AMBP/README.md` → `AMBP/GOAL.md` → `AMBP/MASTER-BLUEPRINT.md`
2. `AMBP/r12/SELF-CHECK-REPORT.md`、`AMBP/r12/DESTRUCTIVE-GAP-TESTS.json`、`AMBP/r12/TOOLCHAIN-COVERAGE.tsv`、`AMBP/r12/SBB-DECISIONS.json`
3. `evidence/r12/RELEASE-RECEIPT.json`、`evidence/r12/SELF-CHECK.json`、`evidence/r12/loop-audit.json`、`evidence/r12/install-probe.json`、`evidence/r12/full-scope/`
4. `AMBP/full_scope/scope.json`、`AMBP/full_scope/oracle-lock.json`、`AMBP/full_scope_spec.json`
5. `AMBP/governance/CR-REGISTER.md`（`CR-AES-029`）、`AMBP/OWNER-AUTHORIZATION-2026-12-22-r14.md`

## 2. 現行版本與位置

- AES `0.11.0`（AMBP `2026.12.22-r12`）：本輪交付 tag `v0.11.0`（遠端 readback 見 `evidence/r12/remote-readback.json`）。
- Plugin bindings：Blueprint Compiler `0.5.0`、FDE Stack `0.4.0`、CKRS `0.7.0`（product pin `0.6.0`）。
- 工具鏈 8/8 `QUALIFIED_ACTIVE_CONSUMED`（`core/toolchains/r12-toolchain.json`）。
- Release ZIP：`release/aes-0.11.0-plugin.zip`（82 files；384,111 bytes；SHA-256 `ee0a42cac5c2de0734e04be6854559255b08d0e2b7a64a9b64c3c881bc155973`）。
- AMBP digest：bundle `253733bafb966a341cd608d9c9bdc1e0e27bf1597ddaa85dd988217a52857bf3`；content `97237d1ccd3df30b7b5f0435231b54ae30f103084723c42cd79516745169fadc`；scope `aa21bd1a34f1b0bf552da8e66a00d9712cfaf0844b6229a3315aad28dbd5901e`；oracle `94f2b7c4a0d6efa14583e37633ca573961bd2f3f88bde38fe8b2bcaa6c1d874c`。
- 封裝：`plugin-dist/aes/` 與 zip 同步；`DELIVERY-MANIFEST.json` 重建並驗證。
- 歷史 r10/r11 artifacts 與 v0.5.0–v0.10.0 ZIP bytes 保留不改寫；`gpt-upgrade-2026-12-21-v090/` 僅為歷史 0.9.0 套件。

## 3. 開工驗證（唯讀）

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONUTF8 = "1"
$env:PYTHONPATH = "C:\Projects\Agent_Workspace\AES_Workspace\AES\src"
python -B -m aes version
python -B -m aes loop audit --out evidence\r12\loop-audit.json
python -B -m pytest -o addopts='' -q -p no:cacheprovider
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```

預期：`0.11.0 / 2026.12.22-r12`；AES 全量 pytest 綠（0 failed）；loop audit `STRUCTURAL_PASS_ONLY`。

## 4. 本輪證據與工作區

- 執行紀錄與分析：`C:\Projects\Agent_Workspace\AES_Workspace\research\aes-fullstack-r12-2026-12-22\`（`PLAN.md`、`analysis/*.md`、`upgrade_r12.py`、`sync_r12.py`、`build_r12_prep.py`、`finalize_r12_evidence.py`、`finalize_acceptance_r12.py`、`render_r12_docs.py`）。
- 破壞性缺漏／來源反向／回歸／漂移／覆蓋／防降級／可行性／Owner／衝突／阻斷／鏈路／殘留檢查：`AMBP/r12/DESTRUCTIVE-GAP-TESTS.json`、`AMBP/r12/SELF-CHECK-REPORT.md`。
- 尚未完成或後續接棒：見 `evidence/r12/remote-readback.json`（遠端 main/tag/CI）與 `evidence/r12/RELEASE-RECEIPT.json` 的 `remote_delivery_state`。
