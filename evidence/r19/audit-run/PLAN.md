# PLAN — AES v1.1.0 Full-Stack/Inner-Chain Audit & Remediation Loop

## 0. Control boundary

- Single canonical writer: Main agent only (AES, AES-PA-ASES, AES-CKRS; one writer per repo).
- Subagents are read-only auditors and use isolated temp copies for destructive probes.
- Baseline records and all new evidence live in this run directory; repo edits occur only after baseline receipts are frozen.
- Historical r14/r16/r17/r18 bytes, tags, ZIPs and sealed evidence remain read-only.

## 1. Phase P0 — Freeze, mount, and baseline

1. Record repo HEAD/tree/status, release ZIP hashes, plugin manifests, toolchain versions, and original session/handoff/RCA source digests.
2. Create a v1.1.0 local marketplace from the four official release artifacts, mount via official `codex plugin` commands, and record installed cache/probe readback.
3. Run baseline: AES `version`, `doctor`, release gate, readback verification, AMBP validators, AES/PA/CKRS pytest, installed-only E2E, secret scan.
4. Preserve every baseline log, including RED findings.

## 2. Phase P1 — Parallel independent audit lanes

- **L1 Intent fidelity & semantics:** r16 F-01..F-08 / IC-01..IC-08 acceptance vs r18 code/tests/AMBP; try false-green probes for Owner anchors, Goal/Plan/Request binding, semantic delta, bundle validation, full-scope/review/handoff, CKRS span consumer, legacy classification.
- **L2 Runtime, packaging, mount & chain:** v1.1.0 artifact content vs manifests; plugin cache drift; installed-only E2E; child runtime resolution; PA→AES→CKRS handoffs; release ZIP docs/skills; rollback/LKG.
- **L3 Destructive gaps, portability & source reverse:** run validator from canonical root and alternate cwd; mutate frozen pins/grants/readback/mirror/manifests in temp copies; verify fail-closed; reverse-check source refs, path assumptions, broken workspace-root derivation, and release asset consistency.
- **L4 Governance, coverage, tools & drift:** 159 REQ / 238 DAG / 315 AC closure; all 78 product AC and 29 CR evidence; tool coverage and named capabilities; single-owner/conflict; docs/version/mirror drift; residual PLANNED/candidate/TODO/runtime-gap claims; open-source/technology selection coverage.

Every finding requires: severity, exact evidence path/line, reproduction command, actual vs expected, impact, proposed regression test, and owner repo.

## 3. Phase P2 — RCA and additive remediation

1. Merge/deduplicate findings into a register and classify blocking vs advisory.
2. For each blocking defect: identify root cause, choose the smallest owner-correct additive fix, add a failing regression test first, patch, and keep historical artifacts untouched.
3. For any version/AMBP/release subject change: use additive AMBP r19 closure baseline and release train metadata as required; update docs/profile/lock/release pins consistently; never overwrite v1.1.0 ZIP/tag/evidence.
4. Mount repaired artifacts and test both clean install and upgrade/rollback paths.

## 4. Phase P3 — Regression and loop closure

- Re-run all owner test suites, validators, negative/mutant suite, installed-only E2E, release gate, secret scan, manifest verification and remote readback.
- Fresh independent FSAR reviewer audits final diff and evidence; `ACCEPT` 0 blocking required.
- Commit/push to authorized GitHub repo(s), read back commit/tree/refs, then write CLOSEOUT/HANDOFF and update workspace top-level state if applicable.

## 5. Verification matrix

| Axis | Required evidence |
|---|---|
| Original intent fidelity | r16 F-01..F-08 mapping + live positive/negative probes |
| End-to-end operations | version/doctor/gate/readback + installed-only E2E + PA/AES/CKRS tests |
| Destructive gaps | temp-copy mutations must fail closed; baseline portability test |
| Source reverse | every active claim maps to raw source/commit/receipt; no broken refs |
| Upgrade regression | r14/r16/r17/r18 immutable pins + v1.1.0 regression suites |
| Drift | plugin cache, repo docs, skill docs, profile/lock/release-pin, AMBP mirror |
| Requirements coverage | 159 REQ / 238 DAG / 315 AC, 0 open/planned required items |
| Tool & OSS coverage | 229 tools retained, named, no degraded substitute; runtime deps checked |
| Feasibility | clean-env rebuild/install/rollback commands reproduced |
| Owner/conflicts/blockers | one writer per repo, no open ownerless conflict/blocker |
| Residuals | search PLANNED/candidate/TODO/runtime gap; each classified or closed |

## 6. Reporting

- Live task/status matrix: `TASKS.md`
- Finding register and RCA: `evidence/FINDINGS.json`, `RCA-REPORT.md`
- Raw command logs: `logs/`
- Final closeout: `CLOSEOUT.md`, `HANDOFF.md`, delivery manifest/SHA256 and remote readback JSON.
