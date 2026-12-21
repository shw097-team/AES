# AIKD — AI Knowledge Distillation reference contract（R2-P8 runtime）

> 本檔是 AES-CKRS 的 AIKD capability pack 契約與 runtime 用法參考。
> R2-P8 已提供可執行的**確定性、bounded 結構契約 runtime**（`aikd-preview` /
> `aikd-evaluate` / `aikd-replacement-check`）；輸出 `PARTIAL_PREVIEW`、
> `PASS_REPLACEMENT` 或 `FAIL_REPLACEMENT` 的本地契約判定，
> **不宣稱語意真值或 external qualification**。正式 replacement 仍需
> 獨立 NRTV 評核、Owner/CR 核准與外部簽章信任根；本地 runtime 是結構契約與證據接縫。

## 邊界
- 保留 AIKD 歷史 model/persona 邊界與 consent；未經 Owner 授權不得刪除、訓練或模仿人格。
  本 runtime 不執行任何模型訓練或人格模仿（`training_performed=false`、
  `persona_mimicry_performed=false`）；若輸入宣稱使用 model/persona distillation，
  必須提供 consent 欄位（`consent_ref`、`subject`、`scope`、`revocation_ref`、
  `sharing_boundary`、`no_mimicry=true`、`granted=true` 或 `consent_status=GRANTED`），
  缺失或失敗即為 hard violation，replacement 直接拒絕。
- source coverage / semantic coverage / body coverage **三分母分開**；不得以 row/capsule 計數冒充正文全量。
- 缺關鍵材料、DOC-00 未完成、EEE 邊界被壓平、或 OPEN critical TT 時只可 `PARTIAL_PREVIEW` / `FAIL_REPLACEMENT`，不得宣稱 replacement。
- 不偽造模型分數：NRTV score 只接受呼叫端明確提供的 verdict；未提供即 `NOT_RUN`，未附外部簽章即 `ABSENT_LOCAL_UNVERIFIED`，不阻斷 preview，但**永不達 replacement**。本 runtime 對簽章只做結構/binding 檢查（`subject_sha256 == verdict_digest`），不進行密碼學驗證（`cryptographic_verification=NOT_PERFORMED_LOCAL_NO_TRUST_ROOT`）。
- non-AIKD domain corpus 可使用同一 runtime；輸出不會注入任何 AIKD 範例詞彙。

## 必要契約（runtime 對應）
1. **DOC-00 術語考古**：每個高風險詞分開記錄 `original_design_motivation`、`source_semantic_axis`、`engineering_projection`、`anti_flattening_rule`、`non_definition`、`locator`、`version`、`owner_adjudication`、`aliases`；同名異義／alias 碰撞標 conflict；未裁決（DRAFT/PENDING）不算完成；不跨版本偷改語義。
2. **EEE 保護**：一級章節 `level=EEE` 不得 `flattened`/`demoted`/`merged_into`/`protected=false`；需有 `definition/mechanism/workflow/example/risk` 與 locator；違反列 hard violation；保留否定、例外、條件與反證。
3. **五 route / 12-slot**：有效 route 為 `DESIGN`、`IMPORT`、`SEARCH_ONLY`、`EVAL`、`DRIFT_PROBE`；adopted cluster 需 12 slot：`source_scope, concepts, motivation, mechanism, module, sop, technology, cases, counter_cases, risks, interfaces, ai_summary`；缺槽輸出 `來源中未提及`（或 caller 提供的 missing reason），不得模板假填。每 adopted cluster 需 capsule 8 欄（definition/mechanism/workflow/example/risk/route_out/interface/evolution）＋正文＋evidence。
4. **Body-first 交付**：每條 evidence 保留 `source_id`、`locator`、`quote` 與 optional `confidence`；quote 若與已提供 source body 不符即 invalid；replacement 需所有 adopted cluster evidence 有效。
5. **NRTV（closed-book）**：外部 verdict 可選介面；需 `blinded=true`、`closed_book=true`、`frozen_target=true`、evaluator、`critical_omissions=0`、score ≥ 0.9（歷史 candidate 門檻，非 Owner 正式核准）及外部簽章 binding。未簽章為 local unverified、不阻斷 preview、不構成 replacement。
6. **AI 建議不得升格**：Owner direct／delegated explicit 才可 formal admission；本 runtime 只回報本地結構契約結果與 `claim_ceiling=LOCAL_CONTRACT_ONLY_NOT_FORMAL_RELEASE_QUALIFICATION`。
7. **覆蓋輸出**：結果含 `coverage.source` / `coverage.semantic` / `coverage.body` 三分母（各自 numerator/denominator/ratio/complete）；`--out <dir>` 可產生 `AIKD-RESULT.json`、`AIKD-COVERAGE.json`、`AIKD-OPEN.md`（bounded JSON artifacts）。

## CLI 用法（plugin root 下）

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'; $env:PYTHONUTF8 = '1'
python -B plugin-dist/ckrs/scripts/ckrs.py capabilities
python -B plugin-dist/ckrs/scripts/ckrs.py aikd-preview --input corpus.json --out aikd-artifacts
python -B plugin-dist/ckrs/scripts/ckrs.py aikd-evaluate --input corpus.json `
  --nrtv-verdict nrtv.json --nrtv-signature nrtv-signature.json --out aikd-artifacts
python -B plugin-dist/ckrs/scripts/ckrs.py aikd-replacement-check --input corpus.json `
  --nrtv-verdict nrtv.json --nrtv-signature nrtv-signature.json --out aikd-artifacts
```

- `aikd-preview` 永遠可用於局部預覽（`ok=true`，status 通常 `PARTIAL_PREVIEW`；缺 consent/EEE 邊界為 `FAIL_REPLACEMENT`）。
- `aikd-evaluate` 額外接入外部 NRTV verdict/signature 檔（JSON）；未帶簽章仍可評估，但 `nrtv.local_unverified=true` 且非 replacement。
- `aikd-replacement-check` 以 exit code 0/1 與 `allowed` 表示是否達 replacement 門檻；`ok` 與 `allowed` 同值。
- 所有結果固定 `runtime_version=r2p8-aikd-1`、`deterministic=true`、`input_digest`；不含時間戳、不捏造分數；輸入上限 4 MiB、sources/terms/clusters ≤256、EEE ≤128，超限 fail-closed。

### 最小輸入 JSON 形狀（詳見同目錄 `AIKD-RUNTIME.md`）

```json
{
  "domain": "example-domain",
  "sources": [
    {"source_id": "s1", "locator": "file:spec.md:1",
     "parse_status": "COMPLETE", "text": "SOURCE TEXT WITH QUOTE"}
  ],
  "terminology": [
    {"term": "...", "original_design_motivation": "...",
     "source_semantic_axis": "...", "engineering_projection": "...",
     "anti_flattening_rule": "...", "non_definition": "...",
     "locator": "file:spec.md:1", "version": "v1",
     "owner_adjudication": "Owner: adjudicated", "aliases": []}
  ],
  "eee": [
    {"id": "EEE-1", "level": "EEE", "locator": "file:spec.md:1",
     "definition": "...", "mechanism": "...", "workflow": "...",
     "example": "...", "risk": "..."}
  ],
  "clusters": [
    {"cluster_id": "c1", "route": "DESIGN",
     "capsule": {"definition": "...", "mechanism": "...",
       "workflow": "...", "example": "...", "risk": "...",
       "route_out": "...", "interface": "...", "evolution": "..."},
     "prose": {"source_scope": "...", "concepts": "..."},
     "evidence": [{"source_id": "s1", "locator": "file:spec.md:1",
       "quote": "SOURCE TEXT", "confidence": 0.9}]}
  ],
  "model_persona": {"uses_model_distillation": false,
                    "uses_persona_distillation": false}
}
```

NRTV verdict 例：`{"evaluator":"blind-1","blinded":true,"closed_book":true,"frozen_target":true,"closed_book_correct_rate":0.92,"critical_omissions":0}`；外部簽章例：`{"signer":"...","signature":"...","subject_sha256":"<verdict canonical digest>"}`。

## 與 AES 的介面
- 由 AES-CKRS `research/references/knowledge` 提供；AES-PA-ASES `owner-intent-reconstruct` 於 DISCOVERY 前 consume；不新增 runtime／scheduler、不改 plugin identity／version metadata。
- runtime 可由 CLI 產生 JSON artifacts；不得把 `PARTIAL_PREVIEW` 或本地 `PASS_REPLACEMENT` 契約結果等同於正式 qualification 或已核准替換。

## Disposition
- 45 REQ／32 drift 的歷史處置對照見同目錄 `AIKD-DISPOSITION.md`（provenance：AES-CKRS 藍圖附錄 D/E；歷史表仍非 runtime 實測）。
