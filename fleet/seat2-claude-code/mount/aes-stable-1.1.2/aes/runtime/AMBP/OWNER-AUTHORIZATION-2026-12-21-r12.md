# Owner Authorization — AES 全棧 r10 落地施工、工具鏈實裝與 v0.9.0 交付（2026-12-21）

- 日期：2026-12-21（Asia/Taipei）；授權來源：Owner 本回合「AES全棧 LOOP」任務指示。
- 授權範圍：
  1. 以《AES全棧工程閉環_升級藍圖》為主藍圖，把新版 AMBP r9 完整落地為 r10 / AES 0.9.0，完成實作施工＋升級＋擴充。
  2. 實際安裝並鑑定工具鏈：OpenSpec 2.4.1、mise 2026.12.14、REA 7.2.0、zizmor 1.33.1、Node 24.24.0 及既有 Python/pytest/Git；產生真實 probe、executable sha256、版本 pin、授權與 rollback 收據。
  3. 實作 TRC executable qualification、RCC strict identity、canonical DAG 修補、整合 loop audit CLI、JIT routing decisions、真實缺陷 EDL Tier B（D1/D2）；全量回歸、CI 同 SHA 全綠、版本化封裝與 GitHub main/tag/release/readback。
  4. 新版 AMBP r10 升格為主用＋可執行施工定案。
- 非阻斷可選（不列阻斷、不重複詢問）：作品授權維持現狀；外部獨立評測不執行；J5/宿主簽章維持可選待辦；不改 GitHub ruleset/required checks。
- 邊界：原始上游與歷史 r9/舊 tags/ZIP bytes/evidence 只讀保留；憑證只經本機 helper/env 記憶體使用，不進 repo/log/argv；本地證據 TEST_ENV_ONLY、host_authenticity_verified=false；CEE DESCRIPTIVE_ONLY；無第四 plugin/runtime/scheduler。
