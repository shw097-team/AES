# Owner Authorization — AMBP 2026.12.22-r11 / AES 0.10.0

Owner 於本次任務明示授權 AES 全棧 LOOP：整合 SBB-FSOC-FSAR 升級藍圖與討論文件、跨 SESSION 讀取 aes-0.9.0 執行與 HANDOFF，以新版 AES、CKRS、Blueprint Compiler 掛載及完整工具鏈，對現行 AMBP 進行全量升級、修補、擴充與自檢修補。

- 授權範圍：本 workspace 的 AES repo、AMBP r11、runtime additive modules、tests、evidence、plugin-dist、release、manifest；使用本機 helper 憑證推送 `shw097-team/AES` main/tag/Release。
- 經檢測/修補後的新版 AMBP 直接升格為 `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`（主用＋可執行施工）。
- 邊界：單一 Owner/Main；不改歷史 tags/ZIP/evidence、不改 ruleset、不新增第四 runtime/scheduler、不列作品授權/外部評測/J5 為阻斷。
- 本地證據固定 `TEST_ENV_ONLY`、`host_authenticity_verified=false`。
