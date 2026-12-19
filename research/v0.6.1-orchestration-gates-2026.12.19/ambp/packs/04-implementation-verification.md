# PACK04 · 施工、驗收與交付（CKRS-V061-ORCHESTRATION-GATES）

## 切片 DAG（投影原生 tasks.md，不另立清單）

| 任務 | 依賴 | 退出 |
|---|---|---|
| V61-T01 |  | AMBP compile, selfcheck and candidate import GREEN |
| V61-T02 | V61-T01 | three-entry mandatory guard, frontmatter/config/version readback |
| V61-T03 | V61-T02 | capability probe, gate lifecycle, dispatch/role enforcement, closeout gates GREEN |
| V61-T04 | V61-T03 | hard tool-budget lock/charge and gated retrieval GREEN |
| V61-T05 | V61-T02,V61-T03,V61-T04 | new gates tests + full regression GREEN |
| V61-T06 | V61-T05 | fresh review ACCEPT or P0/P1 closed with RCA and regression |
| V61-T07 | V61-T06 | evidence manifest, acceptance, push readback, main/tag/frozen unchanged |

## 驗收

- `V61-A1`：Three SKILL files contain identical native orchestration marker plus NON_RESEARCH_ATOMIC boundary; config/version 0.6.1.
- `V61-A2`：host-activation-probe returns AVAILABLE only with required tools; missing returns BLOCKED_HOST_CAPABILITY; bootstrap with blocked capability writes no lanes/JIT.
- `V61-A3`：bootstrap writes pending research-gate; activation verify transitions ACTIVE and writes host-activation; completion verify requires ACTIVE and writes host-completion.
- `V61-A4`：Gated search/search-batch/engineering-research reject missing/pending gate, stale tampering and lane canonical/final actions; authorized main/lane retrieval passes.
- `V61-A5`：tool-budget created per profile; concurrent/atomic charge respects limits, dedupes queries, soft warning and hard exhaustion without new ledger on refusal.
- `V61-A6`：closeout requires gate + activation/completion and preserves audit/ledger/manifest gates and path safety; full manifest verify remains clean.
- `V61-A7`：Legacy no-run-dir atomic retrieval and existing v0.6 regressions stay GREEN.
- `V61-A8`：Full pytest, fresh review, RCA/fix regression, AMBP compile/selfcheck/import, evidence manifest and GitHub push readback complete; main/tag/frozen unchanged.
