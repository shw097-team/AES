# CKRS_AMBP r4 — 2026-12-16 Full Audit Repair & Construction Notice

本分支 `ambp/r4-2026.12.16` 為 CKRS_AMBP r4 的公開宣達與公開投影子集；不包含私有 formal root、approval、owner grant、後端證據或私有環境路徑。

## 摘要

- 依 Owner 2026-12-16 指示，對 CKRS_AMBP r3 進行 12 類完整檢查修補，以 **JIT、輕薄治理、收斂性、HARNESS + LOOP** 實跑→檢測→研究→RCA→修補→回歸→驗收，產出 **r4（bundle `2026.12.16-ckrs-4`）**。
- **分母不變**：32 REQ／64 scenario／64 case／C01–C10 DAG。
- **語義對齊**：統一 JIT 觸發矩陣（REQ-03/12/13）；REQ-11-P 限定為被觸發且要標 `VERIFIED` 之 claim；四軸狀態分離（來源覆蓋 10 狀態／查詢模式／claim 深驗 `DEFERRED`／研究級）；REQ-24 軟→硬預算狀態機（對齊 REQ-15-N `BUDGET_EXHAUSTED`）；REQ-12 複合快取鍵＋TTL／反證失效；REQ-10 Tier-1/Tier-2 為事前核准例外＋Owner allowlist registry；REQ-27 三層收據；REQ-29 可重跑 baseline／門檻；REQ-09 15 秒 deadline 起算範圍；REQ-30-P 附件 SHA／turn locator 分記。
- **Owner 意圖補齊**：REQ-28 單一自然人 Owner（Codex Main 僅 delegated operator）；REQ-17 無人值守（非互動、機讀狀態、有界 timeout、JIT 無回應局部 HOLD）；REQ-32 Native E2E 閉環；REQ-18 具名工具登錄＋替代欄＋禁靜默降級。
- **工具與防降級**：`sources/tooling.candidates.tsv` 40→43 具名列（新增 gh CLI、成熟解析 runtime／OCR、Blueprint Compiler；新增 `alternate` 欄）；`sources/pins.json` 對齊 2026-12-16 現況（QMD 2.9.0 cache 接線、Docling 本體未安裝／mature equivalent、RLM v0.1.4＋native receipt validator、Context7 4.9.9 等）。
- **驗證器強固**：新增 `SOURCES_META`、`TEXT_ALIGN`、`TOOLING_*`、`GATE_PRODUCT`（`g05_g08 != PASS`）、subject 12 檔成員集合檢查；`--selftest` 7→10 負測（全拒）；新增唯讀 `support/preflight.py`。
- **權威治理**：r4 Owner grant／approval 分層記錄 Owner 2026-12-16 r4 原話與 G02 standing grant；r2/r3 formal root 保留不變，r4 formal root 為新隔離根。

## r4 識別（private 同件）

| 欄位 | 值 |
|---|---|
| revision | `2026.12.16-ckrs-4` |
| bundle_digest | `216be66ce004e5f45fba7d8ae032202c94fc25a0e372c100631a37060ca18d10` |
| content_digest | `a0cb647a9112e07e0c2dc6c3c644c02f13e5b2032cde6d27ea0ed057acc60edd` |
| subject_sha256 | `d4ab577e41ecc81e921261e927579240f831fdb634efaa409ebc19c1c5bc427d` |
| base_ref（r3） | `aa88799a0615805c111b5fbd66a47b7131c93ef3a2a7e5fdf170ef817c8ac824` |

## 公開投影內容（`ambp/r4-2026.12.16/`）

- `openspec/changes/build-ckrs/`：`proposal.md`、`design.md`、`tasks.md` 與 `specs/ckrs/**`（6 份 spec.md；32 REQ／64 scenario）
- `cases/cases.tsv`、`cases/expected-case-ids.json`
- `dag.tsv`
- `SHA256SUMS.json`（本目錄投影檔逐檔 SHA-256）

## 驗證摘要（private 同件；公開投影不含 formal root）

- `verify_ambp.py --root . --source-root ..\source` → **PASS**（15 checks；32 REQ／64 case／10 task；gate READY；`tooling_rows=43`）
- `verify_ambp.py --selftest` → **PASS**（10/10 negative cases 被拒）
- `construction_entry.py --root .` → **READY**、next `C01`、remaining 10、`slice_pending` 6 項列出
- `preflight.py --root .` → **READY**（`source_check=CHECKED`）
- 破壞性缺漏測試：29/29 突變全部被拒、baseline PASS

## 邊界（誠實聲明）

- r4 產品 C01–C10 **尚未施工**；`product_acceptance=NOT_RUN`、`g05_g08=NOT_RUN`、正式發布 `NOT_APPLICABLE`。
- 本目錄為公開資訊投影；private AMBP 的 approvals、formal roots、完整 evidence、sources 附件與環境路徑不在此分支。
- 本檔不構成產品驗收、G05–G08 PASS 或正式 release 資格宣稱。
