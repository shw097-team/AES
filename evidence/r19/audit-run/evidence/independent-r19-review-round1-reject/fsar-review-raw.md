# Fresh Independent FSAR Review Raw Report — AES v1.1.1 / AMBP r19

- **Reviewer context:** `fresh-fsar-r19-audit-20261226-02`
- **Maker context:** `main-aes-v1`
- **Review date:** 2026-12-26 (local)
- **Subject:** AES `1.1.1` / AMBP `2026.12.26-r19-fullstack-audit-remediation`
- **Verdict:** **REJECT — 7 blocking findings**
- **Claim boundary:** `TEST_ENV_ONLY`; `host_authenticity_verified=false`; independence is fresh-context/read-only local review, not host-attested independence.

## 1. Scope and method

This review was performed read-only against the candidate source, evidence, release artifacts, and tests in:

- `C:\Projects\Agent_Workspace\AES_Workspace\AES`
- `C:\Projects\Agent_Workspace\AES_Workspace\AES-PA-ASES`
- `C:\Projects\Agent_Workspace\AES_Workspace\AES-CKRS`
- `C:\Projects\Agent_Workspace\AES_Workspace\research\aes-v1.1.0-fullstack-audit-2026-12-26`
- `C:\Projects\Agent_Workspace\AES_Workspace\trust-store\r19-anchor.json`

No repository file was repaired or modified. Read-only Python checks used `python -B` with bytecode disabled. The two files written by this review are the report and JSON receipt under `evidence/independent-r19-review/`.

Inspected and independently exercised:

- AMBP r19 `sources.json`, `dag.tsv`, `acceptance/cases.tsv`, `TRACEABILITY.tsv`, `bundle/`, `full_scope/`, `governance/`, and r19 validator/receipts.
- r14/r16/r17/r18 historical tree digests, `validate_r17.py --root AES`, and git working-tree state.
- `evidence/r19/full-scope/` ledger, binding, raw 87-case receipts, baselines, snapshot manifest, and `trust-store/r19-anchor.json`.
- Intent ledgers, `intent_binding_v1.py`, PA `intent_projection_v1.py`, `compiler_v1.py`, `intent_anchor_v1.py`, plus handoff/doctor/GoalCard consumers.
- `full_scope.py`, `full_scope_gate.py`, `stages_v1.py`, `loop_audit.py`, `release_gate_r16.py`, `verify_release_readback.py`, `r16_installed_only_e2e.py`, and installed-E2E test support.
- Release ZIP/pin/upgrade checksums, `DELIVERY-MANIFEST.json`, `RELEASE-v1.1.1.md`, `CLOSEOUT.md`, `README.md`, `AMBP/r19/README.md`, and evidence receipts.
- PA commit range `690cf85..14cb421` and CKRS commit range `d67f214..796fb8a`.

## 2. Frozen facts recomputed

| Fact | Independent result | Status |
|---|---|---|
| `subject_digest = fc774971e94427e174479663b3b0a634c6a56a95944eea67cc1036919c4dc2ee` / 848 files | Recomputed with both `full_scope._subject_from_root` and the git-ls-files algorithm; 848 files; exact match | PASS |
| `plan_digest = 3e402c89c57aaa606b47a8f4bbb0a59867b7efe59275ce81fa686f68fefdc024` | SHA-256 of `AMBP/r19/sources.json` | PASS |
| `snapshot_digest = 991128bf01253039b7acdf59c805e613b3c69a54464ec9e7e3cb77db7a6f35ef` | Recomputed canonical digest; all 848 rows exist with matching bytes and SHA-256 | PASS |
| `oracle_digest = 575eeb0d98f805402dbd9362f8d7365c3808fd0dc1d26f1912912763ee388902` | Recomputed from `AMBP/r19/full_scope/oracle-lock.json` | PASS |
| `ledger_digest = 70419a724fdcac2e211b5accf97edf885a5e0dac5386fddb3b7b107992c755d2` | Recomputed from `evidence/r19/full-scope/ledger.json`; binding digest also matches `b5120cc6351b00b9b5d1e8f09c6123c1d3330d97ab996a07903ec7154a8232aa` | PASS |
| 87-case exact-function oracle | 87 unique pytest function nodes across 54 files; 29 active outcomes x 3 cases; all files/functions exist and are non-trivial; all 87 raw files exist, hashes match ledger, and raw exit is 0 | PASS |
| r19 validator | `validate_r19.py --root AES`: `ok=true`, 159 REQ / 238 DAG / 315 AC, 119-file r19 tree digest `974e0840...`, no errors | PASS |
| Historical preservation | `validate_r17._tree_digest` gives r14 `4810d962...` (34), r16 `17e7077e...` (84), r17 `9fd743a9...` (102), r18 `e8bd208c...` (110), matching sealed receipts; historical git diff is clean | PASS |
| r17 replay | `validate_r17.py --root AES` produces exactly the expected 78 historical `status_honesty:PLANNED_TEST_ALREADY_EXISTS` entries | PASS (expected historical replay) |
| Loop audit | Fully recomputed `loop_audit.audit_loop(AES)`: `ok=true`, `STRUCTURAL_PASS_ONLY`, `can_accept_mission=false`, RCC 159/238/315, TRC 8/8, JIT T118 9 invoked, EDL IMPROVED, FSOC 29 outcomes | PASS (structural only) |
| Installed E2E receipt | `ok=true`, no loaded-path escape, four artifact hashes/bytes match release artifacts | Hash/provenance PASS; depth FAIL below |
| Release ZIP | SHA `1dccbaf8bda0202d2da55686a233fa65291848cb8829a28086f3b6529d21f7c4`, 5,424,280 bytes, 704 members; exact byte equality with `plugin-dist/aes`; 4/4 upgrade `SHA256SUMS` entries verify | PASS |
| Secret scan | Stored scan: `findings=[]`, 7,438 files / 4,359 ZIP members scanned | PASS with coverage note; scan predates `mounted-plugin-readback.json` |
| Manifest verification | Current `verify_manifest(AES/DELIVERY-MANIFEST.json, AES)` returns `ok=false`, `files_verified=3155`, `unlisted=["evidence/r19/mounted-plugin-readback.json"]` | **FAIL** |
| r19 full-scope finalize | `evaluate_mission_files(...)` returns `ok=false` with `INTENT_LEDGER_MISSING`; no r19 `fsar-review.json`, raw review, or `acceptance-result.json` exists | **FAIL** |

The release ZIP itself is internally consistent, but that does not remedy the blockers below.

## 3. Findings by axis

| Axis | Status | Basis |
|---|---|---|
| `intent_fidelity` | **FAIL** | Actual `O-R19-01` anchor text hashes to the stored raw turn, and `A-R19-1 -> P-R19-GOAL` is textually exact; however, the consumed "verified" marker is forgeable and the r19 full-scope finalizer cannot load the intent ledger. |
| `source_authority` | **FAIL** | `verified_owner_explicit: true` is accepted as self-contained proof by PA/AES ledger validators without re-checking a trusted pin or evidence bytes. |
| `scope_completeness` | **FAIL** | 159/238/315 and 29/87 are numerically present, but the final r19 gap register omits 8 known baseline findings, including unresolved partial residuals. |
| `requirements_traceability` | **FAIL** | Trace rows exist, but AC-AES-253/254/255/298/299/300 are `PASS_TESTED` while their executed tests do not cover the requirements they claim (shallow installed E2E and synthetic fake-evidence fixtures). |
| `dag_integrity` | PASS | `validate_r19.py` accepts the 238-row DAG with no cycle/dependency/ownership errors; loop audit's RCC/bundle checks pass. |
| `acceptance_oracle` | PASS | The 87-case oracle is bound to exact pytest function nodes, all raw receipts exist and hash-match, and no weakened baseline comparison exists; this does not cure the shallow semantics of some selected tests. |
| `architecture_contracts` | **FAIL** | The PA-to-AES trusted intent contract collapses to an unauthenticated boolean; `full_scope.evaluate_mission_files` drops the intent ledger required by r19 scope. |
| `tool_realization` | **FAIL** | r19 `TOOLCHAIN-REGISTRY.json` and `TOOL-COVERAGE.md` are byte-identical to r14; no requirement in 131..159 is mapped in `required_by`; no new runtime/technology coverage was produced for the remediation. |
| `jit_context` | PASS | Recomputed loop audit confirms 8/8 active tools and T118 JIT routing counts (14 considered, 9 invoked, 5 not triggered, 0 blocked); claim is structural only. |
| `governance_cr` | **FAIL** | Release notes claim 55 findings recorded, but `R19-GAP-REGISTER.json` has 47 and `R19-AUDIT-REPORT.md` has 47 bullets; 8 known findings were dropped rather than classified. |
| `security_secrets` | PASS | Stored secret scan has zero findings; the newly added unlisted mount-readback file contains no credential material, though the scan's coverage predates it. |
| `native_host_honesty` | **FAIL** | `scripts/r16_installed_only_e2e.py` executes only version/help/import probes; the intent E2E fixture uses fake evidence hashes and does not perform the claimed full chain. |
| `delivery_release` | **FAIL** | Current manifest verification fails on one unlisted file; release notes claim an ACCEPT that does not exist; `CLOSEOUT.md` points to the old r18 review. |
| `full_scope` | **FAIL** | `full_scope.evaluate_mission_files` cannot pass with the r19 scope and there is no r19 acceptance result; documented `run` command also omits the required `--plan-revision 19`. |
| `upgrade_preservation` | PASS | r14/r16/r17/r18 tree digests and v1.1.0/v1.0.0 ZIP hashes match sealed values; no historical files are modified. |
| `source_reverse` | PASS | r19 source manifest 12/12 hashes, r19 validator, and saved source/evidence links resolve; omissions in the final gap register are tracked separately under governance. |
| `drift` | **FAIL** | `CLOSEOUT.md:38` links the wrong r18 review; `AMBP/r19/README.md:24` says 13-class rather than 15-class; release notes state 55 findings and an ACCEPT not present in evidence. |
| `feasibility` | **FAIL** | The documented full-scope run command regenerates `plan_revision=13` by default (wrong for r19), and finalize is guaranteed to fail on `INTENT_LEDGER_MISSING`. |
| `single_owner` | PASS | Ownership map, CR rows, and r19 DAG expose one writer per repo/task; no composite owner was found in the r19 additions. |
| `residual_gaps` | **FAIL** | Known residuals (`L2-02`, `L2-08`, `L2-11`, `L3-15`, `L4-M3`, etc.) were removed from the final register or left unclassified. |

## 4. Blocking findings

### BF-01 — R19-01 is not closed: r19 full-scope finalize always fails `INTENT_LEDGER_MISSING`; documented run command also uses the wrong plan revision

- **Files:** `AES/src/aes/full_scope.py:887-913,1621-1625`; `AES/scripts/full_scope_gate.py:119,139,223,260`; `AES/AMBP/r19/full_scope/scope.json:1808-1811`; `AES/README.md:31`; `AES/AMBP/r19/README.md:32`.
- **Defect:** `evaluate_mission_files()` calls `evaluate_execution(...)` without reading or passing `AMBP/r19/evidence/INTENT-LEDGER.json` as `intent_ledger`. Because r19 scope sets `intent_binding_required: true`, `evaluate_execution` immediately records `INTENT_LEDGER_MISSING`.
- **Reproduction:** load the actual r19 scope/oracle/ledger/binding and call `full_scope.evaluate_execution(..., require_review=False)` or `evaluate_mission_files(...)`; result is `ok=false`, `errors=["INTENT_LEDGER_MISSING"]`. `evidence/r19/full-scope/` contains no `fsar-review.json`, `fsar-review-raw.md`, or `acceptance-result.json`.
- **Additional reproduction issue:** `full_scope_gate.py` defaults `--plan-revision` to `13` (line 260), while the documented README command omits `--plan-revision 19`. Regenerating the ledger with the documented command would produce `plan_revision=13`, conflicting with `scope_revision=19` and causing `PLAN_REVISION_SCOPE_MISMATCH` during finalize.
- **Expected:** r19 finalize must load the r19 intent ledger, pass intent/scope/oracle/binding checks, and produce a passing acceptance result only after a valid r19 FSAR review.

### BF-02 — Trusted-pin verification is forgeable: self-asserted `verified_owner_explicit: true` plus bogus evidence path/zero hash is accepted as VALID/VERIFIED

- **Files:** `AES/src/aes/intent_binding_v1.py:111-153,156-205`; `AES-PA-ASES/src/pa_ases/intent_projection_v1.py:83-123,126-245`; `AES-PA-ASES/src/pa_ases/compiler_v1.py:185-238`.
- **Defect:** The explicit-anchor validators check field shapes and the boolean `verified_owner_explicit`, but never re-open `evidence.path`, compare `evidence.sha256` to raw bytes, or require a host/config trusted pin. The AES consumer only optionally checks a caller-supplied locator list; its default CLI/doctor/GoalCard/handoff paths do not supply one.
- **Reproduction (read-only, temp/in-memory):**
  1. Copy `AMBP/r19/evidence/INTENT-LEDGER.json`, change the first anchor's `evidence.path` to `NO-SUCH-FILE-FORGED.txt` and `evidence.sha256` to 64 zeros, and recompute `ledger_digest`.
  2. `intent_binding_v1.validate_intent_ledger(forged)` returns `ok=True`.
  3. `doctor.run_doctor(ROOT, intent_ledger=forged)` reports `intent_fidelity: VALID`.
  4. `orchestration.validate_goal_card(...)` returns `intent_status=VERIFIED_INTENT_BOUND`.
  5. `intent_handoff_v1.create_handoff_capsule` + `verify_handoff_capsule` return `ok=True`.
  6. PA `intent_projection_v1.validate_intent_ledger(forged)` also returns `ok=True`.
  7. In a temp copy of the r19 bundle, append a forged instruction to PACK01/PACK02, pair it with a self-asserted anchor whose evidence file does not exist and SHA is zeros, update member/bundle digests, and call `compiler_v1.validate_bundle_v1(bundle, require_intent=True)`: it returns `ok=True`, `intent_status=VERIFIED_INTENT_BOUND`, `claim_ceiling=TEST_ENV_ONLY`.
- **Impact:** Directly defeats REQ-AES-147/148/150/151 and the claimed L1-02/L1-03 remediation. The actual `O-R19-01` artifact happens to have valid raw evidence, but the gate does not distinguish it from a forged ledger.

### BF-03 — Installed-only E2E is too shallow and its intent fixture uses fabricated evidence, yet requirements are marked PASS_TESTED

- **Files:** `AES/scripts/r16_installed_only_e2e.py:134-165`; `AES/v1/tests/intent_fidelity_e2e_support.py:131-184,186-219`; `AES/tests/intent_fidelity_fixtures.py:16-35`; `AES/v1/tests/test_req_139_positive.py:15-19`; `AES/v1/tests/test_req_154_positive.py:15-29`.
- **Defect:**
  - The receipted installed-only script runs only `aes version`, `pa_ases --help`, `ckrs.py version`, and an import/module-path probe. It does not run PA compile/validate/assure/delivery, CKRS knowledge validation, or the owner-prompt-to-scope/oracle/handoff roundtrip required by REQ-AES-139/154.
  - The pytest E2E helper `write_intent_fixture` builds `make_ledger()` where evidence paths point to nonexistent fixture files and SHA-256 values are literal `"a"*64`/`"b"*64`. It calls `aes intent-verify` on those prebuilt JSON files, then creates/verifies a handoff capsule in one probe. It performs no trusted-pin ingest, no raw prompt/redacted snapshot step, no scope/oracle/receipt step, no new-session readback, and no PA/CKRS consumer execution.
- **Impact:** AC-AES-253/254/255 and AC-AES-298/299/300 are recorded `PASS_TESTED` without testing the full stated requirement. This is the known `L2-02` partial residual, but it was omitted from `R19-GAP-REGISTER.json`.

### BF-04 — Tool/technology selection coverage is unchanged from r14; none of REQ-AES-131..159 is mapped

- **Files:** `AES/AMBP/r19/TOOLCHAIN-REGISTRY.json`; `AES/AMBP/r19/TOOL-COVERAGE.md`; `AES/AMBP/r14/TOOLCHAIN-REGISTRY.json`; `AES/AMBP/r14/TOOL-COVERAGE.md`; `research/aes-v1.1.0-fullstack-audit-2026-12-26/evidence/FINDINGS.json` (`L4-M3`).
- **Evidence:** r19 registry SHA-256 `defff740ac3d173c46bafb03a02e4efaefe2fff8bf41b0384697ab658555d5bc` is byte-identical to r14; r19 coverage SHA-256 `031e4b70febed0edca7d681df80c130254af10d44c4b37152d4f70558ecd6b4e` is byte-identical to r14. `required_by` maps only 24 legacy requirements (107..130); zero requirements in 131..159 appear.
- **Impact:** The requested tool/technology/open-source coverage and anti-degradation review was not refreshed for the remediation; the known `L4-M3` partial residual was dropped from the final gap register.

### BF-05 — Final audit register drops 8 known findings while release notes claim all 55 are recorded

- **Files:** `research/aes-v1.1.0-fullstack-audit-2026-12-26/evidence/FINDINGS.json` (55 entries); `AES/AMBP/r19/evidence/R19-GAP-REGISTER.json` (47 entries); `AES/AMBP/r19/evidence/R19-AUDIT-REPORT.md` (47 bullets); `AES/RELEASE-v1.1.1.md:33`.
- **Missing IDs:** `L2-02` (PARTIAL_RESIDUAL), `L2-08` (PARTIAL_RESIDUAL), `L2-10` (MITIGATED_DOCUMENTED), `L2-11` (EXTERNAL_ENV_BLOCKER), `L3-14` (FIXED_PENDING_FINAL_REGRESSION), `L3-15` (RESIDUAL_ADVISORY), `L4-L3` (FIXED_PENDING_FINAL_REGRESSION), `L4-M3` (PARTIAL_RESIDUAL).
- **Impact:** The final closure register and report are incomplete, while the release note states "55 de-duplicated findings ... recorded in ... `R19-GAP-REGISTER.json`". Known unresolved residuals cannot be reviewed as classified if they are silently removed.

### BF-06 — Release notes and closeout assert an independent ACCEPT and point to the wrong review evidence

- **Files:** `AES/RELEASE-v1.1.1.md:53`, `AES/CLOSEOUT.md:38`, `AES/evidence/r19/full-scope/`, `AES/evidence/v1/review/reviewer-output.json`.
- **Evidence:** `RELEASE-v1.1.1.md:53` states "Fresh independent FSAR reviewer `ACCEPT` with zero blocking"; `CLOSEOUT.md:38` points to `evidence/v1/review/`, whose `reviewer-output.json` belongs to r18 (`subject_digest=20adc855...`, 723 files), not this r19 subject (`fc774971...`, 848 files). `AES/evidence/r19/full-scope/fsar-review.json`, `fsar-review-raw.md`, and `acceptance-result.json` do not exist. The current independent verdict is REJECT.
- **Impact:** Release/delivery evidence contains a false green review claim and a dangling/wrong-subject reference.

### BF-07 — Current delivery manifest fails verification due to an unlisted evidence file

- **Files:** `AES/DELIVERY-MANIFEST.json`, `AES/evidence/r19/mounted-plugin-readback.json`.
- **Reproduction:** `verify_manifest(AES/DELIVERY-MANIFEST.json, AES)` returns `ok=false`, `files_verified=3155`, `unlisted=["evidence/r19/mounted-plugin-readback.json"]`, with no missing/hash/bytes errors. The unlisted file was written at 12:37 local after the manifest at 12:34 local.
- **Impact:** Current tree does not satisfy the claimed clean manifest verification (`3155 files, no unlisted`); release gate/manifest integrity fails until the manifest is regenerated and rechecked.

## 5. Advisory notes (non-blocking relative to the blockers above)

- **A-01 Windows temp-path fragility:** Running `AES/v1/tests/test_r19_audit_remediation.py::test_readback_verifier_allows_only_evidence_followup_commits` with the default deep Codex sandbox `TEMP` fails because `git diff <base>..<head>` in `verify_release_readback.py` reports `Filename too long`; the same function succeeds in a short temp path. The R19-03 logic is correct at normal repo paths, but Git invocation or test temp handling should be hardened for deep Windows paths.
- **A-02 Documentation count drift:** `AES/AMBP/r19/README.md:24` says `13-class/r19 closure`, while `R19-AUDIT-REPORT.md:53` and the required final audit define 15 classes.
- **A-03 Release-tag readback check:** `verify_release_readback.py` only compares the tag target when `git rev-parse v1.1.1^{}` succeeds (`if tag_ref and ...`); a missing local release tag would not itself fail a RELEASED readback. Enforce tag existence after tagging.
- **A-04 Pre-commit state:** `release_gate_r16.evaluate_release_gate` currently reports only `DIRTY_WIP:AES`, expected before the final commit; this alone was not counted as a review blocker because the candidate has not yet been committed/pushed.
- **A-05 Secret-scan coverage:** Stored `secret-scan.json` was written before `mounted-plugin-readback.json`; the new file was manually inspected and contains only local paths/version metadata, but the scan evidence does not cover it.

## 6. What passed / what does not

The r19 numeric universe, raw digest chain, 87 exact function-node raw cases, historical r14/r16/r17/r18 preservation, single-owner CR/DAG controls, structural loop audit, installed module-path provenance, deterministic AES ZIP/plugin-dist byte equality, and upgrade checksums all recompute cleanly. Those are real strengths and were not treated as failures.

They do not offset:

1. a guaranteed r19 full-scope finalize failure (`INTENT_LEDGER_MISSING`) and wrong default plan revision;
2. a forgeable trusted-intent boundary accepted as `VALID`/`VERIFIED_INTENT_BOUND`;
3. shallow installed-only/E2E tests and fake-evidence fixtures carrying `PASS_TESTED`;
4. unchanged r14 tool coverage with no mappings for REQ-AES-131..159;
5. dropped known findings/residuals and false 55-finding claims;
6. false/dangling ACCEPT evidence in release notes and closeout;
7. a currently failing delivery-manifest verification.

## 7. Verdict

**REJECT.** The candidate is not ready to seal, publish, or claim `ACCEPT`; the blocking findings above are reproducible and one (BF-02) defeats the core intent-authority guarantee while another (BF-01) makes the official r19 finalize path impossible. Re-mediation and a fresh independent re-review are required before acceptance.

Claim boundary remains `TEST_ENV_ONLY`; `host_authenticity_verified=false`; this review is local context-separated read-only evidence and does not attest host authenticity.
