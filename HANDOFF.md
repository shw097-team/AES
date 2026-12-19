# HANDOFF — CKRS v0.6.2 Released & Closed (2026-12-19)

## 0. 一句話交接

**CKRS v0.6.2 已由 Owner 授權升格主用、合併並推送 `main`、建立 tag
`v0.6.2`、發布正式 ZIP／GitHub Release `v0.6.2`、切換 primary pointer，
並完成回滾演練、證據與結案。** Rollback LKG 為 `v0.6.1`；較舊 LKG 為
`v0.5.0`。Held-out 三臂 verdict 維持 **`INVALID`**，不得宣稱品質或成本勝出。

## 1. 新 Session 先讀

1. 本檔 `HANDOFF.md`、`CLOSEOUT.md`、`README.md`、`AGENTS.md`。
2. `RELEASE-STATUS.md`、`STATUS.md`、`VERSION.json`、`RESUME.md`。
3. `research/v0.6.2-formal-release-2026.12.19/README.md`。
4. `research/v0.6.2-promotion-readiness-2026.12.19/heldout/RESULT_INTERPRETATION.md`。
5. Workspace `SESSION_HANDOFF_2026.12.19_CKRS-v0.6.2-RELEASE.md`、
   `SESSION_CLOSEOUT_2026.12.19_CKRS-v0.6.2-RELEASE.md`、
   `ACTIVE-CKRS-AMBP.json`、`PUSH_FINAL_READBACK_2026.12.19_CKRS-v0.6.2-RELEASE.json`。

## 2. 當前權威狀態

| 項目 | 值 |
|---|---|
| 版本／狀態 | CKRS `v0.6.2` / `FORMAL_RELEASED_PRIMARY_CLOSED` |
| Canonical product | `<CKRS_Workspace>\product\CKRS-c01`，branch `main` |
| Release commit | `462430d102de16cd1850904afe40b175f911ec6a` |
| Annotated tag | `v0.6.2` object `dfcdd130c3af7acc032ee6f6c66e819cde15bf53` |
| GitHub Release | `v0.6.2` id `489169094`，https://github.com/shw097-team/CKRS/releases/tag/v0.6.2 |
| Release asset | `ckrs-0.6.2-skills-plugin.zip`，asset id `906374566`，240,479 bytes，SHA-256 `860ab3bc…e80772b2e` |
| Plugin tree | `f7818fc220b07c58e8357669d88d4e6e1049027e222f3517470134d52d67eafa` |
| Plugin manifest | `43c7c5a2d4ccd6c29cd59316d00e3a4982d7f86ae2d327dfea562b68040af6fa` |
| Regression | **141 passed in 352.91 s**；protocol instrument 6 passed in 0.24 s |
| Install / rollback | 官方隔離 install tree match；LKG `v0.6.1` rollback/restore PASS |
| Rollback LKG | `v0.6.1`（tag/zip/evidence preserved；歷史 LKG `v0.5.0`） |
| Primary pointer | `ACTIVE-CKRS-AMBP.json` → v0.6.2；previous v0.6.1；older v0.5.0 |
| License | Pending — All rights reserved |

## 3. 已完成交付

- 正式 metadata：`builtin.py`、tests、docs、release notes、manifest/report、
  receipt、VERSION、plugin README 與 evidence。
- `main` merge commit `5edfed3`（feature 合併）＋ release commit `462430d`；
  annotated tag `v0.6.2`；GitHub Release／asset 上傳與下載 digest/size 驗證。
- Workspace release snapshot `releases/ckrs-0.6.2-final/` 與載荷檔案。
- Primary pointer 已更新為 v0.6.2，前版保留為 previous_product_release。

## 4. 仍然未證／未完成

- **發布與交付：無未完成項目。**
- **品質效果：** v0.6.2 held-out three-arm 是 `INVALID`；其 judge means、
  pairwise 與成本比值只屬描述性，不是勝出證明。v0.6.1 pilot、
  v0.6 R1、v0.5、v0.4.1、v0.3.0 歷史判決保持不變。
- 若仍要追求品質／成本勝出：必須新建 protocol revision、新 preregistration
  與新 measured cells；不可修改本次凍結 protocol 或重跑以求有利結果。
- License 尚未選定。

## 5. 安全操作提醒

- 不要重寫 tag `v0.6.2`、`v0.6.1`、`v0.5.0` 或歷史 evidence/receipts。
- 未來變更請從 `main` 另開 feature branch，並更新 release docs/evidence。
- GPT 更新：上傳 `releases/ckrs-0.6.2-skills-plugin.zip`（workspace `releases\`
  與 GitHub Release asset 同檔）。
- Codex CLI 僅使用官方 `codex plugin marketplace add` / `codex plugin add`；
  不直接改 plugin cache。
- Rollback LKG：使用 tag `v0.6.1` 或 `releases/ckrs-0.6.1-skills-plugin.zip`。
- Credentials 不得寫入 repo／logs／artifacts；所有測試使用短 TEMP、
  `PYTHONDONTWRITEBYTECODE=1`、`PYTHONUTF8=1`、`python -B`。
