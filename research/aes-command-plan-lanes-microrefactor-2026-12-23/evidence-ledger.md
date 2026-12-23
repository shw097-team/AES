# Evidence Ledger — 指揮官／PLAN LANE／各審查 LANE R0

> 全部本地收據 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；外部為 `SEARCH_SURFACED + ATTACHMENT_CITED`，非 DIRECT_U1。研究狀態 `LIMITED`、`claim_ceiling=PLAN_ONLY`。

| ID | 主張 | 證據／定位 | 類型 | 狀態／上限 |
|---|---|---|---|---|
| E01 | Core 主計畫 `plan.1` 1500 行；格式／研究交付 FAIL-CLOSED；`research_status=NOT_RUN`；不授權施工 | 《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:3-5,483-591,1499-1500 | 文件＋JSON | 非研究／施工准入 |
| E02 | AES main 6a11fa98… 0.11.0/r12；manifest 903 files verified；loop STRUCTURAL_PASS_ONLY | `aes-version.json`、`aes-manifest-verify.json`、`aes-loop-status.json` | LOCAL_COMMAND | 非 v1 acceptance |
| E03 | doctor 加 `--ckrs-root` 0.7.0 回 BINDING_MISMATCH；AES local/mounted 0.11.0 metadata 相同 | `aes-doctor-ckrs.json`、`ckrs-version.json`、`AES/plugin-dist/aes/plugin.json` | LOCAL_COMMAND | CKRS 跨核心 P0 OPEN |
| E04 | PA plugin-dist 0.4.0/0.2.0 vs AES labels 0.5.0/0.4.0；ZIP SHA 65202dec…/8df9acbd…；PA dirty compiler.py | `paases-head.txt`、`paases-repo-status.txt`、`AES/core/profiles/aes-joint.json:11-16`、`AES/core/AES.lock.json:53-59` | LOCAL_COMMAND | 版本／bytes 不一致延續；dirty 未動 |
| E05 | 單一 ACTIVE Plan/CAS：import reject、partial unique index、expected_revision/base_digest CAS | `AES/src/aes/plan_registry.py:224-228,321-339`；`AES/src/aes/control_ledger.py:90-91` | LOCAL_SOURCE | 已存在基礎；race 未測 |
| E06 | **P0** RoundGuard.finish(ACCEPTED) 只查 accepted binding 即寫自身 missions.state=ACCEPTED，無 terminal/scope guard；與 AGENTS sole-terminal 衝突 | `AES/src/aes/round_guard.py:368-401`；`AES/AGENTS.md:27`；`AES/tests/test_ambp_r11_upgrade.py:238-252` | LOCAL_SOURCE | OBSERVED source gap；live regression 未跑 |
| E07 | plan revise 全量撤銷 tickets/grants/leases/results；未按 invalidated_tasks affected-only | `AES/src/aes/plan_registry.py:300-318,345,367-381` | LOCAL_SOURCE | CORE-04/CORE-10 gap |
| E08 | reviewer/acceptance 無 persisted invalidation；stale 只在讀取時 digest 拒絕 | `AES/src/aes/control_ledger.py:225-251`；`AES/src/aes/orchestrator.py:965-970,1060-1070`；`AES/src/aes/full_scope.py:1160-1168` | LOCAL_SOURCE | CORE-10 gap |
| E09 | repo 無 RRR/ABAR symbols；.codex/agents 只有 FSAR；test_core_lane_admission.py 不存在；research_adapter NOT_ASSESSED | repo search NO_MATCH；`AES/.codex/agents/aes_scope_reviewer.toml:1-13`；`AES/src/aes/research_adapter.py:443` | LOCAL_SOURCE＋COMMAND | CORE-06/07 MISSING_BLOCKED |
| E10 | reviewer isolation 依賴 caller boolean／snapshot digest；full_scope 只拒空/PROMPT_ONLY/SELF_DECLARED；無 host isolation | `AES/src/aes/orchestrator.py:949-975`；`AES/src/aes/full_scope.py:1179-1223`；`AES/core/profiles/aes-joint.json:28-33` | LOCAL_SOURCE | PARTIAL_LOCAL／非 host attested |
| E11 | host_adapter raw parser claim ceiling TEST_ENV_ONLY_NOT_ATTESTATION；AES_HOST_RAW_ROOT UNSET；probe 多為 caller token | `AES/src/aes/host_adapter.py:24-31,80-166`；`AES/src/aes/orchestration.py:170-234` | LOCAL_SOURCE＋ENV | CORE-05/G13 缺口 |
| E12 | capability_routing 14 能力＋strict receipt；無 context/skill/prefab/trajectory/harness 實作 | `AES/src/aes/capability_routing.py:19-64,67-110,134-263`；`AES/src/aes/loop_audit.py:169-192` | LOCAL_SOURCE | CORE-09 PARTIAL；G14 MISSING |
| E13 | 106 committed outcomes：scope.json count 106；outcomes 14 active＋inherited 92；r12 FSAR 14 covered、7 advisory、host false | `AES/AMBP/full_scope/scope.json`；`AES/evidence/r12/full-scope/fsar-review.json` | LOCAL_SOURCE | 已有基線；非 v1 驗收 |
| E14 | workflow `AES candidate validation` / job `validate`、contents read、SHA-pinned CKRS sibling；required ruleset contexts 本地未回讀 | `AES/.github/workflows/validate.yml:1-51`；CORE plan CR-18 | LOCAL_SOURCE | 未更動；正式 required 未證 |
| E15 | 142 檔 source inventory；11 附件、10 教程、AES/PA repo、4 前案；3 native read-only lanes；2 search ledgers 15/749 hits | `source-inventory.json`、`native-plan/native-plan.json`、`searches/*/query-ledger.json` | LOCAL_INVENTORY＋HOST_SUBAGENT | 子代理只候選；需 Main 整合 |
| E16 | `pytest --collect-only` 279 collected／27 test files EXIT 0；未執行 pytest | `pytest-collect-only.txt` | LOCAL_COMMAND | 不得當 pass 或 TT nodes |
| E17 | evidence-verify 2 claims／8 records→1 independent origin／2 INSUFFICIENT；challenge query `"if mission_terminal"` 4 candidates→RESISTED | `evidence-case.json`、`evidence/evidence-result.json`、`challenge-case.json`、`challenges/o6/challenge-result.json` | LOCAL_COMMAND | LIMITED；無 VERIFIED |
| E18 | report strict audit：95 locator matches／67 distinct、11/11 dims、11/11 source coverage、errors [] | `report-audit.json`、`query-summary.json` | LOCAL_COMMAND | coverage heuristic，非真偽證明 |
| E19 | 外部 2026-11-01+ sources 只 SUPPORT；無 local matched telemetry | `external-research.md`、`source-manifest.json.external_support` | WEB_SEARCH_SURFACED | 無 DIRECT_U1、不升 VERIFIED |
