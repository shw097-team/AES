# AES v1.0.0 發布說明（AMBP 2026.12.23-r14）

- 版本：AES `1.0.0` / AMBP `2026.12.23-r14`；runtime `V100_FULLSTACK_R14_IMPLEMENTED_LOCAL_TESTED`。
- 範圍：130 REQ／208 DAG／228 AC；78 具名工作包 + 11 gates；229 tools；30 ADR；20 CR；全部 active。
- 新增 runtime（v1 modules）：binding_v1、oirp_v1、stages_v1、compiler_v1、jit_v1、prefab_v1、cee_v1、knowledge_v1、tools_v1、sbb_v1、governance_v1、fde_v1、host_v1、security_v1、evidence_v1、scope_v1、delivery_v1、v1_audit；核心 round_guard／orchestrator／plan_registry／trust_anchors／full_scope 同步修補。
- 封裝：`release/aes-1.0.0-plugin.zip`；GPT/Codex 四插件升級包 `gpt-upgrade-2026-12-23-v100/`。
- 驗證：51 個 v1 AC 節點；legacy 回歸；13 類審查；checker negative；真實 toolchain 8/8；真 install→readback→LKG rollback→reinstall；secret scan 0；manifest verify；fresh independent review verdict 與 r14 full-scope acceptance／Mission E2E 均以 `evidence/v1/review/`、`evidence/v1/audits/final-gate.json`、`evidence/r14/full-scope/` 實測收據為準。
- 邊界：本地證據 `TEST_ENV_ONLY`、`host_authenticity_verified=false`、`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；CEE `DESCRIPTIVE_ONLY`；外部獨立評測／J5／作品授權為非阻斷可選；歷史版本、tags、bytes、evidence 保留不動。
