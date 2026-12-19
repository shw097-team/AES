# AES v0.4.0 Fresh Normative / AMBP Review (read-only)

- Reviewer：fresh-context 子代理 `Wegener`（read-only）
- Subject：AES v0.4.0 current normative docs、AMBP sources／bundle／OpenSpec／acceptance
- Final verdict：**ACCEPT — 0 P0/P1**（delivery evidence 按進度於後續階段驗證）

## Round 1 — HOLD（2 P1）

1. **P1：sources／compiled PACK 的 REQ-AES-001／013 與 r4 規範漂移**
   - REQ-001 仍列 CKRS 0.6.1；REQ-013 將 CKRS binding 寫成無條件驗證。
   - Disposition：已更新 REQ-001 為 0.3.4／0.1.0／0.5.0 與 0.4.0／r4；REQ-013 限定 `--ckrs-full` 才需 v0.5 binding；`sources.json` 重新經 PA-ASES compile，bundle digest 同步。
2. **P1：v0.4 交付證據尚未生成（審查當時仍為 v0.3 交付檔）**
   - Disposition：已重跑 v0.4 E2E、pytest raw、secret scan、delivery drill；commit／push／readback／clean clone 與 manifest 於交付階段完成（見 delivery evidence）。

## Round 1 — P2（已修或保留為非阻斷）

- CR-AES-013 追溯測試只查 001–010；已改查 001–018。
- AC-AES-09 測試名稱含 legacy 詞彙；已改名 `test_below_preregistered_delta_marks_legacy_verdict` 並更新 acceptance。
- `sources.json` 的 CEE domain term 原稱「不設門檻」與實作 legacy observational fields 不一致；已改為準確的「保留 legacy 觀測欄位、固定 DESCRIPTIVE_ONLY、不作為相對優勢主張」。
- `MASTER-BLUEPRINT` 測試檔數文字、T08／T13 描述、AC-10 的 v0.3 字樣已修正。
- 非阻斷殘留：PACK03 的 legacy 說明仍含「v0.3 activation」字樣；R01/R02 為明確被 C01 supersede 的歷史來源，保留。

## Round 2 — ACCEPT

- REQ-001／013 與 compiled PACK 對齊 r4。
- CEE 描述性條文、AC-AES-10、T08／T13、CR 001..018 追溯皆已修正。
- Bundle 驗證 `ok=true`、6 檔、revision `2026.12.20-r4`；digest `0bd74e55fd94ab15edfb88ace103142d81ec36ec77456074c899e36821f3e375` 與 `bundle.json`、`core/AES.lock.json`、E2E evidence 一致。
- pytest `121 passed, 1 skipped`；secret scan 0 findings。
- 現行 README／AGENTS／GOAL／MASTER／blueprint／OpenSpec／qualification 不再要求已退休的相對優勢比較；CKRS v0.5.0、單一 Owner／Main、LOOP／L3、HOLD／license／LIMITED 邊界不變。
