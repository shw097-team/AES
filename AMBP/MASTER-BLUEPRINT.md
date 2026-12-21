# AES Master Blueprint（v0.9.0／AMBP 2026.12.21-r10）

## 1. 身份

| 項目 | 值 |
|---|---|
| Product | AES `0.9.0`（Agentic Engineering Stack） |
| AMBP | `2026.12.21-r10`；`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION` |
| Release | `RELEASED_MAIN_PRIMARY_V0_9_0`；tag `v0.9.0` |
| Runtime | `V090_FULLSTACK_R10_IMPLEMENTED_LOCAL_TESTED` |
| Plugins | blueprint-compiler `0.4.0`；fde-stack `0.2.0`；CKRS `0.6.0` |
| Evidence | `TEST_ENV_ONLY`；`host_authenticity_verified=false` |

## 2. 架構（無第四 runtime）

- AES 是 thin execution control plane：3 個既有 plugin ＋ 1 個 `aes-joint` profile family ＋ `python -m aes` CLI；無第四 plugin/runtime/scheduler/daemon。
- r9 投影 → r10 真實落地：DOP、RCC、TRC、JIT、EDL 全部經 `src/aes/loop_audit.py` 與 `aes loop audit|status` 串接；`core/toolchains/r10-toolchain.json` 保存 8 工具真實 obligation+realization。

## 3. r10 核心契約

- `core/toolchains/r10-toolchain.json`：8 工具 QUALIFIED_ACTIVE，含 probe/authorization/readback/install ref、executable/output sha256、rollback。
- `AES_LOOP_AUDIT_RECEIPT`：DOP/RCC/TRC/JIT/EDL 全 ok → STRUCTURAL_PASS_ONLY；任一失敗 → FAIL_CLOSED exit 1。
- `AES_EDL_R10_REAL_REPORT`：baseline 98adb7e 的真實缺陷 D1/D2 紅→修補→同 oracle 綠，`same_oracle=true`、`repaired_defects=2`。
- Closure strict identity：`contract_digest`＋`plan_revision` 必符；canonical DAG 解析支援 `,`/`;` 與 sources.json dag list。

## 4. 防降級與邊界

- CEE 固定 `DESCRIPTIVE_ONLY`；退役相對優勢 claim 不恢復；無第四 runtime/scheduler；ruleset 不變。
- 作品授權選擇、外部獨立評測、J5/宿主簽章僅非阻斷可選待辦；本地證據 TEST_ENV_ONLY、host_authenticity_verified=false；歷史 r9 與舊 tags/bytes 保留。

## 5. 歷史能力保留（r8/r9）

GoalBinding、TaskSpec、PlanRevision、NativeBindingReceipt、DispatchTicket、HostEventEnvelope、HostEventVerificationReceipt、DelegationReceipt、ExecutionGrant、GrantVerificationReceipt、LaneLease、EffectAttempt、AcceptanceReceipt、ReviewerReceipt、CKRSResearchRequest、CKRSResearchHandoff、AESIntegrationEvidenceManifest、HOST_RAW_VERIFIED_LOCAL、COOPERATIVE_OBSERVATION、NATIVE_BINDING_UNAVAILABLE、UNENFORCED_NATIVE_DIRECT、DoR、DOC_CONTRACT_TESTED、R2-P0..R2-P8、R9 RCC/TRC/JIT/EDL/DOP 投影全部保留並由全量回歸覆蓋。
