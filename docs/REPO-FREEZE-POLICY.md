# AES Series and Upstream Repository Freeze Policy

Owner 2026-12-20 最新指示：

1. **AES repo 是唯一集中交付點**：AES 與 AES 系列（`AES-PA-ASES`、`AES-CKRS`）的程式、AMBP、candidate branches、tags、證據與報告統一集中於 `shw097-team/AES`。其他工作區只作暫存或來源。
2. **CKRS / PA-ASES repo 凍結**：上游 `shw097-team/CKRS` 與 `shw097-team/PA-ASES` 停止新增功能、升級或維護提交；其 README 發布凍結與不再更新公告。
3. **後續更新集中 AES 系列**：未來對 CKRS、PA-ASES 或其 AES 系副本的任何更新、升級、修補、研究或候選整合，直接針對 AES repo 與 AES 系列（`AES-PA-ASES`／`AES-CKRS`）處理，不再回頭修改上游 CKRS／PA-ASES repo。
4. **歷史基線保留**：凍結前的 CKRS v0.5.0 與 PA-ASES baseline commit/tree/tag 與 SHA inventory 保留，供可追溯稽核；凍結不表示刪除歷史。v0.6.1／v0.6.2 仍只是失敗反例。
5. **證據邊界不變**：所有本地證據仍為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；Owner 2026-12-20 已明示 AES v0.5.0 升格主用、發布並併入 main（`MAIN_PRIMARY_RELEASED_V0_5_0`、tag `v0.5.0`）；R2-P8、PA/CKRS J5、HOLD、license PENDING 邊界不變。
