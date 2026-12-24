# T04 Validation Harness — Report

**Verdict:** harness delivered and self-tested; committed baseline is **RED** as required; synthetic fixed fixture is **GREEN**; all **15** required negative mutants **FAIL**; explicit no-grant HOLD positive is **GREEN**.

**Claim ceiling:** `TEST_ENV_ONLY`; `host_authenticity_verified=false`. The synthetic fixture is test scaffolding, not evidence that the real product is fixed.

## 1. Deliverables

| Artifact | Purpose |
|---|---|
| `oracle-remediation.json` | 25 required cases `R-01..R-25`; includes no-grant HOLD branch, native PA subject/receipt contract, full r14 snapshot/full r15 declaration/R12 CR append-only, and 15 negative mutants |
| `exact-set.txt` | Exact required IDs, one per line |
| `baseline-lock.json` | Pins baseline commits/tags, oracle/exact-set hashes (current oracle hash `5aae1b22…`), Owner authorization hash |
| `scripts/verify_remediation.py` | Stdlib baseline/post runner: git archive baseline, staged-installed-cache probes, actual refs/assets checks, native PA receipt/consume, independently recomputed subject manifest + PA tree_digest, full AMBP r14/r15 and CR checks, docs/VERSION, exact-set fail-closed |
| `scripts/preflight.py` | Clean worktree/base/tag/toolchain/Oracle hash/Owner auth (reject DRAFT token)/stop conditions |
| `scripts/fixture_builder.py` | Regenerates minimal synthetic fixed fixture (clean git repos, local bare remotes + asset store, staged cache, ZIPs, active root/r15 + full r14 snapshot manifest, amendment, native PA-shaped receipt, subject dir, remote readback) |
| `scripts/run_selftest.py` | Positive fixture + preflight + 15 negative mutants + explicit no-grant HOLD positive |
| `RUNNING-HARNESS.md` | Commands, exit codes, failure/raw rules, PA native `run_exact_set`/`assure-consume` binding |
| `raw/` | Baseline, preflight, positive, HOLD, mutant and self-test raw reports |

## 2. Case coverage (25 exact cases)

| ID | Pri | Owner | Contract (r1 final) |
|---|---|---|---|
| R-01 | P0 | implementation-blueprint | PA plugin-dist runtime payload + `runtime.json` (`runtime_digest` contract) |
| R-02 | P0 | implementation-blueprint | Canonical PA ZIP runtime bytes vs dist, not metadata-only |
| R-03 | P0 | implementation-blueprint | Staged installed cache (clean temp HOME / non-workspace / no PYTHONPATH) AES+PA+CKRS execution from installed paths |
| R-04 | P0 | implementation-blueprint | `child_runtime` pinned/stale-cache/ambiguity fail-closed |
| R-05 | P0 | implementation-blueprint | CKRS version metadata: manifest/`__version__`/ZIP/lock all 0.8.0 |
| R-06 | P0 | implementation-blueprint | CKRS production consumer reaches/loads `knowledge_v1` |
| R-07 | P0 | implementation-blueprint | PA CLI/chain production consumer imports/executes v1 modules |
| R-08 | P0 | implementation-blueprint | `binding_v1` live installed cache + v1 runtime hash validation |
| R-09 | P0 | implementation-blueprint | Lock/profile/dist/ZIP/cache/receipt identity chain |
| R-10 | P0 | ambp-spec | Active T138–T149 closure-only + T209–T225 exclusive per-repo scopes, overlap/broad/mixing fail, v1/tests coverage |
| R-11 | P0 | ambp-spec | CR amendment points to existing child module/test/receipt, not AES facades |
| R-12 | P0 | ambp-spec | Every baseline AMBP/r14 file (full set, manifest exact) immutable; every AMBP/r15 file declared active pair or r15_only; active root/r15 byte parity; active root historical CR append-only even if mirrored |
| R-13 | P1 | ambp-spec | CEE/JIT/prefab ownership boundary decisions |
| R-14 | P0 | implementation-blueprint | Child local lock/tag/receipt + grant-gated actual `git ls-remote` namespaced refs; no-grant explicit HOLD + no publication claim anywhere |
| R-15 | P0 | implementation-blueprint | Sealed readback bound to PA subject digest + oracle/exact; actual remote refs/assets with grant, sealed HOLD without grant; stale publication.json rejected |
| R-16 | P1 | implementation-blueprint | AES/AMBP/CKRS/PA docs + VERSION.json exist and state current runtime/versions/no stale S0 claim |
| R-17 | P1 | implementation-blueprint | AST-discovered pytest cases executed from staged installed cache only; junit >=4 pass, 0 fail/error/skip, all categories represented |
| R-18 | P0 | validation-harness | Oracle/exact-set/registry exact equality, no skipped case |
| R-19 | P0 | validation-harness | Actual native 25-case workspace receipt produced by unmodified `pa_ases.assure.run_exact_set` accepted by PA `consume`; tampered copy rejected |
| R-20 | P1 | ambp-spec | 6-member bundle and digests + PA `bundle-info` |
| R-21 | P0 | implementation-blueprint | Remediation/readback receipts sealed; subject manifest independently recomputed; PA subject tree_digest + every raw/case binding verified; resealed forged subject rejected |
| R-22 | P1 | implementation-blueprint | Delivery manifest hash verify + secret/claim scan |
| R-23 | P1 | ambp-spec | Single-owner capability placement audit + thin AES facades |
| R-24 | P2 | implementation-blueprint | Substance dashboard (runtime/consumer/tests/artifact/receipt) |
| R-25 | P0 | Main | Clean worktrees + locked child HEAD/tree integrity |

## 3. Baseline run (RED)

Command: `verify_remediation.py --workspace C:\Projects\Agent_Workspace\AES_Workspace --mode baseline --report raw/baseline-report.json`

- Exit code: **1**; verdict **FAIL**.
- Summary: **25 total, 2 passed, 23 failed**.
- Failed: `R-01, R-02, R-03, R-04, R-05, R-06, R-07, R-08, R-09, R-10, R-11, R-12, R-13, R-14, R-15, R-16, R-17, R-19, R-21, R-22, R-23, R-24, R-25`.
- Passed baseline controls: R-18 exact-set integrity and R-20 r14 bundle/CLI.
- Baseline used committed `git archive` at AES `6d38d962…`, CKRS `7104d268…`, PA `63335841…`; active WIP was not counted.

### Live workspace preflight (expected STOP)

`raw/preflight-baseline.json`: verdict **STOP**, exit 1; stop conditions: `['DIRTY_WORKTREE:AES:566', 'HEAD_NOT_BASE_COMMIT:AES-CKRS:426ca61ab125!=7104d2681430', 'HEAD_NOT_BASE_COMMIT:AES-PA-ASES:da459e565210!=633358414f4d']`. Synthetic clean fixture preflight returned **READY** (exit 0).

## 4. Self-test results (GREEN + negative controls)

Command: `python -B scripts/run_selftest.py`; raw in `raw/selftest-mutants.json`.

- Synthetic positive fixture: **PASS, 25/25**, exit 0.
- Synthetic preflight: **READY**, exit 0.
- Explicit no-grant HOLD fixture: **PASS, 25/25**, exit 0; R-14/R-15 observed `conditional_status=HOLD_NO_RELEASE`; publication.json also HOLD.
- Negative mutants: **15 total**, all expected FAIL:

| Mutant | Exit | Target/failing cases | Result |
|---|---:|---|---|
| stale_cache | 1 | R-03, R-04, R-15, R-17, R-19, R-21 | PASS (caught) |
| missing_pa_runtime | 1 | R-03, R-08, R-09, R-17 | PASS (caught) |
| metadata_only_plugin_zip | 1 | R-02, R-08, R-09, R-14, R-15, R-19, R-21, R-24, R-25 | PASS (caught) |
| wrong_version | 1 | R-05, R-09, R-14, R-15, R-19, R-21, R-25 | PASS (caught) |
| broad_write_scope | 1 | R-10, R-12, R-15, R-20 | PASS (caught) |
| overlap_r15_scope | 1 | R-10, R-12, R-15, R-20 | PASS (caught) |
| cr_closure_aes | 1 | R-11, R-12, R-15 | PASS (caught) |
| mirror_mismatch | 1 | R-12, R-15 | PASS (caught) |
| r12_extra_r15_file | 1 | R-12, R-15 | PASS (caught) |
| r12_root_cr_rewrite | 1 | R-12, R-15 | PASS (caught) |
| published_claim_without_grant | 1 | R-14, R-15 | PASS (caught) |
| tampered_remote_asset | 1 | R-15 | PASS (caught) |
| forged_subject_resealed | 1 | R-15, R-19, R-21 | PASS (caught) |
| tampered_receipt | 1 | R-15, R-19, R-21 | PASS (caught) |
| skipped_exact_case | 2 | EXACT_SET_MISMATCH | PASS (caught) |

Raw detail: `raw/selftest-mutants.json`; `raw/selftest-hold-no-release.json`.

Pinned PA native compatibility probe: `raw/pa-native-compat.json` — actual `pa_ases.assure.consume` from AES-PA-ASES@6333584 ACCEPTED the fixture's native 25-case receipt and REJECTED tampered copy with `RECEIPT_TAMPER` (`TEST_ENV_ONLY`).

## 5. Boundaries

- Synthetic fixture only validates harness discrimination; it does not prove the real product fixed.
- Baseline extracts committed objects; dirty WIP/HEAD drift is STOP, not evidence.
- Fixture remote checks use local bare refs/asset store only under `AES_REMEDIATION_FIXTURE=1`; real post requires approved GitHub remote, actual `git ls-remote`, actual Release asset downloads and token in memory.
- No product canonical, AMBP canonical, Oracle canonical, tag/history, or credential was modified by harness runs.
