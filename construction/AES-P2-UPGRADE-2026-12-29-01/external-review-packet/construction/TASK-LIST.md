# TASK LIST — AES P2 升級修補施工

狀態：[x] DONE、[~] IN_PROGRESS、[ ] READY、[!] HOLD。同步 `TASKS.tsv`。

- [x] T00 範圍對帳＋AE-P1-01..06 證據核對；缺口入 must-pass
- [x] T01 Wave 0：入口真相單一指標、convergence baseline 欄位、validator 唯讀化
- [x] T02 AE-P2-01 Wave 3：雜務 lane、gate 產生宣稱、finding 登記冊 exact reconcile（R3-M1 修正中）
- [x] T03 AE-P2-02：B 線前提核對／補驗、AES Tuned 包、paired eval、provider pin、rollback、獨立 review（不切 active）（R3-M2 修正中）
- [x] T04 AE-P2-03：U1 通道真接通／正式承認 bridge、GET-only 安全負測、receipt hash、證據 metrics
- [x] T05 AE-P2-04：lane 切片、cached 重讀下降、每 CLI 範例＋錯誤碼、context hash／least privilege／分級
- [~] T06 P1 R11-M1/M2/M3 修復＋R-P1-01/03/05 非 Owner 部分＋installed 指紋 e2e／doctor／rollback／三地落差（R3-B1 AE-P1-03 補實作中）
- [x] T07 四轉換點維持（OPA shadow、Cedar 不裝、AIKD facts-only M／判定 S、Hermes 只提案）＋Wave 5 排除
- [~] T08 P2 CLI 接線、文件、freeze-before-review（round3 修正後重新 freeze）
- [~] T09 terminal 全量 pytest＋P2 負／正測＋installed e2e；第二席 delta 外審 LOOP 至 PASS/blocking=0（round1/2/3 REJECT，修正續跑）
- [ ] T10 收斂封存：五條件、additive commit＋tag、release zip、restore drill、local readback、殘餘同步、CLOSEOUT-REPORT
- [ ] T11 條件式推送尾段（Owner 2026-12-29 預授權）：四前置全過才非強制推送 P1＋P2 commit/tag＋遠端讀回；任一不符 HOLD
- [ ] T12 UAC 一次提權尾段（Owner 2026-12-29）：最終 subject 重驗信任根包、封存後單次 UAC；Owner 不在場即封存續掛；提權後 admin receipt＋ACL readback＋負測
- [ ] T13 Orca V5 不做；direct harness 正式化關閉／改登記 R-P1-03
- [ ] T14 TASKS.tsv 即時同步實物狀態；結案前帳本與實物機械對帳
