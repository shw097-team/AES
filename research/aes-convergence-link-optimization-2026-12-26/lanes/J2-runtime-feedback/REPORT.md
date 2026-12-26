# J2 Runtime Feedback Loop：AES 即時閉環驗證研究

- **Lane**：`J2-runtime-feedback`（唯讀外部研究）
- **研究日／擷取基準**：2026-12-26（Asia/Taipei；`2026-12-26T21:14:23+08:00`）
- **嚴格窗口**：`2026-11-01` 至 `2026-12-26`（含端點；官方 metadata／GitHub commit UTC／arXiv 日期）
- **Claim ceiling**：外部文獻綜合與 additive engineering contract；未在 AES 執行新實驗，不構成 qualification。
- **來源**：本文列帳 23 筆窗口內來源；逐筆 URL、publisher、發布／修訂日、擷取時間、短摘、AES 關聯與反例限制見 `sources.json`。

## 1. 七條高信心裁決

> 「高信心」指多筆窗口內證據在方向上收斂、可直接落成 fail-closed 契約；不代表 preprint 已 peer review，也不把外部效果量當 AES 預期倍率。

| ID | 裁決 | 主要證據 | 反證／限制 |
|---|---|---|---|
| **V1** | **AES 的 `PASS` 只能由可重算 deterministic receipt 產生；LLM judge 只能是候選排序器，不得單獨判 PASS、解鎖 gate 或把 generated-test 升為 blocking。** | Google Cloud：37 個自測 PASS 有 27 個敗於 secret key；prompt 自稱測 304 corner cases、日誌只有 37（8× overclaim）；keyless AI judges 只抓約 5% bugs，半數 finding 是誤報。VeriBRT 將 deterministic evidence 用於重生、uncertain evidence 僅作 ranking。[S01,S04,S08] | CodeVerifier 顯示生成式 verifier 可低成本排序（9B judgment 在 residual errors 約等於 8 extra tests），但它是 reward/ranker 訊號，不是 fail-closed oracle；Codex reviewer 實驗亦見 high-effort Claude 仍接受 41% wrong patches、Gemini 高 effort 錯拒 33% correct，無設定為可靠 gate。[S13,S22] |
| **V2** | **LLM generated test-fail 先入 `PROPOSED` 隔離區，不得直接阻擋 mission 或盲目改碼；只有 syntax、clean-sandbox reproduce、獨立 oracle 交叉驗證與 minimize 後才升 `CONFIRMED_BLOCKER`。** | 742 tasks／3 Python benchmarks：test-pass 聚合後多可靠，但 most test-fail feedback 在 every model condition and test type 都 unreliable；LLM judge 篩過後 most accepted 仍不可靠。TCG 以 syntax + execution cross-validation 篩 reliable tests，18 設定平均 Pass@1 +6.63%～25.59%。[S06,S07] | 不可反推「generated tests 無用」：TCG 顯示 curation 後有效；Google 把 surviving mutants 變成修補清單後，held-out weak-suite gaps 降 14%（p=0.008）。但 curation 需獨立 oracle，不能由同一模型自判。[S01,S02,S07] |
| **V3** | **數值／約束任務的 acceptance 必有顯式 `ConstraintSpec + ResidualReceipt`；模型不得自訂 tolerance、忽略 NaN/Inf、或以「輸出合理」取代殘差與不變量。** | SWE-Quant：200 任務、26,847 executable tests、offline fail-closed grading；最強模型解 <60%，72.0% 失敗來自 silent quantitative/regression violations（一般 SE 錯誤 9.7%）。QuantLib spec properties（totality、parameter-degeneration limits、model-free bounds、monotonicity）在最少偏差批次旗標 37/126（29.4%）真缺陷；live audit 30 findings、17 已上游修補。[S09,S11] | QuantLib pooled 53.6% 是過採樣上界，非通用召回率；Spec-Driven PBT 找到不同 bug（約 60% 僅單方法找到）且少寫 2.4× tests，但 PBT 不是 proof，仍需 spec＋implementation 對照與 curated oracle。[S09,S10] |
| **V4** | **一次成功不等於 closure：gate 必須同時滿足 target acceptance 與 prior-passing regression ratchet；partial success、刪弱舊測、新增 mock/stub 假綠，判 blocking 或 INSUFFICIENT。** | PCRR：67 個 partial-success states 的完整 recovery@1 僅 11.9%～23.9%，修好 target 同時破壞舊功能是結構化失敗。Google 報告：Ratchet gate 只封鎖新破壞或消失的先前通過項；Zero-Mock AST gate 擋新增 mock/stub；linter/type checker 漏掉 100% 被 answer key 抓到的功能 bugs。[S02,S12] | 主幹不必假設全綠；ratchet 綁定修改前 known-passing baseline digest。Zero-Mock 只套新增 agent-generated verification tests／gate scripts，既有合法 doubles 用 allowlist，避免全域誤殺。[S02] |
| **V5** | **執行與回饋閘門 fail-closed：deny-default sandbox、隔離 egress/secrets、total parser 拒絕 duplicate/unknown/malformed；validator/hook crash、timeout、無 verdict、coverage 降級一律 DENY/ABSTAIN。** | Codex sandbox 預設 `(deny default)`、network 預設關、explicit deny 優先；官方承認 host read／`node_modules` 仍有盲點。Gate 崩潰研究：四個 subprocess harness 60/60 在 hook crash 後仍允許寫入；CallDiff 對 malformed/duplicate-key 可 fail-open 10/12；AEIF 2,639 hooks 有 422（16.0%）fail-open-prone；CCA 指 stale evidence 造成 false assurance。[S03,S15–S17,S20] | blanket fail-closed 有可用性反例：stale cache 產生 136 false allows，但 blanket fail-closed 也 admits none；故「副作用 deny」與「狀態明示 ABSTAIN/ESCALATE」分開，不可無限等待或靜默 PASS。[S21] |
| **V6** | **修補迴圈資源有界並按 failure family 斷路：同 family 達上限即升級到新 oracle／不同模型族／人工；禁止無新證據的第三次盲重試，回滾點是最後已驗證 checkpoint。** | Google 將 surviving mutants 作 repair list、最多 2 cycles，held-out gaps −14%、code quality 無下降；單獨 post-design AI spec check 反令未旗標項失敗率 6.8% vs 5.1%。同模型重試錯誤相關：GPT-4o 一錯後再問同模型 20.8% 正確／問人 51.1%，三錯後 7.4%／55.9%。[S01,S02,S14] | `2` 是對齊窗口實驗的 AES 預設政策，不是外部證明最佳常數；ChatBench 非 coding benchmark。只有新 oracle、不同 family、縮小 counterexample 才可開新 attempt。[S14] |
| **V7** | **Mutation／differential fuzzing 只作探索回饋：以 held-out mutants、container/syscall effect oracle 驗證；survivor／divergence 先最小化、重現、curate，才升 deterministic regression 或 blocker。** | Google 以 held-out mutants 評分，避免同批自證；α-Smith 用 reference semantics 做 workflow differential testing，100% precision vs 26% baseline、24h/framework budget、108 bugs；DiffScope 以 container/syscall boundary 判 effect，9,974 determinate outcomes 與人工一致，command-text matching F1 ≤0.08。[S02,S18,S19] | α-Smith 對象是 agent frameworks；DiffScope 是 10 harness／2 models decoy benchmark；Google 14% 是單一來源內部實驗，窗口內未見獨立重現。campaign findings 不可直接 blocking 或外推命中率。[S02,S18,S19] |

## 2. 交叉比對與矛盾解讀

| 張力 | 支持一方 | 反駁／限定一方 | AES 合成裁決 |
|---|---|---|---|
| Generated tests 可不可信 | TCG curation 後提升 Pass@1；Google mutants 回饋改善測試強度。 | test-fail 多不可靠；self-written suites 漏 27/37；LLM judge 接受者仍多不可靠。 | **分訊號、分狀態**：test-pass 是弱證據；test-fail 先隔離；curation＋independent oracle 後才 blocking。 |
| 生成式 verifier 能否替代執行 | CodeVerifier 1 judgment ≈ 8 tests；hard TACO 比 64-way 平行執行快 6.5×。 | keyless judges 5% bug recall／半數誤報；CodeVerifier 需 execution outcomes 校準；無 AI reviewer 是可靠 gate。 | **角色分離**：judge 只排序下一步 deterministic check；PASS 仍由 execution receipt 簽發。 |
| 迭代回饋還是 parallel sampling | 有界 mutation repair 2 cycles 得 14%；medium LLM-test feedback 得 24.1%。 | 難題 ground-truth hint 5.3%／LLM-test 20.4%，同預算 best-of-N 勝所有 iterative feedback；同模型重試錯誤相關。 | **先有界修補；無進展即換來源／平行候選**；hard task 不以同模型盲重試燒預算。 |
| Fail-closed 會不會全卡死 | hook crash fail-open；partial parser；16% fail-open-prone hooks。 | blanket fail-closed 零核准；budgeted lease 可零 false authorization 並保留部分 certify。 | **副作用 fail-closed；狀態機可終止**：DENY/ABSTAIN 必帶 reason、owner route、deadline，timeout 不得靜默放行。 |
| 更高 effort／第二位 reviewer | 跨模型族／persona diversity 可破 rubber-stamp。 | 高 effort 仍接受 41% wrong patches；Gemini high 錯拒 33% correct；同族 reviewer 放大盲點。 | **多樣性用於發現，不用於宣告完成**；reviewer diversity 不是 acceptance oracle。 |

## 3. Additive contracts（不改既有 schema，新增 sidecar）

### `RuntimeFeedbackEnvelopeV1`
每次執行後立即寫入不可變 sidecar：

```text
run_id, subject_digest, toolchain_digest, policy_digest
execution: argv_digest, env_digest, exit_code, timeout, signal
outputs: stdout_sha256, stderr_sha256, artifact_manifest_digest
checks[]: {check_id, check_version_digest, kind,
  state: PASS|FAIL|INSUFFICIENT|NOT_RUN, deterministic: bool,
  command_digest, expected, observed, evidence_ref, coverage_receipt_ref}
verdict: PASS|BLOCKED|PARTIAL_SUCCESS_REGRESSION|INSUFFICIENT|ESCALATED
verdict_reason[], validator_attestation_ref, advisory_judge[]
```

**不變量**：只有全部 required deterministic checks PASS 且 attestation 有效才 `PASS`；LLM judge 欄位永遠 advisory。缺 schema、stdout/stderr digest、tolerance、validator crash/timeout、duplicate/unknown field、NaN/Inf 未宣告處理 → `INSUFFICIENT` 或 `BLOCKED`。target PASS 但 prior-passing ratchet FAIL → `PARTIAL_SUCCESS_REGRESSION`，帶 rollback checkpoint。budget／family cap／coverage 降級 → `ESCALATED`，不得靜默 PASS 或第三次同 family 無證據重試。

### `RepairTicketV1`／`ConstraintSpecV1`／`ValidatorAttestationV1`
- `RepairTicketV1`：`failure_family, severity, epistemic_state(CONFIRMED|PROPOSED|INSUFFICIENT), reproducible N/N, oracle_crosscheck, minimized_counterexample_digest, allowed_scope, attempt_index, max_attempts_by_family, checkpoint_digest`。只有 `CONFIRMED` 可 blocking／消耗正式 repair cycle；`PROPOSED` 只進 curation queue。
- `ConstraintSpecV1`：domain bounds、units／scale、absolute/relative/ULP tolerance、strictness、finite/NaN 規則、conservation／bound／monotonicity invariants。`ResidualReceiptV1` 記 expected、observed、residual、threshold、pass；tolerance 未宣告即 invalid → `INSUFFICIENT`，不得由模型猜。
- `ValidatorAttestationV1`：validator code/config digest、negative fixtures 全數正確阻擋的 digest、boundary coverage、toolchain/policy fingerprint、valid_until。任何 subject／policy／tool／model 改變即 stale，舊 claim invalid。

## 4. 具體 additive 工作包

| WP | 契約／內容 | 可判定驗收 | 對接父研究 |
|---|---|---|---|
| **WP-J2-01 Deterministic feedback decision engine** | `RuntimeFeedbackEnvelopeV1`＋verdict precedence；judge 輸出獨立 `advisory[]`。 | malformed、duplicate key、missing digest、NaN、timeout、missing attestation 全部不得 PASS；judge-only 路徑 0 次可產生 PASS。 | WP-00D, WP-02A |
| **WP-J2-02 Generated-test quarantine & curation** | `PROPOSED→CONFIRMED`：clean sandbox reproduce、independent oracle、minimize、regression promotion。 | 未重現或 oracle 未交叉驗證之 test-fail 100% 留 `PROPOSED/INSUFFICIENT`；CONFIRMED ticket 必帶 N/N repro 與 oracle digest。 | WP-02A, WP-02D |
| **WP-J2-03 Constraint/residual & spec-property pack** | `ConstraintSpecV1`＋`ResidualReceiptV1`；spec-derived 與 implementation-derived properties 分帳。 | numeric task 無 tolerance/residual schema 不得 PASS；NaN/Inf/out-of-bound/strict-boundary fixtures 全 block；PBT finding 不標 proof。 | WP-02D, WP-06A |
| **WP-J2-04 Regression ratchet & verification integrity** | 綁修改前 known-passing baseline；`ZeroMockScan` 只掃新增 verification tests／gate scripts，allowlist 例外。 | 任一 prior PASS 消失或轉 FAIL → `PARTIAL_SUCCESS_REGRESSION`；新增未允許 mock/stub、刪／skip 舊測 → `BLOCKED`。 | WP-02A, WP-02D |
| **WP-J2-05 Fail-closed sandbox/parser/guard + attestation** | deny-default profile、egress/secret canary、total parser、guard crash/timeout/coverage degrade → ABSTAIN；`ValidatorAttestationV1`。 | crash、timeout、malformed、unknown、partial-token 注入全 fail-closed；coverage 缺失不得繼續副作用；stale attestation 使 claim invalid。 | WP-00D, WP-02A |
| **WP-J2-06 Bounded repair & family breaker** | family ledger、預設同 family 最多 2 個 confirmed attempts、checkpoint rollback、換 oracle/family/human route。 | 第 3 次同 family 無新證據 attempt 被拒；budget 耗盡必 `ESCALATED`；regression 回滾 digest 可重算。 | WP-02B, WP-02C |
| **WP-J2-07 Judge routing shadow & curated mutation/differential** | judge 僅排序 deterministic checks；campaign 用 held-out mutants、effect-level oracle；finding 先 `PROPOSED`。 | judge 建議無 execution receipt 不得 blocking；survivor/divergence 經 minimize+reproduce 才升 regression；campaign 有 wall/tool/attempt cap。 | WP-02D, WP-04A, WP-06A |

## 5. 搜尋／擷取限制與 NO_MATCH_AFTER_CUTOFF

- **窗口**：所有列帳來源發布／首次提交日 2026-11-01～2026-12-26；修訂日亦僅取窗口內。逐筆保留 `published_date`、`revised_date`、`date_basis`、`captured_at`。
- **抓取限制**：初段 `web_search` 額度耗盡後，停止擴大探索，只直接讀已定位的官方 URL、官方 RSS、GitHub API／raw 與 arXiv 摘要／搜尋頁；未做大規模系統性回顧、未取得閉源全文、未重現外部實驗。Google Cloud blog 與 GitHub technical report 同源，不是兩個獨立研究；arXiv 均為 preprint，未確認 peer review。
- **不確定性**：14%、29.4%、6.63–25.59% 等均只屬各來源樣本，不作 AES 預期倍率；高信心是契約方向，不是統計外推。
- **NO_MATCH_AFTER_CUTOFF（本次已檢索範圍）**：
  1. 針對 AES 類證據門禁的 peer-reviewed／ISO-IEC-IEEE／NIST 規範條文：`NO_MATCH_AFTER_CUTOFF`。
  2. 直接以數值殘差／ULP 驅動 coding agent 下一輪修補的門檻研究：`NO_MATCH_AFTER_CUTOFF`；僅 SWE-Quant、QuantLib spec-property 相鄰證據。
  3. Google 14% held-out mutation 結果的獨立重現：`NO_MATCH_AFTER_CUTOFF`。
  4. AES 同款 canonical JSON duplicate-key／partial parser 實測：`NO_MATCH_AFTER_CUTOFF`；僅 CallDiff、gate failure semantics 作 threat-model 相鄰證據。
