# AES v0.2.0 — HANDOFF（新 session 續作入口；2026-12-19）

## 0. 一句話現況

**AES 本體 v0.2.0（AMBP `2026.12.19-r2`）已由 Owner 2026-12-19 升格為主用版本 `MAIN_PRIMARY`，併入 `shw097-team/AES` 的 `main` 並完成本地同步、工程衛生、結案（`CLOSEOUT.md`）與移交。** 程式/AMBP/測試/證據皆在 `main`；`1+1>2` 等未證主張與 PA-ASES/CKRS/AES license 外部 HOLD 不變。

## 1. 先讀順序（新 session）

1. `AGENTS.md`（工程入口與不可違反邊界）
2. `README.md`（版本、狀態、CLI、v0.2.0 升級重點）
3. `AMBP/README.md` → `AMBP/GOAL.md`（§9 v0.2.0、§10 主用升格）→ `AMBP/MASTER-BLUEPRINT.md`（§9–§10）
4. `AMBP/OWNER-AUTHORIZATION-2026-12-19-r2.md`、`AMBP/OWNER-AUTHORIZATION-2026-12-19-main-promotion.md`
5. `AMBP/governance/CR-REGISTER.md`（CR-AES-001..011 與 dispositions）
6. `docs/LOOP-REPORT.md`、`docs/EVIDENCE-MAP.md`、`evidence/review/fresh-review-4.md`
7. `CLOSEOUT.md`、本檔 `HANDOFF.md`
8. 需要深入時：`AMBP/blueprint/01..04`、`AMBP/openspec/changes/build-aes/{spec.md,tasks.md}`、`evidence/tests/pytest-receipt.json`、`evidence/e2e/e2e-summary.json`

## 2. 環境與位置

- **主用 checkout**：`C:\Projects\Agent_Workspace\AES_Workspace\AES`（branch `main`；工作樹應 clean；`git rev-parse HEAD` == `origin/main`）。
- **本地過程/交付目錄**：`C:\Projects\Agent_Workspace\AES_Workspace\upgrade-2026.12.19-r2\`
  - `PLAN.md`、`TASKS.md`、`REPORT.md`、`CLOSEOUT.md`、`HANDOFF.md`、`HYGIENE-LOG.md`
  - `research-run/`：完整 CKRS 0.6.1 Native Orchestration Gate run（brief、goal-card、execplan、jit-state、lanes、searches、research-report、closeout receipt）
  - `delivery/`：`readback-v02.json`、`clean-clone-verify-v02.json`、`readback-v02-final.json`、`clean-clone-verify-v02-final.json`、`readback-main-primary.json`、`clean-clone-verify-main-primary.json`、`final-report.md`
  - `archive/2026-12-19-r2/work-scripts/`：已弃用的一次性 mutation scripts（只供稽核，**勿執行**）
- **歷史存檔**：`AES_Workspace/archive/v0.1.0/FINAL-REMOTE-READBACK.json`（舊 v0.1.0 readback）；repo 內 `evidence/loop/LOOP-LOG-v0.1.0-r1.md`、`docs/LOOP-REPORT-v0.1.0-r1.md`。
- **授權輸入（只讀）**：`AES_Workspace/source/`；外部 `PA-ASES_Workspace`、`CKRS_Workspace`（**永不可改**）。
- **關鍵工具（只讀／既有）**：
  - PA-ASES Blueprint Compiler runtime：`C:\Projects\Agent_Workspace\PA-ASES_Workspace\PA-ASES_PRIVATE\src\pa_ases`（唯讀 `python -B -m pa_ases compile --sources AMBP/sources.json --out AMBP/bundle`；注意此 runtime 自報 `pa-ases 0.1.0`，與 profile 宣告 plugin 0.3.4 屬不同版本軸）。
  - CKRS 0.6.1：`C:\Users\user\.codex\plugins\cache\ckrs-local\ckrs\0.6.1\scripts\ckrs.py`（gate 為 `--local-test-env-only` 結構性；`host_authenticity_verified=false`）。
- **憑證**：`C:\Projects\Agent_Workspace\API KEY\GITHUB-REPO_SHW097-4.txt` 僅供本機 git helper/askpass 在記憶體/臨時檔讀取；**不得**寫入 repo、log、argv 或輸出；push 前跑 secret scan。

## 3. 常用驗證命令

```powershell
cd C:\Projects\Agent_Workspace\AES_Workspace\AES
$env:PYTHONDONTWRITEBYTECODE = "1"; $env:PYTHONPATH = "src"
python -B -m pytest -q -p no:cacheprovider
python -B -m aes version        # 0.2.0 / 2026.12.19-r2 / aes-joint
python -B -m aes doctor         # profile 0.2.0 + AMBP bundle r2 ok
python -B scripts\e2e_demo.py  # 真 CLI E2E -> evidence/e2e
python -B scripts\secret_scan.py
python -B -m aes manifest-build --run-dir . --out DELIVERY-MANIFEST.json
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
git status --short --branch; git rev-parse HEAD; git ls-remote origin refs/heads/main
```

最近已知結果：**107 tests、0 failed、0 error、1 skipped（symlink 無權限主機具名 skip）**；E2E `ok=true`（activation gate M2、未激活 begin 拒、round3 EXHAUSTED、CKRS binding、CEE synthetic `claim_scope=NOT_PROVEN`、bundle r2 6 成員）；doctor ok；manifest verify ok；secret scan 0 findings；remote readback commit/tree 一致；clean clone 的 version/doctor/manifest/pytest 全過（見 delivery receipts）。

## 4. 已完成（不需重做）

- v0.2.0 全部契約升級與測試（activation gate、單一 active Goal/Plan、effect mission scope、CEE hardening、manifest/bundle/bridge/CLI/profile/scope/probe/lane）、AMBP r2 實作與 bundle、CR-AES-006..011、Owner 授權 r2/main-promotion、fresh-review-4 F01–F13 修補、LOOP Iteration 1–3、push/readback、clean-clone 驗證、工程衛生、主用升格。
- 請先讀 `CLOSEOUT.md` 與 `docs/LOOP-REPORT.md` 了解證據等級；不要重跑已完成的 LOOP 或改寫歷史 evidence。

## 5. 未完成／後續工作（依權面與優先序）

| 優先 | 項目 | 權面／前置 | 建議下一步與邊界 |
|---|---|---|---|
| P1 | **真 CEE 效果研究（`1+1>2`、品質/成本優勢）** | Owner 需先核 CR-AES-007（預算、資料集、模型/effort、blind judge、trial cap）；Grant 目前無額外付費額度 | 用 `aes cee preregister → seal-holdout → record-trial（真 telemetry）→ open-holdout → evaluate`；需真 matched arms N/P/C/J、盲評、真實 tokens/wall/cost；未 PASS 前維持 `NOT_PROVEN`，不得用 synthetic 或手填數字宣稱效果 |
| P1 | **Native Plan E2E／host adapter／plugin-hook 入口** | 新 CR-AES-008 與 Owner 邊界決定（本次僅 CLI+SQLite 狀態機強制；native 直接繞過未被攔截） | 如取得 native Plan/attestation 能力，再做 live T3 E2E 與宿主 receipt；缺能力時回 `BLOCKED_HOST_CAPABILITY` 或 `LIMITED` portable fallback；不得 mock PASS |
| P2 | **External CRs（PA-ASES / CKRS 本體）** | PA-ASES Owner、CKRS Owner（本次兩 repo 唯讀未改） | CR-AES-002（CKRS CI drift：validate.yml 0.6.0 vs 0.6.1；CKRS JIT O8 lifecycle）、CR-AES-003（PA-ASES AMBP 整合）、CR-AES-004（CEE 預登記設計）、CR-AES-005（CI candidate workflow）、CR-AES-010（外部 CR 清單）；等原權面核准後在各自 repo 另案施工，AES 不代做 |
| P2 | **AES LICENSE 與正式 release 決策** | AES Owner（您） | `LICENSE-PENDING.md` 仍 PENDING；目前 All rights reserved；若選 OSS 或正式 release，更新 LICENSE、README/AMBP/CR 與 formal claim 狀態；在此之前不得宣正式 OSS/`PRODUCT_QUALIFIED` |
| P2 | **Activation supersede / append-only 歷史鏈** | AES Owner 新 CR（行為變更） | 目前 `activations` PK mission_id 僅允許單一 active＋衝突拒，無舊 revision 保存/CAS；如需 supersede，新增 history 表/expected activation_id CAS 與測試 |
| P3 | **Remote CI required check / Actions 讀回** | Owner 另核 CR（CR-AES-005/010）；不可自行設 ruleset/required check | `.github/workflows/validate.yml` 目前為 candidate workflow（不設 required check）；若需正式閘門，需核准 issuer/check 名並真實讀回 run 狀態 |
| P3 | **Production fencing / trusted clock / symlink on elevated host** | 基礎設施/OS 權限；非本地程式可解 | 目前單機 SQLite 非 production fencing；symlink 測試在無權限主機具名 skip；如需更強保證，另立 CR 與環境 |
| P3 | **PA-ASES `PRODUCT_HOLD`/J5、CKRS v0.6.1 release/license** | 各自 Owner | AES 不得變更；保持 HOLD/PENDING，並在文件中持續揭露 |

## 6. 變更流程（若要繼續實作）

1. 先讀目前狀態與 `CLOSEOUT.md`；確認工作樹 clean、HEAD 與 origin/main 同步。
2. 新行為先加/更新測試（negative-first），依現有 `activation validate` / `lanes validate` / `round` / `cee` / `manifest` 契約與 profile 版本規則；不要放寬既有 107 tests 的斷言。
3. 若修改 `AMBP/sources.json` 或 blueprint：以 PA-ASES_PRIVATE `python -B -m pa_ases compile --sources AMBP/sources.json --out AMBP/bundle` 重編 bundle，再 `aes doctor`／`verify_bundle` 確認；不要手改 bundle digest。
4. 以 fresh-context 唯讀 reviewer 審查 diff；修補後重跑 pytest（含 junit/receipt）、E2E、secret scan、manifest rebuild+verify。
5. 以 local helper 憑證 push（不可把 token 放入 argv/log/repo）；push 後在 workspace `delivery/` 產生 readback／clean-clone receipts。
6. 更新 `CLOSEOUT.md`/`HANDOFF.md`（或新 CR/版本文件）並維持 `1+1>2`/HOLD 的誠實邊界。

## 7. 風險提醒

- 不要把 `evidence/tests`、`evidence/e2e`、`evidence/review` 的舊 receipts 當成新變更後的證據；每次改動後要重生並重建 manifest。
- `work-scripts`（archive 內）含舊狀態文字與 mutation scripts，**不可執行**；只作歷史稽核。
- PA-ASES_PRIVATE runtime 版本自報 `0.1.0` ≠ profile 宣告 Blueprint Compiler plugin `0.3.4`；只記錄事實，不宣稱 live 0.3.4 attestation。
- `host_authenticity_verified` 必須保持 `false`；`TEST_ENV_ONLY` 不得寫成正式資格。
- 不可修改 `PA-ASES_Workspace`、`CKRS_Workspace`、`AES_Workspace/source`；不可改 PA-ASES `PRODUCT_HOLD`/J5 或 CKRS release/license。
