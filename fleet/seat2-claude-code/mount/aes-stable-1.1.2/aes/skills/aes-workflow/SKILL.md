---
name: aes-workflow
description: Use AES to coordinate PA-ASES and CKRS work through native Codex Goal/Plan, subagent, and worktree capabilities with fail-closed bindings, intent fidelity, and local evidence receipts.
---

# AES Workflow (v1.1.2 / AMBP r20)

AES is a thin control plane. It does not replace native Codex Goal/Plan,
subagents, worktrees, or resume. It binds those capabilities through explicit
activation, append-only plan revisions, execution grants, lane leases, effects,
and evidence receipts.

## Locate this plugin

This file is `skills/aes-workflow/SKILL.md` inside the AES plugin. The plugin
root is `../..` relative to this file. The bundled wrappers are:

- `<plugin-root>/scripts/aes_cli.py`
- `<plugin-root>/runtime/src/aes/` (self-contained runtime)

Run the current plugin from any working directory:

```text
python -B <plugin-root>/scripts/aes_cli.py version
python -B <plugin-root>/scripts/aes_cli.py doctor --root <plugin-root>/runtime
```

Installed-only `doctor` resolves the pinned child runtimes from an explicit
environment override or the exact version/content cache; missing or wrong
children fail closed.

## Before work

1. Read the target project's `AGENTS.md`, objective, Owner authorization, and
   current HANDOFF/CLOSEOUT.
2. Bind the GoalCard, PlanRevision, and ResearchRequest to the PA-owned intent
   ledger/projection (`intent_ledger_digest`, `intent_projection_id`).
3. Keep one Owner/Main canonical writer per repository. Parallel lanes must be
   read-only or have disjoint write scopes.
4. Use the current toolchain versions (`aes-joint` profile):
   - AES `1.1.2` / AMBP `2026.12.26-r20-ckrs-0.9.0-fullstack-promotion`
   - CKRS `0.9.0`
   - PA Blueprint Compiler `0.6.1`
   - PA FDE Stack `0.5.1`

## Typical command sequence

```text
aes version
aes doctor --root <runtime-root> [--ckrs-root <ckrs-plugin-root>] [--intent-ledger <ledger.json>]
aes intent-verify --ledger <ledger.json> [--goal-card <goal.json>] [--plan <plan.json>] [--request <request.json>]
aes intent-verify-handoff --handoff <handoff.json> --ledger <ledger.json>
aes plan bind-goal --state <state.db> --goal-card <goal.json> --intent-ledger <ledger.json>
aes orchestrate activate --state <state.db> --mission <id> --mode M2 ...
```

For compilation and delivery, PA owns:

- Blueprint Compiler: `pa_ases.oirp_v1`, `pa_ases.compiler_v1`,
  `pa_ases.intent_anchor_v1`, `pa_ases.intent_projection_v1`,
  `pa_ases.intent_delta_v1`, and the migration/compatibility modules.
- FDE Stack: `pa_ases.fde_v1`, `pa_ases.delivery_v1`, `pa_ases.assure_v1`.
- Each installed PA plugin ships `scripts/pa_ases_cli.py` so its CLI works
  without `PYTHONPATH`.

## Receipts and stop conditions

- `ALLOW`/`DENY` and `ok`/error codes are fail-closed. A denied, expired,
  revoked, wrong-scope, or unreadable grant/evidence stops before effect.
- Keep effect ids stable; do not retry an `UNKNOWN` effect without
  reconciliation. One retry is allowed only after `NOT_APPLIED`.
- `OWNER_EXPLICIT` requires PA trusted-pin verification, full external
  evidence, and `verified_owner_explicit=true`. AI proposals, reviewer
  inference, legacy turns, and model-authored summaries remain separate and
  unverified.
- A non-PRESERVED intent projection needs a traceable Owner authority and
  semantic review. Active atoms must all map to projections; PRESERVED text
  must exactly concatenate the quoted atoms.
- `HandoffIntentCapsule` must include verified anchors, active MUST/MUST_NOT
  atoms, exact projection text, and governance markers; a link-only handoff
  fails. Verification requires the PA ledger (or verified ledger receipt).
- Missing intent binding is `UNVERIFIED_LEGACY`, not a new verified/ACCEPTED
  claim. A rejected/forged ledger is never promoted.
- Review gates use fresh context, read-only/no-repair/no-terminal flags, and
  an FSAR receipt bound to subject/plan/oracle digests. `intent_fidelity` is a
  required ABAR axis with a completed `semantic_alignment` result.

## Current release boundary

- Local evidence is `TEST_ENV_ONLY`; `host_authenticity_verified=false`.
- CEE remains `DESCRIPTIVE_ONLY`; J5/host signature and external formal
  qualification are separate optional Owner decisions.
- Historical AMBP r14/r16/r17/r18/r19 bytes, tags, ZIPs, and sealed evidence
  are immutable. The current additive promotion is `AMBP/r20`, AES `1.1.2`.
