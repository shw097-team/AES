# CKRS Release Rollback and Deprecations (2026-12-19)

Status: **Owner-authorized primary rollback executed**

## Current primary

- **CKRS v0.5.0** — reactivated formal primary baseline on `main`, tag
  `v0.5.0` preserved.
- Artifact: `releases/ckrs-0.5.0-skills-plugin.zip`, 207,502 bytes, 48 files,
  SHA-256
  `9a33989e4fa95338c35260764a46b2da8059cc84e79f89c9a216230ddf3cae37`.
- Plugin tree:
  `6fbabda2abf9252a32d7660966f5b33d1d688dfbab92f238068c3cab8e7ce82f`.
- v0.5.0 remains a lightweight baseline, **not** a proven quality or cost
  winner over Native: its public-RFC dev pilot remains `COST_FAIL` and its
  quality gates did not pass. The prior rollback LKG `v0.3.0` remains historical.

## Deprecated releases — counterexamples

| Version | Tag / artifact status | Decision | Evidence and reason |
|---|---|---|---|
| `v0.6.2` | Tag, GitHub Release, ZIP and receipts preserved but **not recommended** | **`DEPRECATED_COUNTEREXAMPLE`** | Pre-registered held-out three-arm verdict `INVALID`; calibration/schema/ceiling/activation-analyzer failures. Descriptive quality means were not above v0.6.1 in either judge. Cost vs Native: wall 6.694×, main tokens 75.637×, aggregate 83.234×; vs v0.6.1: wall 2.116×, tokens 3.663×. |
| `v0.6.1` | Tag, GitHub Release, ZIP and receipts preserved but **not recommended** | **`DEPRECATED_COUNTEREXAMPLE`** | Three-arm pilot `EVAL_INVALID_CEILING`; full orchestration only 2/4 cells; one reported critical error; cost vs Native wall 3.726×, main tokens 24.017×, aggregate 28.063×. |
| `v0.6.0` | Historical candidate only | **DEPRECATED / historical** | R1 verdict `QUALITY_NOT_PROVEN`; mandatory orchestration activation 0/6 and contract load 0/6. |

Both v0.6.1 and v0.6.2 violated the outcome goal by consuming large cost
without valid proof of superior quality. They are retained as negative evidence
and implementation reference, not as primary or new upgrade baselines.

## Design decision recorded

The failed experiment rejects **forcing full Goal / ExecPlan / native
multi-subagent orchestration on every request**. Future work should start
from the lightweight v0.5.0 core and add **JIT conditional orchestration**:
default light, escalate dynamically on task complexity, risk, conflicting
evidence or real gaps, under explicit budgets and stop conditions. This is a
design direction, not a quality/cost claim.

## Integrity rules

- Do not delete or rewrite tags `v0.6.1`, `v0.6.2`, historical ZIPs, receipts
  or frozen outcomes. Their files remain in `releases/` and `research/`.
- GitHub releases v0.6.1/v0.6.2 are marked deprecated/counterexample in their
  release notation; `v0.5.0` is restored as the latest GitHub Release.
- Any future upgrade must start from `v0.5.0` (or a new branch based on it),
  use a new pre-registered protocol and must prove quality first and cost
  within target before promotion.
