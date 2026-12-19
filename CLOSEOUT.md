# AES v0.2.0 — CLOSEOUT（2026-12-19）

## 1. 結案身分與授權

- **Owner 授權**：2026-12-19 升級授權（`AMBP/OWNER-AUTHORIZATION-2026-12-19-r2.md`）＋ 2026-12-19 主用升格授權（`AMBP/OWNER-AUTHORIZATION-2026-12-19-main-promotion.md`）。
- **狀態**：AES 本體 **v0.2.0 主用版本 `MAIN_PRIMARY`**（Owner 2026-12-19 由候選升格並併入 `main`）；AMBP `2026.12.19-r2`；profile `product_version 0.2.0`、`activation` 強制閘門啟用。
- **封存位置**：`https://github.com/shw097-team/AES` 的 `main`；本地 `C:\Projects\Agent_Workspace\AES_Workspace\AES` 與 `main`/`origin/main` 同步；升格前功能封存 commit `ae75664dde1ef746e75f06e437810624f9175348`（tree `7584d8c62f8b0f9cf3701a20601fcf5633206aea`），本次升格封存 commit 即本檔所在 HEAD（其 hash/tree 讀回見 `AES_Workspace/upgrade-2026.12.19-r2/delivery/readback-main-primary.json`）。
- **不宣稱**：正式 OSS release、`PRODUCT_QUALIFIED`、`DELIVERED`、`CLOSED`、J5、`1+1>2`、品質/成本優勢、native Plan E2E、host authenticity。`formal_release=NOT_AUTHORIZED`；LICENSE 仍 `PENDING`（`LICENSE-PENDING.md`）。

## 2. 本 session 已完成並升格為主用的內容

- **AES 程式**（`src/aes/`）：`orchestration.py`（full profile validation＋版本/binding 釘死、scope 正規化、token probe、M1 單 lane、M2–M4 2–4 read-only lanes＋worktree/base_commit、activation 全驗含 CKRS binding）、`round_guard.py`（`activations` 表 mission PK、receipt 完整驗證＋activation_id 重算、begin/effect_begin 消費 activation、全 effect 必填 mission_id）、`cee.py`（prereg/trial digest 重驗、holdout seal→record→open→evaluate 重雜湊、`STUDY_BUSY` 鎖、confidence==1-alpha、pair strip、非負成本、synthetic claim_scope NOT_PROVEN）、`evidence.py`（excluded/out 自身排除/結構檢查/listed∩excluded 拒絕/symlink 不跟隨/files_verified 不虛報）、`paases_bridge.py`（必要 5 成員/unique/role/安全路徑/digest）、`ckrs_bridge.py`（dict/containment/host_authenticity_verified 必須 False）、`cli.py`（JSON argparse error、`activation validate`、`lanes validate`、`round begin --activation`、effect `--mission` required）。
- **版本/契約**：`__init__.py`/`pyproject.toml`/profile `0.2.0`、AMBP `2026.12.19-r2`；schema parity（`required_tool_groups`、nullable digests、lane_matrix_digest、ok/status）。
- **AMBP r2**：GOAL、四 PACK 補充、`sources.json`（U07、REQ-AES-013..016、T13..T18、AC-AES-01..26）、`CR-REGISTER`（CR-AES-006..011）、Owner 授權 r2、OpenSpec REQ-013..016、acceptance 26 筆（AC-26 PASS_TESTED）；PA-ASES_PRIVATE `pa_ases compile` 唯讀重編 bundle（6 成員、digest `20125757cffa878e60c9fa45e7a8e08cab0c564a4f28223d1c01564de5a89152`）。
- **測試/證據**：8 模組 **107 tests、0 failed、0 error、1 skipped**（symlink 無權限主機具名 skip；raw `evidence/tests/`）；v0.2.0 E2E（`evidence/e2e/`，activation gate M2、未激活 begin 拒、round3 EXHAUSTED、CKRS binding `activation_accepts_binding=true`、CEE synthetic `claim_scope=NOT_PROVEN`、bundle r2 6 成員）；CKRS 0.6.1 gate run（2 唯讀 lanes、strict closeout `ok=true`、`LOCAL_TEST_ENV_ONLY_STRUCTURAL_PORTABLE_EXECPLAN`、`host_authenticity_verified=false`；完整 run 在 `AES_Workspace/upgrade-2026.12.19-r2/research-run`，摘要副本在 `evidence/research/ckrs-v02-upgrade/`）；fresh review（Faraday）初審 FAIL 4 P1/9 P2 → F01–F13 全部修補（`evidence/review/fresh-review-4.md`）；secret scan 0 findings；`DELIVERY-MANIFEST.json` 重建並 `verify-manifest` PASS（以檔案為準）。
- **LOOP**：3 iterations（≤3、early stop）；`evidence/loop/LOOP-LOG.md`（舊 v0.1.0 5-iteration log 保留 `LOOP-LOG-v0.1.0-r1.md`）；`docs/LOOP-REPORT.md`。

## 3. 「候選層／可棄層」檢查結果（本 session 稽核）

| 檢查項 | 結果 |
|---|---|
| 過審內容是否在 `main`？ | 是。原始碼、tests、AMBP r2 bundle、docs、evidence、manifest 全在 `main`；只有 `main` branch（無殘留 candidate branch/stash）；升格前 `HEAD==origin/main==ae75664`、工作樹 clean；升格 commit 完成後再次 push/readback 一致。 |
| 本地指定資料夾是否同步？ | 是。`C:\Projects\Agent_Workspace\AES_Workspace\AES` = `main` = `origin/main`；升格後再次確認 clean、同步。 |
| 是否有項目被錯誤留在「候選層」？ | **狀態文字有**：在 Owner 2026-12-19 升格授權前，README/AGENTS/AMBP/blueprint/spec/policy/LOOP-REPORT/README 仍寫「v0.2.0 升級候選／`FIRST_USABLE_CANDIDATE`」；本次升格 commit 已更新為「主用版本 `MAIN_PRIMARY`」並新增 Owner 授權與 CR-AES-011。歷史 v0.1.0 的 candidate 段落保留且標明歷史。**功能/程式/AMBP/證據沒有被留在候選分支或未 push**。 |
| 是否有項目被錯誤放入「可棄層」？ | 無關鍵項目僅存在於暫存。repo 所需檔案全部在 `main`；固定點設計導致的「push 後 readback/clean-clone receipts、完整 CKRS research-run、最終報告」屬**外部 canonical 證據**（非可棄），位於 `AES_Workspace/upgrade-2026.12.19-r2/{delivery,research-run}`，repo 內以 `evidence/delivery/README-v02.md`、`evidence/research/ckrs-v02-upgrade/` 指向。真正可棄者（apply 腳本、bundle-test、暫存 askpass/test-ask、clean-clone 副本、`__pycache__`、空目錄）已依工程衛生歸檔或刪除，見 `AES_Workspace/upgrade-2026.12.19-r2/HYGIENE-LOG.md`。 |
| 證據是否與宣稱一致？ | 是。`docs/LOOP-REPORT.md`、`docs/EVIDENCE-MAP.md`、`evidence/review/fresh-review-4.md`、`DELIVERY-MANIFEST.json` 與實際檔案/命令一致；readback/clean-clone 由 workspace delivery receipts 保存（push 後產生，不在同一 commit 內，固定點限制如實記錄）。 |

## 4. 本地工程衛生（摘要；詳細於 `upgrade-2026.12.19-r2/HYGIENE-LOG.md`）

- 已歸檔：v0.1.0 舊 `AES_Workspace/FINAL-REMOTE-READBACK.json` → `AES_Workspace/archive/v0.1.0/`；`upgrade-.../work/` 一次性 mutation scripts → `upgrade-.../archive/2026-12-19-r2/work-scripts/`（標示 deprecated，不供執行）；`run/`、`review/` 空目錄移除。
- 已刪除（可重建/暫存）：`clean-clone-v02`、`clean-clone-v02-final` 驗證副本（receipts 保留）；`work/bundle-test`、`work/test-ask.bat`；`AES/src/aes/__pycache__` 等 repo 快取；`work/askpass-tmp`、`work/cred-tmp` 已在 push 後清除。
- 保留：`AES_Workspace/AES`（主用 checkout）、`AES_Workspace/source`（授權輸入）、`upgrade-.../research-run`（CKRS run）、`upgrade-.../delivery`（readback/clean-clone/final report）、`PLAN.md`/`TASKS.md`/`REPORT.md`/`CLOSEOUT.md`/`HANDOFF.md`/`HYGIENE-LOG.md`。
- 未改動：`PA-ASES_Workspace`、`CKRS_Workspace`、`AES_Workspace/source`。

## 5. 維持不變的邊界／HOLD（非本次主用升格可解除）

1. **`1+1>2`、品質/效率/成本勝過原生：`NOT_PROVEN`**（尚未執行真 CEE；synthetic demo 僅 CLI demo，claim_scope 強制 NOT_PROVEN；真 study 需 CR-AES-007 Owner 核准預算/資料/judge）。
2. **Native Plan E2E：`LIMITED`**（本機無 native Plan tool；portable ExecPlan fallback）。
3. **Host authenticity：`false`**；全部本地證據為 `TEST_ENV_ONLY` / `STRUCTURAL_ONLY_LOCAL_TEST`，非正式 qualification/J5/remote required check。
4. **AES LICENSE：`PENDING`**；formal OSS release `NOT_AUTHORIZED`（主用升格 ≠ 正式 OSS 發佈或 license 選擇）。
5. **PA-ASES `PRODUCT_HOLD`/J5 pending、CKRS v0.6.1 release/license `PENDING`**；`PA-ASES_Workspace`/`CKRS_Workspace` 唯讀未改；CR-AES-002..005/007/010 維持 PROPOSED/HOLD（外部 CR）。
6. 技術殘餘：單機 SQLite 非 production fencing/受信時鐘；activations 僅單一 active＋衝突拒（無 supersede/CAS 版本歷史）；worktree isolation 為 planned declaration 檢查，非檔案系統 attestation；Windows symlink 測試在無權限主機具名 skip。

## 6. 回滾

- 回滾到 v0.1.0 基準：`git revert` 升格/功能 commits，或 `git checkout`/reset 至 `1d96b512be033088b06f9cb802de890136b65f78`（保留歷史，不強推）；回到 v0.2.0 封存：`ae75664dde1ef746e75f06e437810624f9175348`。
- 回滾後重建：`PYTHONPATH=src; python -B -m aes manifest-build --run-dir . --out DELIVERY-MANIFEST.json` 與 `verify-manifest`；AMBP bundle 可用 PA-ASES_PRIVATE `python -B -m pa_ases compile --sources AMBP/sources.json --out AMBP/bundle` 重建（唯讀 runtime）。
- 外部 workspace（PA-ASES/CKRS）不在本 repo 回滾範圍；永不修改。

## 7. 續作入口

見 `HANDOFF.md`（新 session 讀取順序、環境、未完成項目、CR 所屬權面、驗證命令與產物位置）。
