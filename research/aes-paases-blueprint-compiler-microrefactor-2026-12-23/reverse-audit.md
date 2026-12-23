# Reverse Audit — AES-PA-ASES Blueprint Compiler R0

1. **可否以 mounted 0.5.0/0.4.0 宣稱新版完成？** 否。cache 只有 plugin.json/.codex-plugin 與同內容 skills/refs；無 src/scripts/tests。除非補 source commit/tree/tests/ZIP，不反轉。
2. **可否以 AES profile/lock label 0.5.0/0.4.0 取代本地 0.4.0/0.2.0 bytes？** 否。lock 的 ZIP SHAs 與 local 0.4.0/0.2.0 ZIP 相同，這是 label/artifact 錯位。
3. **可否把 dirty compiler.py 當 SBB 已實作？** 否。未提交 +6行文字投影，無 decision digest/consumer/tests，且無授權。
4. **可否把 doctor 綠燈當 PA 合格？** 否。doctor 只驗 profile/bundle/optional CKRS；不檢查 PA plugin 版本；CKRS mismatch 仍存在。
5. **可否把 CP/OP 舊 r12 FSAR 借到 v1？** 否。r12 subject 舊、TEST_ENV_ONLY、14+92、7 advisory；v1 需新 FSOC/Oracle/ABAR/FSAR/install/rollback/readback。
6. **ABAR/RRR/FSAR 可否同稱「review」？** 否。三個不同時點、主體與權限；ABAR 不等 Grant，FSAR 不追溯否定 r12。
7. **可否把 SBB/PACK03/04 文件寫了當成消費？** 否。必須同 decision ID/digest 真 readback到三處，無 Grant 不安裝；dirty diff 不是。
8. **六 member 是通用 ABI 嗎？** 否。r12 six payload schema1；舊五 reader/舊 bridge 與 REVISE revision.json 需相容負例；不能以歷史五否定六或擅加第七。
9. **106 是否要全數重跑？** 否。106 committed universe=14 active+92 inherited；新 v1 需 mapping，不能縮分母或寫 106 已全部新測。
10. **可否說 R0 已完成 12 BC？** 否。最高 PARTIAL_LOCAL/INSUFFICIENT；BC09/BC10/BC12 未跑；本報告 LIMITED。
11. **外部 benchmark 是否證明 PA/AMBP 效益？** 否。W01–W05/前回合論文只 SUPPORT、無 DIRECT_U1、無本地 matched telemetry/held-out；不得升 Superiority Gate。
12. **子代理的數值是否 canonical？** 部分已由 Main 實跑 doctor/version/hash/compare/plan parse 補強；其餘只作候選 synthesised evidence，未標獨立/雙源 VERIFIED。
13. **有無覆寫 repo/清理 dirty？** 沒有。AES-PA-ASES dirty 原樣保留；AES、AES-CKRS main 均 clean；所有寫入限新 run dir。
