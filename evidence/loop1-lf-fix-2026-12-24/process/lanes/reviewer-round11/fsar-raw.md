# Independent FSAR Review — Round 11 (split-workspace LF variants and shipped-bytes trust anchor)

## 0. Independence, evidence basis, and limits

This is a fresh, read-only FSAR review. The nested runtime was disabled as instructed, so I executed no commands and modified nothing. I did not rely on an earlier verdict as proof; the frozen evidence bundle, including the in-subject diff and complete current versions of the reviewed files, was the sole basis. No live recomputation or command output is claimed beyond what the bundle records.

## 1. Identity and currentness

The frozen identity is internally consistent:

- Subject: `AES/` pre-commit working tree, 339 files.
- `subject_digest`: `3333c0fad60f1404d03e4846e093ff8aaa33e2857ed9e42d6ac4e43c1cc74d51`.
- `plan_digest`: `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1`.
- `scope_digest`: `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759`.
- `oracle_digest`: `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9`.
- AES release ZIP: `release/aes-1.0.0-loop1-20261224-plugin.zip`, SHA-256 `85c596732e6843305cfe94debd73685120e333524e997a79399ae5a1130dc2eb`, 839,632 bytes.
- The unchanged CKRS GPT Chat ZIP remains `bad94f3e4a4dabe1a15c8c140c6f8c0a318356b8692fbc7b1b1f0a633ae31062`; PA ZIP identities remain those stated in the bundle.

The working-tree status contains the expected modified code, tests, documentation, lock, packaged artifacts, and receipts, plus untracked `tests/test_anchor_shipped_bytes_lf.py`. Current full-scope ledger, binding, FSAR review, final gate, manifest, acceptance, Mission E2E, and external anchor are stale relative to this subject. I do not treat them as current. This is expected at the pre-finalization boundary. Any subsequent claim of current or released state requires Main to rebuild those artifacts and obtain fresh post-rebuild verification.

## 2. Findings

**Blocking findings: none.**

Advisory findings:

- **R11-A1 — Post-ACCEPT verification obligation (ordering, not a defect):** the bundle establishes targeted tests and doctor results, not the rebuilt real anchor, `aes loop status`, full-scope final gate, acceptance, Mission E2E, or remote readback. Main must verify the production TCB mapping, especially `scripts/full_scope_gate.py` and `scripts/secret_scan.py`, against the actual rebuilt anchor and shipped ZIP, then run the complete post-ACCEPT chain before claiming currentness.
- **R11-A2 — Diagnostics hardening:** `_ckrs_dist_lock_errors` calls `sha256_file(ckrs_dist / "plugin.json")` without guarding a missing file. A missing manifest can propagate `FileNotFoundError` instead of returning a structured `LOCK_MISMATCH`/`LOCK_MISSING` result. This is fail-closed, not a bypass, but an explicit structured error would be more robust.

## 3. Code review

### 3.1 `binding_v1._ckrs_dist_lock_errors`

The function requires both raw and LF manifest pins and both raw and LF tree pins. Missing pins produce blocking lock errors. With both pins present, it accepts the manifest hash only if it equals either pinned manifest value and the CKRS tree digest only if it equals either pinned whole-tree value. Archive SHA-256 and byte-size binding remain enforced by `_verify_ckrs_archive_lock`.

This supports exactly the pinned CRLF checkout and LF-normalized official CKRS tree in practice. The manifest is itself a member of the tree, so a mixed assembly cannot satisfy the whole-tree pin merely by matching one manifest variant and an opposite tree variant; hash collisions aside, the whole-tree digest forces the corresponding manifest bytes. Mixed line endings, unpinned extra files outside the existing exclusion set, content tampering, and absent pins all fail. The implementation does not substitute author-tree pins for the verified distribution.

The lock change adds `plugin_manifest_lf_sha256` (`e6a613a97d36ef766e7d1e41188eb1c3b09cf79233b4c8ad32a4aed23fdb8d7f`). The recorded doctor readback confirms the existing raw tree pin `266f35a8…` and LF tree pin `4d208cb9…`, with observed LF tree `4d208cb9…` accepted as `LF_NORMALIZED_OFFICIAL_ZIP`.

### 3.2 `trust_anchors` and ZIP cross-checks

- `_lf_normalize` is limited to the declared text suffixes and canonicalizes CRLF and lone CR to LF.
- `_entries_digest` sorts by the relative-path string, fixing the previous Windows `Path` ordering mismatch. `_tree_digest` now uses the same serializer.
- `zip_plugin_dist_pins` derives raw and LF-normalized pins from all non-directory ZIP members under `aes/`, rejecting members outside that prefix. It does not hash the author's plugin-dist.
- `zip_tcb_pins` derives both raw and LF-normalized hashes from ZIP member bytes, mapping `src/` and `core/` paths to `aes/runtime/…` and other TCB paths, including `scripts/…`, to `aes/…`. Missing members raise rather than falling back.

`verify()` performs the following fail-closed checks:

1. **Anchor integrity:** `anchor_digest` must be a string and equal `canonical_digest` of every anchor field except `anchor_digest`. Editing a release pin, TCB pin, or other anchored field without resealing produces `ANCHOR_DIGEST_MISMATCH`.
2. **TCB pins against shipped ZIP:** `tcb_sha256_lf` must be a dictionary with exactly the raw pin set. When the release ZIP exists, both raw and LF pins for every TCB entry are recomputed from that ZIP and compared with the anchor. A corrupt/unreadable ZIP or missing TCB member produces a TCB error.
3. **Candidate TCB bytes:** each candidate TCB file must exactly match either its pinned raw hash or the hash of its LF-normalized bytes. Other content fails.
4. **Release identity:** ZIP SHA-256, byte size, and confined resolution through `release_zip_path` remain enforced.
5. **Plugin-dist pins against shipped ZIP:** anchor raw and LF plugin-dist pins must equal values recomputed from the ZIP. Resealing an anchor with a forged TCB or plugin-dist pin therefore does not evade the ZIP comparison.
6. **Whole-tree plugin-dist variant:** the candidate tree must equal exactly the whole-tree raw pin or exactly the whole-tree LF pin; mixed trees yield no variant. Member count, relative paths, and bytes are then compared with the ZIP. In LF mode, the normalized ZIP bytes must equal the candidate bytes for every member. Extra files, unknown files, missing files, mixed line endings, and content tampering fail both the digest and ZIP-tree checks. The earlier root scan independently rejects bytecode caches and `.pyc`/`.pyo` files.

I found no author-working-tree fallback and no fail-open path in these checks. `anchor_digest` is an integrity self-digest, not a host signature: an adversary able to replace both the candidate and the externally protected trust anchor is outside this mechanism's threat boundary. The documentation already preserves that boundary through `host_authenticity_verified=false`.

### 3.3 `build_anchor_v1.py`

The builder now resolves and requires the current release ZIP before constructing pins. It removes the author-tree `tree_digest` helper and obtains:

- `tcb_sha256` and `tcb_sha256_lf` from `zip_tcb_pins(zp, tcb_files)`;
- `plugin_dist_tree_digest` and `plugin_dist_tree_lf_digest` from `zip_plugin_dist_pins(zp)`.

TCB member names are enumerated from `src/aes/*.py` plus the two gate scripts, but their hashed content comes entirely from ZIP bytes and missing ZIP members abort the build. After constructing the anchor, the builder adds `anchor_digest = canonical_digest(anchor)`. This satisfies the shipped-bytes requirement and does not silently use author fingerprints.

## 4. Documentation review — prospective wording

`README.md`, `AGENTS.md`, `RELEASE-v1.0.0.md`, `HANDOFF.md`, and `CLOSEOUT.md` consistently qualify the additive work with prospective language: “規劃 tag”, “驗收條件為/需”, “最終發布／readback 狀態以收據為準”, “最終 current … 收據見當輪 evidence”, and “由當輪 final evidence … 提供”. They do not assert that final currentization, the rebuilt anchor, `aes loop status`, acceptance, Mission E2E, remote readback, or the `v1.0.0-loop1-20261224-r2` release have already completed.

The code-behavior descriptions match the reviewed implementation, and the historical `v1.0.0-loop1-20261224` tag/Release bytes are repeatedly declared immutable. The claim ceiling remains `TEST_ENV_ONLY`, `host_authenticity_verified=false`, FSAR independence remains `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`, and CEE remains `DESCRIPTIVE_ONLY`. I found no remaining documentation overclaim sufficient to block pre-finalization acceptance.

## 5. Tests, doctor readback, and ordering

The supplied pre-review targeted regression run reports **76 passed in 24.48s**. It covers the CKRS archive/lock tests, the new shipped-bytes LF anchor tests, CLI/isolation, profile contract, runtime, DAG scope audit, security scanning, bundle gate, round guard, inner-chain resolution, and state-machine scope/lease/deadlock tests.

The supplied doctor readbacks are successful for both variants:

- `r11-doctor-raw`: top-level `ok=true`; CKRS binding `VERIFIED_READBACK` with `LF_NORMALIZED_OFFICIAL_ZIP`; `v1_live_bindings.ok=true`, status `PASS`, `errors=[]`.
- `r11-doctor-lf`: top-level `ok=true`; CKRS binding `VERIFIED_READBACK` with `LF_NORMALIZED_OFFICIAL_ZIP`; `v1_live_bindings.ok=true`, status `PASS`, `errors=[]`.

The different stable matrix digests reflect the raw versus LF-normalized AES plugin-dist state and are acceptable. No full-suite count, current loop-status receipt, rebuilt production anchor, or current full-scope acceptance is supplied. By the review's pre-finalization ordering rule, those are not required before ACCEPT, but none may be cited as current until Main rebuilds and verifies them.

## 6. Fail-closed analysis

- Missing raw or LF CKRS pins: reject.
- Mixed or unpinned CKRS tree: whole-tree digest mismatch, reject.
- Extra non-excluded CKRS file or tampered content/archive: reject.
- Anchor field tamper without digest reseal: `ANCHOR_DIGEST_MISMATCH`.
- Missing/mismatched LF TCB pin set: reject.
- TCB pin forged and anchor digest resealed: mismatch against ZIP-recomputed TCB pins; reject.
- TCB content tamper, including LF-equivalent tamper: candidate TCB hash mismatch; reject.
- Missing/corrupt release ZIP or tampered ZIP bytes: release/TCB/plugin-tree mismatch; reject.
- Plugin-dist raw or LF pin forged and anchor digest resealed: mismatch against ZIP-recomputed pin; reject.
- Mixed plugin-dist line endings, unknown/extra files, missing files, or content tamper: no whole-tree variant and/or ZIP member mismatch; reject.
- Bytecode caches, `.pyc`/`.pyo`, and symlinked/junction directories in the candidate root: rejected independently.

## 7. Verification axes and verdict

- Identity and digests: PASS, within frozen-bundle evidentiary limits.
- `binding_v1` exact dual-variant lock: PASS.
- `trust_anchors` anchor digest, TCB ZIP cross-check, and whole-tree plugin-dist checks: PASS.
- `build_anchor_v1` shipped-ZIP pin derivation: PASS.
- Documentation prospective wording and boundaries: PASS.
- Targeted regression tests and both doctor variants: PASS.
- Pre-finalization currentness discipline: PASS; final current receipts remain pending by design.
- Fail-closed behavior: PASS.

**Verdict: ACCEPT**, with no blocking findings and two non-blocking advisories. Acceptance is pre-finalization only. Main must rebuild the snapshot, full-scope ledger/binding/review, final gate, manifest, acceptance, Mission E2E, and external anchor, and verify the rebuilt current chain before making any current-release claim.

**Claim ceiling:** `TEST_ENV_ONLY`; `host_authenticity_verified=false`; FSAR independence `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`.
