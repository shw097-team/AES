# MASTER-BLUEPRINT — AMBP r21

## 0. Result

AMBP r21 是 additive、已准入、可直接進入全量施工的新版 blueprint。它整合《AES Owner 政策包研究與規劃》與《AES 工程收斂與鏈路優化 RCA 研究》，並原樣保留 r20 的 159 REQ / 238 DAG / 315 AC。r21 新增 24 REQ / 50 DAG / 126 AC（總計 **183 / 288 / 441**），把 29 個 convergence WP（含 3 個 JIT WP）與 14 個 policy WP 全部映射成 **43 個具名 CR/WP**，全部狀態為 `ADMITTED_FOR_CONSTRUCTION` / `NOT_STARTED`。

## 1. Authority / admission

- Owner 2026-12-26/27 直接授權；r21 直接升格為「主用 + 可執行施工」。
- 工程裁決由 AI 依 Owner preauthorization + 政策包 v1.0 代為完成；`pending_owner_decisions=[]`。
- 單一私人 Owner；Main 是唯一 canonical writer；子代理唯讀或互斥 write scope。
- `AMBP/r20` 以下歷史 bytes 不變；AES runtime 保持 `1.1.2`。

## 2. Full quantity / no shrink

`full_scope/FULL-IMPLEMENTATION-CONTRACT.json` 固定：`full_quantity_required=true`、`scope_reduction_allowed=false`、`partial_acceptance_allowed=false`。G0–G5 是同一 LOOP 的施工階段，不是可選切片。`FINAL-FULL-CLOSE` 必須依賴 six gates，six gates 各依賴具名 WP tasks；任何 43/43 缺項、optionalized、planned-only 或宣稱提前 DONE 均 fail-closed。

## 3. Convergence / link / policy integration

- **29 convergence WPs**：G0 current truth/telemetry/read-only validator/CI-release gate/three-site/safe hygiene；G1 evidence graph/content-addressed cache/incremental manifest/shadow tiered gate/replay calibration；G2 closed schemas/family breaker/protected floor/fuzz + Dynamic Harness/Runtime Feedback/Stopping Rules；G3 claim/registry/chore/amendment; G4 link and loop-step governance; G5 eval/host-neutral review.
- **14 policy WPs**：OWNER_POLICY pin、AES_POLICY_DECISION_V1 hash chain、PDP、three-state verify_grant、PA gate contract、record-result/acceptance/CLOSEOUT consumption、budget ledger、family/severity/stopping, amendment pipeline, host PEP, shadow_pdp/golden replay, telemetry, CLI policy explain/plain-language summary, independent policy review.
- **3 JIT addenda**：WP-JH-01 Dynamic Harness、WP-JF-01 Runtime Feedback Loop、WP-JS-01 Stopping Rules are mandatory additive WPs over existing seams; no fourth runtime/scheduler.

## 4. 15-axis self-audit

`evidence/R21-AUDIT-REPORT.md` records explicit coverage/result/evidence for: intent fidelity; destructive gap tests; source reverse check; integration/upgrade regression; drift; requirement coverage; named tool/technology/workflow/open-source coverage & anti-degradation; feasibility; single Owner; Native E2E autonomous closure; unattended high automation; internal conflicts; blockers; link issues; over-governance/weight.

## 5. Policy pack

`policy/policy_pack.v1.0.admitted.json` is derived from v0.2 draft, passes closed schema, has 14 decision classes, 14 forbid rules, four Owner exception classes, five AI-adopted content defaults, 18 terminology mappings, monotonic amendment rules and null/non-measured budgets/thresholds. `policy_digest=95f3faf4ea033a4fbb82faba74609aec6f221aba6f4fbe52be9195f7ed015938`. Forbid always wins; policy is never a second runtime.

## 6. Tooling / anti-degradation

`TOOLCHAIN-REGISTRY.json` carries all 229 r20 tools (original fields preserved verbatim, plus additive `owner` and `acceptance` governance fields on all 234 rows) and 5 named policy boundary tools: 3 `SUPPORT_ONLY` CI/shadow differential tools (OPA 1.23.3, Cedar 4.16.0, cedarpy 4.12.3) and 2 `REJECTED` tools (OpenFGA 1.23.1, OPA Gatekeeper 3.24.0 — resident/K8s-only, excluded from local runtime). None is a runtime dependency. No tool may be silently removed, downgraded, treated as installed without probe, or promoted from CANDIDATE/REJECTED without evidence.

## 7. Conflicts / decisions

16 conflicts C-01..C-16 and D1–D6 are resolved in `governance/R21-DECISION-RECORDS.json` and `R21-DECISION-RECORDS.tsv`; 12 errata and 11 root causes are adopted into WPs/ACs. No `PENDING_OWNER` items remain.

## 8. Suitable for unattended execution

Each WP has owner repo, write scope, dependencies, acceptance, rollback and a stage gate. Checkpoints/resume preserve rounds/budget/family count; only policy four exception classes interrupt the Owner; unknown/missing facts fail-closed. Host capability is honestly `HOST_NOT_ENFORCEABLE` until a real enforceable hook is proven. Optional license/external eval/J5 are non-blocking and never overclaimed.
