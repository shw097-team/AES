# AES Master Blueprint（v0.7.0／AMBP 2026.12.21-r8）

## 1. 身份

| 項目 | 值 |
|---|---|
| Product | AES `0.7.0`（Agentic Engineering Stack） |
| AMBP | `2026.12.21-r8`；`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION` |
| Release | `RELEASED_MAIN_PRIMARY_V0_7_0`；tag `v0.7.0` |
| Runtime | `V070_R2_P8_IMPLEMENTED_LOCAL_TESTED` |
| Plugins | blueprint-compiler `0.4.0`；fde-stack `0.2.0`；CKRS `0.6.0` |
| CKRS tree | `6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1` |
| Evidence | `TEST_ENV_ONLY`；`host_authenticity_verified=false` |

## 2. 架構

- AES 是 thin execution control plane：以 Native Codex 的 Goal／Plan／subagent／worktree／resume 為宿主，不重作原生研究能力。
- 3 個既有 plugin ＋ 1 個 `aes-joint` profile family ＋ 1 個 `python -m aes` CLI；無第四 plugin／runtime／scheduler／第二 canonical writer。
- 狀態權威：Goal/Plan 由宿主；持久 PlanRevision、activation、grant、lease、effect、acceptance 由 AES `RoundGuard` SQLite；PA 只存從屬 checkpoint；CKRS run 由 CKRS CLI。

## 3. 核心契約

- `PlanRevision`：append-only、CAS、舊版 immutable、每 mission 至多一 ACTIVE、變更下游 `REVISION_INVALIDATED`。
- `ExecutionGrant`／`GrantVerificationReceipt`／`LaneLease`：每次 task/effect 前由 AES `verify-grant` 新鮮輸出 ALLOW／DENY；缺 lease／fencing／scope 一致即拒。
- `DelegationReceipt`／`HostEventVerificationReceipt`：worktree／subagent 證據；`HOST_RAW_VERIFIED_LOCAL` 仍為本地 raw 驗證，非宿主簽章；`COOPERATIVE_OBSERVATION` 不進 strict。
- `AcceptanceReceipt`／`ReviewerReceipt`：exact cases、oracle、test raw、fresh reviewer；缺任一 raw 不得 ACCEPT。
- `CKRSResearchRequest`／`CKRSResearchHandoff`：request／brief／scope／plan／task binding，結構完整不等於語義品質。
- `AESIntegrationEvidenceManifest`：相對 POSIX 路徑、SHA-256、bytes，missing／unlisted／tamper／unsafe／duplicate 全拒。

## 4. R2-P8 runtime（全部 IMPLEMENTED_LOCAL_TESTED）

| AC | 能力 | 實作落點 |
|---|---|---|
| 60 | 同 DB goal binding／activation 單一權威 | `round_guard.py`、`plan_registry.py`、`orchestrator.py` |
| 61 | OIRP role strict projection／反向閉合 | `AES-PA-ASES/src/pa_ases/compiler.py`、`oirp.py` |
| 62 | AIKD DOC-00／EEE／12-slot／NRTV 介面 | `AES-CKRS/.../ckrs_runtime/aikd.py` |
| 63 | CEE DESCRIPTIVE_ONLY／evidence 加嚴 | `cee.py`、`r5_contracts.py`、evidence references |
| 64 | SBB Named→Selected→Qualified→Active | `AES-PA-ASES/src/pa_ases/sbb.py` |
| 65 | RCA Specialist R0–R3／八責任／C08 | `AES-PA-ASES/src/pa_ases/rca.py`、`.codex/agents/rca_investigator.toml` |
| 66/74 | strict gate／exact members／expected IDs | `paases_evidence.py`、`paases_bridge.py`、`gate.py`、`assure.py`、`deliver.py` |
| 67/75 | strict_guard／handoff binding／tree pin | `strict_guard.py`、`research_adapter.py`、`ckrs_v050_bridge.py`、`tree_pin.py` |
| 68 | host raw／probe／local lanes／CI lock | `host_adapter.py`、`orchestration.py`、workflow、`requirements-aes-ci.lock` |
| 72 | T-G28 七類整合 dogfood | `scripts/dogfood_p8.py` |

## 5. 防降級與邊界

- CEE 只描述性；撤回之相對優勢比較需求不恢復。
- 作品授權維持現狀、外部獨立評測、J5／宿主簽章列可選待辦，不阻斷本地全功能使用。
- `TEST_ENV_ONLY`、`host_authenticity_verified=false`、不改原始上游、不改舊 tags／bytes／歷史 evidence、不改 ruleset。
