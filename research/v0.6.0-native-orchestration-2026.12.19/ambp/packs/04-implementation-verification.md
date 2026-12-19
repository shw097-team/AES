# PACK04 · 施工、驗收與交付（CKRS-V060-NATIVE-ORCHESTRATION）

## 切片 DAG（投影原生 tasks.md，不另立清單）

| 任務 | 依賴 | 退出 |
|---|---|---|
| V6-T01 |  | Mandatory orchestration contract + GoalCard/ExecPlan + profile route tested |
| V6-T02 | V6-T01 | bootstrap/receipt verifier/batch advance/max_gap_rounds GREEN |
| V6-T03 | V6-T01 | search-batch + research-closeout GREEN with strict failure non-zero |
| V6-T04 | V6-T01 | Triggered cross-document checklist and report fields present |
| V6-T05 | V6-T02,V6-T03,V6-T04 | New RED->GREEN tests + full pytest GREEN |
| V6-T06 | V6-T05 | Fresh review ACCEPT or P0/P1 closed; RCA + fix + regression recorded |
| V6-T07 | V6-T06 | AMBP compile/selfcheck/import; evidence manifest; push readback; main/tag untouched |

## 驗收

- `V6-A1`：Short minimal prompt brief has research_profile=short_fast, GoalCard, ExecPlan, orchestration_contract required=true/min_lanes=2.
- `V6-A2`：research-bootstrap one call creates brief/jit/goal-card/execplan/lane prompts and compact receipt; missing scope handled honestly.
- `V6-A3`：host-receipt-verify accepts valid >=2 native read-only lane receipt and rejects missing/duplicate/writer/canonical violations.
- `V6-A4`：jit-advance-batch applies atomic updates and rejects invalid batch without mutating state; max_gap_rounds enforced.
- `V6-A5`：search-batch writes per-query ledgers + deduped batch ledger + compact receipt; no full findings by default.
- `V6-A6`：research-closeout creates audit/summary/manifest and returns non-zero on strict audit failure without false PASS.
- `V6-A7`：Cross-document reference/Skill trigger fields specified; existing QMD/U1/evidence/RCA boundaries unchanged.
- `V6-A8`：Full product regression GREEN; fresh review ACCEPT; AMBP compile/selfcheck/import PASS; push readback present; main/tag/frozen evidence unchanged.
