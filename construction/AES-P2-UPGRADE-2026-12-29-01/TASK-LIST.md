# TASK LIST — AES P2 升級修補施工

狀態：[x] DONE、[~] IN_PROGRESS／WAITING_TRIGGER_AUTHORIZED、[ ] READY、[!] HOLD。同步 `TASKS.tsv`。

- [x] T00 範圍對帳＋AE-P1-01..06 證據核對；缺口入 must-pass
- [x] T01 Wave 0：入口真相單一指標、convergence baseline 欄位、validator 唯讀化
- [x] T02 AE-P2-01 Wave 3：雜務 lane、gate 產生宣稱、finding 登記冊 exact reconcile
- [x] T03 AE-P2-02：B 線前提核對／補驗、AES Tuned 包、paired eval、provider pin、rollback、獨立 review（不切 active）
- [x] T04 AE-P2-03：U1 通道真接通／正式承認 bridge、GET-only 安全負測、receipt hash、證據 metrics
- [x] T05 AE-P2-04：lane 切片、cached 重讀下降（real provider lane usage）、每 CLI 範例＋錯誤碼、context hash／least privilege／分級
- [x] T06 P1 R11-M1/M2/M3 修復＋AE-P1-03 protected verifier recompute＋R-P1-01/03/05 推進＋installed 指紋 e2e／doctor／rollback／三地落差
- [x] T07 四轉換點維持（OPA shadow、Cedar 不裝、AIKD facts-only M／判定 S、Hermes 只提案）＋Wave 5 排除
- [x] T08 P2 CLI 接線、文件、freeze-before-review
- [x] T09 terminal 全量 pytest（969 passed/5 skipped/exit 0）＋P2 負／正測＋installed e2e；第二席 delta 外審 round5 PASS/blocking=0
- [x] T10 收斂封存：五條件全 met、additive commit＋tag、release zip、restore drill、local readback、殘餘同步、CLOSEOUT-REPORT
- [~] T11 `WAITING_TRIGGER_AUTHORIZED` 常設條件授權（推送；7 天到期 2027-01-05 或下次 subject 變更孰先）：6 條件全過才自動非強制推送＋fresh clone 讀回；任一不符自動升級呈報 Owner；目前停等觸發，不未驗證推送
- [~] T12 `WAITING_TRIGGER_AUTHORIZED` 常設條件授權（UAC；7 天到期 2027-01-05 或下次 subject 變更孰先）：Owner 在場訊號成立才跳窗、每窗口最多一次、總重試 2 次、transactional trust-root；目前停等觸發，不主動跳 UAC
- [x] T13 Orca V5 不做；direct harness 正式化；R-P1-03 Owner amendment 已入 P2 evidence
- [x] T14 TASKS.tsv 即時同步實物狀態；結案前帳本/證據/pin/tag/zip/readback 機械對帳 ok
- [x] T15 Owner 2026-12-29 結案接受入帳（owner_acceptance=ACCEPTED、private_deliverable_accepted=true，綁 tag/commit/subject；封存版＝AES 基線/LKG 凍結錨點）
- [x] T16 T11/T12 常設條件授權寫入政策包/帳本常設區（到期與越界升級規則、同類重用需重滿足）
