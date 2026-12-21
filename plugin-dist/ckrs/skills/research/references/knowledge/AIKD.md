# AIKD — AI Knowledge Distillation reference contract（R2-P8 candidate; PLANNED runtime）

> 本檔是 AES-CKRS candidate 的 AIKD capability pack 契約參考；未經實作／驗收前只可 technical preview／partial，不得宣稱完整替換或 runtime PASS_TESTED。

## 邊界
- 保留 AIKD 歷史 model/persona 邊界與 consent；未經 Owner 授權不得刪除、訓練或模仿人格。
- source coverage / semantic coverage / body coverage 三分母分開；不得以 row/capsule 計數冒充正文全量。
- 缺關鍵材料或 OPEN critical TT 時只可 `PARTIAL` / `HOLD` / `FAIL_REPLACEMENT`。

## 必要契約
1. **DOC-00 術語考古**：原文術語、原動機、工程映射分離；同名異義／rename map／決策 evolution graph；不跨版本偷改語義。
2. **EEE 保護**：一級章節與重要主題不得被摘要模板壓平；保留否定、例外、條件與反證。
3. **五 route / 12-slot**：source-to-prose 依領域適用，不固定書冊或模板填空；每個 adopted cluster 需 capsule + 正文 + evidence。
4. **Body-first 交付**：每條語義主張保留 raw locator（source_id、locator、quote）與 confidence；低支持或重大反證觸發 CKRS evidence verification。
5. **NRTV（closed-book）**：獨立 blinded evaluator、frozen target；未經核准門檻前只列候選，不得以作者自評或回源作答冒充通過。
6. **AI 建議不得升格**：Owner direct／delegated explicit 才可 formal admission；其餘列 inferred／conflict／missing。
7. **覆蓋輸出**：`AIKD-COVERAGE.json` 分列 source/semantic/body/evidence；`AIKD-OPEN.md` 列 OPEN TT／缺件；缺件不得補寫。

## 與 AES 的介面
- 由 AES-CKRS `research/references/knowledge` 提供；AES-PA-ASES `owner-intent-reconstruct` 於 DISCOVERY 前 consume；不新增 runtime／scheduler。

## Disposition
- 45 REQ／32 drift 的歷史處置對照見同目錄 `AIKD-DISPOSITION.md`（provenance：AES-CKRS 藍圖附錄 D/E；非 runtime 實測）。
