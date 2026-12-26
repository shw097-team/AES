# 第二輪 Fresh-Context 獨立審查報告

- **受審標的**：`research/aes-convergence-link-optimization-2026-12-26`
- **審查時間**：2026-12-26 21:33（Asia/Taipei）
- **審查模式**：fresh-context、唯讀、獨立重算；未修改任何交付物、lane、原型或 evidence，只寫本報告與 `second-reviewer-verdict.json`
- **裁決**：**ACCEPT**
- **裁決理由**：上一輪 BLK-01～BLK-04 均已實質修復；新增 JIT 三要素、G0–G4 映射、owner-gate 映射與研究停止邊界均通過。二審唯一的 BLK2-01 已解除：重跑後的 `evidence/verification/self-check.json` 為 `ok=true`，42/42 個登錄檔案的 bytes／SHA-256 均與目前快照一致，包含 `OWNER_DECISIONS.md` 與 `JIT_CONVERGENCE_ADDENDUM.md`。目前無 blocking；其餘僅列非阻擋觀察。

## 1. 上一輪 4 個 Blocking 的獨立驗證

| ID | 判定 | 獨立核實內容 |
|---|---|---|
| BLK-01 | **RESOLVED** | `WP-00C` 已改為新 additive r21+／repo 外唯讀 wrapper，明示不得改 `AMBP/r20/validation/validate_r20_negative.py` 或任何 r20 tree 檔案；`AMBP/r20/**` 與 r20 tree digest pin 保持 byte-identical，驗收要求 pre/post tree digest 與 `validate_r20.py` 仍 PASS。`owner_decision_required=true`，`OWNER_DECISIONS.md` D1 亦明列 WP-00C 且寫明 r20 不動；DAG 節點同步為 owner-gated。 |
| BLK-02 | **RESOLVED** | `ARCHITECTURE_CONTRACT.md` 不變量、B4 LIGHT 必跑欄、WP-01C invariant、WP-00D acceptance、ROADMAP G1 均一致要求：LIGHT 僅省重型 deterministic tests/oracle，任何 governed-subject 變更仍須 fresh independent FSAR；README/AGENTS/HANDOFF/OWNER/contract 仍屬 governed subject。`convergence_harness.py` 的 LIGHT 分支明確加入 `_independent_fsar_check`，`fresh_required=True`；`test_doc_only_is_light_but_still_requires_fresh_fsar` 驗證 `fresh_independent_required=true`，且 fresh FSAR 不得重用。17 個測試本次唯讀重跑全數 PASS。 |
| BLK-03 | **RESOLVED** | `AES_CHECK_SPEC_V1` 已顯式納入 raw input、semantic index（分欄且非權威）、oracle、test、assertion、fixture、helper、scope、policy、toolchain、runner、platform、Python、dependency、env flags；任一變更即 miss，raw pin 不得由 normalized semantic digest 取代。WP-01B invariants/acceptance 同步要求各 closure 任一 tamper miss、CRLF/BOM raw key 與 raw pin 失效、semantic index 只可獨立匹配、cache hit 不得代替 final FSAR。原型 `cache_key` 採 raw input digests，對 oracle/assertion/fixture/helper/scope/policy/toolchain/runner/platform/Python/dependency/env 變動均有測試；CRLF/BOM 同時令 raw key 改變、raw pin 失敗，而 semantic index 相同。 |
| BLK-04 | **RESOLVED** | 實際重算 `EXECUTION_DAG.json`：35 nodes、62 edges、acyclic；所有 WP 的 `depends_on` 與入邊一致。`critical_path` 7 個 transition 全部是實際 edge；`next_decision_sequence` 無 dependency 反序；`GATE-G0` 現有 5 條入邊（WP-00A/00B/00C/00D/05A）。`WP-05A` 在 backlog、DAG、ROADMAP 均為 G0／Wave 0、P0、depends_on WP-00D，且納入 GATE-G0。backlog 與 DAG 的 `next_decision_sequence` 完全一致。 |

### BLK-03 的實作精度註記（非阻擋）

契約 schema 同時列 `test_digest` 與 `assertion_digest`；原型 payload 只有 `assertion_digest`，但其值在 `test::` checks 中直接取整個 test module 的 raw SHA-256，且 test module 內容也會進入 raw input digests，因此任何 test 內容變更都會保守地令 key miss，沒有 stale false-hit。此為欄位命名／冗餘度差異，不影響本次安全判定。

## 2. 二審唯一 Blocking 及解除

### BLK2-01｜`self-check.json` 完整性收據已重跑並與目前快照一致（**RESOLVED**）

二審原先指出 `evidence/verification/self-check.json` 在 `2026-12-26T21:25:33+08:00` 產生後，`OWNER_DECISIONS.md` 與 `JIT_CONVERGENCE_ADDENDUM.md` 曾被修改，導致 42 檔中有 2 檔 bytes／SHA-256 不符。現已依要求在最終交付 bytes 上重跑；獨立唯讀重算結果如下：

- 現行 `self-check.json`：`generated_at=2026-12-26T21:32:22+08:00`、`ok=true`、`errors=[]`、`warnings=[]`。
- `deliverables/OWNER_DECISIONS.md`：記錄與實際均為 **3,377 bytes**、SHA-256 `cd48b54cac7195022a7477d985a022d4e11d692cbf2c745a7a8e3e1651cac4d2`。
- `deliverables/JIT_CONVERGENCE_ADDENDUM.md`：記錄與實際均為 **29,399 bytes**、SHA-256 `304624141947bdb90baf0b5635ddfcf6b9c7cae59163bf098e425f43d841201b`。
- 全量核對 42/42 個登錄檔案：**0 mismatch**。
- `report-audit.json` 為 `ok=true`，且其 `report_sha256` 與目前 `research-report.md` 相符。

**判定**：原 BLK2-01 已解除，目前沒有 remaining blocking。此次獨立審查僅更新本報告與 `second-reviewer-verdict.json`，未修改其他檔案。

## 3. 新增 JIT 三要素審查

### 3.1 高信心與證據分級

三要素均以多筆窗口內來源、反證限制與本地 J4 gap map交叉支持，且有意義地分開「機制方向」與「AES 尚未實測」：

- **Dynamic Harness**：以模型外、副作用前的 PEP 為權限邊界；封閉 `RuntimePolicyEnvelopeV1`、effective surface、action scope、衰減 delegation、egress default-deny、policy-as-code。J1 清楚保留 parallel guardrail、Audit 不阻擋、host hook 覆蓋有限、schema hash 不證明行為等反證，並明示 AES 宿主是否提供 pre-tool hook 尚屬 INSUFFICIENT。
- **Runtime Feedback Loop**：deterministic receipt-first；LLM judge 只排序、不簽 PASS；generated test-fail 先 PROPOSED，經 clean sandbox 重現、independent oracle、minimize 才可 blocking；數值任務需 `ConstraintSpec + ResidualReceipt`；target PASS 與 prior-passing ratchet 同時要求。J2 明確標示 arXiv 為 preprint、未重現外部實驗、效果量不作 AES 倍率。
- **Stopping Rules**：成功與停機雙軌，只有 outcome predicate receipt 可 ACCEPTED；預算動作前預留／扣款、family 第 2 次 blocking 升級、UNKNOWN effect 不重送、escalation／degrade 必有 receipt。J3 明確把 2 輪／3 次／confidence 90% 等標為本地政策或來源特定值，不外推普世最佳常數，也明列 NO_MATCH／INSUFFICIENT。

**證據分級誠實**：JIT 增補報告與三 lane 均標明多數來源為 arXiv preprint、廠商工程文或單一 benchmark，未聲稱 peer-reviewed 或已於 AES 重現；`JIT_SOURCES.json` 共 78 筆 per-lane entries（J1 21、J2 23、J3 34），欄位皆含 URL／日期／quote／limit，三份 lane ledger 的 SHA-256 與記錄一致，且未見把外部效果量外推成 AES 預期倍率。

### 3.2 Runtime／Scheduler 與停止邊界

- 三 WP 均明確 additive，只接既有 ticket/grant、orchestrator、RoundGuard、effects_v2、loop step、CKRS jit／BudgetLedger、PA gate／budget；沒有新增第四 runtime、scheduler、daemon 或第二 registry。
- WP-JH-01、WP-JF-01、WP-JS-01 全部 `owner_decision_required=true`、狀態 `PROPOSED_NOT_IMPLEMENTED`。
- 主報告、ROADMAP、addendum、OWNER_DECISIONS、DAG note 與 backlog `execution_boundary` 均清楚寫明：研究交付後即停、不自動展開施工，任何 repo/runtime 修改需新的 Owner CR/grant。

### 3.3 G0–G4 併入

三 WP 的 G 映射在 ROADMAP、JIT addendum、backlog `jit_addendum.g_mapping`、DAG node `phase` 完全一致：

- `WP-JH-01`：G0、G2、G4
- `WP-JF-01`：G0、G1、G2、G4
- `WP-JS-01`：G0、G2、G3、G4

三者在 DAG 均為真實節點，具有 depends_on 入邊，且均納入 `GATE-G2`；`GATE-G2` 的 purpose 明列三要素契約驗證且 no new runtime。其餘 G 標籤為跨階段整合映射；本次未見與文字承諾衝突。

## 4. Owner-Gated WP 與 D1–D6 映射

`UPGRADE_BACKLOG.json` 與 DAG 均有 **17** 個 `owner_decision_required=true` 的 WP；`OWNER_DECISIONS.md` 的對照表完整覆蓋 **17/17**，無缺漏、無多出：

| 決策 | 對應 owner-gated WPs | 數量 |
|---|---|---:|
| D1 | WP-00C, WP-00D, WP-05A | 3 |
| D2 | WP-00A | 1 |
| D3 | WP-01C, WP-01E2 | 2 |
| D4 | WP-04A, WP-04E, WP-05B, WP-06A | 4 |
| D5 | WP-02C, WP-03A, WP-04C, WP-07A | 4 |
| D6 | WP-JH-01, WP-JF-01, WP-JS-01 | 3 |
| **合計** | **17/17** | **17** |

WP-00B 等非 owner-gated 項目未被誤列進必要映射；D6 明確只接納規劃，不啟動施工。

## 5. 其他結構與一致性檢查

- 指定 JSON（含 `RCA_MATRIX`、`UPGRADE_BACKLOG`、`EXECUTION_DAG`、`SOURCES`、`JIT_SOURCES`、`gap_map`、harness receipt、report audit、self-check）全部合法可解析。
- `research-report.md` 實際 SHA-256 `e1de7292…5ce9c`、32,237 bytes，與 `report-audit.json` 相符；report audit `ok=true`、無 missing dimensions。
- Harness 本次用 `python -B -m unittest` 唯讀重跑：17 tests PASS、exit 0；`unittest.log` SHA-256 `4e398413…52f8` 與 `evidence/harness/receipt.json` 相符。
- `SOURCES.json` 的 33 筆與 L4 full ledger SHA 相符；`JIT_SOURCES.json` 三 lane 78 筆計數與各自 ledger SHA 相符。
- 重跑後 `self-check.json` 的 42/42 個登錄檔案 bytes／SHA-256 全部相符，0 mismatch。

## 6. 非阻擋觀察（Advisory）

1. `research-report.md:130` 仍寫「25 個工作包」，但現行 backlog／DAG 與 self-check 均為 **29** 個（split WP-01E1/E2 及新增 3 個 JIT WPs）。不影響 WP 集合與 gate，但建議更正為 29，避免決策摘要與機器交付物不一致。
2. 原型 `cache_key` 未使用契約中的字面欄位 `test_digest`；目前以 `assertion_digest` 承載整個 test module raw hash，具有同等保守失效效果。建議在下一版原型對齊欄位命名或明示等價關係。
3. 原型 `classify_path` 把 `plugin-dist/` 預設歸 `DERIVED`；未帶 explicit `RELEASE` class 時，ship 的 `plugin-dist/aes/plugin.json` 會走 EVIDENCE（仍含 fresh FSAR，但非 RELEASE_FULL）。`test_release_adds_release_gate` 目前靠 explicit class 驗證。原型已自限為 demo，建議補一個默認分類負向測試或在契約註明 caller 必須提供 artifact manifest classification。
4. `report-audit.json` 仍有 2 個 basename locator（`REPORT.md:1`、`sources.json:1`）為 UNKNOWN_OR_AMBIGUOUS_SOURCE；主報告 Citation Anchors 已改為可解析相對路徑，故屬殘留清理項。

## 7. 審查限制

- 未重新上網抓取外部文獻；只核對 lane ledger、JIT_SOURCES 聚合、日期、quote/limit 與文中是否誠實標示證據等級及反證限制。
- 未修改或重跑 AES／CKRS／PA runtime、full-scope 或負向 validator；也未宣稱重算全部歷史 manifest leaves。
- 唯讀重跑 harness 17 tests；未建立或修改任何交付檔案。

## 8. 最終裁決

**ACCEPT**。上一輪 BLK-01～BLK-04 全部已修復；JIT 三要素、G0–G4 映射、owner-gate 17/17 映射及研究停止邊界均已驗證；二審唯一 BLK2-01 亦因 `self-check.json` 在最終交付 bytes 上重跑而解除。目前 42/42 登錄檔案的 bytes／SHA-256 一致，無 remaining blocking。
