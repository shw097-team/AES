# Fresh Independent FSAR Review — Round 12 (split-LF dual variants and shipped-bytes anchor)

## 1. Scope, independence, and method

This is a fresh, read-only, pre-finalization FSAR review of the frozen subject in the supplied evidence bundle. Per the review instruction, the nested tool runtime was disabled: no tool or shell command was called, nothing was modified, and no claim of a new byte-level rehash or test execution is made. The conclusions below are based solely on the complete frozen bundle, including the supplied identity facts, diffs, current source files, tests, pre-review test output, and doctor outputs.

The review covers the split-workspace LF repair in `binding_v1.py`, `trust_anchors.py`, `build_anchor_v1.py`, the lock and regression tests, the prospective documentation, and the pre-finalization ordering boundary.

## 2. Identity consistency

The frozen identity records agree with one another and with the pre-commit state described in the review request:

- Subject: `AES/` working tree, AES `1.0.0`, AMBP `2026.12.23-r14`, build `loop1-20261224`.
- `subject_digest`: `8ca55542879d42aa0a1b9495162d409766de59bdfc8c62e9be8505f2a9dc6b45`; 339 subject files.
- `plan_digest`: `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1`.
- `scope_digest`: `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759`.
- `oracle_digest`: `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9`.
- AES release ZIP: `release/aes-1.0.0-loop1-20261224-plugin.zip`, SHA-256 `b81269d07c786dedee094aa313cdf6c95935750bb9cb8ee9a9feeca2c9c1b153`, 839,643 bytes, 151 files as stated in the review request.
- CKRS official ZIP remains `bad94f3e4a4dabe1a15c8c140c6f8c0a318356b8692fbc7b1b1f0a633ae31062`, 267,144 bytes, 58 files, with `plugin.json` at ZIP root.
- PA Blueprint Compiler and FDE Stack remain at the abbreviated identities stated in the request (`dbd3ae6d…`, 147,563 bytes; `900a0788…`, 149,091 bytes), with child repositories reported clean.
- `git status --short` confirms an uncommitted subject containing the expected code, lock, tests, documentation, installed/rolled-back copies, release ZIP, and evidence updates. The new regression test is present as untracked `tests/test_anchor_shipped_bytes_lf.py`, consistent with a pre-commit subject.
- No `__pycache__` or `.pyc` entry appears in the frozen status. The pre-review test invocation used `-B` and `no:cacheprovider`, consistent with the bytecode-free requirement.

Because execution was prohibited for this review, these digest and byte values are treated as frozen binding facts rather than values independently recomputed by this reviewer. There is no internal identity conflict in the bundle.

## 3. Code review

### 3.1 `binding_v1._ckrs_dist_lock_errors`

The repaired helper in `src/aes/binding_v1.py` is fail-closed and addresses both the LF split-workspace defect and R11-A2.

- It requires four pins: `plugin_manifest_sha256`, `plugin_manifest_lf_sha256`, `plugin_tree_sha256`, and `plugin_tree_lf_sha256`. Missing pins produce structured `LOCK_MISSING:*` errors.
- The manifest is accepted only when its SHA-256 is in the two exact pinned manifest values. It is not sufficient for either pin to be absent.
- A missing `plugin.json` is handled by an `is_file()` check before reading or hashing. It returns the structured error `LOCK_MISMATCH:CKRS_MANIFEST_SHA256` instead of raising `FileNotFoundError`. The dedicated regression assertion exercises this case.
- The whole CKRS distribution tree is accepted only when `ckrs_tree_digest(ckrs_dist)` equals one of the two exact pinned whole-tree digests. That digest covers `plugin.json` and all non-excluded files. Consequently, a mixture of an LF manifest and a CRLF remainder cannot satisfy either complete raw or complete LF tree pin merely by mixing manifest and tree memberships; the mixed whole-tree digest matches neither pin.
- Unknown files within the digest's scope, content tampering, mixed line endings, and both missing-pin variants fail closed as tested.
- The helper is wired into `build_version_matrix()` before CKRS archive verification, and its errors are appended to the CKRS plugin entry. Existing live archive SHA/byte verification remains in place.
- The lock diff adds `plugin_manifest_lf_sha256`. The doctor readback shows both expected CKRS tree pins (`266f35a8…` and `4d208cb9…`), confirming that the existing LF tree pin is present alongside the new manifest pin.

The docs qualify the unknown-file guarantee as applying outside the excluded scope (`tests`, cache, and Git directories), which matches `ckrs_tree_digest` and avoids overstating what that existing CKRS identity function covers.

### 3.2 `trust_anchors.py`

The new trust-anchor logic correctly moves release metadata pins to shipped ZIP bytes while retaining exact whole-tree LF acceptance.

- `_lf_normalize()` acts only on the declared text suffix set and normalizes CRLF and lone CR to LF. Binary content is unchanged.
- `_entries_digest()` sorts entries by their explicit `path` field before canonical JSON hashing. Both `zip_plugin_dist_pins()` and `_tree_digest()` feed this function, removing reliance on OS-dependent filesystem enumeration or case-insensitive `Path` ordering.
- `zip_plugin_dist_pins()` reads actual shipped AES ZIP members, rejects unexpected members outside `aes/`, and computes raw and LF-normalized whole-tree pins from ZIP bytes.
- `zip_tcb_pins()` reads each requested TCB member from actual ZIP bytes, maps `src/` and `core/` members under `aes/runtime/`, maps scripts under `aes/`, and returns both raw and LF-normalized hashes. Missing ZIP members raise, which the verifier converts to a structured anchor failure.
- `verify()` now validates `anchor_digest` over all anchor fields except `anchor_digest` itself. A field or digest tamper produces `ANCHOR_DIGEST_MISMATCH`.
- The TCB pin set in `tcb_sha256_lf` must have exactly the same keys as `tcb_sha256`. Raw and LF-anchor TCB pins are both recomputed from the shipped ZIP and compared with the anchor values. Tampering with a re-sealed TCB pin therefore remains detectable against ZIP bytes.
- Local TCB files must match either the exact raw pin or the exact LF-normalized pin. There is no fallback to author-tree fingerprints or another unpinned variant.
- For `plugin-dist/aes`, both anchor tree pins are compared with pins independently recomputed from the shipped ZIP. The local distribution's whole-tree digest must match exactly the raw pin or exactly the LF pin; the selected variant is then cross-checked file-by-file against the ZIP. File counts must agree, every local file must exist in the ZIP, and raw or normalized bytes must agree according to the selected variant.
- A mixed tree, unknown extra file, missing entry, content tamper, missing LF pin, or release-ZIP tamper is rejected. Missing or malformed anchor fields produce errors rather than weakening acceptance.
- The release ZIP SHA-256 and byte count remain pinned and checked in addition to the tree cross-check.

This satisfies the requested anchor-digest validation, TCB and plugin-dist pin cross-checks against shipped ZIP bytes, and exact raw/whole-LF tree handling without an author-tree fallback.

### 3.3 `build_anchor_v1.py`

The builder now resolves the current release ZIP through `trust_anchors.release_zip_path(AES)` and fails if it is missing. It computes:

- `tcb_sha256` and `tcb_sha256_lf` with `trust_anchors.zip_tcb_pins(zp, tcb_files)`;
- `plugin_dist_tree_digest` and `plugin_dist_tree_lf_digest` with `trust_anchors.zip_plugin_dist_pins(zp)`.

The removed local `tree_digest()` is no longer used to fingerprint `plugin-dist/aes`, and the TCB loop no longer hashes the author's working-tree bytes for anchor pins. The TCB member-name list is still selected from the subject's `src/aes/*.py` plus the two named scripts, but the pinned bytes and both variants come from the shipped ZIP. The final `anchor_digest` is computed after all anchor fields are assembled, matching what `verify()` recomputes.

### 3.4 Regression tests

The two directly relevant test files provide meaningful positive and negative coverage:

- `tests/test_binding_ckrs_archive_pin.py` covers the pre-existing archive SHA/byte pin, exact raw and LF acceptance, mixed line endings, missing original and LF pins, unknown extra file, content and manifest tampering, and the structured missing-manifest result.
- `tests/test_anchor_shipped_bytes_lf.py` covers raw and LF whole-tree acceptance derived from ZIP bytes, mixed line endings in `plugin-dist`, unknown extra files, TCB content tamper, absent LF pins, release ZIP tamper, anchor-field tamper caught by `anchor_digest`, and re-sealed TCB/plugin-dist pin tampering caught against shipped ZIP recomputation.

The frozen pre-review targeted suite output is `76 passed in 24.66s`, with no failures or skips shown. Per the runtime constraint, this is the supplied frozen test result rather than a newly executed run.

### 3.5 Doctor and split-workspace evidence

Both supplied doctor receipts report `ok: true` with `v1_live_bindings.status: PASS` and an empty error list.

- `r12-doctor-raw`: CKRS live binding is `VERIFIED_READBACK` with `tree_variant: LF_NORMALIZED_OFFICIAL_ZIP`, observed tree `4d208cb9…`, expected raw `266f35a8…`, expected LF `4d208cb9…`; runtime dependency on PA-ASES is false; matrix digest `14cba0d684f93c42a1b18084082fce6ae0f4c25d3ae4f5e9d872c53ab2629d49`.
- `r12-doctor-lf`: the same CKRS verification, with a distinct AES live-binding matrix digest `867f64d09e5d1a3df078f4fae00c0796900e150a4d43aef2b8d813ef992fb09e`.

The distinct AES matrix digests corroborate that the two doctor runs exercised different raw versus LF-normalized AES distribution states, while both passed live bindings. This is doctor evidence only; no pre-finalization loop-status pass is claimed or required.

### 3.6 Prospective documentation and claim boundary

`README.md`, `AGENTS.md`, `RELEASE-v1.0.0.md`, `HANDOFF.md`, and `CLOSEOUT.md` describe the repair accurately and prospectively:

- The additive tag `v1.0.0-loop1-20261224-r2` is consistently presented as planned/conditional, with publication and readback status governed by receipts.
- Historical loop1 tags, release bytes, and r12 evidence are stated to remain untouched.
- The documentation correctly distinguishes whole-tree raw or whole-LF acceptance for plugin-dist from per-file raw or LF-normalized acceptance for TCB.
- It states the intended split-workspace doctor/loop acceptance condition without claiming that finalization or a remote Release has already completed.
- All documents retain `TEST_ENV_ONLY`, `host_authenticity_verified=false`, `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`, and the non-blocking optional status of external evaluation, J5, host signatures, and licensing.

### 3.7 Pre-finalization ordering

The bundle shows many full-scope evidence, ledger, review, final-gate, manifest, installed-copy, and anchor-related paths as modified or pending in the working tree. These are expected to be stale relative to the changed subject before Main finalizes. This review does not treat those artifacts as current proof, does not infer a finalized acceptance from them, and does not require pre-finalization `aes loop status` or full-scope acceptance to pass. ACCEPT applies to the repaired code, regression suite, doctor evidence, and prospective documentation, and authorizes Main to perform the stated post-ACCEPT snapshot, ledger, binding, fresh review binding, final-gate, manifest, acceptance, Mission E2E, and anchor rebuild sequence.

## 4. Findings

- Blocking findings: none.
- Advisory findings: none.
- R11-A2 structured missing-manifest behavior is confirmed fixed in code and covered by a regression assertion.
- The remaining finalization, publication, readback, and anchor rebinding work is explicitly post-ACCEPT ordering work, not a present blocking defect and not evidence of completed finalization.

## 5. Axes

| Axis | Status | Note |
|---|---|---|
| identity_and_digests | PASS | Frozen subject, plan, scope, oracle, ZIP, CKRS, and child identities are internally consistent and match the pre-commit subject description. |
| binding_v1_ckrs_dual_variant | PASS | Both raw and LF pins are mandatory; only exact pinned manifest/tree variants pass; mixed, extra, tampered, missing, and missing-manifest cases fail closed with structured errors. |
| trust_anchors_zip_crosscheck | PASS | Anchor digest and raw/LF TCB and plugin-dist pins are cross-checked against shipped ZIP bytes; whole-tree raw/LF variants are exact and mixed/unknown/tampered trees fail. |
| build_anchor_provenance | PASS | Anchor TCB and plugin-dist pins are computed from the resolved shipped release ZIP, not author working-tree fingerprints. |
| regression_tests | PASS | Frozen targeted output reports 76 passed in 24.66s, including direct coverage of the new fail-closed paths. |
| doctor_split_workspace | PASS | Both raw and LF-normalized AES doctor receipts report ok=true and empty v1 binding errors. |
| documentation_and_claim_ceiling | PASS | Documentation is prospective, qualifiers final release/readback on receipts, and preserves TEST_ENV_ONLY and host_authenticity_verified=false. |
| finalization_ordering | PASS | Stale pre-finalization ledgers, acceptance, anchor, manifest, and review artifacts are excluded as current proof; post-ACCEPT rebuilding remains with Main. |

## 6. Verdict

**ACCEPT**, with 0 blocking findings and 0 advisory findings.

This is a pre-finalization acceptance of the split-LF repair. It does not declare the currently stale full-scope artifacts final, does not assert that the final anchor/acceptance/release/readback have been rebuilt or published, and does not convert structural/local evidence into host attestation.

**Claim ceiling:** `TEST_ENV_ONLY`  
**Host authenticity verified:** `false`
