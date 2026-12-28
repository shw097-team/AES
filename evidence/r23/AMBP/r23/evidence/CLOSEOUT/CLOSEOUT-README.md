# CLOSEOUT evidence bundle — 私人標準收斂交付

- 標示：私人標準收斂交付（Private-Enough Convergence Delivery）；不稱工單結案／PASS。
- Frozen candidate subject：`e087072ecafb4285c9ac5a385cbf395512979b7dff0a9a2f72d95a938ce0caf4`（1020 files）。
- 本目錄是 **結案文件**：`PRIVATE-ENOUGH-STANDARD.md`（Owner standing 條款）、
  Owner 收斂/補充指令、P0 工單原文、最終 RCA、白話結案報告、缺陷趨勢帳、預審紀錄、
  R2 raw 外審結果、validate 真實紅燈、PA/CKRS freeze/readback 與攻擊清單負測對照。
- 依 `full_scope._subject_from_root` 排除規則，`evidence/**` 不在凍結 subject 內；
  本目錄所有檔案均屬結案文件，不因加入它們重凍結 subject。
- `EXTERNAL-ROUND7-OUTCOME.md` 記錄本輪 SYSTEM guardian 外審因 guardian 任務 PT45M
  執行上限而中止：R1 gate timeout、無 signed R1/R2 verdict；R2 raw stream 內容為 REJECT
  （P0-6 反模板 near-template／歷史 56-capsule 回歸證明），原文保存在本目錄。
- `VALIDATE-REQUIRE-REVIEW-RESULT.json` 記錄 `aes r23 validate --require-review`
  真實 exit 1 / FAIL（`INDEPENDENT_REVIEW_MISSING`）；不修改輸出、不改成綠。
- `EVIDENCE-MANIFEST.json` 逐檔列路徑、SHA-256、bytes、是否在凍結 subject 內。
- 宣稱上限：`TEST_ENV_ONLY`；`host_authenticity_verified=false`。
