# Reverse Audit — AES-PA-ASES FDE Stack R0

1. **mounted 0.4.0 可否宣稱新版可用？** 否。cache 11 檔僅 metadata＋skills＋refs，無 src/scripts/tests；skills/refs 與 local 0.2.0 完全相同。除非取得授權完整 source/tree/tests/ZIP，不反轉。
2. **AES label 0.4.0 可否覆蓋 local 0.2.0 ZIP？** 否。lock:59 的 ZIP SHA `8df9…` 正是 local 0.2.0 ZIP，這是 P0 標籤／bytes 錯位，不是版本更新證據。
3. **dirty compiler.py 可否當 SBB 完成？** 否。+6 行只作名字／rule 文字投影，無 decision ID/digest、無雙 consumer、無 tests，且未提交；保留原樣，需 Owner CR。
4. **doctor OK 可否當 FDE 合格？** 否。doctor 不檢查 PA live plugin semver；CKRS binding 仍 `BINDING_MISMATCH`；loop 只是 `STRUCTURAL_PASS_ONLY`。
5. **r12 FSAR ACCEPT 可否借給 v1？** 否。r12 subject 舊、`TEST_ENV_ONLY`、host false、14 active＋92 inherited、7 advisory；v1 需新 subject fresh ABAR/FSAR。
6. **ABAR、FSAR、RRR 是否同義？** 否。RRR 是研究准入，ABAR 是施工前 fresh 獨立審查，FSAR 是施工後精確成果審查；不可代簽、不可把 ABAR 當 Grant。
7. **文件有 SBB/TRC 條文是否就算完成？** 否。必須同一 `decision_id/digest` 在 PACK03/04 與 FDE TRC 真實 readback；selected=true 不等 installed；無 Grant 不安裝。
8. **補 A2 是否可忽略 A1？** 否。A1 trailing junk 可能假接受，A2 decorated valid summary 會假拒絕；兩者同時正反測試，且保留原 cases，不能降低 Oracle。
9. **pytest 綠燈／ZIP hash 正確是否就算完成？** 否。需 exact subject/Oracle/case/raw/exit、真入口 invoke、consumer readback、install 目的地與 rollback/LKG；fixture echo 與 ZIP 存在都不是產品驗收。
10. **106 是否要全部重新驗才算 v1？** 否。106 committed universe＝14 active＋92 inherited；v1 新 REQ 必須 mapping 增量，不縮分母、也不宣稱 106 已逐項新測。
11. **外部 benchmark 是否證明 FDE 效益？** 否。全為 SUPPORT，無 FDE 本地同 task/model/budget/host/held-out；CEE 缺測一律 null，不能做 superiority gate。
12. **machine summary 的 open_p0 13 個是否就是全部 P0？** 否。完整風險表為 27 P0、13 P1、1 nonblocking；13 只是摘要子集，需完整 crosswalk。
13. **子代理结果能否當獨立驗證？** 否。3 lanes 是唯讀研究候選；Main 實跑 version/doctor/hash/diff/plan parse 並統一撰寫 canonical report，不構成雙獨立 origin，更非 host attestation。
14. **研究收據能否當 Grant/ABAR/FSAR/Release？** 否。本輪所有本地收據 `TEST_ENV_ONLY`；`construction_authorized=false`；未改 repo／ruleset／標籤／歷史 evidence；研究狀態 `LIMITED`。
