# Reverse Audit — AES-CKRS R0 反向審計

1. **若說「0.7.0 已是功能升級」？** 只證 version/tree/CLI/capabilities；無來源 commit、同 tree 回歸，mounted runtime 模組清單與 0.6 相同（子代理逐檔比對候選）。必須以重驗反轉，不由版號推論。
2. **若說「AES 已綁定 0.7.0」？** profile bindings 有 0.7.0 字串，但 product pin、adapter、doctor 全以 0.6.0 為 expected，實跑 BINDING_MISMATCH。兩者不可同時宣稱。
3. **若說「0.6.0 文件全一致」？** `RELEASE-STATUS.md:25-26` 的 224,596/52/97cd/1ba0 與實檔 255,955/56/47cd/6ec 衝突；用實檔 hash 與 `VERSION.json` current_release 才對。
4. **若說「QMD 可用」？** capabilities 的 AVAILABLE_CONFIGURED 是 wiring；qmd-doctor 三模型 missing、ready=false。若後續下載模型且自願授權，可重新驗證，不由現在推論。
5. **若說「242 教程已讀完、45 REQ/32 drift 已驗證」？** 只有機械索引／歷史表；沒有逐條 quote、disposition、NRTV、consent。K04 是 OPEN GAP。
6. **若說「AIKD 已替代 Raw」？** runtime header 明定預設 PARTIAL_PREVIEW，replacement 需 signed external NRTV；本輪無簽章、無原件。保留 Raw。
7. **若說「比 Native 快省」？** v0.5 COST_FAIL 是反證，且無新 provider telemetry/同 task/host/seed/held-out 盲評；所有增益 NOT_MEASURED。
8. **若把同一工作區文件當雙源**？evidence-verify 7 records→1 independent origin、2 INSUFFICIENT；本輪報告不視為 semantic VERIFIED。
9. **若以 report-audit PASS 當語義真**？audit 只檢查 requested dims、locator 合法性、檔案覆蓋 heuristic；報告中明示所有外部資料未 DIRECT_U1。
10. **若把 K07 結構 COMPLETE 當研究 RRR**？O0–O8 DAG 完成只是流程 receipt；fresh independent RRR 未跑，K09/K11/K12 仍 OPEN。
11. **若把 C08 當 FDE 修補**？C08 只讀研究與假說；UNKNOWN effect 先 reconcile、FDE 才有授權寫入與交付；本輪無 new RCA 實驗。
12. **若把 K12 研究報告當 v1 FSAR**？K12 只交 R0-18；新 subject 的 Owner CR、ABAR、FSOC/Oracle、FSAR、安裝回滾/遠端 readback 全未做；`construction_authorized=false`。
13. **若把 12 K 當 18 R0 或 18 K-G 當 Release G**？主計畫 12 包是 R0 子工作，K-G01–18 是候選研究 gate；與 R0/Release/CORE 同號不同義，須 namespace。
14. **若把 11/17/31 檔清點混為一談**？本輪授權來源目錄 11 檔，藍圖曾寫 17 主要 MD，主計畫列 31 條名稱/21 去重；必須用 expected manifest 與 source-manifest 的 hash 定位，覆蓋率不是語義完成。
