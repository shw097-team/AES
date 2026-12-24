# Fresh Independent FSAR Review — Split-LF Repair, Round 9

Reviewer context: `fresh-fsar-split-lf-round9-2026-12-24`
Maker context: `main-aes-v1`
Profile: `FSAR`
Claim ceiling: `TEST_ENV_ONLY`
Host authenticity verified: `false`

## 1. Review Basis

This review is based solely on the complete frozen evidence bundle supplied for round 9. The nested shell/tool runtime is disabled, so no local command, digest recomputation, test execution, or filesystem modification was performed. Accordingly, PASS results below mean that the frozen code, declared identities, and supplied receipts are internally consistent and support the repair; they are not independent host attestation.

No current full-scope artifact is credited as final. The request explicitly states that ledger, binding, FSAR receipt, final gate, manifests, acceptance, Mission E2E, and the external anchor remain stale until Main rebuilds them after ACCEPT.

## 2. Identity and Artifact Consistency

All identity values agree across the facts table, review request, and required output schema:

- `subject_digest`: `5de22c6c82d4a926597e34700053168319246f030937346d56fa18213e623068`
- Subject file count: `339`
- `plan_digest`: `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1`
- `scope_digest`: `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759`
- `oracle_digest`: `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9`
- Current release ZIP: `release/aes-1.0.0-loop1-20261224-plugin.zip`
- Release ZIP SHA-256: `e508d014f368546fb3f6820f162af4fa6079e3c4bb253023324899a6d178662b`
- Release ZIP bytes: `839316`; declared member count: `151`
- CKRS archive and PA child-repository identities in the request are unchanged.

The bundle does not contain a separate raw shell transcript for recursive bytecode scanning, SHA256SUMS verification, or ZIP-to-tree byte comparison. Those checks therefore cannot be independently re-executed in this review and are not overstated. The supplied ZIP identity and split-workspace doctor receipts are consistent with the frozen facts.

## 3. Code Review

### 3.1 `src/aes/binding_v1.py`

`build_version_matrix()` now replaces the prior single raw CKRS manifest/tree comparison with `_ckrs_dist_lock_errors(ckrs_dist, ckrs_lock)`.

`_ckrs_dist_lock_errors()`:

- Requires both the original raw manifest pin and the LF manifest pin to be non-empty. A missing pin always produces a blocking error.
- Requires both the original raw CKRS tree pin and the LF CKRS tree pin to be non-empty. A missing pin always produces a blocking error.
- Accepts `plugin.json` only when its digest equals one of the two pinned manifest digests.
- Accepts the complete CKRS distribution only when `ckrs_tree_digest()` equals one of the two pinned whole-tree digests.

The manifest and tree checks are independently expressed as membership in a two-element set, but this does not create a practical hybrid bypass: `ckrs_tree_digest()` covers `plugin.json`, and the tree digest must equal one of two exact whole-tree SHA-256 pins. Without a collision, matching either tree pin forces the entire tree, including `plugin.json`, to be that pinned variant. Mixed line endings, an added included file, a missing file, or modified content cannot reproduce either exact tree digest. The expanded tests exercise mixed endings, unknown files, missing raw/LF pins, and content tampering.

This check fails closed for missing, mixed, unknown, or tampered distributions. It does not fall back to the author checkout.

### 3.2 `src/aes/trust_anchors.py`

The new `_lf_normalize()` normalizes CRLF and lone CR to LF for the declared text suffixes. Binary and unlisted suffixes remain byte-exact. This is applied only when computing or matching the explicitly pinned LF variant.

`zip_plugin_dist_pins()` computes both a raw whole-ZIP-entry digest and an LF-normalized whole-ZIP-entry digest directly from the release ZIP. It rejects members outside the shipped `aes/` namespace. `_entries_digest()` sorts by exact relative path string, fixing the prior platform-sensitive ordering concern and matching repository tree computation.

`zip_tcb_pins()` reads each requested TCB member from the shipped ZIP and emits both raw and LF-normalized pins. Missing TCB members raise an error rather than silently falling back to the working tree.

`trust_anchors.verify()` now performs the following relevant checks:

- Rejects an invalid or missing `anchor_digest`. Any changed anchor field, including a pin-only change while another variant remains valid, produces `ANCHOR_DIGEST_MISMATCH`.
- Verifies each TCB file against its raw pin, or against its LF-normalized pin when exact LF normalization matches. There is no author-tree fallback.
- Requires the actual `plugin-dist/aes` whole-tree digest to equal either the pinned raw tree digest or the pinned LF tree digest. It does not accept a mixed tree assembled file-by-file.
- Requires the raw tree pin to exist. An LF tree cannot pass unless an LF pin exists; an LF tree without that pin fails.
- When the LF variant is selected, requires the shipped ZIP member bytes, LF-normalized by suffix, to equal the actual plugin-dist bytes.
- Compares the complete non-directory ZIP member set with the plugin-dist file set, so an unknown extra file or missing member fails even if counts otherwise suggest consistency.
- Continues to reject symlinked/junction directories, bytecode caches, `.pyc`, and `.pyo` files in the checked tree, except the pre-existing `.git` exclusion.
- Continues to confine the release ZIP path through `release_zip_path()` and to verify the release ZIP SHA-256 and byte size against the anchor.

TCB line-ending selection is per file, as documented; plugin-dist selection is whole-tree. For the Python TCB files here, exact raw or exact LF normalization preserves executable text content. The critical whole-tree invariant is enforced for `plugin-dist/aes`. No fail-open path or author-tree fallback was found.

### 3.3 `evidence/v1/process/scripts/build_anchor_v1.py`

The anchor builder now:

- Resolves the current release archive through `trust_anchors.release_zip_path(AES)` and requires it to exist.
- Computes `tcb_sha256` and `tcb_sha256_lf` with `trust_anchors.zip_tcb_pins()` from release ZIP bytes.
- Computes `plugin_dist_tree_digest` and `plugin_dist_tree_lf_digest` with `zip_plugin_dist_pins()` from the same ZIP.
- No longer computes TCB or plugin-dist fingerprints from the author's Windows working tree or from `plugin-dist/aes` directly.
- Writes the completed anchor with `anchor_digest = canonical_digest(anchor)` before adding that digest field.

This matches the detached-anchor integrity formula checked by `trust_anchors.verify()`. The existing anchor remains stale until rebuilt after finalization, as expected.

## 4. Tests

The supplied frozen targeted run reports:

```text
76 passed in 25.19s
```

The changed tests provide relevant coverage:

- `tests/test_binding_ckrs_archive_pin.py` covers acceptance of exact raw and exact LF CKRS trees; rejection of mixed trees, unknown files, missing raw or LF manifest/tree pins, and manifest/tree content tampering; and existing archive SHA/size/missing-file failures.
- `tests/test_anchor_shipped_bytes_lf.py` covers raw and LF plugin-dist acceptance when pins come from ZIP bytes; mixed-ending, extra-file, TCB-content, and release-ZIP tampering; missing LF pins for an LF tree; missing TCB LF pin; and anchor-field tampering through `anchor_digest`.

No test failure or assertion contrary to the fail-closed design is present in the frozen bundle. The generic output does not provide per-node timings, so this report does not claim more granularity than supplied.

## 5. Split-Workspace Doctor Results

Supplied doctor receipts show:

- Non-LF-normalized AES split workspace (`r9-doctor-raw`):
  - top-level `ok: true`
  - CKRS live binding `ok: true`, `status: VERIFIED_READBACK`, variant reported as `LF_NORMALIZED_OFFICIAL_ZIP`
  - v1 live bindings `ok: true`, `status: PASS`, `errors: []`
- LF-normalized AES split workspace (`r9-doctor-lf`):
  - top-level `ok: true`
  - CKRS live binding `ok: true`, `status: VERIFIED_READBACK`
  - v1 live bindings `ok: true`, `status: PASS`, `errors: []`
- Tampered CKRS distribution:
  - top-level `ok: false`
  - CKRS live binding `BINDING_MISMATCH`, variant `UNKNOWN`
  - v1 errors include `LOCK_MISMATCH:CKRS_PLUGIN_TREE`
- Unknown CKRS tree content:
  - top-level `ok: false`
  - CKRS live binding `BINDING_MISMATCH`, variant `UNKNOWN`
  - `LOCK_MISMATCH:CKRS_PLUGIN_TREE`

Both positive doctor variants therefore pass, while the supplied negative doctor cases fail closed. No current split-workspace `loop status`, finalized full-scope acceptance, Mission E2E, or r2 tag/readback receipt is present in the bundle. Those are correctly treated as post-ACCEPT finalization obligations, not verified current evidence.

## 6. Fail-Closed Analysis

The repaired paths fail closed under the intended preimage assumptions of SHA-256:

| Condition | Result |
|---|---|
| Exact pinned raw CKRS tree | Accepted |
| Exact pinned LF-normalized CKRS tree | Accepted |
| Mixed CKRS line endings | Tree mismatch |
| Extra included CKRS file | Tree mismatch |
| Missing raw or LF CKRS pin | Lock missing error |
| CKRS manifest/tree tamper | Manifest and/or tree mismatch |
| Exact raw AES plugin-dist tree matching ZIP | Accepted |
| Exact whole-tree LF AES plugin-dist matching ZIP | Accepted |
| Mixed or unknown AES plugin-dist tree | Anchor plugin-tree and ZIP-tree mismatch |
| Exact raw or LF TCB file | Accepted |
| Tampered TCB content | TCB mismatch |
| Missing pin required by the selected variant | Mismatch |
| Modified anchor field without matching digest | `ANCHOR_DIGEST_MISMATCH` |
| Tampered release ZIP bytes | Release mismatch; normally split binding/runtime failures as well |

The external anchor is not presented as host-attested or signed. Its integrity digest detects modification of the pinned anchor object; the security model still relies on the anchor residing outside the candidate root in the workspace trust store. That limitation is consistent with `TEST_ENV_ONLY` and `host_authenticity_verified=false`.

## 7. Documentation, Claims, and Ordering

The documentation preserves the claim ceiling and does not claim host attestation or external independent accreditation. The additive `v1.0.0-loop1-20261224-r2` statements and split-workspace `loop status` success statements are forward-looking release/finalization claims until Main rebuilds the post-ACCEPT evidence and produces the final receipts. They must not be cited as current proof before that step.

Existing modified full-scope review, acceptance, ledger, binding, final-gate, manifest, E2E, and anchor files are stale relative to this frozen subject and are not accepted by this review as current. After ACCEPT, Main must rebuild the snapshot, ledger, binding, fresh review binding, final gate, acceptance, Mission E2E, manifests, additive release, and external anchor in the required order, then verify the finalized loop and record the post-write raw SHA-256 binding.

## 8. Findings

Blocking findings: none.

Advisory finding (non-blocking): The final additive r2 publication and split-workspace `loop status ok=true` documentation statements still require post-ACCEPT receipts. Before final delivery, Main should ensure those receipts bind the rebuilt subject and should not cite the currently stale full-scope artifacts as current evidence.

## 9. Axes and Verdict

- Identity and digest consistency: PASS
- `binding_v1` CKRS dual-variant fail-closed review: PASS
- `trust_anchors` shipped-bytes and integrity review: PASS
- `build_anchor_v1` provenance review: PASS
- Supplied targeted tests: PASS
- Supplied split-workspace doctor results: PASS
- Fail-closed negative-path analysis: PASS
- Claim boundary and documentation review: PASS, with post-ACCEPT verification obligation
- Pre-finalization ordering and stale-artifact handling: PASS

Verdict: ACCEPT for the frozen round-9 subject for progression to finalization.

Claim ceiling: `TEST_ENV_ONLY`
Host authenticity verified: `false`
