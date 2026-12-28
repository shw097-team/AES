# AES AMBP 2026.12.22-r12 — 完整檢查與缺口修補

1. **FSOC v2**：106 committed outcomes（14 active r12 + 92 inherited r10/r11），authority/source sha、parent digest、typed tasks/capabilities/priority/acceptance kind/oracle_env。
2. **Oracle/Scope**：CR/authority 必須真檔 sha；oracle case-outcome 精確映射；metric schema 分離。
3. **Mission trust**：`full_scope_evidence` DB registration + runner sha；未註冊 bundle 拒絕；RoundGuard 不得繞過 binding 作第二 Mission 終態。
4. **Dynamic DAG**：revise_plan 同交易撤 tickets/grants、release leases、invalidate stale results、保留 applied effect、回報 unknown。
5. **SBB/JIT/TRC**：decision body digest + candidate fit-gap/why-reject；derived trigger exact basis；artifact/consumer/probe 真欄位與 digest。
6. **EDL**：D5/D6 paired before/after run manifests；same_oracle 由 manifest digest 計算；regression 動態計算。
7. **版本**：AES 0.11.0/r12；`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`；Runtime `V0110_FSCL_R12_IMPLEMENTED_LOCAL_TESTED`；所有必要能力已落地並具回歸證據；歷史 tags/bytes 與外部 optional 邊界不變。

## 契約詞彙與能力保全

`GoalBinding`、`TaskSpec`、`PlanRevision`、`NativeBindingReceipt`、`DispatchTicket`、`HostEventEnvelope`、`HostEventVerificationReceipt`、`DelegationReceipt`、`ExecutionGrant`、`GrantVerificationReceipt`、`LaneLease`、`EffectAttempt`、`AcceptanceReceipt`、`ReviewerReceipt`、`CKRSResearchRequest`、`CKRSResearchHandoff`、`AESIntegrationEvidenceManifest`、`HOST_RAW_VERIFIED_LOCAL`、`COOPERATIVE_OBSERVATION`、`NATIVE_BINDING_UNAVAILABLE`、`UNENFORCED_NATIVE_DIRECT`、`R2-P0`、`R2-P1`、`R2-P2`、`R2-P3`、`R2-P4`、`R2-P5`、`R2-P6`、`R2-P7`、`R2-P7-PG`、`R2-P8`、`DoR`、`DOC_CONTRACT_TESTED`、`IMPLEMENTED_LOCAL_TESTED`。
