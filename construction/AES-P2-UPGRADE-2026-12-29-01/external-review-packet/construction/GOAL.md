# GOAL — AES P2 升級修補施工（PRIVATE-ENOUGH v3 · additive）

- **Goal ID**: `AES-P2-UPGRADE-2026-12-29-01`
- **Owner authority**: 使用者本次直接指令（全量、不切片、不因成本縮小；WP-PEV3-06/07 已於 P1 完成，不重做）＋ Owner 2026-12-29 範圍增補（條件式推送預授權、UAC 一次提權尾段、Orca V5 不做並以 direct harness 正式化關閉/改登記 R-P1-03、TASKS 即時同步與結案前機械對帳）。
- **Baseline**: P1 converged `v1.1.2-p1-20261228-converged` @ `ac27769d434d0643c011f9d39d3cf1866b43a73a`；P1 closeout v2；936 passed / 0 failed / 5 skipped；五條件全 met；不外改 P0/P1 封存 bytes。
- **Claim ceiling**: `TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`；`public_release=false`。
- **Owner gates / 不做**: 不公開發布／不宣稱 public_release、不開 Orca GUI（V5 不做）、不切 active routing/authority、不做 workspace 衛生搬移、不 StoryForge 商業化、不代簽 owner_acceptance、不新增第四 runtime/daemon/第二帳本、不把模型評測當 formal qualification、Wave 5 eval 留後段。**Owner 2026-12-29 增補**：遠端推送僅在條件式預授權全數滿足時可執行（五條件全 met＋外審 PASS/blocking=0＋secret-scan 全樹乾淨＋remote facts 查明 visibility/owner/分支；任一不符自動不推續掛 HOLD；private 推送不宣稱 public_release）；UAC 僅限 P2 最終 subject 封存後依重新預驗信任根包執行一次尾段提權（Owner 不在場即封存續掛殘餘、不停工等授權；提權後 admin receipt＋ACL readback＋負測入帳）。

## 範圍（全量）

1. **T00 範圍對帳＋AE-P1-01..06 證據核對**：Wave 1（證據失效傳播／收據複用／兩段式 gate）、Wave 2（封閉生成／同族熔斷／嚴重度地板／fuzz）、BudgetLedger reserve/charge；逐項以現行 code/test/CLI/gate 證據核對，缺口補為本票 must-pass。
2. **T01 Wave 0**：入口真相單一指標、convergence baseline 欄位（wall/tool calls/blocking severity/reseal count+duration）、validator 預設唯讀不覆寫封存證據。
3. **T02 AE-P2-01 Wave 3**：雜務 lane 不升版本／不觸發全封；宣稱只由 gate 產生（手寫 RELEASED/ACCEPT＝未宣稱，無證據宣稱負測必紅）；finding 登記冊計數 exact compare、丟項無處置＝gate FAIL。
4. **T03 AE-P2-02**：先核 B 線驗證票結案證據，前提不足先補驗證；官方直連正式化、router 退備援、model∩provider∩harness∩policy 能力准入寫入 AES Tuned 包、reasoning 分級、paired eval、provider pin、rollback、獨立 review；**不切 active routing/authority**；裁決與證據落盤待 Owner 接受/拒絕，不把模型評測當 formal qualification。
5. **T04 AE-P2-03 U1／證據鏈**：真接通或正式承認 bridge 並標記（不得冒充 U1 HIT）；GET-only／無憑證／timeout／256KiB 大小上限／SSRF／redirect／allowlist 正負測；raw receipt+hash 入帳；證據目錄檔數、重複率、operator-fed 比例揭露；不借 bridge 繞 U1 或憑證。
6. **T05 AE-P2-04 lane 切片與範例**：lane 只帶任務切片、回傳精簡摘要、主代理不讀回全文、fork 切片化；cached 重讀量相對 440k baseline 下降量測；每 CLI 最小範例＋錯誤碼對照，猜格式翻原始碼次數=0；context hash/least-privilege；被 gate/runtime 載入者升 S/M，不得標 L。
7. **T06 P1 遺留非 Owner 門項**：R11-M1（major）/M2/M3 修復＋負測；R-P1-01/R-P1-03/R-P1-05 非 Owner 權限門部分完成（獨立 verifier 形狀、direct harness 正式化登記、2027-01-15 前關閉或續期入帳）；installed 指紋＝封存指紋安裝 e2e（doctor、rollback 演練、三地版本落差處置）。
8. **T07 四轉換點維持**：OPA 只 shadow 不 enforce；Cedar 不裝 runtime；AIKD facts-only M、供判定 S；Hermes 只提案不寫政策；跨點啟用停等 Owner 授權；Wave 5 eval 集明示排除留後段。
9. **T11 條件式推送尾段（Owner 2026-12-29 預授權）**：僅當五條件全 met＋第二席外審 PASS/blocking=0＋secret-scan 全樹乾淨＋remote facts（visibility/owner/分支）查明，才准非強制推送 P1＋P2 commit/tag 並遠端讀回對帳；任一不符自動不推續掛 HOLD；private 推送不宣稱 public_release。
10. **T12 UAC 一次提權尾段（Owner 2026-12-29 增補）**：依 P2 最終 subject 重新預驗信任根包；封存後彈一次 UAC 等 Owner 按；Owner 不在場就封存續掛殘餘、不停工等授權；提權成功後 admin receipt＋ACL readback＋負測入帳；不提權也可完整封存。
11. **T13 Orca V5 不做**：不開 Orca GUI；以 direct harness 正式化登記關閉／改登記 R-P1-03（不得冒充 Orca live）。
12. **T14 TASKS／帳本機械對帳**：TASKS.tsv 即時同步實物狀態；結案前殘餘帳、證據、pin、tag、zip、readback 逐項機械對帳。

## 停點（全數達成才停）

- 範圍逐項完成；負測必紅、正測必綠；terminal 全量 pytest 綠（不省）。
- 第二席 delta 外審 PASS 或 blocking=0：Claude Code 只經 OpenCode Go 跑 DeepSeek V4.1 Flash 1214 全釘版、唯讀直跑 CLI、brief 綁 v3 版本＋指紋；判定直落不經施工者轉述；標「未簽章外審/異 harness 複核」；REJECT 即 RCA 修補續 LOOP。
- 五條件機械對帳全 met。
- 本地 additive commit＋tag＋release zip＋還原演練＋local readback；殘餘帳同步；CLOSEOUT-REPORT。
- 僅五類例外可停：意圖矛盾、不可逆、真金錢支出、對外發布／花費、Owner 本人權限門。

## 五條件

1. 不假完成：每項 requirement→acceptance→entrypoint→executed_receipt→observed_outcome→verifier_verdict。
2. 真實測試綠：最終 subject bound 全量測試＋P2 負測＋installed e2e。
3. 可追溯可回滾：來源／需求／raw evidence／gate receipt；commit/tag/zip/restore drill/readback。
4. 殘餘誠實：append-only hash-chain 有效、到期／禁入 fail-closed，P1 殘餘同步。
5. 宣稱不超標：`TEST_ENV_ONLY`；`owner_acceptance=PENDING`；`private_deliverable_accepted=false`；`public_release=false`。
