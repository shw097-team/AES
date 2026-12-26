# IMPLEMENTATION-ENTRY — AMBP r21

## Admission

- Revision: `2026.12.27-r21-fullstack-convergence-owner-policy-construction`; status: `AMBP_R21_ADMITTED_PRIMARY_EXECUTABLE_CONSTRUCTION_LOCAL_TEST_ENV_ONLY`
- Owner authorization: `OWNER-AUTHORIZATION-2026-12-27.md`
- Manifest/coverage: `governance/WP-COVERAGE.tsv`, `governance/CR-REGISTER.tsv`, `governance/GATE-TASKS.tsv`
- DAG: `dag.tsv` (288 tasks); acceptance: `acceptance/cases.tsv` (387 cases)

## Read-first order

1. `MASTER-BLUEPRINT.md` and `FULL-IMPLEMENTATION-CONTRACT.md`.
2. `governance/R21-DECISION-RECORDS.json` (D1–D6 / C-01..16) and `CONFLICTS-AND-BLOCKERS.md`.
3. `policy/POLICY-PACK-ADMITTED.md` + `policy/POLICY-CROSSWALK.tsv`.
4. `governance/WP-COVERAGE.tsv` and `dag.tsv`; all 43 WPs are mandatory.
5. `full_scope/scope.json`, `full_scope/oracle-lock.json`, `full_scope/FULL-IMPLEMENTATION-CONTRACT.json`.

## Mandatory construction order (inside one full LOOP)

| Gate | Required tasks | Exit |
|---|---|---|
| G0 | T239–T242, T253, T264, T267, T268–T271, T279, T282 | current truth/telemetry/read-only validator/CI-release gate/three-site/hygiene/policy pin+PDP+hash chain/three-state grant |
| G1 | T243–T248, T278, T283 | evidence graph/cache/incremental manifest/shadow router + shadow_pdp/replay calibration |
| G2 | T249–T252, T261–T263, T274–T275, T277, T284 | closed schema, family breaker, severity floor, fuzz, Dynamic Harness, Feedback, Stopping Rules, policy budget/breaker/host PEP |
| G3 | T253–T255, T273, T276, T285 | chore lane, gate-emitted claim receipt, finding registry, policy result/acceptance + amendment |
| G4 | T256–T260, T272, T280, T286 | links 04A–04E, PA gate contract, policy explain/plain summary, loop-step PEP |
| G5 | T265–T267, T281, T287 | host-neutral adapter, private eval, hygiene/policy review, independent policy red-team |
| Final | T288 | 43/43 WPs implemented/tested, all gates PASS, full-scope fresh evidence + independent review |

## Per-WP implementation loop

1. Read the CR row/WP coverage row and its `primary_requirement` + three ACs.
2. Write a failing test first (RED) for each AC in the owner repo.
3. Implement only in assigned write scope; no child-owner logic copied into AES.
4. Run real command/tests, preserve raw stdout/stderr/exit/digest.
5. Update CR/task status only with receipt-backed evidence; do not edit sealed r21 baseline. Add a new additive evidence revision/commit.
6. Run affected regressions and the relevant gate; never downgrade protected tools/classes/acceptance.
7. Keep checkpoint/resume/rollback; UNKNOWN effect requires reconciliation, never blind retry.

## AMBP self-verification (read-only)

```powershell
Set-Location C:\Projects\Agent_Workspace\AES_Workspace\AES
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'; $env:PYTHONPATH="$PWD\src"
python -B AMBP\r21\validation\validate_r21.py --root .
python -B AMBP\r21\validation\validate_r21_negative.py --root .
python -B -m pytest -q -p no:cacheprovider tests/test_ambp_r21_upgrade.py
python -B -m pytest -q -p no:cacheprovider v1/tests tests
```

## Claim boundary

All local evidence is `TEST_ENV_ONLY`; `host_authenticity_verified=false`. No J5/formal qualification/production release. Runtime remains AES 1.1.2 / CKRS 0.9.0 / PA Compiler 0.6.1 / FDE 0.5.1.
