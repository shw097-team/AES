# AES r23 additive evidence (AMBP/r23)

This tree is additive on AES `1.1.2` at baseline `9eb0aa3`;
historical r14-r22 bytes, tags, ZIPs and review archives are untouched.

**Local claim ceiling:** `TEST_ENV_ONLY`; `host_authenticity_verified=false`;
`formal_qualification=false`; `production_release=false`.  This is not host
attestation or a public release.

## Current closure state

- P0-0 through P0-7 and P0-9 structural/behavioral evidence is present here
  and all mapped pytest nodes passed on two real full-suite runs
  (`839 passed, 5 skipped in 509.88s (0:08:29)` / `839 passed, 5 skipped in 506.92s (0:08:26)`).
- **P0-8 provisioning is complete (pending third-round signed verdicts):**
  two distinct reviewer OS principals, non-exportable CNG keys, protected
  trust store, protected reviewer output, bootstrap package and the SYSTEM
  guardian `AES-ReviewGate-Guardian` are provisioned.  Third-round signed
  R1/R2 verdicts are produced only by a real guardian-executed review round.
- **Review submission sequencing (process facts only):** P0-8's fresh signed
  R1/R2 ACCEPT verdict is produced by this round's independent review gate
  against this frozen subject; the P0-8 files frozen here are intentionally
  the provisioned pre-review state and the signed results are collected
  afterward. P0-9's AES additive commit, annotated tag, non-force push to
  `main` and remote readback are performed only after the review returns
  ACCEPT (approved step 5 review, then step 6 seal/push). This ordering note
  does not weaken any acceptance criterion. See
  `evidence/R23-REVIEW-SEQUENCING-NOTE.json`.
- `R23-SELF-CHECK.json` is the pre-review self-check: `structural_ok=true` but
  `ok=false` / `status=FAIL` with `INDEPENDENT_REVIEW_MISSING` and
  `review_gate=null`. It never reports PASS without signed R1/R2 verdicts.
  Post-review collection writes the final PASS self-check and closure-gate
  receipt only after real signed R1/R2 ACCEPT.

## Evidence files

- `R23-SUBJECT-PIN.json` — pre-bundle candidate subject pin (evidence excluded).
- `evidence/R23-VERSION.json` — carried version/AMBP mapping and command receipts.
- `evidence/R23-BASELINE-PINS.json` — three-repo baseline pins and sealed checks.
- `evidence/R23-PYTEST-EXECUTION.json` — real per-node pytest receipt + log hash.
- `evidence/R23-PYTEST-STABILITY.json` — two real full-suite runs on same subject.
- `evidence/R23-TEST-MANIFEST.json` — P0→test mapping and behavioral acceptance rows.
- `evidence/R23-GAP-CLOSURE.json` — closure conditions and honest blocked item.
- `evidence/R23-ACCEPTANCE-MATRIX.json` — behavior matrix result.
- `evidence/R23-NEGATIVE-MUTANTS.json` — negative probes all executed via pytest.
- `evidence/P0-4-PA-R23-EVIDENCE-SUMMARY.json` — PA nine-gate and plugin evidence.
- `evidence/P0-5-REAL-RUN-VERIFY.json` — real goal→artifact run7 verification
  with ProgramData protected rollout/oracle custody (no Main-writable copy).
- `evidence/P0-6-CKRS-EVIDENCE-SUMMARY.json` — AIKD fixtures/fake-x/45 REQ,
  generated `AIKD-TRIGGER.json` (status INVOKED) and consumer receipt chain.
- `evidence/P0-7-REAL-PROBES.json` — DeepSeek marker, profile, AGENTS chain, OS
  ACL, and current read-only sandbox probe denied receipt (RCA included).
- `evidence/P0-8-PRE-REVIEW.json` — reviewer provisioning and guardian state.
- `evidence/P0-9-INSTALLED-CONSISTENCY.json` — repo vs installed cache/marketplace.
- `evidence/R23-REGISTRY.json` / `R23-REGISTRY-CHECK.json` — four-layer registry.
- `evidence/R23-INTENT-CONSTITUTION.json` — 32-source manifest and atoms.
- `evidence/R23-REVIEW-SEQUENCING-NOTE.json` — process-order submission note.

All digests are content SHA-256.  Elapsed values are actual measurements from
the captured run; wall/elapsed variation is disclosed in stability evidence.
