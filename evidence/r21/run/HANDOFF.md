# HANDOFF — AMBP r21 Construction Baseline

## Current state

- Sealed subject: `AES/evidence/r21/AMBP/r21` (tree digest `cfe3464897bee77bbf07ea894baf4f30dfc0f0152fda12c13f5b81002bfd5f2a`, 89 scoped files / 92 present including 3 excluded self-receipts).
- Admission: `AMBP_R21_ADMITTED_PRIMARY_EXECUTABLE_CONSTRUCTION_LOCAL_TEST_ENV_ONLY` — admitted primary + executable construction blueprint, local `TEST_ENV_ONLY` only.
- Counts: `183 REQ / 288 DAG / 441 AC / 43 WPs / 234 tools / 126 oracle cases`. All 43 WPs `ADMITTED_FOR_CONSTRUCTION` / `NOT_STARTED`; `pending_owner_decisions=[]`.
- Runtime unchanged: AES `1.1.2`, CKRS `0.9.0`, PA Compiler `0.6.1`, PA FDE `0.5.1`; `host_authenticity_verified=false`.

## Where to read first

1. `AES/evidence/r21/AMBP/r21/MASTER-BLUEPRINT.md`
2. `AES/evidence/r21/AMBP/r21/IMPLEMENTATION-ENTRY.md` and `FULL-IMPLEMENTATION-CONTRACT.md`
3. `AES/evidence/r21/AMBP/r21/governance/WP-COVERAGE.tsv`, `CR-REGISTER.tsv`, `WP-ACCEPTANCE-MATRIX.tsv`, `dag.tsv`
4. `AES/evidence/r21/AMBP/r21/full_scope/FULL-IMPLEMENTATION-CONTRACT.json`, `scope.json`, `oracle-lock.json`, `CONVERGENCE-OUTCOME-METRICS.json`
5. `AES/evidence/r21/AMBP/r21/evidence/R21-SOURCE-OBLIGATIONS.json` (active vs non-normative provenance), `R21-POLICY-ADMISSION.json`, `R21-GAP-REGISTER.json`
6. `AES/evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json`, `POLICY-BUNDLE-V1.json`, `PDP-CONTRACT.md`
7. Run evidence/review: `AES/evidence/r21/run/` (mirrors this run dir, including `CLOSEOUT.md`, `review/R1-final-structural/`, `review/R2-final-adversarial/`, `review/round0-rejected/`, `review/round1-rejected/`, `delivery/`).

## How to re-verify (read-only)

From `C:\Projects\Agent_Workspace\AES_Workspace\AES` with `PYTHONPATH=src`, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1`:

```powershell
python -B evidence\r21\AMBP\r21\validation\validate_r21.py --root .
python -B -m pytest -v -o addopts="" -p no:cacheprovider evidence\r21\tests\test_ambp_r21_upgrade.py
# optional full negative harness (~4 min, temp copies only):
python -B evidence\r21\AMBP\r21\validation\validate_r21_negative.py
```

Full baseline was verified with `python -B -m pytest -v -o addopts="" -p no:cacheprovider --basetemp C:\Temp\a21-r6\bt v1/tests tests` under a clean short ACL-restricted temp dir → 554 passed, 3 skipped, exit 0.

## Next construction entry

1. Run the LOOP under `FULL-IMPLEMENTATION-CONTRACT.json`: G0 current truth/telemetry/read-only validator/CI-release gate/three-site matrix/safe hygiene + policy G0 items → G1 evidence graph/cache/manifest/shadow/replay calibration → G2 closed schemas/family breaker/severity floor/fuzz + Dynamic Harness/Runtime Feedback/Stopping Rules → G3 claim/registry/amendment/chore lane → G4 link/loop-step governance → G5 private eval/host-neutral/policy red-team → `FINAL-FULL-CLOSE T288`.
2. Before any WP status change, read its dedicated AC expected (contains policy-aligned source obligations + outcome metrics where bound), its oracle node, write scope, rollback, and gate.
3. Do not mutate sealed r21 baseline in place; add a new additive revision/receipt. Do not shrink scope (no MVP/sample/P0-only/optional/slice); no fourth runtime/scheduler/daemon/registry/second canonical writer.
4. Source clauses superseded by admitted policy (WP-01C/01E2/07A/PP-06/PP-10) remain only in labelled provenance fields and must not be reintroduced as active normative acceptance.
5. Record fresh receipts for every acceptance/oracle; unmeasured outcome metrics remain null → FAIL/HOLD. Policy pack `forbid_list` always wins; protected severity never downgrades; `policy_digest`/bundle digest must remain bound.
6. Only four policy exception classes interrupt the Owner; do not create a pending-Owner engineering list. Keep `TEST_ENV_ONLY`/`host_authenticity_verified=false` until real host enforcement and qualification evidence exist.

## Known limits / non-blocking notes

- All 43 product WPs remain unimplemented (`NOT_STARTED`); AMBP admission self-check is not product acceptance.
- WP-00D runtime full_scope/trust_anchors allowlist extension for `evidence/r21/AMBP/r21` remains scheduled (validator reports `AUTHORITY_PATH_NOT_APPROVED` as a recorded scheduled gap, not a runtime pass).
- Host enforcement is `HOST_NOT_ENFORCEABLE` until a real enforceable pre-tool hook is implemented and proven.
- Policy-superseded source wording is retained only as non-normative provenance; see `source_provenance_disposition` and `superseded_source_clauses`.
- Optional CI/shadow differential tools OPA/Cedar/cedarpy were not run; OpenFGA/Gatekeeper rejected for local runtime; none is a dependency.
- T240 sealed-file write-scope wording is clarified in `IMPLEMENTATION-ENTRY.md` as verification/readback ownership + additive `tool-coverage-readback.json`, not in-place mutation.
