# CLOSEOUT — CKRS v0.5.0 Upgrade, Release & Session Closeout (2026-12-19)

> **Branch note:** this file records the historical v0.5.0 release state on
> `main`. On `feat/ckrs-v0.6-native-orchestration-2026.12.19`, the v0.6
> candidate implements the native orchestration/round-trip proposals below;
> see `V0.6-CANDIDATE.md`. Statements that v0.6 proposals are unimplemented
> describe the v0.5.0 release snapshot only.

## 0. 結案摘要

- **Session 狀態：COMPLETE**（版本升格、發布、稽核、本地工程衛生與移交均完成）。
- **產品最終狀態：** CKRS Codex plugin **v0.5.0** — `FORMAL_RELEASED / PRIMARY / CLOSED`。
- **Local canonical product：** `product\CKRS-c01`，branch `main`，release/readback commit `7654576586e4b490f1478bb49b57501bd9d4f31d`（tag `v0.5.0` 指向 `fb8659fc0687018852851c1a78f47a114ec1777b`）。
- **Remote：** `https://github.com/shw097-team/CKRS`，`main` 已合併並推送；GitHub Release `v0.5.0` 已發布，zip asset 下載驗證通過。
- **Release artifact：** `releases\ckrs-0.5.0-skills-plugin.zip`（207,502 bytes，48 files，SHA-256 `9a33989e4fa95338c35260764a46b2da8059cc84e79f89c9a216230ddf3cae37`），同時在 repo `releases/` 與 GitHub Release asset。
- **Rollback LKG：** `v0.3.0`。
- **Evidence honesty：** v0.5 public-RFC dev pilot 為 **`COST_FAIL`**，未達原效能目標；Owner 授權升格／發布不改變此反證，文件不宣稱 v0.5 全面勝過 Native。
- **本地工程衛生：** 本 session 工作層淨縮減約 **953.58 MiB**（v0.5：`251.40→1.99 MiB`；v0.4.1：`698.61→1.98 MiB`；`ptmp`：`7.53→0`）；兩個已合併／detached session worktree 已移除；目前 `product\CKRS-c01` 為唯一 canonical local main product checkout。

## 1. Owner 授權

### 1.1 v0.5 升格與發布授權（2026-12-19）

> 你把0.5的zip產出，供用戶對GPT的CKRS外掛程式進行升級；
> 你使用憑證把0.5升格為主用並發布，併入MAIN，連帶把zip和相關測試證據也上推；
> 然後把REPO首頁的README和AGENTS，進行0.5對應的完整重構升級。

### 1.2 本輪稽核、衛生與結案授權（2026-12-19）

> - 你必須檢查本SESSION的執行內容，過審的項目是否已經「從候選升格為主用」&「上推、併入主MANI和本地指定資料夾」?或是有被錯誤放進「可棄層 或 候選層」?
> - 你必須進行本SESSION的完整本地「工程衛生整理」，對執行過程產生的相關檔案進行適當的歸位，或符合生命週期的刪除。
> - 你最後必須進行本SESSION的完整「結案、移交」，並產出完整CLOSEOUT和HANDOFF，讓我能在全新SESSION繼續執行未完的項目。

## 2. 「核准項目是否升格主用／上推 MAIN／本地歸位」稽核

| 核准項目 | 實際位置與狀態 | 層級判定 | 是否誤置候選／可棄層 |
|---|---|---|---|
| v0.5.0 產品程式、Skills、CLI、plugin README | `product\CKRS-c01`（branch `main`，HEAD `7654576`）＋ remote `origin/main` `7654576` | **主用／正式發布** | 否 |
| Release CLI metadata | `ckrs.py version`：`0.5.0`、`release_class: formal_release`、`foundation_level: PRIMARY_RELEASED_OUTCOME_DRIVEN_CLOSURE`、`runtime_dependency_on_pa_ases: false` | **正式發布** | 否 |
| Local 指定產品資料夾 | `product\CKRS-c01` 已由 SBB 研究分支切回 `main`（clean，`main...origin/main`）；`main` 不再留在 session worktree | **本地 canonical main** | 修正前不在 main；現已對齊 |
| Local base repository checkout | `repo\CKRS` 仍在 `feature/ckrs-0.2.2-qmd-hardening-20261216`，為 git base checkout，非 canonical product folder；未改動 | 歷史 feature checkout | 非本次發布物；已於 HANDOFF 註明不要誤用 |
| Remote `main` 與 release tag | Remote `main`（release/readback commit）`7654576586e4b490f1478bb49b57501bd9d4f31d`；annotated tag `v0.5.0` 物件 `4673636054ffcda866a26a2bf3874221f654ab8c` → release merge commit `fb8659fc0687018852851c1a78f47a114ec1777b` | **主線／正式 tag** | 否 |
| GitHub Release `v0.5.0` | `https://github.com/shw097-team/CKRS/releases/tag/v0.5.0`，release id `488661968`，draft=false、prerelease=false、Latest；asset id `903837525`、state=uploaded、207,502 bytes、digest 與下載後 SHA-256 一致 | **對外發布層** | 否 |
| GPT（ChatGPT）plugin update zip | Repo `releases/ckrs-0.5.0-skills-plugin.zip`；workspace `releases\ckrs-0.5.0-skills-plugin.zip`；GitHub Release asset；SHA-256 `9a33989e...3cae37` | **正式交付層** | 否 |
| Release snapshot／receipts／evidence | Workspace `releases\ckrs-0.5.0-final\`、`ckrs-0.5.0-release-receipt.json`、package manifest/report、install probe、pytest log/receipt、publication/push readback；Repo `releases/` | **正式 evidence 層** | 否 |
| Repo 研究證據 | `research/v0.5.0-outcome-closure-2026.12.19/`（AMBP、review、pilot protocol/results/RCA）、`research/v0.4.1-outcome-jit-2026.12.18/`（SUNF A/B task gate） | **Canonical 歷史證據層**（已併入 main） | 否；candidate 期 README 保留為歷史快照，不作為 current release authority |
| `ACTIVE-CKRS-AMBP.json` | 已新增／更新 `current_product_release` 至 v0.5.0、`main`、release artifact、rollback `v0.3.0`，原 v0.3.0 移至 `previous_product_release`；`session_closeout`／`session_handoff` 指 12.19 | **Active pointer** | 修正前仍指 v0.3.0；現已對齊 |
| Root README / AGENTS / 狀態文件 | `README.md`、`AGENTS.md`、`RELEASE-STATUS.md`、`STATUS.md`、`CLOSEOUT.md`、`HANDOFF.md`、`RESUME.md`、`VERSION.json`、CI assertion 均為 v0.5.0；誠實保留 pilot `COST_FAIL` | **主用文件層** | 否 |
| v0.5 候選 delivery／舊 zip | `work\ckrs-v05-upgrade-2026.12.19\archive\pre-release-candidate\delivery\`（舊候選 zip／private tree）；不再位於 active delivery 層 | **歷史候選歸檔**（不可當 release 交付） | 修正前仍在 active `work\...\delivery`；已隔離 |
| v0.4.1 分支與工作目錄 | Branch commit `a322002a...` 已為 `main` 祖先；repo evidence 保留於 `research/v0.4.1-outcome-jit-2026.12.18/`；session worktree 已移除，raw run 歸檔／清除 | **歷史證據／祖先層** | 否；非 current primary |
| v0.4.0 歷史 worktree | `work\ckrs-v040-upgrade-2026.12.18\product`（`a70ccbb`，`main` 祖先）保留未動，屬 prior-session 歷史 worktree | 歷史候選 checkout | 非 v0.5 交付；未刪除以保留前次 provenance |
| v0.3.0 正式 release 資料 | `releases\ckrs-0.3.0-skills-plugin.zip`、`releases\ckrs-0.3.0-final\`、tag `v0.3.0`、`research/evidence-v2-2026.12.18/` 不變 | **Rollback LKG／凍結歷史** | 否 |
| 舊 v0.2.0 candidate release | `releases\ckrs-0.2.0-candidate\*`、`ckrs-0.2.0-candidate.receipt.json` 保留原樣 | 舊歷史 candidate | 屬前次歷史，不當 v0.5 交付 |

### 稽核中發現並修正的歸位問題

1. **本地 main 檢出位置錯位：** `main` 原先只檢出在本次 session 的 `work\ckrs-v05-upgrade-2026.12.19\product`；既有 canonical 產品資料夾 `product\CKRS-c01` 被另一個研究 session 切到 `research/sbb-session-ab-eval-2026.12.18`。已將 session worktree detach，並把 `product\CKRS-c01` 切回 `main`；兩者現均 clean，canonical local product 為 `product\CKRS-c01`。
2. **Active pointer 滯後：** `ACTIVE-CKRS-AMBP.json` 的 `current_product_release` 仍指 v0.3.0；已更新為 v0.5.0 並保留 v0.3.0 為 `previous_product_release`。
3. **候選層與正式層分隔：** v0.5 pre-release delivery 仍在 active `work\...\delivery`，與正式 release zip 同名易混；已移入 `archive/pre-release-candidate/delivery/`。正式 release zip 僅在 `releases\`、repo `releases/`、GitHub Release。
4. **Session worktree 重複：** `work\ckrs-v05-upgrade-2026.12.19\product` 與 `work\ckrs-v041-outcome-jit-2026.12.18\product` 均為 clean、已併入／祖先於 main 的重複 worktree；已用 `git worktree remove` 移除，保留 branch refs 與遠端歷史。

## 3. 證據狀態（不得改寫或過度宣稱）

| 證據 | 結果／裁決 | 位置 |
|---|---|---|
| v0.4.1 SUNF-VNMCE isolated A/B | **PASS（單一任務 × 2 repeats 任務級 gate）**：CKRS 122/256 vs Native 113/256；wall 1.3027×；main tokens 1.4834×；aggregate 1.5537×；critical 0/0 | `research/v0.4.1-outcome-jit-2026.12.18/ab_run_2026-12-19_r1/AB_RESULT.md` |
| v0.5 public-RFC dev pilot (r3) | **`COST_FAIL`**：4 dev tasks × 2 arms × 1 repeat；wall 1.7285×（gate 1.5×）；main tokens 3.0561×（gate 2×）；aggregate 3.1428×；J1 CKRS 31.75 vs Native 32.0；J2 31.5 vs 31.75；preferences 4–4；critical 0/0；required points 17/17 both | `research/v0.5.0-outcome-closure-2026.12.19/ab_rfc_pilot_2026-12-19/results/` |
| v0.3.0 formal evaluation v2 | `UPGRADE_EFFECTIVE`（48×2×3、3-judge median/majority）為 **frozen historical v0.3.0 evidence**；非 v0.5 acceptance | `research/evidence-v2-2026.12.18/` |

- **Owner release authorization 與 evidence verdict 分離：** v0.5.0 由 Owner 授權升格與發布，但 pilot `COST_FAIL` 保留，不構成「v0.5 全面勝過 Native、較快或較省 tokens」的證據。
- v0.5 RCA 記錄 token 超支主因為 CKRS 工具回合 20–29 次 vs Native 4–16 次，以及 S3/S4 的跨 RFC 替代防護／negative tests 覆蓋不足；v0.6 建議（短題 O0–O2 fast path、批次查詢、工具回合預算、cross-RFC checklist）在 v0.5.0 release 當時尚未實作，現由 v0.6 candidate branch 實作。

## 4. 本 Session 工程衛生整理紀錄

### 4.1 歸位（歸檔，不刪除有追溯價值內容）

| 原位置 | 歸檔位置 | 用途 |
|---|---|---|
| `Downloads\【2】SWNF GENIE\CODEX研究\v05_release_staging` | `work\ckrs-v05-upgrade-2026.12.19\archive\staging\release-automation\` | release build/install probe/publish/finalize scripts 與 final pytest staging |
| `...\v05_rfc_staging` | `work\ckrs-v05-upgrade-2026.12.19\archive\staging\rfc-protocol-work\` | RFC pilot staging、j1/j2 工作副本、probe 腳本 |
| `...\v05_docs_update` | `work\ckrs-v05-upgrade-2026.12.19\archive\staging\docs-update\` | 升格文件更新工作副本 |
| `...\v041_staging` | `work\ckrs-v041-outcome-jit-2026.12.18\archive\staging\v041-scripts\` | v0.4.1 A/B/publish helper scripts |
| `work\ckrs-v05-upgrade-2026.12.19\delivery`（舊 candidate） | `...\archive\pre-release-candidate\delivery\` | pre-release candidate zip/private tree 隔離 |
| v0.5 AMBP/blueprint/assurance 與候選期 logs | `...\archive\pre-release-candidate\`、`...\archive\pre-release-logs\` | 候選過程 provenance |
| v0.5 push/GitHub publication readback 原始 JSON | `...\archive\session-ops\` | session 操作紀錄（正式副本在 repo `releases/`） |
| v0.4.1 delivery 與 session evidence | `work\ckrs-v041...\archive\pre-release-candidate-delivery\delivery\`、`...\archive\session-evidence\` | v0.4.1 歷史候選證據 |

### 4.2 已符合生命週期而刪除（可重建／私有 scratch）

- v0.5 raw A/B run：`ab_rfc_pilot_2026-12-19_r1`、`_r2`、`_r3`（合計約 163 MiB；compact 51-file archive 已經 repo `results/archive-manifest.json` 驗證 0 mismatch）。
- v0.5 probe/preflight：`dev_preflight_v05_rfc`（含 2 個 dummy `{}` `auth.json`）、`plugin_install_probe*` 4 個、8 個 sandbox/MXC probe、`release-install-probe-v050-2026.12.19`、`release-package-2026-12-19`。
- v0.4.1 raw A/B cells `ab_run_2026-12-19_r1`（670.88 MiB）、`judge_input_2026-12-19_r1`、`ab_probe*`、`harness_preflight*`、`plugin_install_probe*`；compact evidence 已在 repo。
- Shared pytest temp `ptmp`（2,791 files, 7.53 MiB）。
- Session worktrees（clean）：`work\ckrs-v05-upgrade-2026.12.19\product`、`work\ckrs-v041-outcome-jit-2026.12.18\product`。
- Archive 內可重建 Python caches（`__pycache__` × 2）。

### 4.3 清理量化

| 區域 | 清理前 | 清理後 | 淨變化 |
|---|---:|---:|---:|
| `work\ckrs-v05-upgrade-2026.12.19` | 251.40 MiB | 1.99 MiB | −249.41 MiB |
| `work\ckrs-v041-outcome-jit-2026.12.18` | 698.61 MiB | 1.98 MiB | −696.63 MiB |
| `ptmp` | 7.53 MiB | 0 | −7.53 MiB |
| **合計** | — | — | **−953.58 MiB（約 0.93 GiB）** |

- 另有 4 個 staging 目錄（合計約 0.75 MiB）由下載研究資料夾移入 workspace archive，未遺失。
- 清理紀錄：`work\ckrs-v05-upgrade-2026.12.19\archive\cleanup-report.json`、`cleanup-report-part2.json`。
- 清理後 v0.5/v0.4.1 archive 內無 `auth.json`、token 或 credential 檔；歷史 releases、v0.3.0 evidence、v0.4.0 歷史 worktree、其他 session 資料均未動。

## 5. 最終驗證

- Product suite：**104 passed in 130.39s**（`releases/ckrs-0.5.0-pytest.txt`、`releases/ckrs-0.5.0-pytest-receipt.json`）。
- Package：48 files、207,502 bytes、SHA-256 `9a33989e...3cae37`；manifest SHA-256 `7fa97b66ec06c10114258ed205fc601690669abfcb4fa0f15c14adab7d8b8d9e`。
- Extracted zip tree == source tree：`6fbabda2abf9252a32d7660966f5b33d1d688dfbab92f238068c3cab8e7ce82f`。
- Official isolated Codex CLI `plugin marketplace add` / `plugin add` / `plugin list`：exit 0；installed version `0.5.0`、tree match、runtime dependency PA-ASES false。
- LKG rollback：`v0.3.0` zip SHA 驗證通過，rollback/restore drill 通過。
- GitHub Release：Latest `v0.5.0`、draft false、prerelease false、asset uploaded；下載後 SHA-256 與 digest 一致。
- 清理後 canonical `product\CKRS-c01`：clean，`main` 與 `origin/main` 對齊；release zip SHA 一致。

## 6. 未完成／後續事項（移交新 Session）

1. **v0.6 研究能力改良（v0.5.0 後續建議；v0.6 candidate branch 已實作，仍待新 pre-registered A/B）：** 針對 v0.5 `COST_FAIL`，做短題 fast path、批次工具呼叫、profile／gap cap、裁剪工具輸出、補 S3/S4 跨 RFC 替代防護與 negative tests；不可改寫 v0.5 pilot 結果或 v2 凍結證據。
2. **GPT（ChatGPT）外掛上傳：** 使用者以 `releases\ckrs-0.5.0-skills-plugin.zip` 上傳並在 GPT plugin 頁確認版本 `0.5.0`（若尚未執行，由使用者操作）。
3. **License／CR11：** 尚未選定，維持 All rights reserved；由 Owner 決定，不由 Agent 自行改授權。
4. **歷史 AMBP frozen verifier：** 僅為唯讀歷史，不作 v0.5 acceptance，也不重簽。
5. **若未來修改主線：** 由 `product\CKRS-c01` 的 `main` 開新 branch／新 worktree，避免在另一個 worktree 同時 checkout `main`；任何新版本都需新 evidence／新 release record，不能覆寫舊 tag／receipt。

## 7. 結案判定

- **Session closeout：COMPLETE。**
- v0.5.0 已是正式主用、已併入／推送 `main`、已發布 GitHub Release、zip 與證據均已上推；本地 canonical 產品與 active pointer 已校正；本 session 暫存／候選層已按生命週期歸檔或刪除。
- 剩餘項目（v0.6 改良、License、GPT 上傳）不是 v0.5.0 發布阻斷；接手步驟見 `HANDOFF.md` 及 workspace `SESSION_HANDOFF_2026.12.19.md`。
