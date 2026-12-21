# AES Master Blueprint（v0.8.0／AMBP 2026.12.21-r9）

## 1. 身份

| 項目 | 值 |
|---|---|
| Product | AES `0.8.0`（Agentic Engineering Stack） |
| AMBP | `2026.12.21-r9`；`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION` |
| Release | `RELEASED_MAIN_PRIMARY_V0_8_0`；tag `v0.8.0` |
| Runtime | `V080_FULLSTACK_FSC_IMPLEMENTED_LOCAL_TESTED` |
| Plugins | blueprint-compiler `0.4.0`；fde-stack `0.2.0`；CKRS `0.6.0` |
| CKRS tree | `6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1` |
| Evidence | `TEST_ENV_ONLY`；`host_authenticity_verified=false` |

## 2. 架構（不新增第四 runtime）

- AES 是 thin execution control plane：以 Native Codex Goal/Plan/subagent/worktree/resume 為宿主。
- 3 個既有 plugin ＋ 1 個 `aes-joint` profile family ＋ `python -m aes` CLI；無第四 plugin／runtime／scheduler／第二 canonical writer。
- r9 五項升級全部投影到既有控制面：
  - DOP：profile `purpose`/`nonblocking` ＋ `src/aes/purpose.py`；
  - RCC：`src/aes/closure.py` ＋ `aes closure`；
  - TRC：`src/aes/tool_realization.py` ＋ `aes tools`；
  - JIT：`src/aes/capability_routing.py` ＋ `aes capability`；
  - EDL：`scripts/edl_dogfood.py`、`scripts/closure_preflight.py`。

## 3. r9 核心契約

- `AES_RCC_CLOSURE_CONTRACT`：r8 baseline=VERIFIED_SAME_OUTCOME；r9 cohort REQ-049..060 必具 task+case；exact-set、無孤兒/cycle/降級；只宣稱 STRUCTURAL_PASS_ONLY。
- `AES_TOOL_OBLIGATION`：15 欄位＋7 policy；DAG deadline；Resolved≠Installed≠Wired≠Qualified≠Active；Active 需消費 receipt；SBB 零副作用。
- `AES_CAPABILITY_DECISION`：14 能力逐一被考慮；四狀態；triggered+authorized 未調用為 routing violation；INVOKED 缺 consumer 為 orphan。
- `AES_EDL_DOGFOOD_REPORT`：動態 metadata；same oracle digest 的 before red→after green 才 IMPROVED，否則 REJECTED。
- `AES_OWNER_SUMMARY`：缺值 NOT_MEASURED、derived null、不補 0。

## 4. 防降級與邊界

- CEE 固定 `DESCRIPTIVE_ONLY`；不恢復撤回之相對優勢 claim。
- 作品授權維持現狀；外部獨立評測、J5／宿主簽章為可選待辦，不阻斷。
- `TEST_ENV_ONLY`、`host_authenticity_verified=false`；舊 tags／bytes／歷史 evidence 不改寫；原始上游唯讀；ruleset 不變。

## 5. r8 歷史能力（保留）

R2-P8 runtime（OIRP、AIKD、CEE／evidence、SBB、RCA Specialist、strict gate／Assure／Deliver、CKRS handoff／tree pin、host／dogfood）維持 `IMPLEMENTED_LOCAL_TESTED`；r9 全量回歸確保不回退。

## 6. r8 歷史核心契約（保留，r9 全量回歸涵蓋）

GoalBinding、TaskSpec、PlanRevision、NativeBindingReceipt、DispatchTicket、HostEventEnvelope、HostEventVerificationReceipt、DelegationReceipt、ExecutionGrant、GrantVerificationReceipt、LaneLease、EffectAttempt、AcceptanceReceipt、ReviewerReceipt、CKRSResearchRequest、CKRSResearchHandoff、AESIntegrationEvidenceManifest、HOST_RAW_VERIFIED_LOCAL、COOPERATIVE_OBSERVATION、NATIVE_BINDING_UNAVAILABLE、UNENFORCED_NATIVE_DIRECT、DoR、DOC_CONTRACT_TESTED。

R2-P0、R2-P1、R2-P2、R2-P3、R2-P4、R2-P5、R2-P6、R2-P7、R2-P7-PG、R2-P8 全部維持 IMPLEMENTED_LOCAL_TESTED（歷史 r8 報告見 `AMBP/r8/`、`evidence/r8/`）。
