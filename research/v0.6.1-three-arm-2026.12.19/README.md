# CKRS v0.6.1 — v0.6.1 / v0.5.0 / Native Three-Arm Pilot Evidence

This directory records the frozen three-arm preflight and directional
measurement run for CKRS **v0.6.1**, compared with **v0.5.0** and **Native
Codex** on four public-RFC tasks. It fills the prior absence of an executed
v0.6.1 comparison record without changing any v0.6.1 release claim.

## Verdict

- **Execution validity:** PASS — 12/12 measured cells valid; runtime probe
  passed; 0 infrastructure errors; 0 seed mutations; credentials removed.
- **Treatment/blind:** PASS — v0.6.1 and v0.5.0 used their own plugins; Native
  had zero CKRS activity; both neutral judge trees passed `blind_audit.py`.
- **Quality:** **`EVAL_INVALID_CEILING`** — both judges scored every arm near
  the ceiling (arm means 30.25–31.50/32). The pilot therefore **does not prove
  v0.6.1 superiority over Native or v0.5.0**. Descriptive combined
  preferences were Native 4 / v0.6.1 3 / v0.5.0 1.
- **Activation:** v0.6.1 full native orchestration ran on S2-03 and S4-03
  (2/4 cells); S1-02 and S3-02 were explicitly classified
  `NON_RESEARCH_ATOMIC` by the plugin and used CKRS CLI without the full gate.
- **Cost:** pooled v0.6.1/Native ratios were **3.7255× wall**,
  **24.0166× main tokens**, **28.0626× aggregate tokens**. The 2–4× token
  target was not met; wall pooled mean was within 4× while task-level wall
  max was 11.47×.
- **Decision:** keep v0.6.1 as the current primary release and keep the core
  architecture; apply a thin/micro-refactor track (entry routing, full-path
  cost governor, normative-strength validation, discriminating judge
  instrument). See `DECISION_PLAN.md`.

## Scope and honesty

- 4 public-RFC tasks × 3 arms × 1 repeat = 12 cells; 2 fresh-context blind
  judges. This is a cost-constrained directional pilot, not a held-out formal
  benchmark.
- Model: `opencode-go/deepseek-v4.1-flash`, reasoning `high`, via local
  loopback router.
- Protocol revisions are preserved in `PROTOCOL_REVISIONS.md`; the r2
  measurement manifest hash is
  `497811112a95c179a09928373be2414f566bf469471f5e58e433f3d6f44c1bda`.
- Post-measurement analysis fixes are isolated under `analysis_tools/`; raw
  cells, rollouts, blind inputs, and judge outputs were not rewritten.
- No credentials are included. Per-cell plugin caches, `router-runtime`
  vendor files, and preflight home caches were omitted as reproducible local
  tool/cache material. Per-cell seed `work/` scratch directories are excluded
  by the repository's `work/` ignore rule; `cell.json`, `raw/`, `delivery/`,
  `last-message.txt`, and the complete main/subagent `raw-rollouts/` are
  retained.

## Contents

- `FINAL_REPORT.md`, `DECISION_PLAN.md`, `PROTOCOL_REVISIONS.md` — verdict,
  attribution, plan, and amendment record.
- `protocol/` — frozen r2 protocol scripts, tasks, prompts, rubric, manifest;
  `protocol_r1_snapshot/` preserves the initial freeze.
- `preflight_r1/` — S1-02 atomic-capability probe audit and raw cells;
  `preflight_r2_S4-03/` — S4-03 full-orchestration capability probe.
- `measurement_r1/` — 12 measured cells (`cells/`), raw main/subagent
  rollouts (`raw-rollouts/`), blind judge inputs (`judge_input/`), judge
  outputs (`judges/`), summaries, and `result.json`.
- `EVIDENCE_MANIFEST.json` — SHA-256 inventory for the staged evidence files.

## Verify protocol manifest

```powershell
cd research/v0.6.1-three-arm-2026.12.19/protocol
python -B -c "import hashlib,json,pathlib; m=json.loads(pathlib.Path('protocol-manifest.json').read_text()); assert all(hashlib.sha256(pathlib.Path(k).read_bytes()).hexdigest()==v for k,v in m['files'].items()); print('protocol manifest OK')"
```
