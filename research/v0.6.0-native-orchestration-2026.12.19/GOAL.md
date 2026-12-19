# CKRS v0.6 Native Orchestration Upgrade — Goal

## Outcome

Upgrade CKRS v0.5.0 so that every CKRS-enabled research task on Codex runs with native Goal, ExecPlan, and native read-only multi-subagent collaboration, automatically expanded from a minimal user prompt. The CKRS stack must first target superior research quality over Native; cost convergence is a second-stage goal only after quality gates pass.

## Done when

1. A short natural-language research prompt still produces a GoalCard, lightweight ExecPlan, 2–4 native read-only subagent lanes, and a host-orchestration receipt requirement; missing host capabilities fail closed or are explicitly `LIMITED`.
2. Tool-turn overhead is reduced through one-shot bootstrap, batched search/advance, compact receipts, dynamic fast-path profiles, gap-round cap, and one-shot closeout.
3. Cross-document/false-premise/engineering tasks trigger a compact alternatives + negative-test checklist without adding unnecessary tool rounds.
4. All existing CKRS behavior remains green, new features have RED→GREEN tests, a fresh-context review finds no open P0/P1, and fresh review/RCA/fix/regression evidence is archived.
5. AMBP bundle is compiled, self-checked, imported as candidate, and execution/acceptance evidence plus a GitHub feature-branch push readback are stored under `CKRS_Workspace`.

## Non-goals / stop

- Do not create a second scheduler, Agent OS, Goal tracker, RAG engine, or generic runtime.
- Do not overwrite `main`, published tags, v0.5 artifacts, or frozen evidence; work on the dedicated feature branch.
- Do not claim global superiority over Native or cost convergence without new pre-registered held-out A/B evidence; this task delivers implementation + local validation evidence, with benchmark claims kept honest.
- Stop and preserve raw evidence on host-capability missing, credential failure, unsafe scope, or unresolved review P0/P1.
