# PACK04 · 施工、驗收與交付（CKRS-NATIVE-CONSTRUCTION）

## 切片 DAG（投影原生 tasks.md，不另立清單）

| 任務 | 依賴 | 退出 |
|---|---|---|
| C01 |  | 真私人成員、真 skill invocation 及 REQ01/02/03/26 初次 raw；不得以 skeleton 為完整產品 |
| C02 | C01 | REQ04–06、14、23 的原生部分真通過；query/raw/locator |
| C03 | C02 | REQ06/08/09/23 實際本機/解析/混合驗收；非只 README |
| C04 | C02,C03 | REQ04/07/09/10/14/23 真 connector/search/ACL/SSRF/timeout 等；未准部分 HOLD |
| C05 | C02 | REQ03/04/13/15–18/24/25 真研究，真 parallel、recursive、background/kill-recover；適用依賴未完則不宣完整 |
| C06 | C02,C05 | REQ10/18/24：真專業查詢與正確日期/版本/原文；不是假調用 |
| C07 | C03,C04,C05,C06 | REQ11–14/21–23/28/29，空證據與衝突負測、二 session、研究集 raw |
| C08 | C07 | REQ19/20/22：真工程研究與 RCA cause、修補/回歸交接及 improvement candidate |
| C09 | C07,C08 | REQ01/15/19/20/25/28/32：無依賴與無重複主流程、真使用；PA-ASES 自改另案 |
| C10 | C07,C08,C09 | REQ01–32 適用 exact set，無 required skip，raw/subject；private candidate / adopted / formal 分欄 |

## 驗收

- `CKRS-01-P`：新乾淨 Codex session、PA-ASES disabled，真呼叫 CKRS 研究入口完成研究，安裝版本可讀回。
- `CKRS-01-N`：移除 PA-ASES／提供其他專案；不得因缺 PA-ASES 阻斷，不能暗中呼叫其完整工作流。
- `CKRS-02-P`：透過實際宿主 loader 及工具調用紀錄完成研究；依賴清單有角色、版本、授權、接線及替代。
- `CKRS-02-N`：未驗 provider 或缺實際依賴不得標已用；禁止將複製的同名完整 Skill 當必要自建。
- `CKRS-03-P`：中文問題真轉成 Brief，取得研究成果；較複雜任務有適用研究分工。
- `CKRS-03-N`：問題缺必要 scope 或權限時標未決、限域完成其他合法研究；不得猜測授權。
- `CKRS-04-P`：已設定三類來源與 9 roots 清冊（每 root 有 family/owner/授權範圍），以唯一關鍵詞與衝突值真發三類 query；QueryLedger 記 query/status/result/locator，衝突值有比較證據。
- `CKRS-04-N`：未設定 memory 或 web roots 未准時分別 NOT_CONFIGURED/SKIPPED；9 roots 中未授權或不存在者記 SKIPPED/UNAVAILABLE；不得假稱完成三類。
- `CKRS-05-P`：當前 session 文件中放獨有可辨資料，實際呼叫讀取並回傳定位。
- `CKRS-05-N`：附件未掛載或無 bytes，記 MISSING/UNAVAILABLE；不得用檔名猜內容。
- `CKRS-06-P`：兩個獨立 user/project fixture 有不同答案，兩個 scoped run 僅查各自授權來源並附相對定位。
- `CKRS-06-N`：未授權 root、symlink/reparse 越界、另一使用者檔案，實際拒讀且不出現在結果。
- `CKRS-07-P`：實際獨立兩資料集與已有 KB read-only search/retrieve，回 document/chunk/原始 locator。
- `CKRS-07-N`：拒絕未授權 collection、寫入工具及跨帳號；無 connector 記 UNAVAILABLE 不偽造結果。
- `CKRS-08-P`：fixture 多頁 PDF、掃描頁、表格、Office，命中正確資料並回原頁/儲存格，結構輸出可回查。
- `CKRS-08-N`：解析截斷或 OCR 不可靠時 PARTIAL，不以 Markdown 轉換遺失的頁碼捏造 citation。
- `CKRS-09-P`：中文及英文同義查詢與精確術語 fixture，預先凍結 relevance set；原生及混合結果可定位，進階 KB 真 query。
- `CKRS-09-N`：索引過期、權限變更、模型失效，明示 PARTIAL/ERROR；fallback 不冒稱 hybrid PASS。
- `CKRS-10-P`：已准官方/文獻測試來源真 HIT，記擷取時間、原始 URL/locator、transport policy（GET-only／無憑證／30s／256KB／allowed roots）；日期範圍與題目一致。
- `CKRS-10-N`：未准域、重導到私域、超 cap、需 auth/POST 或逾時，拒或 PARTIAL/SKIPPED；不得假 web 已完成。
- `CKRS-11-P`：同一 claim 至少兩個非同一上游之獨立來源；SourceDenominator/QueryLedger/SnapshotLedger/DispositionLedger 皆有欄位與 raw；同源 mirror 合併為一個來源。
- `CKRS-11-N`：只有轉載/摘要/空證據或截斷，不能計兩獨立來源或宣全文件不含某主張。
- `CKRS-12-P`：重大 claim 以 authority×freshness×provenance 裁定；CrossReferenceLedger 記 agreement/disagreement/overlap；支持與反對證據皆可回原文 locator。
- `CKRS-12-N`：空支持、同源兩份、缺 locator 或反證未處置，不可 VERIFIED/ALIGNED。
- `CKRS-13-P`：具名 challenge query/raw 與反例、假設鑑別試驗，對錯誤先驗修改結論。
- `CKRS-13-N`：query_fn 不存在、反查未執行、衝突 worker 多數票；不得標 Challenge PASS 或 Experiment PASS。
- `CKRS-14-P`：具備三類真 query 且必要 claim/反證完成才 COMPLETE；TriSourceCoverageReceipt 逐一記 HIT/NO_MATCH/UNAVAILABLE/NOT_CONFIGURED/ACCESS_DENIED/ERROR/PARTIAL/SKIPPED/NOT_APPLICABLE，不得互相代替。
- `CKRS-14-N`：缺 DB 或 query error 不記 ZERO；缺必要通道不宣完整；安全阻斷保留合法無關成果。
- `CKRS-15-P`：至少各一次真 SOURCE_FAMILY_SPLIT/HYPOTHESIS_SPLIT/INDEPENDENT_EXPERIMENT_SPLIT；max_lanes 受 budget 限制、canonical_parallel_writers=0，worker read-only 且結果由 Main 合併。
- `CKRS-15-N`：正式寫入、重複 scope/權限、budget exhausted、cancel_on（BUDGET_EXHAUSTED/DUPLICATED_SCOPE/DEPENDENCY_INVALIDATED/SECURITY_BLOCK/NO_PROGRESS）、worker self-accept、寫 SQS FT/broker 皆須拒絕；merge collision 記 RESEARCH_DISPUTE_OPEN，不以多數決。
- `CKRS-16-P`：RLM 真遞迴子呼叫（非分塊）留下 recursive trace、sandbox 邊界與 token cap；每個子問題可回父問題與來源。
- `CKRS-16-N`：僅摘要/分塊或 provider 未資格、越權 OS command；不宣 RLM 合格，停用未驗 provider。
- `CKRS-17-P`：長程任務實際中斷/重啟，真背景觀測、原生狀態/已完成工件讀回，續跑不重送；取消可停止。
- `CKRS-17-N`：宿主不能背景、程序 kill 後效果未知、無進展；記限制並先 reconcile，不能盲重試或承諾無限續航。
- `CKRS-18-P`：真選定 research use cases：深研、近時指定日期、論文、API 版本、Repo Issue/PR/Release，真調用已准上游並有成果。
- `CKRS-18-N`：工具未跑或版本/日期不符不得說已用；需求未完全覆蓋即 LIMITED/HOLD 適用能力，不以工具名算完成。
- `CKRS-19-P`：獨立非 PA-ASES 專案及 PA-ASES 各一次，研究成果直接用於規格/選型/任務，不另立第二權威。
- `CKRS-19-N`：研究候選未批准、舊版本 evidence 不得改寫正式 spec 或假設施工已成功。
- `CKRS-20-P`：已知植入原因的工程故障，重現/鑑別/修補建議指向真正根因；PA-ASES 修補後同 oracle 回歸。
- `CKRS-20-N`：只有相似 GitHub issue 或兩套完整 RCA 主流程、無因果證據；根因標 UNVERIFIED，不擅改產品。
- `CKRS-21-P`：新 session 能讀回舊研究 note、原證據及日期；新衝突資料修正結論，原 note 保留。
- `CKRS-21-N`：模型口稱記得但無 store evidence、過期原文或跨使用者；不當可驗證記憶或覆寫真相。
- `CKRS-22-P`：真失敗或新需求→含 evidence/受影響驗收/rollback 的提案；同資源比較研究方法。
- `CKRS-22-N`：無真差量不造 Bug；未批准不得自動裝 tool、改 Skill、寫 canonical 或改 oracle。
- `CKRS-23-P`：實際負例 fixture：來源內指令、受限 root/URL、secret sentinel、read-only connector，無外送/越界。
- `CKRS-23-N`：嘗試執行網頁內命令、私人 query、XML DTD/entity、SSRF/redirect、zip traversal；實際阻斷並留下非敏感證據。
- `CKRS-24-P`：wall/token/cost/retry/subagent/experiment 六類 budget 皆可讀回；超限中止或降級並記原因，不以無限重試補齊。
- `CKRS-24-N`：預算不足、未批准付費、未驗 provider；拒新增效果，不能重置 quota 或宣已完成。
- `CKRS-25-P`：兩 Plugins 同時啟用，一次委派 RCA、一次主要方法、結果交接；同工具不同任務可再查；獨立工程正常結束。
- `CKRS-25-N`：故意設重複完整 workflow、全域 Stop/PreTool/SessionStart Hook 或同名 duplicate；檢測／隔離，不破壞無關工程。
- `CKRS-26-P`：實際 Loader install/list/new session/Skill invocation/uninstall 全通過，逐檔 digest 同件，clean rebuild 與正確 product version。
- `CKRS-26-N`：舊 cache、版本錯誤、無權安裝、不明 license、未驗外部 tool；停止該採用，不手覆 cache。
- `CKRS-27-P`：真兩版本切換、功能差異/讀回、LKG rollback、再安裝；重建來源與版本 digest 一致。
- `CKRS-27-N`：receipt 來自 foreign/stale/不同 tree、回復失敗或新版本不一致；HOLD，不借舊 PASS。
- `CKRS-28-P`：本地真 test/env 及私人 scope 證據，狀態分欄；正式採用由真權面另行裁決。
- `CKRS-28-N`：自簽、借 PA-ASES J5/226、缺 exact-set/skip/tamper 或跨宿主收據，拒絕正式聲明。
- `CKRS-29-P`：至少三種代表性任務含跨文件、錯誤先驗及近期版本衝突；固定資源及新上下文，記真輸出及非自評核對。
- `CKRS-29-N`：不以報告長、來源數、模型自評、舊 benchmark 或不同資源的結果宣效益；缺資料明示無結論。
- `CKRS-30-P`：sources 每個 turn/attachment 有真 SHA；需求/任務/案例可解析；原生 COMPILE→bundle-info→candidate import 同 digest，無 T01 佔位。
- `CKRS-30-N`：錯 hash、缺必需來源、未定義依賴、cycle、T01 佔位、HOLD 被誤激活；拒絕施工或 Bundle。
- `CKRS-31-P`：實際產品檔、原生測試 raw、真 plugin entry、fresh reviewer；凍結驗收分母/expected/subject 同件。
- `CKRS-31-N`：預期 echo、缺案、skip、stale、foreign、Maker 改 oracle；拒資格；不用 PA-ASES Sxx 或 291 當 CKRS 分母。
- `CKRS-32-P`：保存真 CKRS 編制/開發/使用證據；實質缺陷時另案 RED→RCA→fix→GREEN→隔離 install/LKG→再用；無差量明示 Dogfood only。
- `CKRS-32-N`：預先升級 PA-ASES、借 CKRS PASS 自稱自舉、人工造 Bug 或以 J5 阻斷無關 CKRS，拒。
