# PACK01 · 原意、成果與非目標（CKRS-V060-NATIVE-ORCHESTRATION）

## 原意 ledger（逐輪，不升格推論）
- `U01` [explicit] 整合本篇對話產出的全部評估、分析、鑑定、規劃，對 CKRS 進行完整升級。
- `U02` [explicit] 讓每次只要啟用 CKRS 都必須讓 Codex 以 GOAL、EXECPLAN、原生多子代理並行協作執行研究任務；極簡短 Prompt 下整體研究能力、表現與品質全面勝過 Codex 原生研究能力，成本第一階段不必優於原生。
- `U03` [explicit] 第一目標達成後，在保持品質前提下，把時間與 TOKEN 成本盡可能收斂到原生 2–4 倍內（最佳期待，不強求）。
- `U04` [explicit] 先以 CKRS + Blueprint Compiler 編制並自檢 AMBP；再用 PA-ASES FDE Stack 實作；最後完成實作→實跑/檢測/審查/RCA/修補/回歸/驗收，並推送成果到目標 REPO。
- `U05` [explicit] 必須先用原生 Goal、輕薄 ExecPlan、任務清單分工，避免重複內容、約束與治理，降低常駐上下文與不必要的驗證。
- `V01` [inferred] v0.5 public-RFC pilot 為 COST_FAIL：wall 1.7285×、main tokens 3.0561×、aggregate 3.1428×，品質 gates 亦未過（J1 31.75 vs 32.0；J2 31.5 vs 31.75；偏好 4–4）；不可宣稱勝過 Native。
- `V02` [inferred] 成本主因是短題 20–29 次工具回合造成累積上下文重送；品質差距主因是 S3/S4 跨文件替代防護與 negative tests 不足。
- `V03` [inferred] v0.5 缺原生 Goal/ExecPlan/subagent receipt 閉環；native-plan 僅為 prompt builder；multi_agent_default 設定未接 runtime；search/jit-advance/closeout 缺少批次命令。

## 非目標

- 不新建第二 scheduler、Agent Runtime/OS、Goal tracker、RAG 平台或通用 eval 平台。
- 不改寫 main、已發布 tag、v0.5 凍結證據或 v0.3/v0.4.1 歷史證據。
- 未执行新 pre-registered held-out A/B 前，不宣稱 v0.6 全面勝過 Native 或成本已達 2–4×。
- 不將 Python fixture worker 冒充 Native subagent，不將 heuristic report-audit 冒充語意真值。
