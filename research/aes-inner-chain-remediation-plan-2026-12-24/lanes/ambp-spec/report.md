# T02 AMBP Spec Lane — r15 additive remediation candidate

**Claim ceiling:** `TEST_ENV_ONLY`, `host_authenticity_verified=false`. Candidate only; frozen for handoff, not promoted to canonical product AMBP.

## Result

- r14 preserved: 130 REQ / 208 DAG / 228 AC.
- Additive: 16 REQ (`REQ-AES-131..146`) / 17 tasks (`T209..T225`) / 48 AC (`AC-AES-229..276`).
- Total: 146 REQ / 225 DAG / 276 AC; traceability 0 orphans; DAG no cycles; T209–T225 scope overlap=0; CU→task coverage orphan=0.
- Bundle compiled with committed PA `6333584` extraction: compile exit 0, bundle-info exit 0, validate/PASS; 6 exact members.
- **bundle_digest:** `fac3badc26d912d6540c8b7bfd6351cddda8c28e9f359001628bae5c77bfdf43`
- **content_digest:** `36566c2042dce0c0ab983dff66f4d36e20aea70e5e6b1143a76edbe2d7aa832a`

## Final r1 contract fixes

- **Version:** target CKRS 0.8.0 globally (no old-version leftover in T213/AC-235/bundle).
- **Scopes:** T209–T225 single repo per task, no broad root, no pair-wise overlap (directory prefix included), `AES/v1/tests/**` covered; all CU listed files covered by one task; active root T138–T149 narrowed to closure-only records in `AMBP/r15/legacy-closure/`; r14 snapshot rows untouched.
- **CR closure:** `CR-CLOSURE-AMENDMENT-R15.tsv` closes focused CR-V1 rows with existing child module + child test + receipt, no AES facade, no rewrite of r14 or active root historical CR.
- **Mirror:** AMBP/r14 full baseline file set manifest+git-bytes immutable; every AMBP/r15 file declared active_pairs or r15_only; active root/r15 byte-identical with `MIRROR-SYNC.json` hash pairs + r14 baseline_commit.
- **Packaging/receipts:** canonical unversioned `plugin-dist/<plugin_id>.zip`; `runtime.json` uses `runtime_digest`; PA receipt at `delivery/evidence/v1-owner-runtime-2026-12-24/release-receipt.json` with release_tag/source commit+tree/runtime_payload_sha256/plugins.*.zip_sha256/version; CKRS receipt binds source commit/tree/release_tag/release_artifact/plugin_tree_sha256.
- **Remote/HOLD:** release grant gates actual refs/assets; no grant only sealed `HOLD_NO_RELEASE` with no publication claim anywhere; R-14/R-15 conditional required PASS.
- **PA native producer:** no PA `run_exact_set` modification; subject manifest dir `AES/evidence/remediation/subject`, native receipt `AES/evidence/remediation/receipt.json`, raw_ref relative out_dir; R-19/R-21 align.
