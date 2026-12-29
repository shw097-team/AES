# PATCH_BASE RCA（卡21）

## RCA-C21-01 — HCS-S6-012 / HCS-S6-040（同根因，只修一次）

- **Observed**：P2 policy v1.0 facts 沒有 `visibility/remote_owner/audience`；`policy_engine.evaluate(GIT_PUSH_BRANCH)` 在四個 evidence 為 true 時對 public repo 也回 `AUTO/RUN_AUTO`。`release_gate_pev3` 已有部分檢查，但 policy facts/核心 PDP 入口仍 fail-open。
- **Root cause**：CLASS-R-01 / DC-PUSH-RESEARCH-BRANCH 只在 P1 backlog 標成完成，沒有把「Owner 私有 remote」條件寫入 policy facts 與 PDP；呼叫端自填的 facts 沒有區分為不可信宣告。
- **Fix**：
  1. 新增 active policy v1.1.0（TIGHTEN）與 schema v1.1：新增 optional facts `visibility/remote_owner/audience/push_variant` 與 enums；push class obligations 增加 `AUTHORITATIVE_REMOTE_FACTS_REQUIRED`、`REMOTE_PRIVATE_OWNER_ONLY`。歷史 r21 政策/schema bytes 不動。
  2. `policy_engine.evaluate` 對 `DC-PUSH-RESEARCH-BRANCH` 加入 fail-closed guard：
     - 呼叫端 raw visibility 不採信；
     - 需 wrapper/PIP 傳入 authoritative、verified、fresh、conflict-free provider observation；
     - 缺值/未知/衝突/過期/來源不明/自填 private 但實查 public → 永不 AUTO；
     - tag/merge/release → ESCALATE；force → FORBID；
     - 僅 `branch` + `PRIVATE/OWNER/OWNER_ONLY` 且權威 facts 全綠才 AUTO。
  3. 第二入口 `release_gate_pev3.evaluate_release_action` 以 signed visibility/facts receipts 驗證；本次矩陣覆蓋確認 branch/private 才 ALLOW_AUTO_PRIVATE_REMOTE，其餘非 AUTO；偽造 public→private receipt 被拒。
- **Negative matrix**：48 rows（policy engine 20 + authority 7 + release gate 20 + forged 1），全部符合預期；見 `NEGATIVE-MATRIX-RECEIPT.json`。
- **Mutation**：停用 guard 後 matrix 測試轉紅；還原後轉綠（見 `../PATCH-BASE-MUTATION-RECEIPT.json`）。

## RCA-C21-02 — HCS-S6-046（條件升級 PATCH_BASE）

- **Observed**：`policy_runtime.make_guardian_review()` 是公開函式，可用 caller 提供的 subject_digest 直接 mint `AES_INDEPENDENT_GUARDIAN_REVIEW_V1`（hash-only）；`AmendPipeline.propose()` 與 `governance.policy_amendment()` 對該 receipt 只驗 digest/欄位，不驗 issuer/signature/trust anchor。實際跑出 forged guardian PASS → `AUTO_ADOPTED`。
- **Root cause**：guardian 自簽／無外部 principal、無 signature 驗證；`red_team_report` 自己也以同樣方式自簽。
- **Fix**：
  1. `make_guardian_review()` 改為只回 `AES_GUARDIAN_REVIEW_DRAFT`（不可用）。
  2. `_validate_guardian_review()` 只接受 kind `AES_INDEPENDENT_GUARDIAN_REVIEW_V1`，要求 pinned external `guardian-policy-verifier.json` anchor、Ed25519 簽章、issuer/key id、author≠reviewer、subject/version/digest、issued/expires、fresh context、non-self-approval；缺 anchor 一律 fail closed。
  3. `AmendPipeline.propose` 傳入 `now`/candidate version；`governance.policy_amendment` 也改用同一驗證器。
  4. `red_team_report` 不再自簽；RT-09 同時檢查 self-minted draft 被拒。
- **Negative**：self-minted、manual finalize hash-only、attacker key、wrong issuer、wrong key id、replay、tamper subject/hash、expired、non-PASS 全拒；positive signed control 綠。

## RCA-C21-03 — HCS-S8-012 (R1-A1)（條件升級 PATCH_BASE）

- **Observed**：`validate_tuned_package(require_independent_review=False)` 與自洽 unsigned review path 接受 `provider_pin.observed_receipt_sha256="f"*64`、改寫 provider/model、改寫 capability_inputs 的 forged package（`ok=True`）。R1-A1 原為 major advisory，因真實生產驗證入口接受偽造 receipt 而升級 PATCH_BASE。
- **Root cause**：provider pin 只檢查「非空 checksum 形狀」，capability inputs 直接嵌入 caller 值，未綁到 `PROVIDER-PIN.json`/`MODEL-ENTRY.json`/`HARNESS-READONLY.json`/source model file。
- **Fix**：
  1. 新增 `_bind_tuned_evidence()`：驗證 source_ref source_sha256、PROVIDER-PIN receipt_sha256 == MODEL-ENTRY.json SHA == package provider_pin、provider identity 欄位一致、capability_inputs.model_entry canonical == MODEL-ENTRY、provider_caps == PROVIDER-PIN.capabilities、harness/harness_caps/registration_digest == HARNESS-READONLY/DIRECT-REVIEW-HARNESS。
  2. `build_tuned_package()` 與 `validate_tuned_package()` 都呼叫此綁定；失敗即 errors/ok=false。
- **Negative**：forged provider pin/capability inputs 被多個 error code 拒絕；自洽 forged review 也拒；既有 frozen TUNED-PACKAGE 正控制仍綠。

## 與卡30 policy_runtime 邊界

見 `AES/AMBP/governance/BASELINE-PATCH-RULE.md`。本次未發現卡30目錄；無合併/寫入；`baseline_patch_gate` 只判 baseline patch 資格與證據，policy semantic amendment 仍由現有 policy_runtime 擁有。
