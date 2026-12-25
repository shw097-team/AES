# FSAR Raw Report — Split-Workspace LF Dual Variant and Shipped-Bytes Anchor

- Reviewer context: `fresh-fsar-split-lf-round8-2026-12-24`
- Maker context: `main-aes-v1`
- Profile: `FSAR`
- Verdict: `ACCEPT`
- Claim ceiling: `TEST_ENV_ONLY`
- Host authenticity verified: `false`
- Review mode: frozen evidence bundle only; no runtime or shell execution was performed.

## 1. Scope and Evidence Basis

This is a fresh, read-only review of the supplied pre-finalization subject changes for:

1. CKRS raw-CRLF and official LF manifest/tree dual pinning in `src/aes/binding_v1.py` and `core/AES.lock.json`.
2. Raw and LF-normalized TCB/plugin-dist release pins derived from shipped AES ZIP bytes in `src/aes/trust_anchors.py` and `evidence/v1/process/scripts/build_anchor_v1.py`.
3. Regression coverage in `tests/test_binding_ckrs_archive_pin.py` and `tests/test_anchor_shipped_bytes_lf.py`.
4. Consistency of the supplied test, doctor, negative-path, documentation, and pre-finalization ordering evidence.

No files were modified and no commands were executed by this reviewer. Accordingly, raw-file hashing could not be independently rerun. Identity verification below is limited to consistency checking among the duplicated identities, counts, archive facts, diffs, and supplied receipts in the frozen bundle. This limitation is disclosed rather than presenting supplied hashes as newly executed measurements.

## 2. Identity and Digest Consistency

The supplied facts and review request agree on all repeated identity values:

| Item | Supplied value | Consistency |
|---|---|---|
| `subject_digest` | `1a45da692be1452187af611b5a21e476d8af14e80433825d5234aeab1d60523a` | Identical in facts, request, and required reviewer output |
| Subject file count | `339` | Stated consistently |
| `plan_digest` | `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1` | Identical in facts and request |
| `scope_digest` | `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759` | Identical in facts and request |
| `oracle_digest` | `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9` | Identical in facts, request, and required reviewer output |
| AES release ZIP | `release/aes-1.0.0-loop1-20261224-plugin.zip` | Path consistent |
| AES ZIP SHA-256 | `0ad0f4c2d8533e9206a29df7ee18efffefcb422b748f50f55e7d5534d5edd742` | Identical in facts and request |
| AES ZIP size | `839272` bytes | Identical in facts and request |
| CKRS ZIP SHA-256 | `bad94f3e4a4dabe1a15c8c140c6f8c0a318356b8692fbc7b1b1f0a633ae31062` | Identical in facts and request |
| PA blueprint ZIP prefix | `dbd3ae6d…` | Prefix consistent between facts and request |
| PA FDE ZIP prefix | `900a0788…` | Prefix consistent between facts and request |

No contradictory identity value appears anywhere in the bundle. The subject diff, test additions, and documentation edits are all relevant to the stated LF/anchor repair. The release ZIP itself, generated plugin-dist trees, and generated evidence are intentionally omitted from the displayed diff, so their byte-level consistency rests on the supplied facts and receipts.

## 3. Code Review — `binding_v1`

### 3.1 `_ckrs_dist_lock_errors`

The new helper is fail-closed with respect to required pins:

- `plugin_manifest_sha256` and `plugin_manifest_lf_sha256` are both required to be non-empty.
- `plugin_tree_sha256` and `plugin_tree_lf_sha256` are both required to be non-empty.
- A missing pin produces an explicit `LOCK_MISSING:*` error, so the enclosing binding cannot report `ok=true`.
- When pins exist, `plugin.json` must hash to one of the two pinned manifest identities.
- The entire CKRS tree digest must equal one of the two pinned whole-tree identities.
- There is no fallback to an author-local file, a single old pin, or an unpinned tree.

Manifest and tree selection are independently membership-tested, but the whole-tree digest includes `plugin.json` and the other tree bytes. Therefore a mixed manifest/tree pairing cannot satisfy the raw or LF tree pin without a hash collision.

The excluded CKRS identity directories (`tests`, `__pycache__`, `.pytest_cache`, `.git`) are part of the existing `ckrs_tree_digest` identity definition, not an unpinned fallback introduced by this change. Unknown files outside those identity exclusions change the tree digest and are rejected.

### 3.2 Integration into `build_version_matrix`

`build_version_matrix` now delegates CKRS manifest/tree validation to `_ckrs_dist_lock_errors`, removes the previous single-variant comparisons, and retains archive SHA/byte verification. Because reported errors are propagated into the version matrix and checked by `verify_version_matrix`, `ok=false`/`BINDING_MISMATCH` results follow from missing pins, mixed variants, unknown files, and tampering.

No author-tree fallback or acceptance of an unpinned third variant is present.

## 4. Code Review — `trust_anchors`

### 4.1 Shipped-ZIP pin helpers

`zip_plugin_dist_pins` and `zip_tcb_pins` compute identities from bytes read through `zipfile.ZipFile`; they do not hash the author working tree.

`zip_plugin_dist_pins`:

- Enumerates non-directory members.
- Requires each member to be under `aes/`.
- Produces a raw whole-member digest and an LF-normalized whole-member digest over deterministic path-sorted entries.
- Counts payload files for later tree-size comparison.

`zip_tcb_pins`:

- Reads each requested TCB member from the shipped AES ZIP.
- Produces raw and LF-normalized per-file SHA-256 pins.
- Raises on a missing required member rather than silently omitting it.

`_entries_digest` explicitly orders entries by path, making the digest independent of filesystem enumeration order and matching the sorted ZIP-derived identities.

### 4.2 `verify()` TCB handling

TCB verification requires every raw-pinned path to exist and match either:

- the raw pinned bytes, or
- the exact LF-normalized bytes against `tcb_sha256_lf[rel]` when that LF pin exists.

Tampered content fails both comparisons. For an LF-form root, removing `tcb_sha256_lf` prevents acceptance when raw bytes differ. A raw-exact file does not need its LF companion because the raw pin already fully binds it. This is consistent with the intended raw-or-LF acceptance rule.

### 4.3 `verify()` plugin-dist tree handling

Plugin-dist verification now distinguishes the exact whole-tree variant:

- The required `plugin_dist_tree_digest` must exist.
- The observed raw whole-tree digest must equal either the raw pin or the LF pin.
- Otherwise both an `ANCHOR_PLUGIN_TREE_MISMATCH` and ZIP-tree failure are emitted.
- Once a variant is selected, ZIP member count must equal the local payload file count.
- Every local path must exist in the ZIP under `aes/`.
- For the raw variant, ZIP member bytes must equal local bytes exactly.
- For the LF variant, ZIP member bytes are LF-normalized and must equal the local bytes exactly.

Consequences:

- Exact raw whole-tree variant: accepted only when pinned raw and byte-identical to ZIP.
- Exact LF whole-tree variant: accepted only when pinned LF and byte-identical to the LF-normalized ZIP.
- Mixed line endings: whole-tree digest matches neither pin and is rejected.
- Unknown extra local file: digest and file count fail.
- Missing or extra ZIP member: count/member comparison fails.
- Tampered content: digest and member-byte comparison fail.
- Unknown or absent variant: explicit failure; no fallback.
- A missing LF pin cannot authorize the LF variant. If the actual tree is still the exact raw variant, the raw pin remains sufficient; this is not a mixed-variant acceptance.

Anchored release SHA-256 and byte-size checks still occur before tree verification, and the existing TCB cache/symlink guard remains in place.

## 5. Code Review — `build_anchor_v1.py`

The anchor builder now hashes the shipped release ZIP, not the author's TCB and plugin-dist files:

1. Resolves the current ZIP using `trust_anchors.release_zip_path(AES)` and exits if it is missing.
2. Calls `zip_tcb_pins(zp, tcb_files)` for raw and LF TCB pins.
3. Calls `zip_plugin_dist_pins(zp)` for raw and LF plugin-dist tree pins.
4. Writes `tcb_sha256`, `tcb_sha256_lf`, `plugin_dist_tree_digest`, and `plugin_dist_tree_lf_digest` into the external anchor.

The TCB path list still defines which source/script files belong in the TCB, but the hashes come exclusively from the ZIP. Missing ZIPS or missing ZIP members fail closed rather than falling back to local files. This satisfies the stated requirement that anchor TCB and plugin-dist pins be derived from shipped release bytes.

## 6. Supplied Tests and Doctor Results

The frozen bundle reports:

- Targeted pre-review suite: `76 passed in 26.91s`.
- Included coverage spans CKRS archive pinning, CKRS dual-variant dist locking, shipped-bytes anchor generation/verification, CLI/profile/runtime/DAG/security/bundle/round-guard regression, inner-chain routing, and lease/deadlock behavior.
- Raw split-workspace doctor: `ok=true`, CKRS `VERIFIED_READBACK` with `LF_NORMALIZED_OFFICIAL_ZIP`, v1 live bindings `PASS`.
- LF-normalized split-workspace doctor: `ok=true`, CKRS `VERIFIED_READBACK`, v1 live bindings `PASS`.
- The two doctor matrix digests differ, as expected when the AES plugin-dist representation differs while live bindings remain valid.
- CKRS tamper doctor: `ok=false`, CKRS binding `BINDING_MISMATCH`, v1 error `LOCK_MISMATCH:CKRS_PLUGIN_TREE`.
- CKRS unknown-tree doctor: `ok=false`, CKRS binding `BINDING_MISMATCH`, v1 error `LOCK_MISMATCH:CKRS_PLUGIN_TREE`.

These are accepted as supplied execution receipts; this reviewer did not rerun them.

The anchor tests cover both accepted variants and the principal negative paths: mixed whole-tree line endings, unknown local file, TCB tamper, missing LF tree pin on LF tree, missing LF TCB pin on LF tree, and tampered release ZIP bytes. The CKRS tests cover raw/LF positive paths, mixed tree, extra file, missing raw or LF pins, manifest replacement, and content tampering.

## 7. Fail-Closed Analysis

| Scenario | CKRS binding | Anchor / plugin-dist | Result |
|---|---|---|---|
| Exact pinned raw CRLF tree | Accepted when both raw/LF pins are present and raw manifest/tree match | TCB accepts exact raw pin; plugin-dist accepts exact raw whole-tree pin | PASS |
| Exact pinned LF-normalized tree | Accepted when both raw/LF pins are present and LF manifest/tree match | TCB accepts exact LF-normalized pin; plugin-dist accepts exact LF whole-tree pin and normalized ZIP equality | PASS |
| Mixed line endings | Whole tree matches neither pin | Whole-tree digest matches neither pin | FAIL_CLOSED |
| Unknown extra file | CKRS tree digest changes outside identity exclusions | Plugin-dist digest, count, or member equality fails | FAIL_CLOSED |
| Tampered manifest or code | Manifest/tree mismatch | TCB hash mismatch and/or ZIP equality mismatch | FAIL_CLOSED |
| Missing required pin | Raw and LF pin presence is checked explicitly | Raw pin missing fails; LF variant cannot pass without LF pin | FAIL_CLOSED |
| Author-local fallback | None in binding verifier | Anchor builder derives pins from ZIP; verifier has no author-tree variant selection fallback | None |
| Missing/tampered release ZIP | Archive SHA/size check | Release SHA/size and ZIP-member equality fail | FAIL_CLOSED |

No blocking fail-open path was identified in the supplied changes.

## 8. Pre-Finalization Ordering

This subject is a pre-finalization candidate. The subject changed after the prior full-scope artifacts were sealed, so the existing full-scope ledger, binding, FSAR review receipt, final gate, snapshot manifest, acceptance, and external anchor are stale until Main regenerates them after this ACCEPT. The bundle does not present those stale artifacts as current, and this review does not rely on them as current evidence.

Likewise, split-workspace `loop status` was not supplied and is not required to pass before anchor regeneration. After ACCEPT, Main must rebuild the snapshot, ledger, binding, fresh review receipt, final gate, acceptance, Mission E2E, manifest, anchor, and associated delivery/tag artifacts in the established order, then record the resulting readbacks before claiming release completion.

## 9. Documentation and Claim Ceiling

The documentation edits describe the LF dual-variant behavior, ZIP-derived anchor pins, negative-path rejection, and additive `v1.0.0-loop1-20261224-r2` release plan. Existing boundary language remains intact:

- Evidence ceiling is `TEST_ENV_ONLY`.
- `host_authenticity_verified=false`.
- Local independence is not host-attested.
- CEE remains descriptive only.
- No host authenticity, external attestation, or finalization claim is made.

Advisory wording observation: `README.md`/`CLOSEOUT.md` state that split-workspace `loop status` also passes, while the supplied bundle contains doctor receipts but no `loop status` receipt. Because anchor regeneration is intentionally post-ACCEPT, this is non-blocking and should be evidenced after finalization or understood as the intended post-rebuild condition. It does not affect the code verdict.

## 10. Findings

### Blocking findings

None.

### Advisory findings

1. The frozen bundle supplies raw/LF split-workspace `doctor` receipts but not a post-finalization `loop status` receipt; record that receipt after anchor regeneration or keep documentation wording explicitly prospective until then.
2. Command execution is disabled for this FSAR lane, so byte-level digest recomputation from the 339 files was not independently rerun. Identity acceptance rests on consistent frozen digest facts and supplied receipts, with that limitation explicitly recorded.

## 11. Axes

- `identity_and_digests`: PASS — all supplied subject/plan/scope/oracle and archive identities are internally consistent; byte-level recomputation was unavailable in the frozen-only review environment.
- `release_archive_pins`: PASS — ZIP-derived raw/LF plugin-dist and TCB pin helpers are deterministic and ZIP-backed.
- `ckrs_dual_variant_binding`: PASS — both raw and LF pins are required; only exact pinned manifest/tree variants are accepted.
- `trust_anchor_lf_verification`: PASS — TCB raw/LF and whole-tree raw/LF checks are exact and fail closed without author-tree fallback.
- `fail_closed_negatives`: PASS — mixed trees, unknown files, tampering, and missing relevant LF pins are rejected by code/tests; supplied CKRS tamper doctors are `ok=false`.
- `test_and_doctor_evidence`: PASS — supplied targeted suite reports 76 passed and both split raw/LF doctors report `ok=true`.
- `pre_finalization_ordering`: PASS — stale full-scope artifacts are not accepted as current; post-ACCEPT rebuild obligations are explicit.
- `documentation_and_claim_ceiling`: PASS — ceiling remains `TEST_ENV_ONLY`, host authenticity remains false; loop-status wording is an advisory prospective-evidence point only.

## 12. Verdict

`ACCEPT` for the pre-finalization subject code and supplied evidence, subject to the stated post-ACCEPT rebuild and finalization ordering.

The Maker may proceed to regenerate current full-scope artifacts and bind this review only through the normal post-write raw SHA-256 binding process. This acceptance is not a claim that the currently stale full-scope artifacts are current and is bounded by `TEST_ENV_ONLY` and `host_authenticity_verified=false`.
