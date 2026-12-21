# Owner Authorization — AES R2-P8 全量修補、全棧升級與交付（2026-12-21）

- 日期：2026-12-21（Asia/Taipei）
- 授權來源：Owner 本回合指示（AES 全棧 LOOP）。
- 授權範圍：
  1. 整合前輪 R2-P8 RCA，完成缺口解決方案研究，修補 AMBP／AES／AES-PA-ASES／AES-CKRS。
  2. 將 R2-P8 的全部 runtime 能力實作、測試、驗收並消除候選／PLANNED／runtime 缺口：OIRP、AIKD、CEE／evidence-verify、SBB、RCA Specialist、strict gate／Assure／Deliver／evidence、CKRS handoff／tree pin、host lanes／CI／dogfood。
  3. 升級 AMBP 至 `2026.12.21-r8`，同步 sources、四 Blueprint、OpenSpec、bundle、acceptance、lock、profile、plugin-dist 與證據。
  4. 以版本化方式交付 AES 全棧新版本、重建工具鏈封裝、執行安裝／讀回，並授權使用本機既有憑證推送至 `shw097-team/AES`。
- 非阻斷可選待辦（不影響全功能使用，不列阻斷／HOLD）：
  - 作品授權／license 選擇維持現狀。
  - 外部獨立評測不執行。
  - J5／宿主簽章維持可選待辦，不以外部簽章阻斷本地 runtime。
  - GitHub ruleset／required check 不變。
- 邊界：
  - 保留舊版本 tags／ZIP bytes 與歷史 evidence，不改寫歷史。
  - 原始上游 `PA-ASES_Workspace`／`CKRS_Workspace`／`AES_Workspace/source` 唯讀。
  - 憑證不進 repo／log／argv／artifact；推送前 secret scan 0。
  - 所有本地 runtime 證據維持 `TEST_ENV_ONLY`、`host_authenticity_verified=false`，不冒充外部簽章或正式 qualification。
