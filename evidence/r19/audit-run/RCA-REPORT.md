# AES v1.1.0 Full-Stack Audit RCA Report (2026-12-26)

Claim ceiling: `TEST_ENV_ONLY`; `host_authenticity_verified=false`.

## 1. Scope and baseline

- Baseline repos: AES `7b545086...` (v1.1.0/r18), PA `690cf851...`, CKRS `d67f214...`.
- Baseline artifacts: AES ZIP `a2a6b0f9...` (4413879 B, 565 files), CKRS 0.8.0,
  PA Compiler 0.6.0, FDE 0.5.0.
- Host mounting gap at start: `codex plugin` cache still loaded AES 1.0.0 /
  CKRS 0.7.0 / PA 0.5.0+0.4.0. The four official v1.1.0 ZIPs were extracted into
  `codex-local-plugins/fullstack-v110-20261226` and mounted via official
  `codex plugin marketplace add` + four `codex plugin add` calls; cache bytes
  matched source ZIPs.

## 2. Evidence lanes

- **L1 intent fidelity:** PA/AES/CKRS false-green probes (forged/ locator-only
  anchors, bundle/PACK contradictions, semantic delta wiring, handoff without
  ledger, CKRS PA schema mismatch) — see `evidence/FINDINGS.json` L1-01..15.
- **L2 runtime/package/mount:** release ZIP/plugin-dist parity, clean-HOME
  official install, installed child cache resolution, PA CLI without
  PYTHONPATH, deterministic rebuild, SKILL/help freshness — L2-01..11.
- **L3 destructive/portability/source reverse:** canonical validator depth bug,
  vacuous negative suite, forged grant/readback/evidence, missing-child-git
  fail-open, path traversal/PYTHONPATH shadowing — L3-01..15.
- **L4 governance/coverage/drift:** r14-only audit bindings, tag/head mismatch,
  DAG/source scope drift, lock bundle digests, matrix path dependence,
  acceptance status parity, stale HOLD/PLACEHOLDER labels — L4-H1..M6/L3.
- **Main baseline commands:** canonical `validate_r17.py --root .` produced 136
  errors instead of documented 78; `v1/tests` combined run produced 17 failures
  from validator depth, temp path length and a test that rewrote
  `evidence/v1/audits/drift.json`; `aes doctor` validated legacy r14 bundle and
  skipped live child checks in installed mode.

## 3. Root causes

1. Intent gates were largely **self-consistency checks**: callers could supply
   `role=explicit` with a locator, without PA trusted-pin/raw evidence
   verification; bundle and handoff validators did not consume the strict
   verification state.
2. Audit/evidence checks were **existence-only or bound to stale root r14
   baselines**, so code/test/subject changes could drift from sealed receipts.
3. Several helpers hard-coded repo/worktree depth (`parents[2]`) or absolute
   paths; audit matrix digest included absolute roots/cache observations.
4. Release/package pipeline had a **mutable README** copied before final doc
   edits, stale shipped skill docs, missing PA CLI bootstrap and metadata-only
   unversioned PA pointer ZIPs.
5. Test fixtures encoded pre-r19 assumptions (old release strings, old r14
   bundle hash, old r18 DAG overlaps) and some tests wrote tracked evidence or
   mutated root state.

## 4. Remediation landed

- PA: strict verified-anchor shape/evidence validation, mandatory modality,
  Owner authority for every lossy projection, verified anchor locators only,
  real bundle PACK01/02 semantic binding, semantic_delta wiring in
  `compile_path_receipt`, stricter compatibility/migration and CLI, installed
  `scripts/pa_ases_cli.py`, current unversioned plugin ZIP pointers.
- AES: strict intent ledger/handoff/governance/ABAR/scope gates, path-independent
  matrix digest, current bundle/installed-cache doctor, hardened release gate
  (grant schema, evidence content, git/status fail-closed, ZIP/plugin-dist/
  manifest/lock checks), strict readback verifier, deterministic current build,
  portable r17 replay, dedicated r19 validator, 13-axis ABAR, full T236-238
  write-scope coverage.
- CKRS: accepts `owner_intent_anchors`/`intent_anchors`, declared-only semantic
  review labels, version 0.8.1 and deterministic receipt/probe files.
- AMBP: additive r19 baseline with 159 REQ / 238 DAG / 315 AC, complete
  acceptance status parity, DAG/source parity, verified Owner-intent ledger
  bound into bundle/full-scope, r19 closure receipt, r19 mirror, r19 validator
  and r19 negative replay.

## 5. Residual / non-blocking boundaries

- Full no-PYTHONPATH official-CLI installed E2E drill and LKG four-artifact
  rollback are recorded as delivery evidence; any test still using `PYTHONPATH`
  is a test harness limitation, not a runtime requirement.
- Historical r14/r16/r17/r18 anchor/evidence tests that were sealed to earlier
  subjects are preserved as history; current r19 equivalence is covered by r19
  evidence and does not rewrite old anchors.
- Tool registry still carries inherited 229 named tools and some legacy
  placeholder fields; no silent substitution/downgrade was found, but complete
  per-tool receipt refresh remains a future improvement (flagged in findings).
- Host `pi-oaea-local` marketplace is unrelated broken host configuration and
  is not modified; isolated clean-HOME installs prove the AES marketplace path.
- No J5/host signature, external formal qualification, or license decision is
  claimed; those remain Owner/external decisions.

## 6. Late-freeze loop findings

- **R19-01:** full-scope run passed under file-level r17 oracle nodes, but r19 finalize still used r14 pins and the 87-case oracle was weaker than the per-case source verification nodes. Fixed by strengthening all 87 r19 oracle nodes to exact pytest functions, adding the r19 execution validation branch/baseline pins, and rerunning the full-scope ledger.
- **R19-02:** installed-only E2E nested historical evidence paths exceeded Windows MAX_PATH under sandbox temp roots. Fixed with extended-length extraction paths in test support and installed E2E.
- **R19-03:** readback verifier now accepts only evidence/manifest commits after the tagged release commit and rejects any code/test/AMBP/release drift.
