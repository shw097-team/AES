# audit-intent-tools — AMBP/r16 原意保真、工具防降級、治理與 E2E 自主性審查

- **Lane：** `audit-intent-tools`（獨立唯讀審查；最終交付僅寫入本 lane；受審 r16 core/tracked 檔案 SHA-256 在審查開始與結束一致）
- **Claim ceiling：** `TEST_ENV_ONLY`；`host_authenticity_verified=false`
- **審查快照（UTC）：** 2026-12-25T04:11Z–04:22Z
- **受審基線：** `workstreams/r17ws/AES` 分支 `ambp-r17-20261225`、HEAD `60b2c77ecf85f073ab040874a1aa57e198419e95`；受審核心 `AMBP/r16` 檔案（sources/anchors/registry/coverage/blueprint/acceptance/dag/governance/validator）與 r16 baseline commit `4ddb4dd04b4e2b8c852d791ea9f3072bff4b0789` 相同（60b2c77 僅追加 13 個 `evidence/research-run` 結案檔），審查期間其 bytes 未變
- **排除範圍：** 審查期間 `AMBP/r17/`、`src/aes/full_scope.py` 與 `v1/tests/test_ambp_r17_validation.py` 正由 Main 建置中（untracked/WIP），不是本次判定標的；本報告所有 r16 判定均以固定 r16 bytes 為準
- **結論：** r16 的 9 則既有 Owner anchors、檔案 digest 鏈、bundle 與 validator 重跑結果可重現（positive）；但 **r17 不可把 r16 self-check 當 closure-ready**：目前有 **5 blocking、5 non-blocking、7 positive、4 limitation**。最關鍵的是新 Owner prompt 缺漏、legacy turns 仍印刷為 `[explicit]`、Native E2E／無人值守被判成 true 但其實只做靜態 helper 檢查，以及工具覆蓋表仍是 r14 原樣、完全未映射 r16 新 26 條 REQ。

## 1. 實跑命令與可重現證據

所有命令均以 `PYTHONDONTWRITEBYTECODE=1`、`PYTHONUTF8=1`、`python -B` 執行；`git status --short` 在本 lane 寫入前後均未出現本 lane 造成的 canonical 變更（`AMBP/r17/` 等於審查期間已由 Main 產生，非本 lane）。

| 命令（摘要） | 退出碼 | 結果 | 證據（本 lane） |
|---|---:|---|---|
| `python -B AMBP/r16/validation/validate_r16.py --root workstreams/r17ws/AES --out <lane>/evidence/r16-self-check-rerun.json` | 0 | `PASS`；`receipt_digest=65f015f362903f1fd18ddc67baa4f40b6791780c14ba9203805416fd254be024`；與 committed `R16-SELF-CHECK.json` byte-identical | `evidence/r16-self-check-rerun.json`（sha256 `56f1f496…`） |
| `python -B AMBP/r16/validation/validate_r16.py --root workstreams/r17ws/AES --negative-tests --out <lane>/evidence/r16-negative-rerun.json` | 0 | `PASS`；`mutant_count=21`、`all_rejected=true`；與 committed `R16-NEGATIVE-TESTS.json` byte-identical | `evidence/r16-negative-rerun.json`（sha256 `1e7f5a99…`） |
| `python -B -m pytest -q -rA -p no:cacheprovider --basetemp <lane>/tmp-pytest workstreams/r17ws/AES/v1/tests/test_ambp_r16_upgrade.py` | 0 | `3 passed`：self-check、21 mutants、files/lineage | `evidence/r16-pytest-rerun.txt` |
| 獨立 Python 重算 9 anchors：raw rollout line hash、ordinal、timestamp、`response_item.payload.content[0].text`、raw sha/bytes、redacted sha、locator、舊/新 rollout bytes | 0 | 9/9 通過；詳第 2 節 | 本報告與 `findings.json`（未複製原 transcript 文本） |
| 掃描 r16 全部文字與 registry：O-R15 使用、REQ 131–156 的 `required_by`、r14/r16 registry 差異、ownership 模組複本/import | 0 | 見第 3、4 節 | 本報告與 `findings.json` |

> 這些是 **本機 validator／pytest／靜態查核**，不是產品 runtime release、外部 host attestation、JAI/J5 或真 provider E2E。未重跑 8 個外部工具 probe，也未執行 push/readback；8/8 mandatory 工具的已存在收據來源為 r14。

## 2. Owner-intent anchors 驗證

### 2.1 既有 9 anchors：逐項真偽與 digest 鏈

`OWNER-INTENT-ANCHORS.json` 的 `owner_intent_anchors` 共 9 筆；以唯讀方式重新解析兩支原始 rollout JSONL，9 筆全部通過下列每一項：

- `type=response_item`、`payload.type=message`、`payload.role=user`，但只取 `content[0].type=input_text`；`ordinal`、`timestamp_utc` 與原始行一致；
- raw text 的 SHA-256、UTF-8 byte 數與 `source_raw_text_sha256` / `source_raw_text_bytes` 一致；
- `verbatim_text` 的 SHA-256 與 `redacted_text_sha256` 一致；有 redaction 的 4 筆（O-PREV-01/02/05、O-CUR-02）只將 credential-file path 換成 `<REDACTED_CREDENTIAL_FILE_PATH>`，其餘前後綴逐字相同；
- `source_line_sha256` 與原始 JSONL 該行 bytes 的 SHA-256 一致；`locator` 格式與 `session:<id>/<timestamp>/line:<n>` 一致；
- 原始檔案存在且 `source_evidence_ref` 指到的 JSON path 可解析。

| Anchor | 原始 session 尾碼 / 行 | Timestamp（UTC） | 重算結果 |
|---|---|---|---:|
| `O-PREV-01` | `…598-…0a3` / L8 | 2026-12-24T01:11:04.425Z | PASS |
| `O-PREV-02` | `…598-…0a3` / L1421 | 2026-12-24T02:15:19.368Z | PASS |
| `O-PREV-03` | `…598-…0a3` / L2377 | 2026-12-24T03:10:10.386Z | PASS |
| `O-PREV-04` | `…598-…0a3` / L2389 | 2026-12-24T03:11:59.783Z | PASS |
| `O-PREV-05` | `…598-…0a3` / L2401 | 2026-12-24T03:15:57.045Z | PASS |
| `O-PREV-06` | `…598-…0a3` / L4606 | 2026-12-24T05:02:03.923Z | PASS |
| `O-PREV-07` | `…598-…0a3` / L5229 | 2026-12-24T09:48:41.260Z | PASS |
| `O-CUR-01` | `…774-…3eb` / L8 | 2026-12-24T09:53:21.561Z | PASS |
| `O-CUR-02` | `…774-…3eb` / L1498 | 2026-12-24T11:21:49.798Z | PASS（rollout 全檔 sha 已因後續 append 改變，見 N04；該行 hash 仍完全相符） |

跨檔一致性也全部成立：

1. `OWNER-INTENT-ANCHORS.json` 本體 sha256 = `5ccaf639aa11767a80717df6c8dce85e9cabdd81e25af283e518a94d4907a1ec`，等於 `sources.json.intent_ledger.evidence_sha256`。
2. `intent_ledger.required_anchor_ids`（9）與 anchors set 完全相同；`required_locators`（9）與 anchors 的 locator 逐項相同；`current_owner_anchor_ids=[O-CUR-01,O-CUR-02]`。
3. `sources.json.turns` 的 9 個 anchor turn，其 `text`、`sha256`、`locator`、`source_raw_sha256` 與 anchors 檔案相同。
4. r16 六 payload bundle 與 `R16-PA-COMPILE-RECEIPT.json` 的 `source_refs` 保留 41 turns（32 legacy + 9 anchors）；`PACK01` 有 9 anchors；PA compile/validate exit 0、`bundle_digest=b4a59d9a…`、`content_digest=9b52043b…`。

### 2.2 缺漏：目前 Owner 對話流少收 2 則 Owner-authored prompts

以下僅列 meta，不貼原文；`r17-current` 的 credential-file path 已按同一 redaction policy 遮罩。

| 缺漏 | Session / locator | 行 / ordinal | Timestamp（UTC） | Raw / redacted 摘要 | 內容摘要 |
|---|---|---|---:|---|---|
| `r16-session follow-up` | `session:01a2a774-4b45-7ec1-a860-ef85989263eb/2026-12-24T12:31:35.342Z/line:3045` | L3045 / ordinal 3044 | 2026-12-24T12:31:35.342Z | raw=redacted, 540 bytes, sha256 `1c0d6fe4…1770f26`; line sha256 `ade9d7c4…65cce86` | 檢查 session 成果是否從候選升格為可施工、是否上推/併入主 MANI 與本地指定資料夾、是否誤置可棄層；要求本地工程衛生整理、CLOSEOUT/HANDOFF |
| `r17-current Owner prompt` | `session:01a2ab5a-0587-7e03-a7d0-236a772c1fe0/2026-12-25T04:01:10.171Z/line:8` | L8 / ordinal 7 | 2026-12-25T04:01:10.171Z | raw 2282 bytes, sha256 `cb66463f…9fb3de`；redacted（1× `windows_credential_file_path`）2253 bytes, sha256 `09d37939…2d844`；line sha256 `ba0197cb…9a1624` | 對 `AMBP/r16` RCA/修復方案整合，對最新 AMBP 做完整審查、檢查、檢測、修補；要求 goal/PLAN/tasks、全量不切片、三外掛+工具鏈、JIT/HARNESS/LOOP/動態 DAG、15 類檢查、fresh independent review、授權上推/readback |

- **是否應納入 r17：是，且兩則都應納入。** 第一則是 r16 快照（2026-12-24T11:32Z）之後才出現的 Owner-authored 訊息，第二則是本次 r17 SESSION 的 Owner prompt。r16 既有 9 anchors 在當時快照仍真；r17 應以 **additive** 方式新增（例如 `O-R17-01` / `O-R17-02`），保留舊 9 筆 bytes 不動，並更新 r17 的 `required_anchor_ids` / `required_locators` / `current_owner_anchor_ids`。
- **不可納入 Owner ledger 的東西：** 本次 `audit-*` lanes 的委派 prompt 是 Main/子代理撰寫的工作指令，不是 Owner-authored；`research/aes-ambp-r17-upgrade-2026-12-25/GOAL.md:12-18` 的六點「使用者／Owner 原意」是摘要，不是逐字引文，只能作 derived/projection 並回綁真實 anchor，不能直接當 quote。
- **現行 validator 抓不到：** `validate_r16.py:607-619` 將 current anchor 硬編碼成 `O-CUR-01` 與該舊 session，且只要求 `required_anchor_ids` 等於檔案中现有的 9 筆；它不會知道 Owner 在檔案快照之後又發了 prompt。`validate_r16.py:575-604` 只檢查 locator `startswith("session:")` 與欄位非空/內部 sha，不讀原始 rollout 重算 raw/line hash；因此即使新 prompt 漏收，self-check 仍 PASS。
- **O-R15：** r16 anchors/sources turns 沒有 `O-R15-*`；全部出現處僅在「拒絕名單／負向 retro-audit 要求」文字。`O-R15-01..03` 在 r15 被標為 explicit 的來源是 `spawn_agent` function_call 與 AI 摘要（既非 Owner 訊息，也不是原始 Owner prompt），故 **沒有被 r16 升格成 Owner**。本 lane 另行比對全訊息正規化文字時，3 則 O-R15 文字並非 rollout L2486 的逐字子串，僅有代表性任務語意相符；不影響拒絕結論，但其 `origin_evidence` 不可當成逐字出處（L03）。

### 2.3 Legacy turn 的 authority 標示（blocking）

- `sources.json` 共 41 turns；其中 37 筆 `role=explicit, speaker=Owner`，包含 9 verified anchors 與 **28 筆 legacy U\* turns（無 raw sha/locator/source bytes 欄位）**；3 筆 inferred、1 筆 conflict。28/32 legacy 被標成 explicit。
- `sources.json:4354` 的 `intent_ledger.legacy_turn_policy` 明確說 legacy 32 turns「without trusted raw provenance; not backfilled to OWNER_EXPLICIT; treated UNVERIFIED_LEGACY unless separately evidenced」。
- 但 `blueprint/01-intent-outcomes.md:4-145` 將 28 筆 legacy U\* 全部印成 `- \`Uxx\` [explicit]`，bundle PACK01 同內容；PA compile receipt 也保留 `role=explicit`。只有 policy 文字說它們是 legacy，實際投影沒有隔離。
- `validate_r16.py` 的 `_intent_check` 只巡 verified anchors，不檢查 legacy turn 是否被誤投影；21 個 negative mutants 中也沒有「未驗證 legacy 宣稱 OWNER_EXPLICIT」這類 mutant。
- 這正是原 RCA 要消除的 authority laundering 風險：未證 legacy 仍可能被下游當 Owner explicit 原話。
- 另 legacy `U06` 在 `PACK01:9` 仍保留 credential-file 絕對路徑（本報告不重錄），與新增 anchors 的 redaction policy 不一致（N05）。

### 2.4 Projection / atom 現況

r16 `sources.json` 的 REQ 131–156 只有 `{id,text}` 與 `source_refs` 字串式引用（131–146 引 O-PREV-05/06/07，147–156 引 O-CUR-01/02，皆配研究報告檔）；**尚未有 quote-bound `atoms[]`、`projections[]`、modality/priority/authority、loss descriptor 或 semantic delta**。這些是 REQ-148/149/T227/T228 的 `PLANNED_FOR_CONSTRUCTION` 工作，不是 r16 已完成物；因此本報告不把現有 `source_refs` 當成已驗證的原意投影（L04）。r17 必須真的把 Owner prompt 與 26 條新 REQ 的義務對應建起來，不能用檔案級引用冒充。

## 3. 工具、技術、選型、工作流、開源具名與防降級

### 3.1 Registry 本身（r14 範圍）品質

- `TOOLCHAIN-REGISTRY.json`：`tool_count=229`，`TOOL-COVERAGE.md` 表格亦恰 229 列，逐列 ID/name/category/disposition/required_by/rule 均一致（0 mismatch）。
- Disposition 分佈：`ACTIVE_REQUIRED=82`、`JIT_ON_DEMAND=53`、`SUPPORT_ONLY=37`、`CANDIDATE_EVAL=29`、`REJECTED=25`、`NOT_APPLICABLE=3`。
- 30 條 ADR 規則（`ADR-01..30`）全部有定義，registry 中每個引用到的 ADR ID 都有定義，無 dangling；`tools_missing_adr=0`；alias collision 0。
- 8 個 mandatory tools 有具體版本：OpenSpec 2.4.1、mise 2026.12.14、REA 7.2.0、zizmor 1.33.1、Node 24.24.0、Python 3.11.9、pytest 9.1.1、Git 2.53.0；validator 的 `mandatory_consumed=8` 來自 r14 lived realizations（`core/toolchains/r14-toolchain.json` + `evidence/r14/toolchain/*-probe/consumer.json`），不是 registry placeholder 自報。`build_coverage_receipt` 明示 placeholders 不計 receipts，這是正向誠實設計。
- `not_covered` 10 項明列（例如 AI 教程 242 條未逐條語意裁決、AIKD 原始 ZIP 未掛載、第三方工具未完整 license/CVE/probe 等），沒有把缺口假裝成 PASS。
- 未見必要工具被靜默降級成 optional；Promptfoo/Inspect/DeepEval 等為 SUPPORT_ONLY/CANDIDATE 是既有政策，Temporal/LangGraph/CrewAI/AutoGen/OpenAI Agents SDK 等 25 項為 REJECTED duplicate core，與「不加第四 runtime/scheduler」一致。

### 3.2 但 r16 的工具／技術覆蓋完全沒有更新（blocking）

- `workstreams/r17ws/AES/AMBP/r16/TOOLCHAIN-REGISTRY.json` 與 `AMBP/r14/TOOLCHAIN-REGISTRY.json` 的 SHA-256 同為 `defff740ac3d173c…`（byte-identical）；`TOOL-COVERAGE.md` 同為 `031e4b70febed0ed…`（byte-identical）。
- 229 項的 `required_by` 只包含 24 個 REQ（`REQ-AES-107..130`，最大 130）；**`REQ-AES-131..156` 出現次數為 0**。`blueprint-compiler`、`fde-stack`、`aes-ckrs` 等仍為 `version_pin=PIN_REQUIRED_AT_TRC` / `probe_receipt=PENDING_V1_TRC_PROBE`，未反映 r16 新需求所新增的 packaging/runtime/intent-ledger/CEE-JIT-prefab workstream。
- `validate_r16.py:728-744` 呼叫 `tools_v1.validate_registry`、`build_coverage_receipt` 時**不傳 `required_req_ids`**，只檢查舊的 229 counts、adr_count、mandatory_consumed、rejected_preserved、alias、r12 named union；所以 r16 新 26 條 REQ 的工具／技術／選型／工作流／開源覆蓋不被驗證。`TOOL-COVERAGE.md` 的「所有被 v1 要求的能力均有 executable runtime、exact test node 與 evidence receipt」仍是 r14 的 v1 句子，未改寫成 r16 範圍。
- 因 validator 的 PASS 只證明「r14 229 清單仍完整」，不證明 r16 新增方案有具名／防降級覆蓋；以目前 r16 self-check 當 r17 工具覆蓋證據是 false green。

### 3.3 CEE/JIT/prefab 與 registry 空泛項

- 既有 ownership 正向：`governance/OWNERSHIP-ENFORCEMENT.json:56,66,72` 已把 `cee_v1`、`jit_v1`、`prefab_v1` 都指派 AES；`OWNERSHIP-ENFORCEMENT.md:8` 說 AES retains CEE control plane + shared `jit_v1`/`prefab_v1`。掃描 workstreams 原始碼，`cee_v1.py`/`jit_v1.py`/`prefab_v1.py` 只在 AES 本體（及 installed copies），child PA/CKRS 沒有複本、也沒有 `import aes` 的 child source。CEE 的 ADR-18 清楚限 `DESCRIPTIVE_ONLY`，不作 superiority gate。    
- 但 **r16 規劃的正式化尚未實作**：`governance/OWNERSHIP-BOUNDARY.json`、`capability-placement.json`、`ADR-R16-SHARED-OWNER.md`、`OWNERSHIP-MATRIX-R16.tsv` 全部 absent；`T220` 與 `AC-AES-268..270` 仍是 `PLANNED_FOR_CONSTRUCTION`。現行 ownership JSON 的 `shared_harness` 只列 `jit_v1`/`prefab_v1`，`cee_v1` 只在 `capability_owners`；也尚無 r16 ownership import-graph 正反測試。r17 必須把它補成實際 machine-enforced boundary，不能只靠目前文字。
- 空泛項（non-blocking）：`W-JITOrch` 的 purpose 僅「無人值守自動化閉環」、consumer 僅 `AES/Main`、source_ref 只到檔案無行號；`W-Reviewer` 的 purpose 僅「fresh/read-only/no repair/no terminal」；這些 mandatory workflow 沒有可操作的 stage/trigger/consumer/AC 細目（其規則本身有 ADR 約束，故非 immediate blocker）。

## 4. Native E2E、無人值守、治理負擔、blocker linkage、衝突／權威重複

### 4.1 r16 真正已做 vs 只規劃

| 項目 | r16 已存在／可重跑 | 仍是 `PLANNED_FOR_CONSTRUCTION`／absent |
|---|---|---|
| AMBP 規格、156/235/306、六 payload bundle、9 anchors | 是（本次 self-check、negative、pytest 重跑通過；bundle digest 由 self-check 重算；PA compile/validate 收據已存在但本次未重跑 PA CLI） | — |
| 26 新 REQ / 78 新 AC / 26 CR | 作為規格與關聯表存在 | **全部新 AC 為 PLANNED（78/78）；26 CR 全 OPEN_FOR_CONSTRUCTION** |
| 產品 runtime 修改（T209–T235） | `4ddb4dd` 僅加 AMBP 樹、`src/aes/full_scope.py` 3 行 allowlist 與 validator 測試；**沒有新增 intent/CEE/JIT/prefab runtime 模組** | `src/aes/intent_*`、`release_gate_r16.py`、PA `intent_anchor/projection/delta/migration/compatibility_v1.py`、r16 新 v1 tests 等皆 absent |
| CEE/JIT/prefab 正式 ownership boundary | 既有 ownership JSON 已指 AES；child 無複本/無 import | `OWNERSHIP-BOUNDARY.json`、`capability-placement.json`、ADR/matrix、r16 tests absent（T220） |
| installed-only Native E2E（REQ-139、154） | 無本次 r16 實跑；只有舊 r14 機制/dogfood 遺產 | `scripts/r16_installed_only_e2e.py`、`v1/tests/test_r16_installed_only_e2e.py`、`evidence/r16/installed-e2e` absent（T222/T233；AC-253..255/298..300 planned） |
| 無人值守 resume 實測 | `v1_audit.audit_unattended_resume()` 只檢查 profile 常數與呼叫一次 in-memory `host_v1.resume_budget()` | 無重啟/中斷/durable store replay/E2E 收據；r16 無新增 unattended AC 實作 |
| 15 類 final audit | 無；`validate_r16.py` 只有 8 個 check bucket | `v1/tests/test_ambp_r16_final_audit.py`、`evidence/r16/final-acceptance` absent（T235；AC-306 planned） |

### 4.2 Self-check 的 `native_e2e_ok=true` / `unattended_ok=true` 是誤導性綠燈（blocking）

- `MASTER-BLUEPRINT.md:35-37` 寫「15 類自檢 ... 全部由 `validation/validate_r16.py` 與 negative harness 驗證」。實際 `R16-SELF-CHECK.json` 只有 8 個 checks，且第 94、98 行是 `native_e2e_ok: true`、`unattended_ok: true`。
- `validate_r16.py:746-751` 呼叫 `v1_audit.audit_native_e2e_autonomy(repo)` 與 `audit_unattended_resume(repo)`。實際 `src/aes/v1_audit.py:669-687` 只做：`host_v1.build_host_matrix()`、驗 `host_authenticity_verified is False`、capability 名稱集合、`core/AES.lock.json` 的 3 rounds/3 children、failure route `automatic is True`。它**沒有**執行 mission、安裝 artifact、啟動 child CLI、讀取 loaded `__file__`、檢查 provider/host raw 或任何 E2E。
- `v1_audit.py:690-711` 只驗 `aes-joint.json` 的 `reset_rounds_on_resume/max_*` 與一次 dict-to-dict `host_v1.resume_budget()` 呼叫；沒有 process kill/restart、checkpoint replay、SQLite 持久化讀寫或無人值守迴圈。
- 新 26 條中，E2E 的 T222/T233 與 final audit T235 均 absent/planned；legacy `AC-AES-208`（REQ-122，PASS_TESTED）的指定實作 `v1/tests/test_req_122_positive.py` 也只是重複同一組 static helper 斷言，不是 unattended E2E 執行。21 個 negative mutants 沒有「偽造 E2E/unattended receipt 仍 PASS」的 mutant。
- 因此：**r16 沒有可據以宣稱 Native E2E／無人值守已實測的證據**；目前只能列為 `PLANNED_FOR_CONSTRUCTION` 或 `STATIC_HELPER_ONLY`，不可寫成 PASS。這不是「本次沒跑」而已；是現行 self-check 本身把非執行 helper 當成 `ok=true`。

### 4.3 Governance weight 與 CR 負擔

- `validate_r16.py:809-817` 呼叫 `governance_v1.compute_governance_overhead`，帶入的 `requirement_count=EXPECTED["requirements"]`（156）等於寫死 expected 值；公式在 `src/aes/governance_v1.py` 為 `(REQ+CR)/named_workstreams = (156+26)/78 = 2.333 < 3.0`。function docstring 自己寫「descriptive heuristic, not proof」。它沒有計入 235 tasks、306 AC、30 ADR、229 tools、89 workstream rows、11 gates 或 26 份 CR 模板的重複成本。
- 26 份 `CR-R16-01..26` 與 26 條新 REQ 呈 1:1，`closure_gate`/`closure_required`/`closure_evidence`/`owner_decision_ref`/`status` 全部各自只有 1 個唯一值（同一模板），summary 只是把 REQ 文字複製；這提供機械連結，但沒有 26 份獨立決策內容，治理成本主要是重複紀錄。不是 immediate blocker，但不可用 2.333 這一個自製 heuristic 宣稱「治理不過重」已證。

### 4.4 Blocker linkage、ownership、決策權威

- **正向：** 26/26 新 REQ 都各有 1 個 CR；每個 CR 的 `tasks`、`acceptance_cases` 與 `requirement_traceability` 完全一致；`owner` 與 REQ owner 一致；`owner_decision_ref`、`rollback`、`closure_required` 非空；27 個新 tasks（T209–T235）都有單一 owner/owner_repo、無跨 child/AES 混寫；planned test paths 53 個皆有且僅有一個 owner。`DR-R16-004`（SemVer/版本列車）明確保持 `AI_PROPOSAL` / `PROPOSED`，沒有被升格 Owner。
- **blocking 的權威漂移風險：** `R16-DECISION-RECORDS.json` 5 筆中只有 `DR-R16-001` 有 `source_anchor_ids`；`DR-R16-002`（authority=HISTORICAL、state=OWNER_APPROVED、by Owner）、`DR-R16-003`（OWNER_DELEGATED、OWNER_APPROVED、by Owner）、`DR-R16-005`（OWNER、OWNER_APPROVED、by Owner）都無 anchor/quote/locator/decision_ref，核准時間都與 O-CUR-02 同一秒 `2026-12-24T11:21:49Z`。目前看不出 Owner 曾逐字批准 DR-002/003/005 的命題（尤其是 PA 為唯一 intent ledger owner、push 與 release grant 切割）；validator `validate_r16.py:819-832` 只驗 enum 值與欄位存在，不驗授權來源。r17 若沿用這些 records 當 Owner 決策，必須重綁 anchor/quote 或降為 `AI_PROPOSAL`/`MAIN_DESIGN_CHOICE_UNDER_SCOPE`。
- **legacy ownership 邊界（non-blocking but must be explicit）：** r16 `dag.tsv` 共 235 列，其中 208 列（T01–T208）`owner`/`owner_repo`/`acceptance`/`rollback` 皆空白；44 列 legacy write_scope 跨 AES/CKRS/PA。`OWNERSHIP-ENFORCEMENT.json:119` 卻寫「Every DAG row ... each task includes ... owner」；`validate_r16.py:376,391-439` 只檢查 `T209+` 27 列。這是 r16 保留 legacy schema 的結果，但任何「全 235 task 都已單一 owner 強制」的宣稱必須刪除；r17 應在 T218 真正收斂 active T138–T149，並在剩餘 legacy 列標明歷史／非執行。
- **雙 ownership map（additive 但尚未同步）：** active root `AMBP/governance/OWNERSHIP-ENFORCEMENT.json` 仍是 r14-loop1（21 capability owners、無 r16_intent_boundary）；r16 版本是 r16-construction（24 capability owners、有 r16_intent_boundary）。T218/T219 尚未執行，兩者 bytes 不同；r16 README/authorization 有講清楚 candidate vs runtime，所以目前不是祕密雙真相，但 r17 必須鏡像同步並加 checker，不能同時把兩份當 current。

### 4.5 工具、技術、開源項目之降級判斷

就本次可檢視資料，**未發現**現行 `ACTIVE_REQUIRED` 的 mandatory 8 項目被改成 optional 或替換；`8/8` 有 r14 probe/consumer 收據，`not_covered` 有列，rejected duplicate core 也保留。真正問題不是「已降級」，而是 **r16 新 26 條 REQ 沒有被納入同一個具名 registry／coverage 與 validator**，以及 CEE/JIT/prefab 正式邊界尚未實作；加上 `W-JITOrch`/`W-Reviewer` 兩個空泛 workflow 條目過度簡略（N03）。R17 不應以「r14 的 229 清單 PASS」當成 r16 工具覆蓋 PASS。

## 5. Findings 總表

| ID | 分級 | 主題 | 重點 |
|---|---|---|---|
| AIT-B01 | **blocking** | Owner anchors 目前少 2 則 Owner prompt，validator 也不驗 raw rollout | 補 O-R17 anchors；不可把 GOAL 六點摘要或 audit 子代理 prompt 當 Owner 原話 |
| AIT-B02 | **blocking** | 28 legacy U* 仍標 `[explicit]` 印入 PACK01 | 與 legacy_turn_policy 矛盾；r17 必須分 authority 標 UNVERIFIED_LEGACY 並加負測 |
| AIT-B03 | **blocking** | 15 類／Native E2E／無人值守 self-check overclaim | 實際只有 8 check bucket + static helper；新 E2E/final audit 均 absent/planned |
| AIT-B04 | **blocking** | 工具／技術／選型／工作流 coverage 仍是 r14 原樣 | 0 個 required_by 覆蓋 REQ 131–156；CEE/JIT/prefab boundary 檔案/tests 尚未實作 |
| AIT-B05 | **blocking** | 4/5 DecisionRecords 無 Owner anchor 卻標 OWNER_APPROVED | DR-002/003/005 授權來源不可重算；validator 只驗 enum |
| AIT-N01 | non-blocking | 208/235 dag rows owner/rollback 空白、44 rows 跨 repo；enforcement 文字過廣 | 保留 legacy 可接受，但 r17 宣稱需收窄並真正收斂 T138–T149 |
| AIT-N02 | non-blocking | Governance ratio 只是 (REQ+CR)/78 heuristic；26 份 CR 模板重複 | 需以可稽核負擔指標取代，或合併冗餘 CR |
| AIT-N03 | non-blocking | `W-JITOrch`/`W-Reviewer` registry 條目空泛 | purpose 一行、source 只到檔名，無親子 receipt/接受條件細節 |
| AIT-N04 | non-blocking | live rollout 全檔 sha 已變，不等於 anchor snapshot sha | O-CUR-01/02 行 hash 仍對；r17 應存 snapshot/prefix digest |
| AIT-N05 | non-blocking | legacy PACK01 U06 仍印 credential-file 絕對路徑 | 與 anchors redaction 不一致；以安全 hygiene 修補，不改歷史 bytes |
| AIT-P01 | positive | 9 anchors raw/redacted/line/ordinal/locator 全數可重算 | 完整通過，無偽造或漂移 |
| AIT-P02 | positive | O-R15 未被升格入 r16 anchors/sources turns | 只在拒絕名單與負向要求出現 |
| AIT-P03 | positive | Digest/projection chain、bundle/PA receipts、rerun 可重現 | self-check/negative hash 與 committed 完全相同；21/21 mutants rejected；pytest 3 passed；PA compile/validate 僅核對既有收據，未重跑 PA CLI |
| AIT-P04 | positive | r16 新增狀態誠實：26 REQ/78 AC planned、26 CR open | README 明示仍 r14 runtime；bundle/PA compile 真存在 |
| AIT-P05 | positive | r14 範圍 registry 結構良好 | 229 named、30 ADR 全定義、alias collision 0、8/8 mandatory receipts、placeholders 不算 receipt |
| AIT-P06 | positive | CEE/JIT/prefab 目前單一 AES owner、child 無複本/無 import | 現況邊界清楚；但仍欠正式 r16 ADR/matrix 與 tests |
| AIT-P07 | positive | 新 tasks 單一 owner/repo、無 overlap；26 CR 與 REQ/task/AC 結構連結完整；AI 版本提案未升格 | T209–T235 scope/owner 檢查 PASS；DR-004 為 PROPOSED |
| AIT-L01 | limitation | 審查快照有 concurrent r17 WIP | 不代表 r17 最終品質；r17 交付前需 fresh review |
| AIT-L02 | limitation | 本次只跑本機 validator/pytest/靜態查核 | 未跑真 provider/host E2E、未重 probe 8 外部工具、未 push/readback |
| AIT-L03 | limitation | O-R15 `origin_evidence` 只有代表性 spawn_agent 行，非逐字對照 | 不影響 O-R15 非 Owner 的結論，但 origin 不可當逐字出處 |
| AIT-L04 | limitation | Quote-bound atoms/projections 尚未實作 | 現況只有檔案級 source_refs；REQ-148/T227 仍 planned |

## 6. 給 r17 的優先修補順序

1. **先補 anchors（B01）：** 將本報告 2.2 的兩個 locator 以 additive anchors 收進 r17；更新 `required_anchor_ids/required_locators/current_owner_anchor_ids`；validator 改成讀 trusted raw snapshot、重算 raw/line hash、join session/turn/timestamp，並新增「缺少 current Owner prompt」及「self-consistent forged anchor」負測。不要收 audit lane 委派 prompt，也不要把 GOAL 六點摘要當 quote。
2. **修 legacy authority（B02）：** `sources.json` 每個 legacy turn 分開 `authority=UNVERIFIED_LEGACY` 與 `provenance_status`，PACK01 不再印 `[explicit]`；加 negative mutant 禁止 legacy 被升 Owner explicit；對 credential-path 紅化做安全輸出（N05）。
3. **拆穿 E2E 綠燈（B03）：** 把 `native_e2e_ok` / `unattended_ok` 改為 honest enum（`NOT_RUN` / `STATIC_HELPER_ONLY` / `EXECUTED_LOCAL`），不要把 PLAN consistency 當成執行 PASS；實作 T222/T233 的 installed-only E2E、重啟/UNKNOWN reconcile 的 unattended 測試、T235 final audit，或保持 PLANNED 並重寫 MASTER §6；補偽造 E2E/unattended 的 negative mutants。
4. **重做 coverage map（B04）：** 更新 `TOOLCHAIN-REGISTRY`/`TOOL-COVERAGE`，把 REQ 131–156 的技術／工作流／開源／選型全部具名 mapping/disposition/ADR/consumer；實作 T220 的 `OWNERSHIP-BOUNDARY.json`、`capability-placement.json`、ADR/matrix 與 import-graph tests；把 `W-JITOrch`/`W-Reviewer` 補成可操作條目（N03）。
5. **重綁 DecisionRecords（B05）：** DR-002/003/005 要嘛附 Owner anchor locator/quote，要嘛降成 delegated/design decision；validator 需要求每個 OWNER_APPROVED 有真實 anchor ref（不只是 enum）。同步 active root/r16 ownership map，並把 legacy 208 rows 與 44 mixed scopes 的宣稱收窄（N01）。
6. **治理收斂（N02）：** 26 份模板 CR 可保留為 per-REQ 索引，但不要再宣稱 2.333 ratio 證明不過重；改用實際 task/CR/AC/gate/審查輪次/人工介入的 receipt 量測。

## 7. 重現路徑

- 本 lane：`research/aes-ambp-r17-upgrade-2026-12-25/lanes/audit-intent-tools/`
- Rerun receipts：`evidence/r16-self-check-rerun.json`、`evidence/r16-negative-rerun.json`、`evidence/r16-pytest-rerun.txt`
- Machine-readable findings：`findings.json`
- 本 lane 未造成最終 canonical repo、受審 r16 檔案、r17 產物或其他 lane 的留存 byte 變更；受審 r16 核心檔案 SHA-256 前後一致（r17 WIP 由 Main 同步建置，見 AIT-L01）。
