# Owner 收斂指令（2026-12-28）— AES-P0-RCA-2026-12-27-01

## 原文（保留）

> 收斂指令（Owner 定案 2026-12-28）：AES 私人自用，夠用即收斂，雙 ACCEPT 不再是結案硬門。
>
> 做：跑完當前一程——run2 全量、證據凍結、L2 預審 7C 一次、外審一輪（R1/R2 當證據）、validate、AES/PA/CKRS 封存推送讀回、白話結案報告（含缺陷趨勢表、KPI、殘餘 UNVERIFIED 清單）。
>
> 判定：外審或預審再挖到假完成級漏洞（偽造 ACCEPT、fail-open、身分偽造、帳本可改寫）才修復續跑；證明嚴密度類退件列殘餘 UNVERIFIED 直接收斂，不再開新一輪全量重跑。宣稱上限維持 TEST_ENV_ONLY。
>
> 不做：不追雙 ACCEPT、不因小項重凍結重跑、不擴大範圍。
>
> 完成後即停，下一階段待我授權。回報白話摘要：十項狀態、外審判定、殘餘清單、封存指紋。

## 執行映射

- 保留現有 workflow 的真實性：不改 reviewer prompt／模型／判定條件、不偽造 ACCEPT、
  不弱化 `validate --require-review` 的真實輸出。
- 完成：run2 全量 → 凍結 → L2 預審 7C（一次）→ SYSTEM guardian 外審一輪 →
  validate 真實結果 → AES/PA/CKRS additive 封存／推送／讀回 → 白話結案報告。
- 只對「假完成級漏洞」（偽造 ACCEPT、fail-open、身分偽造、帳本可改寫）修復續跑；
  證明嚴密度類 findings 列入殘餘 UNVERIFIED 後直接收斂，不因小項重凍結或重跑全量。
- 宣稱上限維持 `TEST_ENV_ONLY`；`host_authenticity_verified=false`。
- 結案後即停，不展開 P1/P2、不開新票、不編譯 AMBP r23。

## 補強：私人夠用標準（Owner 定案 2026-12-28，CKRS 鑑定後接受補強）

在既有收斂定案之上，另以 standing 條款 `PRIVATE-ENOUGH-STANDARD.md` 補強，且不重開施工、
不因小項重凍結重跑、不擴大範圍；當前一程照原定案跑完：

1. 五條件（全滿足即收斂交付）；完成標籤為「私人標準收斂交付」，不稱工單結案／PASS。
2. 假完成級 vs 嚴密度級分類，以審查方（預審或外審）判定為準，施工方不自批分類；
   分類有爭議或未知，預設假完成級。
3. 攻擊清單逐項負測、殘餘四欄位（影響上限／到期日或事件觸發／負責工單／補償措施）。
4. 若當前 subject 已凍結，不因標準文件重凍結；標準文件以結案封存 commit 入 repo，
   manifest 註明其不在凍結 subject 內、屬結案文件。
5. validate --require-review 真實輸出照實入帳入報告；若因外審未雙 ACCEPT 而紅，
   紅列殘餘，不改程式或判定讓它變綠；外審判定原文入帳入封存，不刪改降級。
