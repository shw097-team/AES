# CKRS v0.5.0 Outcome-Driven Closure — 施工與驗證報告

日期：2026-12-19（Asia/Taipei）  
分支：`feat/ckrs-v0.5-outcome-closure-2026-12-19`  
產品 commit：`d54ab3b6bb69684e973498ca2c909b4fc4caf596`  
Pilot 執行時 branch HEAD：`2e682754d7a6c983b83853c46d145f41552ea034`  
Plugin tree SHA-256：`cd64938f76e484c4585b9b1f2d41a2864efcbc476d4dd3b70ac1887d727ae778`  
狀態：**V0.5.0_CANDIDATE / REGRESSION_GREEN / REVIEW_CLOSED /
RFC_PILOT_COST_FAIL（原效能目標未達）**

> v0.5 建基於 v0.4.1 SUNF-VNMCE 任務級 A/B 通過證據；v0.5 本身已執行
> 4 題公開 RFC dev pilot，結果為 `COST_FAIL`，不可把 v0.4.1 成績當成
> v0.5 成績，也不宣稱 v0.5 已全面勝出或正式發布。

## 1. 為何升級 v0.5

v0.4.1 SUNF-VNMCE A/B：盲評 CKRS 122/256 vs Native 113/256；wall 1.3027×、
main tokens 1.4834×、aggregate tokens 1.5537×；critical errors 0；兩評審
首選皆 CKRS。盲評仍指出：

- CKRS r2 覆蓋較窄，漏讀部分 40 項 RCA、LB/EB、後續 E12 路線等；
- CASE-02 密度高、工具流程敘述偏重；
- evidence-verify 僅覆蓋 material claims，其餘引文靠人工核對；
- 個別編號口徑張力（如 EB16? vs EB01–14）。

因此 v0.5 最小新增 **report-audit + coverage obligations**，用可重現的
維度／定位／來源覆蓋檢查把缺口送回 JIT O4/O1b/O3b 再讀。

## 2. 實作變更

- **`brief` OutcomeContract**
  - 新增 `coverage_obligations`：requested_dimensions、來源 inventory 要求、
    後續/反證要求、`audit_thresholds`（min_locators、min_distinct_source_files、
    min_source_coverage_ratio、strict_coverage_recommended）。
  - quick/single-line 保持 lean/advisory；long/multi-source 建議 strict。
  - completion criteria 加入 report-audit 步驟。
- **`report-audit` CLI（新 runtime 模組 `audit.py`）**
  - 檢查 requested dimensions 是否以標題／清單／粗體／表格／段落標籤實質出現。
  - 統計多種定位格式（`file:path:line`、`《alias》:line`、`L123`、第N行）。
  - 以 distinct locator 計數避免重複充數；strict 模式要求至少一個有效
    explicit file locator。
  - 掃描來源 inventory，計算 referenced source files / coverage ratio；
    對 `file:line` 驗證存在性、行號範圍、路徑安全與 reparse 邊界。
  - strict 模式 fail-closed：缺 `--source-root`、掃描不完整、維度缺失、
    locator/source coverage 不足、invalid file locator 均報錯。
  - `--out` 寫完整 `report-audit.json`，stdout 只回短 receipt。
- **Skill**：最終前跑 report-audit；只有
  `outcome_contract.coverage_obligations.audit_thresholds.strict_coverage_recommended`
  為真或使用者要求時加 `--strict-coverage`；將審計錯誤視為 O4 gap 並觸發
  O1b/O3b 再讀，O8 前重跑；主報告避免 CLI/tool 敘述。
- **版本／文件**：plugin 0.5.0、README 與 OpenSpec `outcome-closure-v050`。

## 3. 測試與校準

- v0.4.1 基線：101 passed。
- v0.5 最終回歸：**104 passed**（新增 3 個 report-audit 正負測），於
  commit `50792c6...` 執行；raw log SHA-256
  `264ef8fa0923ce835df748867522c9922ed8320255136ef87094f1d0f20381c6`。
- 新測試涵蓋：
  - brief coverage obligations + strict audit 通過
  - 缺維度、低 locator、低來源覆蓋、缺檔／越界行、traversal/absolute
    locator、重複 locator、缺 source-root strict、非法 threshold、純段落標籤、
    無實質維度（incidental mention）
- 對 v0.4.1 四份報告的校準（不修改報告）：
  - CASE-02（CKRS r1）strict audit PASS：9/9 dims、distinct 296、valid file refs 3、source 12/47。
  - CASE-01（CKRS r2）FAIL：source 4/47（0.0851）+ 無有效 explicit file locator。
  - CASE-03（Native r2）FAIL：source 8/47（0.1702）+ 無有效 explicit file locator。
  - CASE-04（Native r1）FAIL：無有效 explicit file locator（source 17/47）。
  說明：strict audit 捕獲 r2 覆蓋弱點，且嚴格要求可使用 `file:line` 回查；
  它是 heuristic，不是語意真值裁判。

## 4. 獨立 review

- 第一輪 fresh-context review：無 P0；5 項 P1（unsafe locator 靜默跳過、
  重複/未驗證 locator 繞過、strict 缺 source-root/掃描錯誤、reparse 前
  檢查、Skill 無條件 strict）與多項 P2。
- 修補後回歸 review：**原五項 P1 全部關閉、無新 P0/P1**。
- 第二輪剩餘 P2：Skill 欄位路徑、純段落維度標籤已再修補；未驗證 shorthand
  仍可充實 distinct locator、filename range 尾行/重名 basename 屬 heuristic
  殘餘，已明列限制。

## 5. AMBP 與交付

- Blueprint Compiler v1：`CKRS-V050-OUTCOME-CLOSURE` /
  `2026.12.19-ckrs-v050-1`，bundle digest
  `0901a1a64d50e4472f71df797116f9df65c3fc5b3efeb22f8308d6b389497e44`；
  四 PACK + dag.tsv + discovery 自檢通過；`pa_ases import --candidate` 已匯入 `ambp/`。
- 官方隔離 CODEX_HOME 使用 `codex plugin marketplace add` + `plugin add`
  安裝 `0.5.0`；installed tree 與來源同為
  `cd64938f76e484c4585b9b1f2d41a2864efcbc476d4dd3b70ac1887d727ae778`。
- 私人候選交付包 `ckrs-0.5.0-skills-plugin.zip`：48 files、207,160 bytes、
  SHA-256 `69113b831dc95256fc09e567ce0db30d50021827a13daec2371c5e55eb4b9136`；
  私人安裝 / LKG `0.4.1` rollback 讀回通過。

## 6. 公開 RFC dev pilot（r3，2026-12-19）

- 設計：既有 formal-v2 dev split 4 題（S1-02、S2-03、S3-02、S4-03）
  × 2 臂 × 1 repeat = 8 格；公開 RFC 6749/7636/9449/9700 語料，未送 HQMCF。
- 有效性：8/8 valid、exit 0、無種子改寫、安裝樹匹配、無 sandbox
  infrastructure 錯誤、runtime probe `ok=true`、auth 已移除；usage audit
  CKRS command marker 4/4、Native 0/4。
- 成本：
  - wall（activity）：CKRS 288.978s vs Native 167.184s = **1.7285×**（>1.5×）
  - main tokens：731,234 vs 239,274 = **3.0561×**（>2×）
  - aggregate tokens：751,981 vs 239,274 = **3.1428×**（>2×）
- 品質（2 位 fresh-context 盲評）：
  - 平均每案 /32：J1 CKRS 31.75 vs Native 32.0；J2 CKRS 31.5 vs Native 31.75。
  - preferences：S1-02、S2-03 兩裁判皆偏好 CKRS；S3-02、S4-03 兩裁判
    皆偏好 Native；合計 4/4，critical errors 0/0，required points 17/17。
- **Verdict：`COST_FAIL`。** 詳細分題、根因與 v0.6 建議見
  `ab_rfc_pilot_2026-12-19/results/RCA_RESULT_V05.md`。
- 根因摘要：CKRS skill 在短題產生 20–29 次工具呼叫（Native 4–16 次），
  累積上下文使 main tokens 達 540k–982k（Native 64k–471k）；S3/S4 另暴露
  跨 RFC 替代防護與 negative-test 覆蓋不如 Native。

## 7. 未證與下一步

- **v0.5 未達原效能目標**：不能在 ≤1.5× wall／≤2× tokens 宣稱勝過 Native；
  未正式發布；v0.3.0 tag、v0.4.1 證據、凍結 v2 evidence 均不改。
- v0.5 可保留為 local candidate（104 tests passed、review closed、
  package/install/rollback passed、pilot 方法與原始證據完整），但不能作為
  預設掛載優於 Native 的證明。
- v0.6 建議（未實作）：短題 O0–O2 fast path、合併 search/ledger、
  設工具回合預算、裁剪工具輸出、保留規範強度但避免重讀，並補跨 RFC
  false-premise／engineering checklist；新一輪需另立 pre-registration。
- 程序事件：r1 在 cell 前因 driver bug 中止；r2 因 legacy elevated sandbox
  provisioning 間歇失敗污染而中止（未評分）；r3 改走 `prefer_mxc` +
  `windows_sandbox_service` 並加 runtime probe／infra-error gate。
  post-run 聚合器有一個統計 lookup bug，僅修正於隔離副本，原始資料未改。
