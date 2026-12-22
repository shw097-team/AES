# AES v0.4.0 Fresh Code Review (read-only)

- Reviewer：fresh-context 子代理 `Chandrasekhar`（read-only）
- Subject：AES v0.4.0 worktree（v0.3.0 tag `fcf73f6` 之上的未提交變更）
- Verdict：**ACCEPT — 0 P0/P1**

## Findings（P2，非阻斷，已於 review 後修正）

1. `native_plan_e2e` 的 `claim_status` 值只驗非空字串，未釘選 LIMITED 值；已改為精確要求 `LIMITED_PORTABLE_FALLBACK_ON_HOST_WITHOUT_NATIVE_PLAN`，並新增 negative test。
2. CEE evaluate 已移除退役欄位但缺明確 absence test；已在 `tests/test_cee.py` 加入 `assert "synergy" not in result`。
3. 少數 AMBP 現行產物仍有 r3／v0.3 的舊版本／角色字串；已更新 `sources.json`、policies 並重編 bundle。

## Verified

- Profile `claim_status` 精確只有 `native_plan_e2e` 與 `formal_release`；退役 key 皆回 `PROFILE_INVALID`。
- CEE 兩個 evaluate 回傳路徑皆固定 `claim_scope="DESCRIPTIVE_ONLY"`，且不再含退役欄位；prereg／holdout／provenance 完整性保留。
- Version／revision／lock／bundle digest 一致；CKRS v0.5.0 pin、live readback、goal_key、acceptance binding、activation gate 與 bounded rounds 未倒退。
- PA-ASES `PRODUCT_HOLD`／J5 pending、licenses `PENDING`、native Plan `LIMITED`、formal release `NOT_AUTHORIZED`、host authenticity `false` 保留。
- 當時完整 pytest：121 passed、1 skipped（Windows symlink privilege）。
