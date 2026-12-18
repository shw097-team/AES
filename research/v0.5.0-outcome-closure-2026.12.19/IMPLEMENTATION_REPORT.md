# CKRS v0.5.0 Outcome-Driven Closure — 施工與驗證報告

日期：2026-12-19（Asia/Taipei）  
分支：`feat/ckrs-v0.5-outcome-closure-2026-12-19`  
產品 commit：`d54ab3b6bb69684e973498ca2c909b4fc4caf596`  
Plugin tree SHA-256：`cd64938f76e484c4585b9b1f2d41a2864efcbc476d4dd3b70ac1887d727ae778`  
狀態：**V0.5.0_CANDIDATE / REGRESSION_GREEN / REVIEW_CLOSED / MODEL_AB_NOT_RUN**

> v0.5 建基於 v0.4.1 SUNF-VNMCE 任務級 A/B 通過證據；v0.5 本身尚未做模型 A/B，
> 不可把 v0.4.1 成績當成 v0.5 成績，也不宣稱 v0.5 已勝出或正式發布。

## 1. 為何升級 v0.5

v0.4.1 SUNF-VNMCE A/B：盲評 CKRS 122/256 vs Native 113/256；wall 1.3027×、
main tokens 1.4834×、aggregate tokens 1.5537×；critical errors 0；兩評審
首選皆 CKRS。盲評仍指出：

- CKRS r2 覆蓋較窄，漏讀部分 40 項 RCA、LB/EB、後續 E12 路線等；
- CASE-02 密度高、工具流程敘述偏重；
- evidence-verify 僅覆蓋 material claims，其餘引文靠人工核對；
- 個別編號口徑張力（如 EB16? vs EB01–14）。

因此 v0.5 最小新增 **report-audit + coverage obligations**，用可重現的
維度／定位／來源覆蓋檢查把缺口送回 JIT O4/O1b/O3b 再讀，不新增重型平台。

## 2. 實作變更

- **`brief` OutcomeContract**
  - 新增 `coverage_obligations`：requested_dimensions、來源 inventory 要求、
    後續/反證要求、`audit_thresholds`（min_locators、min_distinct_source_files、
    min_source_coverage_ratio、strict_coverage_recommended）。
  - quick/single-line 保持 lean/advisory；long/multi-source 建議 strict。
  - completion criteria 加入 report-audit 步驟。
- **`report-audit` CLI（新 runtime 模組 `audit.py`）**
  - 檢查 requested dimensions 是否以標題／清單／粗體／表格／段落標籤實質出現。
  - 統計多種定位格式（`file:path:line`、`《alias》:line`、`L123`、`第N行`）。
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
  安裝 `0.5.0`；installed tree 與來源同為 `030d2873...165cfb`。
- 私人候選交付包 `ckrs-0.5.0-skills-plugin.zip`：48 files、207,160 bytes、
  SHA-256 `69113b831dc95256fc09e567ce0db30d50021827a13daec2371c5e55eb4b9136`；
  私人安裝 / LKG `0.4.1` rollback 讀回通過。

## 6. 未證與下一步

- **v0.5 模型 A/B 未執行**：先前 Owner 的 payload 外送授權是針對 v0.4.1
  A/B；v0.5 若要再送 HQMCF 至外部模型，需另行明確確認。
- 未正式發布；v0.3.0 tag、v0.4.1 證據、凍結 v2 evidence 均不改。
- v0.5 目前只能宣稱：local candidate、104 tests passed、review P0/P1 關閉、
  交付與安裝 rollback 通過；不能宣稱 v0.5 品質勝過 Native。
