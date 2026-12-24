# OWNER AUTHORIZATION DRAFT — AES r15 內鏈閉環施工

**目前狀態（DRAFT，尚未生效）：`DRAFT_PENDING_OWNER_SIGNATURE`**

> 交付 owner 簽署前，本文件只有草案效力。Owner 簽署時必須依「簽署後有效格式」完成兩步，並把已簽文件放在三個 Git repo 之外的 `<clean-root>/control/OWNER-AUTHORIZATION-2026-12-24-r15-inner-chain-closure.md`，供 `refresh_baseline_lock.py` 與 preflight 驗哈希；之後才可複製到 `AES/AMBP/OWNER-AUTHORIZATION-2026-12-24-r15-inner-chain-closure.md`（T218 scope）。

## 簽署後有效格式（Owner 必須執行）

1. 將上方狀態列整行替換為：

   **狀態：`AMBP_AUTHORIZED_FOR_CONSTRUCTION`**

2. 刪除上方狀態列的 DRAFT 標記，確保整份文件不再含任何 DRAFT 狀態 token；preflight 會拒絕任何仍殘留該 token 的文件。
3. 勾選下方 Owner 決策並填寫簽署時間/依據。`AMBP_AUTHORIZED_FOR_CONSTRUCTION`、`OWNER_AUTHORIZED`、`OWNER_DECISION_RECORDED` 或 `Owner authorization` 任一精確 token 會被 preflight 接受；本方案要求使用 `AMBP_AUTHORIZED_FOR_CONSTRUCTION`。

## 授權對象與基線

- 對象：`CR-INNER-CHAIN-CLOSURE-01`、additive AMBP r15 candidate `2026.12.24-r15-inner-chain-closure-candidate`（candidate bundle `fac3badc26d912d6540c8b7bfd6351cddda8c28e9f359001628bae5c77bfdf43`）。
- 研究 pinned 基線：committed AES `6d38d96`、CKRS `7104d26`（v0.7.0）、PA `6333584`（Compiler 0.5.0 / FDE 0.4.0）；r14 bundle `3bfb9bf05124b225904afa37799c16b7329733fbdec2563c053c5d0099d4dde4`。新 SESSION 若選 Owner 明文批准的其他 clean baseline，必須在 active lock 重新釘選並重跑 preflight/baseline/post。
- 範圍：`REQ-AES-131`..`REQ-AES-146`、`T209`..`T225`、`AC-AES-229`..`AC-AES-276`；不得以 MVP/sample/切片縮減。
- 目標 release train（施工目標，非自動發布授權）：AES `1.1.0` / CKRS `0.8.0` / Compiler `0.6.0` / FDE `0.5.0`；LKG 為 `1.0.0/0.7.0/0.5.0/0.4.0`。

## 允許

1. Main 於各自 owner repo 建立 clean branch/worktree，實作、測試、產出本地 `TEST_ENV_ONLY` receipts 與 additive CR/mirror/docs 變更；每個 task 只在 DAG 宣告的 write_scope 內寫入。
2. 將目前 dirty/untracked WIP 視為候選 patch，逐一映射到 r15 task 後在 clean branch 重新套用、修正、測試與 commit；只有 commit 後且有 receipt 才可計入 acceptance。
3. 建立本地 candidate commit 與本地驗證收據；執行 preflight、negative、positive、audit、installed-only temp HOME E2E、fresh adversarial review。

## 明確不授權（限制語義）

1. **不得自動 release**：不得建立或 push release tag、不得建立 GitHub Release、不得升格 main / production / marketplace、不得宣稱 delivered/released。child remote publication（`REQ-AES-141`）必須在 acceptance 通過後另取 Owner release grant（記錄於 `AES/evidence/r15/release-grant.json`）；無 grant 時只准 sealed `status=HOLD_NO_RELEASE`、`claimed_published=false`、`assets=[]` 的 receipt，不得宣稱已發布。
2. **不得改歷史**：不得 amendment/rewrite/re-tag/force-push 既有 commit/tag/history；不得覆寫歷史 ZIP bytes、r12/r14 evidence、已發布 CR columns、`AMBP/r14/**`；只能 additive append/errata 與 active root/r15。
3. 不得以工作區 dirty/untracked WIP、pytest 綠燈、版本字串、README、metadata-only cache、AES-only tests、自報 receipt、本地 JSON boolean 冒充 child substance、installed-only 或 remote readback。
4. 不得把 child 能力重新複製回 AES；不得新增第四 runtime/plugin/scheduler/daemon；不得改 GitHub ruleset/required checks。
5. 不得輸出或提交憑證；憑證僅授權 helper 在記憶體使用，任何 push 前 secret scan 必須 0 findings。

## 停止條件

- dirty worktree/untracked WIP preflight FAIL；任何 scope 越界、cross-owner 寫入、unresolved UNKNOWN effect、secret finding、release gate BLOCK、Oracle fail/skip 即停並保持 OPEN/HOLD。
- 未取得 child remote release grant，`REQ-AES-141` 以明示 `HOLD_NO_RELEASE` 條件式 required PASS 處理；不得自動補授權或偽造 remote claim。
- 所有本地結果為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`，不是 host attestation 或 formal qualification。

## Owner 簽署欄（尚待填）

- Owner 決策（簽署後勾選）：`[ ] AMBP_AUTHORIZED_FOR_CONSTRUCTION`　`[ ] HOLD`
- 簽署時間 / 依據：
- Owner 簽名 / 可驗證決策記錄：
