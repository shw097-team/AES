# GOAL — 【卡21】AES P0~P2 完整結案入帳收尾

- **Ticket / 卡號**：`CARD21-B-LEDGER-2026-12-29`（卡21）
- **Owner authority**：本次 Owner 直接指令；驗收／入帳工單，不是重做普查、不是 MAKER 擴編施工、不是 Wave5。
- **承接對象**：`research/aes-half-census-2026-12-29/` 的 211 列 CENSUS、ENTRY-INPUT、VERIFICATION-RECEIPTS、SPOTCHECK，以及 P2 結案／基線收據。
- **基線**：AES `v1.1.2-p2-20261229`，sealed code commit `b21af0ed2a2554ba186b1cab2a4f4b4900dbc223`，subject `34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1`（1118 檔）。僅假完成級缺陷可 patch 基線並 delta 重驗。
- **宣稱上限**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`；`public_release=false`；`published=false`。
- **意圖錨**：私人夠用五條件（不假完成／功能實測綠／可追溯可回滾／殘餘誠實列清／宣稱不超標）、零裁決。Maker ≠ Checker；五條件由第二席 fresh-context 複核判，same-model bounded 明標。
- **寫入邊界**：本票自有目錄 `CARD21-B-LEDGER-2026-12-29/`；AES 殘餘帳與政策 patch；共用收據帳 append 摘要；普查原件僅加 superseded 指標。卡30/31 自有目錄只讀快照。
- **停點**：211 exact compare 第二席重跑通過；PATCH_BASE（含條件升級列）修畢與負測／mutation／delta／外審綠；全量實跑綠；整票 fresh-context 複核 blocking=0；三佇列有載體與簽收；watcher 綁定與真 tick 證據；(2)(3)(4) 全處置；subject 變更收據入共用帳；五條件複核席判 met；封存讀回還原 ok；白話結案報告落盤即停，下一階段待 Owner 授權。
- **不做**：普查本身、對普查原房續跑、MAKER 擴編施工、Wave5、四轉換點啟用、active routing 切換、public release／公開上推、T11 實際推送／T12 實際提權、全量 enforce 啟用、SUNF 組裝宣稱、ACC-2／Gen2、卡17 消費閉環、Orca V5、刪 cache、代簽 owner_acceptance、花真錢、approve 下放。

