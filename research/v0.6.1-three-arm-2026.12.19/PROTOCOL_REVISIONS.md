# Protocol revisions before scored measurement

## r1 (initial freeze)

- Manifest SHA-256: `62060cadbead37f298db4c35395d10ac8e31b9243d99e429aac3074a9420bc92`.
- Snapshot: `protocol_r1_snapshot/`.
- No scored measurement cell ran under r1.

## Preflight evidence

### P1 `preflight_r1` — S1-02 × 3 arms

- All 3 cells valid; runtime probe okay; credentials removed; zero seed mutation.
- v0.6.1 used the actual v0.6.1 CLI (21 structured CLI invocations; 1 SKILL read) and explicitly labelled the run `NON_RESEARCH_ATOMIC`. It did **not** run bootstrap/Goal/subagent gate.
- v0.5.0 used its own plugin (17 CLI invocations; 1 SKILL read).
- Native had 0 CKRS CLI/Skill activity.
- Initial r1 audit expected full gate on this direct-extraction task, so reported failure. Under r2, raw rollout reparse establishes `atomic_lookup_ok` and the audit passes; the full-gate absence remains documented as an activation finding.

### P2 `preflight_r2_S4-03` — S4-03 × 3 arms

- All 3 cells valid; runtime probe okay; credentials removed; zero seed mutation.
- v0.6.1 full native orchestration activated: `create_goal`/`get_goal`/`update_goal`, 4 `spawn_agent`, 4 `wait_agent`, 4 `close_agent`, 3 bootstrap calls, activation/completion receipt verification, 3 closeout calls, gate file `COMPLETED`, portable `execplan.json` present; 2 spawns completed before activation and 2 more subagents for targeted reread.
- v0.5.0 used its own plugin (7 CLI invocations; 1 SKILL read).
- Native had 0 CKRS CLI/Skill activity.
- Initial audit falsely reported missing lane completion because `wait_agent` uses `targets: [...]`; r2 parser reads multi-target lists and raw reparse passes all gates.

## r2 (final measurement freeze)

- Parser fix only: extract multi-target `wait_agent.targets` / `agent_ids` and retain `NON_RESEARCH_ATOMIC` markers; reparse stored raw rollouts into derived `cell.json` (raw files unchanged; `reparse-evidence.json` records hashes).
- Treatment separation: actual v0.6.1 CLI plus explicit `NON_RESEARCH_ATOMIC` with no partial gate signals is valid *atomic lookup* treatment; full orchestration remains separately counted and is required for S4-03 capability proof. Quality validity therefore does not erase the activation gap, and activation does not masquerade as full gate success.
- Both P1 and P2 preflight audits pass under r2.
- The r2 manifest is frozen **before any scored measurement cell**.

## Measurement execution under r2

- 12/12 cells valid; runtime probe okay; credentials removed; no infrastructure errors.
- Measurement was executed under the r2 manifest hash
  `497811112a95c179a09928373be2414f566bf469471f5e58e433f3d6f44c1bda`.
- All raw stdout/rollout/cell files and judge outputs are preserved unchanged.

## Post-measurement analysis-only amendments

No protocol change can alter the completed cells or raw judge outputs. Two analysis
helpers under `analysis_tools/` fix defects discovered while constructing the blind
inputs and aggregating the frozen judge outputs:

1. `prepare_judge_inputs_v2.py` — exclude `ckrs-*` files and whole run directories
   containing gate/receipt/ledger artifacts from the judge `answer/` view; the
   canonical report is separately copied to neutral `report.md`, and all remaining
   arm markers are redacted. Both blind audits pass with identical neutral tree hash.
2. `aggregate_three_arm_results_v2.py` — use the neutral `CASE-*` mapping (not the
   execution `cell-*` mapping), and accept `research-closeout` as proof of completion
   when the persisted gate file is `COMPLETED` even if a redundant explicit
   `host-receipt-verify --phase completion` was called afterward.

The frozen r2 aggregator remains unmodified in `protocol/` as provenance.
