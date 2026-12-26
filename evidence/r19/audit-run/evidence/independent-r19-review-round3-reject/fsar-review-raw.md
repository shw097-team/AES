# Fresh Independent FSAR Review Raw Report — AES v1.1.1 / AMBP r19 (Round 3)

- **Reviewer context:** `fresh-fsar-r19-audit-20261226-03`
- **Maker context:** `main-aes-v1`
- **Review date:** 2026-12-26 (local)
- **Subject:** AES `1.1.1` / AMBP `2026.12.26-r19-fullstack-audit-remediation`
- **Verdict:** **REJECT — 2 blocking findings**
- **Claim boundary:** `TEST_ENV_ONLY`; `host_authenticity_verified=false`; independence is fresh-context, read-only local review, not host-attested independence.

## 1. Scope and method

This review was performed read-only against:

- `C:\Projects\Agent_Workspace\AES_Workspace\AES`
- `C:\Projects\Agent_Workspace\AES_Workspace\AES-PA-ASES`
- `C:\Projects\Agent_Workspace\AES_Workspace\AES-CKRS`
- `C:\Projects\Agent_Workspace\AES_Workspace\research\aes-v1.1.0-fullstack-audit-2026-12-26`
- prior archived review under `research\aes-v1.1.0-fullstack-audit-2026-12-26\evidence\independent-r19-review-round1-reject\`

No repository file, evidence file, log, or archive was modified. All Python probes used `python -B`; destructive/forged probes ran only in auto-cleaned temp directories. The only files written are the two required outputs under `evidence\independent-r19-review\`.

## 2. Frozen facts recomputed

| Fact | Independent result | Status |
|---|---|---|
| `subject_digest` | Recomputed via `scripts/full_scope_gate.py::subject_digest(AES)` = `024ef73da9f902a0ec612a12e87aa0362d82a0cdbecb2d179d150a67dbe4926b`, 848 files | PASS |
| `snapshot_digest` | Recomputed canonical digest = `8ca6d35bf6d7eaae9624599057ef83bd901a83eedeef978d7d57b81d4cee8d63`; stored value matches; 848 rows; 0 missing, 0 byte mismatch, 0 SHA-256 mismatch | PASS |
| `plan_digest` | SHA-256 of `AES/AMBP/r19/sources.json` = `3e402c89c57aaa606b47a8f4bbb0a59867b7efe59275ce81fa686f68fefdc024` | PASS |
| `oracle_digest` | Recomputed via `full_scope.oracle_digest(AMBP/r19/full_scope/oracle-lock.json)` = `575eeb0d98f805402dbd9362f8d7365c3808fd0dc1d26f1912912763ee388902`; 87 cases | PASS |
| `ledger_digest` | Recomputed via `full_scope.ledger_digest(evidence/r19/full-scope/ledger.json)` = `112913d9bcd3d3dbfe7748a0cdfe2666981c15239793bf7ef4b5f0d157c87adb`; 87 cases; binding digest valid and binds subject/oracle/ledger/plan_revision 19 | PASS |
| Release ZIP/pin | `release/aes-1.1.1-plugin.zip`: SHA-256 `a68752e83657581e859df4c2a9b098b7f4726e2a7b1630b56b8b0220f312f9f5`, 5,433,695 bytes, 704 members; 0 missing/mismatch/extra vs `plugin-dist/aes`; 4/4 `gpt-upgrade-2026-12-26-v111/SHA256SUMS.txt` entries verify | PASS |
| Source locks | PA HEAD `9ca24eb75d420982adfd23315801b839b7913238` clean; CKRS HEAD `796fb8aa8912f2d13f5f2c13584c868932a9b99b` clean; AES is dirty WIP candidate on branch `ambp-r19-audit-remediation-20261226` (expected pending final commit) | PASS |
| Historical preservation | `validate_r17._tree_digest` reproduces r14 `4810d962...` (34), r16 `17e7077e...` (84), r17 `9fd743a9...` (102), r18 `e8bd208c...` (110), all equal `MIRROR-SYNC.json`; no git diff/status entries under r14/r16/r17/r18 | PASS |
| r19 validator | `validate_r19.py --root AES`: `ok=true`, 159 REQ / 238 DAG / 315 AC, no errors, 119-file r19 tree digest `658655df...` | PASS |
| Loop audit | Recomputed `loop_audit.audit_loop(AES)`: `ok=true`, `STRUCTURAL_PASS_ONLY`, `can_accept_mission=false`, RCC 159/238/315, TRC 8/8, T118 JIT considered 14/invoked 9/not_triggered 5/blocked 0, EDL IMPROVED, FSOC 29 outcomes | PASS (structural only) |
| 87-case raw receipts | 87 unique exact pytest function nodes across 54 files; all files/functions exist; all 87 raw files exist, SHA-256 match ledger, `exit=0`, nodes match oracle | PASS |
| AES suite | `remediation-aes-full-final4.log` completed: `554 passed, 3 skipped in 407.45s` | PASS |
| PA suite | `remediation-pa-tests-r2.log` shows all progress blocks through 100% with no failure lines; maker reports exit 0 via escalation | PASS from stored log (not independently rerun in full) |
| CKRS suite | `remediation-ckrs-full-final-escalated.log`: `153 passed in 200.49s` | PASS from stored log |
| Delivery manifest | `aes.evidence.verify_manifest(AES/DELIVERY-MANIFEST.json, AES)`: `ok=true`, `files_verified=3156`, 0 missing/unlisted/hash/bytes/unsafe/duplicates; includes mounted-plugin-readback and all r19 evidence | PASS |
| Secret scan | `evidence/r19/security/secret-scan.json`: `findings=[]`, `files_scanned=7439`, `zip_members_scanned=4359`, created after mount readback at `2026-12-26T05:45:07Z` | PASS |

## 3. Prior round-2 blocking findings re-verification

| Prior finding | Current status | Independent evidence |
|---|---|---|
| **BF-01** r19 finalize/intent ledger/plan revision | **FIXED** | `full_scope.evaluate_execution(r19 scope, oracle, ledger, {}, binding, root=AES, require_review=False)` returns `ok=true`, `status=FULL_SCOPE_ACCEPTED`, `errors=[]`, `remaining_outcomes=[]`; no `INTENT_LEDGER_MISSING` or `PLAN_REVISION` error. `evaluate_mission_files` with r19 paths + placeholder review returns only `ANCHOR_REVIEW_PIN_MISSING`/`FSAR_REVIEW_MISSING`. `full_scope_gate.py::cmd_run` derives `plan_revision` from `scope.scope_revision` when `--plan-revision` is omitted. README and AMBP r19 README run commands include `--fs-dir AMBP/r19/full_scope --evidence-dir evidence/r19/full-scope --plan-revision 19`. |
| **BF-02** forged trusted-intent anchor / PA bundle | **PARTIALLY FIXED — STILL BLOCKING (B-01)** | The prior narrow false-green reproduction now rejects everywhere: forged `NO-SUCH-FILE-FORGED.txt` + zero `evidence.sha256` raises `INTENT_EVIDENCE_DIGEST_MISMATCH` in AES validate, doctor (`intent_fidelity {ok:false,status:FAIL}`), GoalCard, handoff capsule, PA `validate_intent_ledger`, and a forged PA bundle. **However**, PA still accepts a forged bundle with a tampered ledger/lossy projection as `ok=true`, `intent_status=VERIFIED_INTENT_BOUND` because PA never verifies the ledger canonical digest and lossy authority is spoofable; see B-01. |
| **BF-03** installed E2E depth/fake fixture | **PARTIALLY FIXED — STILL BLOCKING (B-02)** | Depth is materially improved and verified: stored `evidence/r19/installed-e2e/summary.json` has `ok=true`, `chain_results` all true, 6/6 command exits 0; `r16_installed_only_e2e.py` runs installed `doctor --intent-ledger`, AES closure projection, PA `compiler-v1`, CKRS raw-intent probe; `intent_fidelity_e2e_support.run_installed_e2e` executes real raw/pin fixture + `intent-verify` + handoff capsule and returns `ok=true`; extracted top-level packaged script runs with `--workspace` returning rc 0. **However**, both harnesses still set `PYTHONPATH` to installed roots even though REQ-AES-139/154 and AC-AES-253/298 require no `PYTHONPATH`; no PA `assure` or `delivery` path is executed; AC-253/254/255/298/299/300 remain `PASS_TESTED`; `L2-02` remediation text admits partial coverage while marked `REMEDIATED_REGRESSION_TESTED`. See B-02. |
| **BF-04** r19 tool coverage | **FIXED** | r19 registry SHA `39bfa9d9...` differs from untouched r14 SHA `defff740...`; coverage SHA `47ee3ea6...` differs from untouched r14 `031e4b70...`; all 29 `REQ-AES-131..159` mapped to existing named tools (229 tools retained, 29/29 new mappings); `TOOL-COVERAGE.md` has r19 additive mapping and anti-degradation section; r14 git status/diff clean. |
| **BF-05** register completeness | **COMPLETENESS FIXED; STATUS HONESTY STILL FAILS** | `FINDINGS.json`, `AMBP/r19/evidence/R19-GAP-REGISTER.json`, and `R19-AUDIT-REPORT.md` each contain 62 unique entries; all 8 previously dropped IDs (`L2-02`, `L2-08`, `L2-10`, `L2-11`, `L3-14`, `L3-15`, `L4-L3`, `L4-M3`) and `RV-01..07` are present; release notes state 62. However `L2-02` says “partially covered (see residual)” while status is `REMEDIATED_REGRESSION_TESTED`, `L2-08` remediation text still says “pending” despite current top-level packaged script working, and `RV-02`/`RV-03` are marked remediated while B-01/B-02 remain reproducible. |
| **BF-06** docs/review paths/ACCEPT preclaim | **FIXED** | `RELEASE-v1.1.1.md` no longer preclaims ACCEPT: it states independent r19 review is sealed after freeze and only `evidence/r19/full-scope/fsar-review.json` with zero blocking may close. `CLOSEOUT.md` points to `evidence/r19/full-scope/fsar-review.json` and `evidence/r19/review/review.json`, explicitly marks `evidence/v1/review/` as historical r18. `AMBP/r19/README.md` says `15-class/r19 closure`. |
| **BF-07** manifest unlisted file | **FIXED** | Final `DELIVERY-MANIFEST.json` verified `ok=true`, 3156 files, 0 missing/unlisted/hash/bytes/unsafe/duplicates; includes `evidence/r19/mounted-plugin-readback.json` and all r19 evidence. Mount readback matches official cache/source byte-for-byte for all 4 plugins (704/58/60/62 files). |

Advisories from round 2: A-01 fixed (`verify_release_readback.py` uses `git -c core.longpaths=true`; targeted long-path test passes in default deep TEMP); A-03 fixed (missing local release tag produces `READBACK_TAG_MISSING`, `ok=false`, rc 2 in temp repo probe); A-05 fixed (secret scan after mount, 7439 files, includes post-mount artifact, findings `[]`).

## 4. Current axes

| Axis | Status | Basis |
|---|---|---|
| `intent_fidelity` | **FAIL** | Actual `O-R19-01` raw turn SHA `93f33f...` and `A-R19-1 -> P-R19-GOAL` text reconcile exactly; however PA accepts forged lossy projection bundles as `VERIFIED_INTENT_BOUND` (B-01). |
| `source_authority` | **FAIL** | PA `intent_projection_v1` trusts stored `ledger_digest` without recomputation and accepts spoofed `owner_authority_ref` + arbitrary `semantic_review_ref` for NARROWED projections. |
| `scope_completeness` | PASS | 159 REQ / 238 DAG / 315 AC, 29 outcomes / 87 cases, 62 audit findings all present. |
| `requirements_traceability` | **FAIL** | REQ-AES-148 digest consistency is not enforced by PA bundle validation; AC-AES-253/298 are `PASS_TESTED` despite missing no-`PYTHONPATH` and PA assure/delivery coverage. |
| `dag_integrity` | PASS | `validate_r19.py` 238 rows no cycle/dependency/ownership errors; loop audit RCC bundle ok. |
| `acceptance_oracle` | PASS | 87 unique exact function nodes across 54 files, all raw receipts hash-match and exit 0; mechanical oracle chain sound. |
| `architecture_contracts` | **FAIL** | PA-to-AES intent contract remains forgeable for bundle consumers; BF-01 ledger auto-load itself fixed. |
| `tool_realization` | PASS | All 29 r19 requirements map to named existing tools; 229 retained; r14 unchanged; anti-degradation section present. |
| `jit_context` | PASS | Recomputed loop audit: 8/8 active tools, T118 14/9/5/0, structural-only ceiling honored. |
| `governance_cr` | **FAIL** | 62-entry register complete, but L2-02/RV-02/RV-03 statuses overstate closure and contradict remediation text/current blockers. |
| `security_secrets` | PASS | Post-mount secret scan findings `[]`; 7439 files / 4359 zip members; exact-token check `CHECKED`. |
| `native_host_honesty` | **FAIL** | Installed E2E is deeper and real-fixture based, but sets `PYTHONPATH` and omits PA `assure`/`delivery`, so “installed-only/no-PYTHONPATH/full chain” claim exceeds executed evidence. |
| `delivery_release` | PASS | ZIP pin/members/plugin-dist equality verified; manifest 3156 clean; release notes no longer preclaim ACCEPT; closeout paths correct. |
| `full_scope` | PASS | Independent `evaluate_execution` r19 inputs passes with no intent/plan errors; documented run command fixed. Advisory A-06 for bare finalize default `--fs-dir`. |
| `upgrade_preservation` | PASS | r14/r16/r17/r18 tree digests match sealed mirror; zero historical path modifications. |
| `source_reverse` | PASS | Plan/snapshot/oracle/ledger/raw hashes, validators, source links resolve; r17 78 expected historical entries preserved. |
| `drift` | PASS | BF-06 targeted docs drift fixed (ACCEPT preclaim, r18 review pointer, 13/15-class); remaining remediation-text contradiction tracked under governance_cr. |
| `feasibility` | PASS | Documented r19 commands and packaged installed E2E script reproduce; advisory A-06/A-07 remain non-blocking. |
| `single_owner` | PASS | r19 ownership/DAG/CR rows preserve one documented writer per repo/task; no composite r19 owner found. |
| `residual_gaps` | **FAIL** | L2-02 no-PYTHONPATH/official-install residual is still present yet labeled remediated; AC statuses and gap-register closure overstate. |

## 5. Blocking findings

### B-01 — PA bundle validator still accepts forged intent ledger/lossy projection as `VERIFIED_INTENT_BOUND` (BF-02 residual)

- **Files:** `AES-PA-ASES/src/pa_ases/intent_projection_v1.py:244-253,268-274`; `AES-PA-ASES/src/pa_ases/compiler_v1.py:224-230,243-265`.
- **Defect 1 (canonical digest not verified):** `validate_intent_ledger()` returns `ledger.get("ledger_digest")` verbatim (lines 272-273) and never recomputes or compares the canonical digest of ledger content. `compiler_v1.validate_bundle_v1()` compares that returned value only to the bundle's `intent_ledger_digest`, so a ledger mutated without updating `ledger_digest` is accepted whenever its stale digest matches the bundle field. This directly violates REQ-AES-148 (“Compiler 與 validate_bundle_v1 ... 必須驗 ... digest 一致”).
- **Defect 2 (lossy authorization spoofable):** For non-PRESERVED projections, lines 246-253 only check that the prefix of `owner_authority_ref` equals a verified anchor ID and that `semantic_review_ref` is non-empty. It does not verify that the referenced Owner evidence authorizes narrowing, nor that a semantic review receipt exists. A forged `NARROWED` projection can reference the real verified anchor `O-R19-01#forged` with `semantic_review_ref="forged:review"`.
- **Independent reproduction (temp copy, no repo writes):**
  1. Copy `AES/AMBP/r19/bundle` and `AES/AMBP/r19/evidence` to temp; modify `projections[0]` (`P-R19-GOAL`) to `disposition=NARROWED`, `text="FORGED NARROWED PROJECTION: only bump version and skip remediation."`, `owner_authority_ref="O-R19-01#forged"`, `semantic_review_ref="forged:review"`, and a valid-shape `loss_descriptor`.
  2. Variant A leaves stored `ledger_digest="7adfce...e3e"` unchanged while canonical content digest is `26be65...68cc`; variant B recomputes `ledger_digest="26be65...68cc"` and updates bundle `intent_ledger_digest`.
  3. Append the forged text to PACK01 and PACK02, update member SHA-256s, `content_digest`, `bundle_digest` in `bundle.json`.
  4. `compiler_v1.validate_bundle_v1(temp_bundle, require_intent=True)` returns `ok=True`, `intent_status="VERIFIED_INTENT_BOUND"` for **both** variants.
  5. Actual CLI `python -B AES-PA-ASES/scripts/pa_ases_cli.py compiler-v1 --bundle <temp_bundle>` exits 0 with `ok: true`, `intent_status: VERIFIED_INTENT_BOUND`, `claim_ceiling: TEST_ENV_ONLY`, and reports the stale digest `7adfce...e3e` in `intent_binding`.
- **Note:** The narrow round-2 path/zero-hash reproduction now fails closed everywhere as claimed. The remaining failure is in the PA-owned digest/lossy-projection validation path that feeds bundle compilation.
- **Required remediation:** In PA `validate_intent_ledger`, require valid 64-hex `ledger_digest`, recompute canonical digest over ledger excluding `ledger_digest`/`created_at`, and fail `INTENT_LEDGER_DIGEST_MISMATCH` on any mismatch. In `compiler_v1`, compare bundle declaration to the recomputed digest. Verify lossy projections against actual Owner authorization / semantic review evidence rather than string presence; at minimum reject mismatched/unverifiable review refs. Add regressions asserting stale-digest and fresh-digest forged narrowed bundles fail `validate_bundle_v1` and `pa_ases_cli compiler-v1`, never returning `VERIFIED_INTENT_BOUND`.

### B-02 — Installed-only E2E/traceability still overclaims “no PYTHONPATH” and full REQ-AES-139/154 coverage (BF-03 residual)

- **Files:** `AES/scripts/r16_installed_only_e2e.py:107-118,148-164,220-227`; `AES/v1/tests/intent_fidelity_e2e_support.py:114-124,161-165,190-207`; `AES/AMBP/r19/sources.json` (`REQ-AES-139`, `REQ-AES-154`, `AC-AES-253`, `AC-AES-298`); `AES/evidence/r19/installed-e2e/summary.json`; `FINDINGS.json`/`R19-GAP-REGISTER.json` (`L2-02`, `RV-02`, `RV-03`).
- **Defect:** REQ-AES-139/154 and AC-AES-253/298 explicitly require a clean environment with **no `PYTHONPATH`** and PA CLI/compile/validate/assure paths. Both E2E harnesses set `PYTHONPATH` to extracted installed source directories (`_env` line 113 / `_clean_env` line 120), and the receipt records that non-empty `pythonpath`. The executed command list in `summary.json` contains only `aes version`, `pa_ases --help`, `ckrs.py version`, AES doctor, AES closure projection, and PA `compiler-v1`; no PA `assure` or `delivery` command is run. The support harness likewise runs `intent-verify`, doctor, closure, compiler-v1, CKRS validation and handoff, but no assure/delivery and still injects PYTHONPATH.
- **Traceability/status impact:** AC-AES-253/254/255/298/299/300 remain `PASS_TESTED`; `L2-02` remediation text still says “full no-PYTHONPATH/official-install drill partially covered (see residual)” while status is `REMEDIATED_REGRESSION_TESTED`; `RV-02`/`RV-03` and the top gap-register status claim closure. This is a material overclaim against the explicit acceptance text.
- **Positive verification:** The claimed depth improvements are real and were reproduced: stored chain results all `ok=true`; 6/6 command exits 0; support harness returned `ok=true` with real raw/pin fixture and handoff capsule; extracted top-level packaged script returned rc 0 when run with `--workspace`; no fake `a*64`/`b*64` evidence hashes remain in the ledger fixture.
- **Required remediation:** Run an installed-only E2E with `PYTHONPATH` truly unset (use installed CLI bootstraps/entrypoints or a documented wrapper inside installed root), exercise PA `assure` and `delivery` in addition to `compiler-v1`, and record the resulting raw receipt. Update AC-AES-253/298/others only after that passes; otherwise classify `L2-02`/`RV-02`/`RV-03` as residual/non-PASS and align the gap-register closure status and remediation text (including stale `L2-08` wording).

## 6. Advisory findings (non-blocking)

- **A-06 `full_scope_gate.py` default `--fs-dir` still points to r13:** `scripts/full_scope_gate.py:118,230` default `fs_dir` to `root/AMBP/full_scope`, while `AMBP_REVISION` is r19. `evaluate_mission_files` against the default scope path with r19 ledger/binding fails with `PLAN_REVISION_SCOPE_MISMATCH` and r14/r19 anchor/case mismatches. Documented README/AMBP r19 run commands explicitly pass `--fs-dir AMBP/r19/full_scope`, so this is non-blocking for the documented command, but bare `run`/`finalize` should default to r19 or fail early requiring explicit `--fs-dir`.
- **A-07 Duplicate packaged script path:** Extracted `aes/scripts/r16_installed_only_e2e.py` runs successfully (`--workspace` rc 0), while the duplicate `aes/runtime/scripts/r16_installed_only_e2e.py` fails because its `ROOT` is `aes/runtime` and lacks `plugin.json`. Keep only the runnable top-level copy or make the runtime copy resolve the plugin root.

## 7. What passes and what remains

The r19 numeric universe, frozen digest chain, 87 exact function-node raw cases, r14/r16/r17/r18 preservation, r19 validator, loop audit structural controls, tool mapping refresh, 62-entry register completeness, BF-01 ledger plumbing, BF-04, BF-06, BF-07 manifest/mount/secret-scan evidence, and prior advisories A-01/A-03/A-05 are verified. The AES suite completed `554 passed, 3 skipped` in `final4`; CKRS stored log is `153 passed in 200.49s`; PA stored log shows no failures.

The candidate is nevertheless not acceptable because PA still returns `VERIFIED_INTENT_BOUND` for forged intent bundles (B-01), and the installed-only E2E/acceptance statuses still overclaim no-`PYTHONPATH`/full-chain coverage with admitted residual text (B-02). Both are directly reproducible and affect the core intent-authority and native-host honesty axes.

## 8. Verdict

**REJECT.** Do not seal, publish, or claim independent ACCEPT until B-01 and B-02 are fixed and independently re-reviewed. Claim boundary remains `TEST_ENV_ONLY`; `host_authenticity_verified=false`.
