---
name: aes-workflow
description: Use AES to coordinate PA-ASES and CKRS work through the native Codex Goal/Plan, subagent, and worktree capabilities with fail-closed receipts and local evidence.
---

# AES Workflow

AES is a thin control plane. It does not replace native Codex Goal/Plan, subagents, worktrees, or resume. It binds those capabilities through explicit activation, plan revisions, execution grants, lane leases, effects, and evidence receipts.

## Locate this plugin

This skill lives at `skills/aes-workflow/SKILL.md` inside the AES plugin. The plugin root is `../../..` relative to this file. The bundled CLI wrapper is `scripts/aes_cli.py`, and its self-contained runtime is under `runtime/`.

Run the CLI from any working directory:

```text
python -B <plugin-root>/scripts/aes_cli.py version
python -B <plugin-root>/scripts/aes_cli.py doctor --root <plugin-root>/runtime
```

## Before work

1. Read the project's `AGENTS.md` and the target project's instructions.
2. Record the user goal, constraints, stop conditions, and verification in a GoalCard. Keep the single Owner and Main canonical-writer rule.
3. Use native Codex tools for planning, delegation, worktrees, execution, and review. Do not create a second scheduler, daemon, or writable Goal/Plan.
4. For strict AES-managed tasks, bind the goal and an append-only PlanRevision, activate with a LaneMatrix, then obtain an ExecutionGrant/LaneLease before execution.

## Typical command sequence

```text
python -B <plugin-root>/scripts/aes_cli.py version
python -B <plugin-root>/scripts/aes_cli.py profile show --root <plugin-root>/runtime
python -B <plugin-root>/scripts/aes_cli.py doctor --root <plugin-root>/runtime
python -B <plugin-root>/scripts/aes_cli.py plan bind-goal --state <state.db> --mission <id> --goal-card <goal.json> --out <binding.json>
python -B <plugin-root>/scripts/aes_cli.py plan import-native --state <state.db> --mission <id> --goal-card <goal.json> --plan <plan.json> --out <import.json>
python -B <plugin-root>/scripts/aes_cli.py orchestrate activate --state <state.db> --mission <id> --mode M2 --goal-binding <binding.json> --plan <plan-revision.json> --lanes <lanes.json> --host-receipt <host.json> --out <activation.json>
python -B <plugin-root>/scripts/aes_cli.py orchestrate next --state <state.db> --mission <id> --activation <activation.json> --out <ticket.json>
python -B <plugin-root>/scripts/aes_cli.py orchestrate grant --state <state.db> --ticket <ticket.json> --out <grant.json>
python -B <plugin-root>/scripts/aes_cli.py orchestrate verify-grant --state <state.db> --grant <grant.json> --task-id <task> --lane-id <lane> --write-scope <json> --json
```

## Receipts and stop conditions

- Respect `ALLOW`/`DENY` exit codes. A denied, expired, revoked, wrong-scope, or unreadable grant must stop before any effect.
- Keep effect ids stable; never retry an `UNKNOWN` effect without reconciliation. One retry only after `NOT_APPLIED`.
- Use `verify-accept` with a fresh reviewer receipt and exact evidence references before claiming acceptance.
- Treat all local receipts as `TEST_ENV_ONLY` with `host_authenticity_verified=false`; never present them as host attestation, formal qualification, J5, or a release claim beyond the owner's explicit release decision.
- R2-P8 is implemented and locally tested (OIRP/AIKD/CEE/SBB/RCA/strict gate/handoff/host/dogfood); local receipts remain `TEST_ENV_ONLY`, while license, external evaluation, and J5/host signature are optional non-blocking follow-ups.
- AMBP r9 (AES 0.8.0): DOP purpose routing (`aes purpose check`), RCC closure projection (`aes closure project|verify|summary`), TRC tool realization (`aes tools project|verify`), JIT capability routing (`aes capability registry|verify`). All structural outputs are STRUCTURAL_PASS_ONLY / TEST_ENV_ONLY.
- AMBP r10 (AES 0.9.0): `aes loop audit --out evidence/r10/loop-audit.json` and `aes loop status` run the integrated DOP/RCC/TRC/JIT/EDL gate; toolchain registry is `core/toolchains/r10-toolchain.json`; helper scripts are `scripts/closure_preflight.py`, `scripts/edl_dogfood.py`, `scripts/edl_r10_report.py`, `scripts/qualify_toolchain_r10.py`.
- AMBP r11 (AES 0.10.0): `full_scope.py` provides FSOC/Oracle Lock/Mission Gate; `scripts/full_scope_gate.py` builds a real execution ledger; `loop_audit.py` remains STRUCTURAL_PASS_ONLY and can_accept_mission=false; r11 toolchain registry is `core/toolchains/r11-toolchain.json`; FSAR role is `.codex/agents/aes_scope_reviewer.toml`.
- AMBP r12 (AES 0.11.0): `full_scope.py` provides FSOC/Oracle Lock/Mission Gate; `scripts/full_scope_gate.py` builds a real execution ledger; `loop_audit.py` remains STRUCTURAL_PASS_ONLY and can_accept_mission=false; r12 toolchain registry is `core/toolchains/r12-toolchain.json`; FSAR role is `.codex/agents/aes_scope_reviewer.toml`.


## AES v1.0.0 / AMBP r14 updates

- `version` reports 1.0.0 / 2026.12.23-r14.
- `doctor --ckrs-root <path>` verifies live plugin binding matrix (CKRS 0.7.0, Blueprint Compiler 0.5.0, FDE Stack 0.4.0) and fails closed on BINDING_MISMATCH.
- Layer review receipts: RRR (research) → ABAR (pre-construction 12 axes) → FSAR (post-construction).
- Mission ACCEPTED remains solely `orchestrator.verify_accept(MISSION)`; RoundGuard cannot bypass it.
- Plan revisions persist stale reviewer/acceptance state; UNKNOWN effects reconcile before retry; NOT_APPLIED allows one retry.
- JIT seven duties: Context, Skill, Harness, Trajectory, ToolRealization, Verification, Evolution.
- Run `python -B -m pytest v1/tests` for v1 exact nodes and inspect `evidence/v1/audits/` for the 13 audits.
