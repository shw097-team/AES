# CKRS v0.5.0 公開 RFC Pilot：結果 RCA

## 1. 裁決與範圍

- Pilot verdict：**`COST_FAIL`**（未達預算門檻，品質亦未證明高於 Native）。
- 設計：4 個 formal-v2 dev split public-RFC 題（S1-02、S2-03、S3-02、S4-03）
  × 2 臂 × 1 repeat = 8 格；2 位 fresh-context 盲評。
- 有效性 gates 全部通過：8 格 exit 0/valid、CKRS 安裝樹匹配、無種子改寫、
  無 sandbox infrastructure 錯誤、runtime probe `ok=true`；所有複製的
  `auth.json` 已移除；usage audit 4/4 CKRS 命令含 CKRS marker、Native 0/4。
- 成本 gates 全失敗：
  - wall（activity）：CKRS 288.978s vs Native 167.184s = **1.7285×**（門檻 1.5×）
  - main tokens：731,234.25 vs 239,274 = **3.0561×**（門檻 2.0×）
  - aggregate tokens：751,980.75 vs 239,274 = **3.1428×**（門檻 2.0×）
- 品質 gates 未通過：
  - 平均每案總分（/32）：J1 CKRS 31.75 vs Native 32.0；J2 CKRS 31.5 vs Native 31.75。
  - task preferences（2 裁判 × 4 題）：CKRS 4 / Native 4 / tie 0。
  - required points covered：兩臂兩位裁判皆 17/17；critical errors：兩臂皆 0。

## 2. 分題結果

| Task | Stratum | Wall ratio | Main tokens ratio | 兩裁判偏好 | 解讀 |
|---|---|---:|---:|---|---|
| S1-02 | S1 normative_precision | 2.6421× | 8.461× | CKRS (2/2) | CKRS 規範邊界更細，但多輪工具代價極高 |
| S2-03 | S2 cross_document_synthesis | 3.4372× | 10.0695× | CKRS (2/2) | CKRS 補入更多跨文件限制，但 token 成本過高 |
| S3-02 | S3 false_premise_control | 2.1076× | 1.8911× | Native (2/2) | CKRS 僅聚焦 RFC 6749；Native 額外整合 PKCE／DPoP 等替代防護 |
| S4-03 | S4 engineering_application | 1.1551× | 2.0876× | Native (2/2) | CKRS 控制設計完整，但漏部分測試子項與 RFC 9700 SHOULD；Native 稍獲高分 |

## 3. 根因分析

### 3.1 Token 超支的主要驅動：工具回合數的累積輸入

| Task | CKRS tool calls | Native tool calls | CKRS input tokens | Native input tokens |
|---|---:|---:|---:|---:|
| S1-02 | 25 | 4 | 522,172 | 57,315 |
| S2-03 | 26 | 6 | 716,846 | 65,931 |
| S3-02 | 29 | 16 | 638,812 | 333,288 |
| S4-03 | 20 | 12 | 928,204 | 426,059 |

CKRS cell 的 main tokens 約 540k–982k，其中 cached input 佔絕大部分；
Native 在短題（S1/S2）只需 4–6 次工具呼叫、約 64k–74k tokens。
Codex 每一輪工具呼叫都會累積重送上下文，因此每多一次 search／ledger／
audit round-trip，成本近似疊加；v0.5 skill 把單題拆成多個 ledger／search／
audit 步驟（S1-02 交付 8 組 search ledger、25 個工具事件），在「短題 ×
小語料」上形成固定 orchestration overhead，遠超 Native 的直接讀取。

### 3.2 品質差距的來源

- S1-02、S2-03：CKRS 在規範強度、條件與限制的逐點區分更細，兩位裁判皆
  偏好 CKRS（CASE-06、CASE-03）。
- S3-02、S4-03：CKRS 忠實限縮在 RFC 6749 必要內容，Native 回答（CASE-07、
  CASE-08）補入 RFC 7636／9700／9449 的 public-client 替代防護與更完整的
  負面測試（unknown client、跨 client refresh、非對稱簽章失敗、日誌外洩），
  因此兩位裁判改偏好 Native。S4-03 的 CKRS 在 normative precision 與
  coverage 被扣分（J1 31/32、J2 30/32）。
- 兩臂於 required points 幾乎全滿分與 0 critical errors，顯示此 4 題對
  品質評分有天花板效應；「品質未勝出」主要來自 S3/S4 的取捨，而非嚴重錯誤。

### 3.3 與 v0.4.1 SUNF 結果的張力

- v0.4.1 在 SUNF-VNMCE 長文件／多維整理任務以 wall 1.30×、tokens 1.48×
  通過單題任務級 gate；v0.5 則在短 RFC 題組 cost fail。
- 這支持「不同任務型態需要不同 orchestration overhead」的判斷：單一題、
  單一來源、明確 sub-question 的任務應走極簡 O0／少量批次工具路徑；將
  v0.5 的重型 coverage closure 套在短題上會得不償失。

## 4. 對原目標的結論

- 依預先登記 gates，v0.5 **沒有**在極簡短 prompt 下以 ≤1.5× wall／≤2×
  tokens 勝過 Native；不能宣稱「整體研究表現全面勝出」。
- v0.4.1 的 SUNF 任務級 PASS 與 v0.5 的 RFC pilot COST_FAIL 並存，兩個
  主張適用不同任務範圍；不得互相掩蓋。
- v0.5 僅可保留為：local candidate、104 tests passed、review P0/P1 closed、
  install/LKG rollback passed、RFC pilot 方法與原始證據完整，但效能目標未達。

## 5. 建議的 v0.6（本次未實作，須另立目標與新 pre-registration）

1. **任務自適應 fast path**：短題／單一來源／單一問題直接 O0–O2，不啟動
   多 ledger、反覆 evidence-verify 或 strict audit；long/multi-source 才進
   v0.5 outcome closure。
2. **限制工具回合**：合併多個查詢成單一 `knowledge-search`／search 批次；
   預設更嚴格截取工具輸出（line slice／summary-only），避免每次回傳大段
   原文；為每題設 tool-call budget（例如 6–10 次）。
3. **保留精準度但壓縮**：維持 v0.5 的 MUST／SHOULD 強度與引文核對，但把
   audit／verify 變成單個批次 receipt；避免在簡單題目重複引用同一段落。
4. **補跨 RFC 延伸**：對 false-premise／engineering strata，加入明確的
   「必要原文 + 相關後續 RFC 替代防護」checklist（PKCE、DPoP、rotation、
   per-installation 例外、negative tests）。
5. **重測設計**：先預先登記新一輪 4-strata pilot（至少 2 repeats）與
   held-out split；沿用本次 runtime probe／infra-error gate，並修正盲化
   檔名（隱藏 `.ckrs/` 等工具目錄）以避免方法線索。

## 6. 限制與程序事件

- 本輪僅 4 題 dev split、1 repeat、單一模型供應鏈；非 held-out formal
  benchmark，不能外推所有研究任務。
- 盲評接近天花板（多數 4/4），裁判間差異小；仍存在主觀判準。
- 部分 CKRS 交付樹含 `.ckrs/` 工具記錄目錄（CASE-04、CASE-06），
  雖指示裁判只評內容，仍屬盲化限制。
- r1 為 pre-cell driver bug；r2 因 legacy elevated sandbox provisioning
  失敗污染而中止、未評分；r3 改走已驗證的 MXC sandbox 路徑
  （`prefer_mxc` + `windows_sandbox_service`）並加
  runtime probe 與 infrastructure-error gate 後執行。
- 執行後 `aggregate_rfc_results.py` 在統計 critical errors 時有一個 KeyError
  打字錯誤；修正僅套用在隔離的 post-run 聚合副本，未改動任何原始 cell、
  judges 或 protocol manifest 所列檔案。
- 邏輯 `cwd`/`CODEX_HOME` 隔離不是 OS 安全邊界；憑證複本已在執行後移除。
