# CLOSEOUT — CKRS-AMBP-COMPILATION

日期：2026-12-14（Asia/Taipei）
狀態：**COMPILATION_COMPLETE／PRIVATE_CANDIDATE**
產品施工：**NOT_STARTED**（依 EP 禁止）
施工閘門：**HOLD／execute_allowed=false**

## 1. 本 Session 的實際成果

| 產出 | 位置 | 驗證 |
|---|---|---|
| 私有主藍圖 | `MASTER-BLUEPRINT.md` | SHA-256 `9e845cc8…38eb94`（與 EP 基線一致） |
| 唯一 OpenSpec | `openspec/changes/build-ckrs/` | 32 REQ／64 scenarios；`--strict` valid |
| 施工 DAG | `dag.tsv`、`openspec/.../tasks.md` | C01–C10；無 cycle／未知依賴／T01 佔位 |
| 驗收 exact set | `cases/cases.tsv`、`expected-case-ids.json` | 64 案（32 POS＋32 NEG），全 REQUIRED |
| 來源與追溯 | `sources/` | 18 附件 bytes/hash；32 條 REQ 各自 source_refs；traceability 32 列 |
| 四 PACK／Bundle | `bundle/`，鏡像 `packs/`、`dag.tsv` | digest `9d746a44…89d3589a`；6 檔；獨立重算 PASS |
| candidate import | `evidence/candidate-import/` | `formal=false`；不是 activation |
| 研究備忘 | `research/` | 深研、知識堆疊、宿主／工具鏈；標 SUPPORT/UNVERIFIED |
| Fresh review | `evidence/fresh-review.md` | 初判 REJECT；缺陷已修補 |
| 修補紀錄 | `evidence/review-fixes.md` | 5 BLOCKER／4 MAJOR／3 MINOR 全數處置 |
| 公開交付 | `repo/CKRS` → GitHub | content commit `c53a96a`；tag `ambp-2026.12.14-r1` |

## 2. 升格判定（候選 → 主用）

| 項目 | 判定 | 理由 |
|---|---|---|
| v2 Bundle（`9d74…`） | **已升格為本 Mission 主用** | 取代 v1；位於 `bundle/`；mirror 與 candidate import 同 digest |
| v1 Bundle（`50fd…`） | **降為歷史層** | fresh review REJECT；保留於 `history/bundle-v1`，不得再用 |
| OpenSpec `build-ckrs` | **編制主用／採納候選** | 是唯一 SSOT，但 Owner 尚未正式採納（CR03） |
| 64 案 exact set | **凍結候選主用** | 作為 Bundle 驗收分母；產品未執行 |
| 公開 Repo main | **已推送並讀回** | 遠端 commit/tree 與本機一致；含 redacted master |
| CKRS 產品 | **未升格** | 沒有 C01–C10、沒有 Loader、沒有 Grant |
| 外部 specialist | **未升格** | 未安裝／未實測；維持 UNVERIFIED |

**結論**：本 Session 沒有任何「已過審但被錯放候選層」的交付物；v2 Bundle、OpenSpec、cases、公開
Repo 都在主用／交付層。唯一刻意留在候選層的是 **產品本身** 與 **candidate import 證據**，這是
EP 的要求，不是漏升格。

## 3. 工程衛生

| 動作 | 對象 | 結果 |
|---|---|---|
| 刪除 | `work/scratch-openspec/` | OpenSpec 格式測試，可重建 |
| 刪除 | `work/build/__pycache__/` | Python bytecode |
| 刪除 | `work/research/` | 空目錄 |
| 升格 | `work/build/gen_ambp.py` → `support/generate_ambp.py` | 私有產生器，保留可重現性 |
| 歸位 | `candidate-root/` → `evidence/candidate-import/` | 明確標為證據層，不是產品 |
| 保留 | `history/bundle-v1`、`history/candidate-root-v1` | 舊版審計，不刪 |
| 清理 | `%TEMP%\ckrs-*` | 無殘留 |
| 保留 | `source/` | 唯讀原件，未改 |

詳細 before/after 見 `evidence/hygiene.md`。

## 4. 安全事件與處置

- 首個公開 commit（`5359d31`）誤含未去敏的逐字 Owner prompt 與 U1/U2 全文。
- 已將該 Repo 改名並轉私有：`shw097-team/CKRS-AMBP-prepublication-archive`。
- 以乾淨歷史重建公開 `shw097-team/CKRS`；現行公開 master 為 redacted projection
  （`e3a990ce…6b8ccf`），不含 §8.7 逐字候選與附錄 A–C。
- 現行公開 commit 經 staged scan：無 token、私鑰、絕對磁碟路徑、逐字 prompt。

## 5. 驗證讀回

```text
openspec validate build-ckrs --strict        -> valid
preflight (verify_blueprint_inputs.py)      -> STRUCTURAL_PASS_ONLY 32/10/64/18
pa_ases compile                             -> bundle 6 files
pa_ases bundle-info                         -> 9d746a44…89d3589a
pa_ases import --candidate                  -> evidence/candidate-import, formal=false
verify_ambp.py                              -> PASS（所有 digest／分母／DAG／追溯）
GitHub readback                             -> content commit c53a96a / tree 3e4a627
```

## 6. 殘留風險（不得淡化）

| CR | 狀態 | 影響 |
|---|---|---|
| CR03 | PARTIAL | OpenSpec 未正式採納；無 CKRS 產品 repo/target |
| CR05 | OPEN | U1 與 hosted search／MCP／POST 差量未批准 |
| CR11 | PENDING | license/NOTICE、CKRS manifest/Loader 未定 |
| CR12 | HOLD | 無正式發布權面 |
| CR04/06/07/08/09/10 | UNVERIFIED | Hyperresearch／QMD／Docling／RAGFlow／specialists 未實測 |

## 7. 結案判定

- **Mission**：SUCCESS（編制、核證、公開讀回；G01–G04 有真證據）。
- **產品**：PRIVATE_CANDIDATE，不是正式完工。
- **下一步**：見 `HANDOFF.md`。
