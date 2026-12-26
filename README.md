# AES — Agentic Engineering Stack (v1.1.1 / AMBP r19 audit remediation)

**Current release:** AES `1.1.1` · AMBP `2026.12.26-r19-fullstack-audit-remediation` · build `r19-20261226` · profile `aes-joint` · tag `v1.1.1`

**Release status:** `RELEASED_V1_1_1_AMBP_R19_MAIN_LOCAL_TEST_ENV_ONLY`

**Inner chain:** CKRS `0.8.1` · PA-ASES Blueprint Compiler `0.6.1` · PA-ASES FDE Stack `0.5.1`

**Claims:** `TEST_ENV_ONLY` · `host_authenticity_verified=false` · CEE `DESCRIPTIVE_ONLY` · no J5/host-signature/formal-qualification claim.

## Scope and remediation

- Universe: **159 REQ / 238 DAG / 315 AC** (`AMBP/r19` additive closure of `r18`).
- Product ACs `AC-AES-229..306`: `PASS_TESTED`; construction CRs 26 R16 + 29 R17: `CLOSED_R19_CONSTRUCTION_TESTED`.
- Intent fidelity is fail-closed in PA/AES/CKRS: PA trusted-pin verified anchors, full external evidence fields, owner authority for every lossy projection, active-atom coverage, project-bound bundle PACK01/02 checks, and verified-ledger handoff capsules.
- CKRS consumes the real PA `owner_intent_anchors` schema and keeps semantic claims `semantic_pass=false` with declared-only review labels unless a review receipt is supplied.
- AES `1.1.1` fixes path-dependent matrix digests, canonical `doctor` bundle resolution, installed-cache child runtime checks, ABAR 13-axis/intent axis requirements, write-scope range coverage, and hardened release gates/readback verification.
- PA plugins now ship a `scripts/pa_ases_cli.py` bootstrap so canonical CLIs work from the installed cache without `PYTHONPATH`; canonical unversioned plugin ZIP pointers are refreshed to the current runtime-inclusive artifacts.
- AES package skill content is updated to the current release; root README is copied into the deterministic release ZIP at build time.

## Verify from the canonical repo

```powershell
Set-Location C:\Projects\Agent_Workspace\AES_Workspace\AES
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'; $env:PYTHONPATH="$PWD\src"
python -B -m aes version
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m pytest -q -p no:cacheprovider v1/tests tests
python -B AMBP\r19\validation\validate_r19.py --root .
python -B AMBP\r19\validation\validate_r17.py --root .
python -B scripts\full_scope_gate.py run --root . --fs-dir AMBP\r19\full_scope --evidence-dir evidence\r19\full-scope --plan-revision 19
python -B scripts\release_gate_r16.py --root . --release-grant evidence\r19\release-grant.json --claim-release
python -B scripts\verify_release_readback.py --root . --readback evidence\r19\remote\readback.json
```

`validate_r17.py --root .` from the canonical repo returns the expected 78
historical pre-existing-test status-honesty entries; all other checks are
green. The additive `validate_r19.py` validates the current r19
universe (counts, DAG parity, acceptance/source status parity, closure
receipts, mirror, intent ledger, bundle, and full-scope contract).

## Evidence and historical preservation

- New baseline: `AMBP/r19/` (`sources.json`, `dag.tsv`, `acceptance/cases.tsv`,
  `bundle/`, `full_scope/`, `governance/`, `evidence/`, `MIRROR-SYNC.json`).
- r14/r16/r17/r18 directories, historical tags/ZIPs and sealed evidence remain immutable.
- Local evidence is `TEST_ENV_ONLY`; installed host cache is verified against
  the exact release artifacts and versions rather than trusted by path alone.
- No second scheduler, daemon, writable goal/plan, or fourth runtime was added.

Historical baseline (**v1.0.0** / AMBP `2026.12.23-r14` / loop1-20261224):
PA Compiler `0.5.0`, FDE `0.4.0`, CKRS `0.7.0`; old ZIPs/tags/evidence remain immutable.
