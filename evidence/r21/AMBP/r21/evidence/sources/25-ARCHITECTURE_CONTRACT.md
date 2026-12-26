# ARCHITECTURE CONTRACT｜分級驗證、證據複用與鏈路契約

> 狀態：**PROPOSED／RESEARCH_AND_PLANNING_ONLY**。不是 Owner grant，不是已落地 Runtime。  
> 設計原則：AES 仍是 thin control plane；不新增第四 Runtime、第二 Registry、常駐 daemon 或排程器。沿用現有 `src/aes`、SQLite/JSON receipt、CKRS `knowledge_v1`、PA compiler。

## A. 不變量（不可跨越）

1. **保真優先**：意圖、oracle、scope、subject digest 與獨立 FSAR 不得被 cache 或分級繞過。
2. **歷史不可變**：r14–r20 的 `AMBP/`、`evidence/`、release ZIP/tag、trust anchor 只能讀，不得補欄位、縮小或去重。
3. **raw ≠ semantic**：release pin、ZIP/tree hash、manifest 用 raw bytes；LF/BOM 正規化只能用於額外 semantic/cache key。兩者不得互相取代。
4. **未知即全量**：依賴圖缺漏、工具/策略版本未知、動態輸入不可枚舉、critical 路徑或安全/證據偽造類變更 → FULL。
5. **獨立審查不外包給 cache**：subject 變則 fresh FSAR；同一 subject 未變時可沿用「仍有效」之 receipt，但不是把舊 PASS 當新審查。
6. **宣稱只認 receipt**：machine claim 由 gate 驗完 outcome predicate 後產生；人手 narrative 不得填結構化 verdict 欄位。
7. **保護級永不自動降級**：安全、證據偽造、scope bypass、credential exposure、historical rewrite、claim-before-evidence 永遠 BLOCKING。
8. **計量只報誠實值**：未量 = `null / NOT_MEASURED`，不是 0；cached token 總量不是浪費單一指標。

## B. 建議資料模型（additive）

### B1. `AES_EVIDENCE_GRAPH_V1`

```json
{
  "schema": "aes.evidence_graph.v1",
  "graph_digest": "<sha256 canonical graph>",
  "nodes": [
    {
      "id": "node:test:test_req_116_positive",
      "kind": "TEST|ORACLE|REQUIREMENT|SOURCE|TOOL|POLICY|REVIEW|RECEIPT",
      "raw_digest": "<sha256 bytes>",
      "semantic_digest": "<sha256 normalized optional>",
      "locator": "AES/v1/tests/test_req_116_positive.py:1-36",
      "owner": "aes-core",
      "version": "1"
    }
  ],
  "edges": [
    {"from":"src/aes/plan_registry.py","to":"node:test:test_req_116_positive","relation":"exercises"},
    {"from":"REQ-AES-116","to":"node:oracle:87","relation":"covered_by"}
  ],
  "unknown_policy": "FULL_SCOPE"
}
```

圖由現有 `oracle-lock.json`、`dag.tsv`、`TRACEABILITY.tsv`、tests/import 規則與工具/策略 pin 生成。任何無法歸因的 input 記為 `UNKNOWN`，routing 必須升 FULL。第一版不必做完美 AST 資料流；**假精確比明示不完整更危險**。

### B2. `AES_CHECK_SPEC_V1` 與 cache key

```json
{
  "schema": "aes.check_spec.v1",
  "check_id": "oracle:AC-AES-196",
  "command": ["python","-B","-m","pytest","...::test_req_116_positive"],
  "input_raw_digests": {"AES/src/aes/plan_registry.py":"<exact-sha256>"},
  "input_semantic_digests": {"AES/src/aes/plan_registry.py":"<optional-normalized-index-only>"},
  "oracle_digest": "<sha256 oracle-lock/scope contract>",
  "test_digest": "<sha256 test module>",
  "assertion_digest": "<sha256 assertions/cases>",
  "fixture_digest": "<sha256 fixture closure>",
  "helper_digest": "<sha256 helper/import closure>",
  "toolchain_digest": "<sha256 python+deps+runner>",
  "runner_digest": "<sha256 runner script>",
  "policy_digest": "<sha256 routing/oracle/severity policy>",
  "scope_digest": "<sha256 scope>",
  "platform": "windows-x64",
  "python_digest": "<sha256 interpreter identity/version>",
  "dependency_digest": "<sha256 pinned dependency closure>",
  "env_flags": ["PYTHONDONTWRITEBYTECODE=1","PYTHONUTF8=1"],
  "check_version": "2"
}
```

`cache_key = SHA256(canonical_json(check_spec))`。**raw input digests、oracle/test/assertion/fixture/helper closure digests、scope/policy/toolchain/runner/platform/Python/dependency/env flags 任一改變即 cache miss**。`input_semantic_digests` 只供非權威索引，不得放行 cache 或取代 raw pin。以下任一不成立亦 miss/rerun：原始 receipt 存在且 digest 自洽、exit code/verdict PASS、policy/check 版本相符、未過 TTL、全部 inputs 仍存在且 raw hash 相符、無 `UNKNOWN` dynamic input。

**Payload 與 run metadata 分離**：timestamp、duration、temp path、host name 不入 payload cache key，也不入「可重用 payload digest」；但仍保留在 provenance metadata。ADV-1 的 temp 路徑寫入 receipt 是需修正的實例。

Cache hit 記成 `REUSED_VERIFIED_RECEIPT`，引用原 receipt digest，不改寫原封存檔；cache 位於非封存、可清除的目錄，例如 `.aes-cache/` 或 OS temp。cache 清除永遠安全，只是下次重跑。

### B3. `AES_GATE_DECISION_V1`

```json
{
  "schema": "aes.gate_decision.v1",
  "subject_raw_digest": "<sha256>",
  "base_commit": "<git>",
  "target_tree": "<git or digest>",
  "changed_files": [{"path":"...", "class":"DOC_PROSE|DERIVED|CODE|CONTRACT|SECURITY|RELEASE|UNKNOWN"}],
  "tier": "LIGHT|EVIDENCE|AFFECTED|FULL|RELEASE_FULL",
  "forced_full_reasons": ["UNMAPPED_INPUT", "CRITICAL_PATH", "CONTRACT_CHANGE"],
  "selected_checks": ["..."],
  "reused_checks": ["..."],
  "rerun_checks": ["..."],
  "excluded_checks": [{"id":"...", "reason":"not_in_affected_closure"}],
  "shadow_full": {"executed":true, "disagreements":0},
  "decision": "PASS|FAIL|HOLD|DENY",
  "claim_ceiling": "TEST_ENV_ONLY"
}
```

每一決策都必須能 `--explain`：為何選此 tier、哪些 input 導致、哪些被排除。Shadow 模式下 `shadow_full.executed=true`，所以省時尚未發生；這是啟用前校準。

### B4. 分級規則（保守版）

| Tier | 觸發 | 必跑 | 不可省 |
|---|---|---|---|
| `LIGHT` | governed subject 內 prose/doc 變更，且不改 structured claim、contract、version、plugin/release；只省重型 deterministic tests/oracle | 輕量 docs/claim-marker schema、manifest fragment、**fresh independent FSAR** | FSAR 不可省；shipped plugin/release/docs 變更不算 LIGHT；README/AGENTS/HANDOFF/OWNER/contract 仍屬 governed subject |
| `EVIDENCE` | 只重建 derived evidence/manifest，不改 governed subject source | deterministic rebuild、引用解析、provenance digest、**接受用 evidence 的 fresh FSAR** | 不得覆寫歷史 evidence；output 必須新路徑 |
| `AFFECTED` | code/test 有完整映射，且不碰 critical/security/contract/oracle | affected tests + contract invariants + secret scan + fresh independent FSAR；manifest delta | 只可在 shadow 證明清白後啟用 |
| `FULL` | contract/schema/oracle/toolchain/security 變更、未知輸入、closure >80%、任何 critical path | 全 oracle/tests、contract/security、fresh FSAR | 預設安全 fallback |
| `RELEASE_FULL` | 版本/ZIP/tag/release grant/readback | 全量 + release gate + manifest full verify + remote readback | 不得用 LIGHT/AFFECTED 宣告 release |

若 product change 包含 plugin/release ZIP 內 docs（例如 shippable README），因 ZIP/tree 會變，必須是 product/release rebuild，不可當純家務。Shipped 與 non-shipped 由 path+artifact manifest 判定，不靠檔名。

### B5. 失效傳播與全量 backstop

- 以 graph reverse closure 從 changed paths 找受影響 checks；任何 `UNKNOWN`、缺 node、stale graph digest、規則變更 → FULL。
- Shadow 期間：每次仍跑 full，但另算 proposed subset，記 disagreement（would-skip 中實際 fail 的 severity）。至少 30 samples 或 2 個 release cycle，且 high-severity false negative = 0，才可提 Owner 啟用。任何 false negative → 自動回退 FULL 並新增 regression。
- 校准 backstop：每 N 次（初始建議 10）或每個 release train 仍跑 FULL；歷史洞 replay 每次政策版本變更必跑。外部 Tuist 12-19 示例顯示歷史式選測可省時但漏抓；不得以 cache hit ratio 取代召回率。

## C. 打地鼠四件套（具體契約）

1. **封閉 schema**：machine contract 用 JSON Schema/typed parser，`additionalProperties=false`（或明列 extensible map），enum/type/required/foreign-key 由生成器共用；自然語言只填入結構化 discriminated slots，禁止靠全文 regex 猜語義。
2. **同族熔斷**：finding 需 `family_id`（規則/不變量 ID，不是錯誤訊息 hash）；連續 2 輪 blocking → `ESCALATE_REQUIRE_RCA_AND_CLASS_FIX`，同實例不得第 3 次 patch；清除需 strategy-change receipt + replay pass。沿用現有 state，不加 daemon。
3. **嚴重度地板**：`severity_policy.json` 定義 classes 與 protected flags；default floor `ADVISORY`，protected floor `BLOCKING` 不可 override。降級需 `reason_code`、policy version、reviewer；原 finding 仍保留。
4. **property/fuzz**：限定不變量與有限 campaign；counterexample 最小化→人工/第二來源確認→deterministic regression。LLM 生成的 test-fail 未經 curation 不得直接 blocking。Flaky auto-rerun ≠ quarantine；quarantine 需 owner、到期、退出率與誤殺率，protected invariant 不接受 flaky 例外。

## D. 宣稱、登記冊與結案

- `CLAIM_RECEIPT_V1`：gate 驗完後另存；欄位 `verdict, status, subject_digest, receipt_digest, scope_digest, oracle_digest, plan_digest, claim_ceiling, issued_at, expires_at`。
- 文件只可放 `<!-- AES:CLAIM id=... digest=... -->` 或清楚的 generated block，gate 驗 receipt digest/subject；自然語言出現「完成/released」不應被粗暴 regex 當 claim，避免自造黑名單問題。
- Finding registry 以 **ID set** 對帳：expected = lane findings 的 union；missing/duplicate/尚未終態/無 disposition proof → FAIL。Terminal 包含 `FIXED, DEFERRED_OWNER, NOT_APPLICABLE, DUPLICATE`；`DEFERRED_OWNER` 需 owner decision ref。
- Chore lane / scope fence：`PRODUCT_CHANGE, EVIDENCE_REBUILD, NON_SHIPPED_CHORE, FOLLOWUP_NEW_GOAL, OPERATIONAL_FOLLOWUP` 五類；closeout 後無新 grant 只允許 operational follow-up（install/readback/cleanup）並記 receipt，不新開版本；發現真缺陷 → 新 additive CR/版本。

## E. 治理與節點完成

- 在現有 CLI 增單一 `loop step` wrapper（不是新 scheduler）：讀 state → 列 READY → 給 executable command → `advance` 時強制：
  - artifact 必須存在、相對路徑安全、sha256 記入；
  - verifier 必須 exit 0 且 receipt digest/verdict PASS；
  - `evidence-ref` 必須解析到存在的 evidence node，不接受只是字串；
  - state 寫入 `completed_by`、`tool_version`、`artifact_digest`。
- 任何 orchestrate/jit-advance 未跑的 mission，在 CLOSEOUT 記 `GOVERNANCE_NOT_RUN_DECLARED`；不得寫「已依 orchestrate 全程治理」。
- 度量：治理執行率 = 真跑必要步驟 / 必要步驟；手動命令數/step、schema error 次數、每步 friction time。

## F. 五鏈＋兩斷點

### Link 1 模型

`capability_admission = task_need ∩ model_capability ∩ provider ∩ harness ∩ policy ∩ health`。每次決策記 chosen model/effort/path/reason；嚴禁永久 `high`。A/B 同一凍結任務集、同 repo snapshot、交錯順序；量 quality/false-completion、wall、turns、tool errors、cached/prompt tokens。A/B 未達 parity 前，現行 router 保留為 fallback；不先砍它。先重收 wired catalog，因主報告對 `parallel=False/text-only` 的宣告與目前檔案互相矛盾。

### Link 2 工具

所有 agent-facing CLI：每子命令 help、最小可複製 example、錯誤碼→原因→修復、JSON output 與穩定 exit code（argument 2 / denied 2 / runtime/blocking 非 0 區分清楚）。範例由 parser 生成並在 CI 真跑 smoke，避免 docs drift。

### Link 3 證據

先單一裁決 CKRS U1 或 local-bridge；AES gate 實際消費 `knowledge validate-ledger` / `evidence-span`。**新寫入、非歷史、非 pinned** evidence body 以 hash/content-addressed reference 單存，報告只放短摘與 locator；r14–r20 封存/受 pin body 永不刪除或去重。U1 未設 → `NOT_CONFIGURED/PARTIAL`，不自己寫 web fetch 繞過。

### Link 4 上下文

Lane request = task slice + intent/constraints/acceptance digest + source locators + output schema。回傳 = `{verdict, evidence_refs, artifacts_with_digest, unresolved, limitations, confidence}` 上限；長文只落檔。保持 prefix 穩定，不重寫早期訊息；compaction record 說明保留/刪除/合併。量 cached re-read、copied bytes、lane return bytes，同時測 fidelity/quality；不可只追 token 降幅。

### Link 5 治理

見 E；完成綁 artifact hash + verifier PASS，不是只綁 existence。以 session replay 量實際 orchestrate/grant/jit-advance 執行率。

### Link 6 入口／三地

`CURRENT.json` generated current pointer；archive cutover 兩階段（freeze list + active lock → copy/hash/redirect → Owner move）。三地/多 profile 使用同一驗證矩陣：scope case、route M1/M2、bind-goal/import-native 串跑、binding_v1 LF、anchor shipped bytes、task_id、post-closeout operational follow-up。VM Muse 沒有可讀 live 證據前只寫 `NOT_VERIFIED`。

### Link 7 宿主

`HostAdapter` 契約只暴露 capabilities/read/write/run/spawn/plan_export/emit_receipt；Codex adapter 包住現行行為；上層不得出現 `codex` 執行檔字串或 `~/.codex`。用 fake adapter + 真正沒有 `codex` PATH 的乾淨 VM/container 跑 conformance；未通過前不宣稱 host-neutral。

## G. 必要負向／紅隊測試（提案驗收）

1. unknown/stale dependency → FULL；不得 skip。
2. critical contract/security/oracle 變更 → FULL；不得被 explicit class 降級。
3. oracle/test/assertion/fixture/helper/scope/toolchain/runner/platform/Python/dependency/env/content/policy 任一變 → miss。
4. raw pin 拒絕 CRLF/BOM 變體；只有獨立的非權威 semantic index 可相同，且不得放行 cache。
5. 獨立 FSAR 未重跑、digest 不同、過期、來源改 → DENY。
6. finding 少一 ID、重複、無 disposition proof → FAIL。
7. register count 不變但 ID 一進一出 → FAIL。
8. unbacked/mismatched structured claim → FAIL；普通散文不誤報。
9. protected severity 嘗試 advisory → BLOCKING；style finding 可 advisory。
10. module 無 artifact/空檔/錯 hash → node DONE 拒絕。
11. ticket/lease 過期/錯 scope/錯 plan → DENY（沿用）。
12. archive move active writer 存在 → refuse。

## H. 原型（本研究的可驗證 HARNESS）

`scripts/convergence_harness.py` + `scripts/test_convergence_harness.py` 以標準庫實作 routing/cache/family/register/severity/claim 7 組契約，共 **17 tests 全數 PASS**；LIGHT 仍含 fresh FSAR；cache key 採 raw bytes + 完整 oracle/test/fixture/helper/context closure。收據見 `evidence/harness/receipt.json`。它是設計可反駁的 demo，不是 AES runtime 變更。

