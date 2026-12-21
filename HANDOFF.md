# HANDOFF — AES 全棧 v0.9.0 / AMBP r10（2026-12-21）

## 0. 一句話狀態

本 SESSION 完成 AMBP r9 → r10 全棧落地：工具鏈真實安裝與 TRC qualification、closure strict identity（D1）、canonical DAG（D2）、整合 `aes loop audit`、JIT per-task routing、real-defect EDL、release v0.9.0 與 GitHub 推送。**不要改寫 r9 及更早的 tags／ZIP bytes／歷史 evidence。**

## 1. 新 SESSION 先讀（順序）

1. `CLOSEOUT.md` → `README.md` → `AGENTS.md` → `AMBP/README.md` → `AMBP/GOAL.md` → `AMBP/MASTER-BLUEPRINT.md`
2. `AMBP/r10/SELF-CHECK-REPORT.md`、`AMBP/r10/TOOLCHAIN-COVERAGE.tsv`、`AMBP/r10/DESTRUCTIVE-GAP-TESTS.json`
3. `evidence/r10/RELEASE-RECEIPT.json`、`evidence/r10/SELF-CHECK.json`、`evidence/r10/loop-audit.json`、`evidence/r10/install-probe.json`
4. `research/aes-fullstack-r10-2026-12-21/delivery-evidence/remote-readback.json`（workspace）
5. `AMBP/governance/CR-REGISTER.md`（CR-AES-027）、`AMBP/OWNER-AUTHORIZATION-2026-12-21-r12.md`

## 2. 現行版本與位置

- AES `0.9.0`（AMBP `2026.12.21-r10`）：tag `v0.9.0`。
- 工具鏈 QUALIFIED_ACTIVE：OpenSpec `2.4.1`、mise `2026.12.14`、REA `7.2.0`、zizmor `1.33.1`、Node `24.24.0`、Python `3.11.9`、pytest `9.1.1`、Git `2.53.0`；註冊 `core/toolchains/r10-toolchain.json`。
- Release ZIP：`release/aes-0.9.0-plugin.zip`（279,990 bytes；SHA-256 `d60acf598c1bc6d482d3b679ab0f3a84a6168dc478a643eb5e8830c09252b224`）。
- AMBP digest：bundle `8679e17e…`；content `fe3a1a13…`。
- 歷史 r9/r8 artifacts 與 v0.5.0/v0.6.0/v0.6.1/v0.7.0/v0.8.0 ZIP bytes 保留。

## 3. 開工驗證（唯讀）

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONUTF8 = "1"
$env:PYTHONPATH = "C:\Projects\Agent_Workspace\AES_Workspace\AES\src"
python -B -m aes version
python -B -m aes loop audit --out evidence\r10\loop-audit.json
python -B -m aes loop status
python -B -m pytest -o addopts='' -q -p no:cacheprovider
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```

## 4. 非阻斷可選（不影響全功能、不提醒）

- 作品授權维持現狀；外部獨立評測不執行；J5/宿主簽章待簽；ruleset 不變。
- 條件式工具（Docling/MarkItDown/Playwright/MCP/Dev Container 等）為 JIT_ON_DEMAND，TRC trigger 成立才由 Execute 在授權下安裝。

## 5. 紅線

- 不改寫已發布 tags／ZIP bytes／歷史 evidence（含 r9/r8）；原始上游唯讀。
- 憑證只由本機 helper／環境記憶體使用，不進 repo/log/argv/artifact。
- 本地證據 TEST_ENV_ONLY、host_authenticity_verified=false；CEE 固定 DESCRIPTIVE_ONLY；不冒充宿主簽章/J5/formal qualification。


## 6. 本 SESSION 審計與工程衛生（2026-12-21 結案）

- **升格／主用核對**：所有過審升級（AES 0.9.0／AMBP r10、GPT 升級包 v0.9.0、Release assets、README/AGENTS 重構、evidence/r10）皆在 `main` 與 tag `v0.9.0`；無項目留在候選分支或可棄層（僅歷史 `candidate/aes-fullstack-loop-2026-12-21` 為舊 dd71b85 祖先，無獨立未併內容）。
- **GitHub Release v0.9.0 assets**：`aes-0.9.0-plugin.zip`、`ckrs-0.6.0-skills-plugin.zip`、`pa-ases-blueprint-compiler-0.4.0.zip`、`pa-ases-fde-stack-0.2.0.zip`、`aes-fullstack-0.9.0-gpt-upgrade.zip`、`SHA256SUMS.txt` 共 6 項已上傳；收據在 workspace `research/aes-fullstack-r10-2026-12-21/delivery-evidence/release-assets-upload.json`。
- **本地指定資料夾**：`gpt-upgrade-2026-12-21-v090/` 保留於 workspace 根與 repo；本地 Codex 外掛已由官方 CLI 更新為 `aes@aes-local 0.9.0`（來源 `codex-local-plugins/aes-0.9.0`、installed=true、enabled=true）；`ckrs@ckrs-local 0.6.0`、`pa-ases-blueprint-compiler@0.4.0`、`pa-ases-fde-stack@0.2.0` 維持。舊 `codex-local-plugins/aes-0.7.0` 已歸位 workspace `archive/codex-local-plugins-v070-aes-2026-12-21/`；舊 `gpt-upgrade-2026-12-21-v070` 已歸位 `archive/gpt-upgrade-2026-12-21-v070/`。
- **工程衛生**：已清除 workspace 全部 `__pycache__`／`.pytest_cache`／`.pyc`（20 項、401,220 bytes）；清除清單 `research/aes-fullstack-r10-2026-12-21/removed-cache-list.json`；repo 工作樹 clean；manifest、evidence、release、GPT 套件 digest 一致。
- **新 SESSION 注意**：Codex 需重新載入新對話或重新載入 plugin 快取，才會看到 AES 0.9.0 skill；GPT 平台端需由使用者在平台重新上傳 `gpt-upgrade-2026-12-21-v090/` 四顆 ZIP（本地已備妥）。
