# AES v1.0.0 loop1 發布說明（AMBP 2026.12.23-r14）

- 版本：AES `1.0.0` / AMBP `2026.12.23-r14`；runtime `V100_FULLSTACK_R14_IMPLEMENTED_LOCAL_TESTED`。
- Build revision：`loop1-20261224`；歷史 `release/aes-1.0.0-plugin.zip`／`gpt-upgrade-2026-12-23-v100/` bytes 保留唯讀。
- 範圍：130 REQ／208 DAG／228 AC；78 具名工作包 + 11 gates；229 tools；30 ADR；20 CR；全部 active。
- 新增 runtime（v1 modules）：binding_v1、oirp_v1、stages_v1、compiler_v1、jit_v1、prefab_v1、cee_v1、knowledge_v1、tools_v1、sbb_v1、governance_v1、fde_v1、host_v1、security_v1、evidence_v1、scope_v1、delivery_v1、v1_audit；核心 round_guard／orchestrator／plan_registry／trust_anchors／full_scope 同步修補。
- 內鏈 build：CKRS `0.7.0`（`knowledge-v1` CLI）、PA Blueprint Compiler `0.5.0`、PA FDE Stack `0.4.0`（bundled canonical `pa_ases` runtime 與 v1 product CLI）；AES `child_runtime.py` 依 lock pin 做 fail-closed 解析。
- loop1 修補：依賴死鎖（PA DAG 拓撲排序）、lease／grant 不釋放（expiry reaper、merge 出口、MISSION ACCEPTED 原子清理）、scope 大小寫／順序正規化、effect scope／attempt 綁定、revise 撤銷一致性；`final_gate` sealed FSAR 收據強制驗證；bundle scope/payload 檢查；secret scan 加入 bearer/JWT/generic secret 與 ZIP member。
- 治理：AMBP v1 verification 可執行化、root/r14 mirror 同步、CR closure 指 child canonical、v1 write scope 收窄、`WORKSTREAMS-EVIDENCE.tsv` 89 rows、`OWNERSHIP-ENFORCEMENT.json`。
- 封裝：`release/aes-1.0.0-loop1-20261224-plugin.zip`；GPT/Codex 四插件升級包 `gpt-upgrade-2026-12-24-v100-loop1/`；`core/release-pin.json`。
- Split-LF additive 修補（additive release 規劃 tag `v1.0.0-loop1-20261224-r2`，最終發布狀態以 remote-readback 收據為準）：`binding_v1` 接受且僅接受 pinned CRLF 或 LF-normalized CKRS manifest/tree 雙變體；`trust_anchors` 的 TCB 與 plugin-dist metadata tree pins 改以出貨 AES ZIP bytes 重算（raw + LF normalized），`verify()` 驗證 `anchor_digest`、TCB pins 對照 ZIP 重算值，並對 whole-tree LF 與 ZIP bytes 同時驗證，混合／未知樹與竄改仍 FAIL_CLOSED。官方 ZIP 解壓到非作者 split workspace 的 `doctor`／`loop status` 驗收條件均需 `ok=true`，最終 current 收據見當輪 evidence；歷史 loop1 tag/Release bytes 不覆寫。
- 驗證：51 個 v1 AC 節點；legacy 回歸；13 類審查；checker negative；真實 toolchain 8/8；真 install→readback→LKG rollback→reinstall；secret scan 0；manifest verify；fresh independent review verdict 與 r14 full-scope acceptance／Mission E2E 均以 `evidence/v1/review/`、`evidence/v1/audits/final-gate.json`、`evidence/r14/full-scope/` 實測收據為準。
- 邊界：本地證據 `TEST_ENV_ONLY`、`host_authenticity_verified=false`、`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；CEE `DESCRIPTIVE_ONLY`；外部獨立評測／J5／作品授權為非阻斷可選；歷史版本、tags、bytes、evidence 保留不動。
