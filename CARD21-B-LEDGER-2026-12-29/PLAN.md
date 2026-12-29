# PLAN — 卡21 入帳收尾（JIT + HARNESS + LOOP + 動態 DAG）

## P0 凍結與證據前置

1. 建立 GOAL/PLAN/TASKS/TASK-LIST（本檔）；原生 goal 無 token budget。
2. 落盤 `INPUT-FREEZE.json`：CENSUS TSV/JSONL、ENTRY-INPUT、SPOTCHECK 的 SHA-256、211 row ID 集合雜湊、逐列原處置。
3. 落盤 `ROLLBACK-SNAPSHOT/` 與 `ROLLBACK-SNAPSHOT.json`：入帳前目標檔位元副本與 digest。
4. 落盤 `WRITE-SET-DECLARATION.json` 與卡30/31 只讀 subject 指紋對帳（開工／結束）。
5. 落盤冪等重跑規則 `IDEMPOTENCY-RULES.json`、`DEDUP-KEYS.tsv`，實跑一次重跑演練。

## P1 211 列入帳承接

1. 規則表 `DECISION-RULES.json`：真相軸較嚴、處置軸 PATCH>RESIDUAL>MAKER；真門／不做／退役邊界不改判，疑義殘餘另計不入 211。
2. (1b) 12 列抽核不一致逐列裁定；擴大抽核（補列 9、冒充 22、真門邊界全查、其餘分層）；預登記門檻 5%，未超即不桶全量重判。
3. 安裝刷新收據逐列核銷：已修列 superseded-by-refresh；未修照處置。stale duplicate CKRS 退役列按實況核銷；未執行且本票不刪 cache 者轉殘餘＋觸發。
4. 產出 `211-ROW-MAP.tsv/jsonl`：逐列 before→after、bucket、rule_id、carrier、reason、decision_ref、evidence_refs。
5. 76（或 1b 後等價）明示不入帳列逐列登記理由／決策參照／退役依據；參照逐一驗存在。
6. RESIDUAL 59 列逐列 dedup／既有殘餘交叉參照，寫入 AES 殘餘帳（本票 additive hash-chain，舊簽章帳 bytes 不動）；R1-A1~A6、R-FLEET-02~06 逐筆給去向。
7. OWNER_TRUE_GATE 7 列合併一份 Owner 呈請包（只備不按）＋送達證據；MAKER 67 列建輸入佇列（dedup／相依／優先序／觸發／到期／後果）。
8. 三佇列建現存載體＋消費者讀回筆數與佇列雜湊簽收；schema validator 掃禁用填充詞。
9. 冒充 22 列宣稱降級傳播；落盤掃描清單與降級後位置 grep 收據。

## P1b PATCH_BASE 與條件升級列

1. 兩列 `HCS-S6-012/040` 同根因：政策 facts 加 `visibility/remote_owner/audience`，fail-closed；呼叫端自填不採信。
2. HCS-S6-046 偽造驗證：消費者清單 grep、真閘程式＋真設定＋生產形狀收據、偽造變體全套（自簽／重放／改 subject／改雜湊／過期／錯 issuer）＋正控制；第二席獨立另攻一次。若真下游接受即升級 PATCH_BASE 同票修補。
3. 負測矩陣：兩入口點 × push 變體（branch/tag/force/merge/release）× visibility（public/private/unknown/缺值），含自填 private＋實查 public 偽造例。
4. Mutation 還原 patch 負測轉紅；delta 重驗；安裝面 runtime 指紋；新 session smoke；外審複核。
5. 修畢兩列（及條件升級列）同一收據結案，發 subject 變更收據入共用收據帳；通知卡30/31 delta 重驗（只加訊息／收據，不改其自有目錄）。

## P2 watcher、清舊登記、機械 gate

1. T11 推送／T12 UAC 常設條件授權監看：指名機制與 ID、enabled 讀回、首次真實排程 tick 心跳、心跳中斷 fail-closed、到期與 subject 變更各驗一次；登入共用 watcher 登記面、與卡30 去重對帳一筆；不跳 UAC、不推送、不公開。
2. 清舊登記：R-P1-02 依 Orca V5 不做定案改登記；MODEL-CHAIN-DECISION 回寫接受狀態（active routing 不切）；P1 證據舊快照加 superseded 指標指向 P2／卡21 現行真相。
3. 基線 patch 規則機械強制：新增 gate＋負測（守凍結基線、假完成防線），與卡30 policy_runtime 邊界明文對帳。

## P3 驗收與封存

1. 修補後全量 pytest 綠；15F 逐筆處置登記（未綠修到綠或明示降級與殘餘，不借封存全綠）。
2. 第二席 fresh-context 從原始凍結清單獨立重跑 211 exact compare。
3. 入帳後第二席以帳本查詢（非讀報告）重算每桶筆數與 ID 集合。
4. 整票第二席 fresh-context 複核 blocking=0，五條件由複核席判；same-model bounded 明標。
5. 結案前卡30/31 期間變更／衝突列對帳；封存讀回還原演練；HANDOFF／CLOSEOUT／白話報告落盤即停。

