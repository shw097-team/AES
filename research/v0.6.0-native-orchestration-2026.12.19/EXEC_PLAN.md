# CKRS v0.6 Native Orchestration — Exec Plan

Outcome/stop authority lives in `GOAL.md` and native `/goal`; this file only holds dependencies, write scopes, and executable verification.

| ID | Task | Depends | Write Scope | Verification |
|---|---|---|---|---|
| V6-T01 | Contract + mandatory native orchestration policy | — | `brief.py`, `SKILL.md`, config, version metadata | Short prompt yields GoalCard/ExecPlan/2-lane contract; fail-closed host policy tests |
| V6-T02 | One-shot bootstrap + receipt verifier + batch JIT | V6-T01 | new `orchestration.py`, `jit.py`, CLI registration | bootstrap files, receipt positive/negative, atomic batch advance, gap cap |
| V6-T03 | Batched search + one-shot closeout | V6-T01 | knowledge-search module, runtime closeout | multi-query ledger dedupe, closeout audit/summary/manifest, strict failure non-zero |
| V6-T04 | Cross-document quality trigger/reference | V6-T01 | `references/methods`, research Skill | trigger checklist and report fields; no extra mandatory rounds |
| V6-T05 | Product tests + full regression | T02,T03,T04 | tests | new tests RED→GREEN; full pytest GREEN |
| V6-T06 | Fresh review → RCA → fix → regression | T05 | only files implicated by review | fresh reviewer ACCEPT or all P0/P1 closed; full pytest GREEN |
| V6-T07 | AMBP self-check, evidence archive, commit/push/readback | T06 | research evidence + branch | AMBP compile/selfcheck/import; evidence manifest; push readback; main/tag untouched |

**Current state:** V6-T01 ready.
