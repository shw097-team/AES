# CKRS v0.6.2 Promotion Readiness, Independent Review & Held-Out Evaluation

Status: **LOCAL_EVIDENCE_READY + PUSHED TO FEATURE BRANCH — NOT A FORMAL RELEASE**

Formal primary on `main` remains **v0.6.1**; rollback LKG remains **v0.5.0**.
Final frozen candidate tree:
`8e4ea1df31bcf0635aae915fad092413eb5f810f6dcc1fde44e390e460365394`.

## Completed in this task

1. **Independent review closure.** R3–R10 fresh-context reviews were repaired;
   final two fresh reviewers (`FRESH_REVIEW_R10_A.md` /
   `FRESH_REVIEW_R10_B.md`) returned **ACCEPT**, no open P0/P1.
   Final product suite: **141 passed in 337.26 s**; protocol instrument:
   **6 passed in 0.23 s**.
2. **Pre-registration and unscored preflight.** Frozen held-out protocol
   (`protocol-lock.json`, manifest 16 files, pre-registration 5/5 hashes) on
   the final tree. Unscored preflight: runtime probe ok; `S3-02` and `S4-03`
   both valid; CKRS bootstrap/closeout and `COMPLETED` research gates observed.
3. **Held-out three-arm experiment.** 4 new RFC tasks × 3 arms × 1 repeat;
   `cell-07` (`H3-01` / `ckrs061`) had one infrastructure failure and was
   retried once with identical inputs; failed attempt raw and retry log are
   preserved (`cells_failed_infra/cell-07_attempt1`,
   `retry_infra_cell07_a2.json`). Final measurement: **12/12 cells valid**.
   Two fresh blind judges ran calibration + cases.
   Final pre-registered verdict: **`INVALID`** (calibration failure, j1
   `CASE-10` checklist-set schema failure, ceiling saturation, activation
   analyzer gate failure). No quality or cost-superiority claim is made.
   See `process/RESULT_INTERPRETATION.md` and `heldout/RESULT_SUMMARY.md`.
4. **Promotion rehearsal.** Isolated candidate build/install from extracted
   rehearsal ZIP and immutable v0.6.1 rollback install passed; no formal
   release/tag/ZIP/main merge occurred.
5. **FDE and push.** Promotion-readiness FDE checkpoints P01–P08 are APPLIED
   (terminal status `COMPLETE`); feature-branch push readback verified in
   `process/PUSH_READBACK.json`; `main` and tags v0.6.1/v0.5.0 unchanged.

## Final evidence map

- `process/FRESH_REVIEW_R3_A/B.md` … `FRESH_REVIEW_R10_A/B.md`,
  `REPAIR_R3..R7.md` — independent review and repair trail.
- `process/pytest-full-final.txt`, `pytest-protocol-final.txt`,
  `version-readback-final.json` — final-tree regression/readback evidence.
- `preflight/` — unscored runtime/activation preflight summary and notes.
- `heldout_protocol/` — frozen tasks/checklist/rubric/prompts/manifest/lock.
- `heldout/` — summary, retry log, result, judge outputs, interpretation.
- `process/release_rehearsal_receipt.json` — local package/install/rollback
  rehearsal receipt (not a formal release).
- `process/FDE_ACCEPTANCE.json`, `FDE_STATE.json` — local FDE checkpoints.
- `process/FINAL_SANITIZATION_LOG.json`, `HYGIENE_REPORT.json`,
  `EVIDENCE_MANIFEST.json` — copied-evidence sanitization/hygiene/manifest.

## Non-claims and boundaries

- No merge to `main`, formal v0.6.2 tag, release ZIP, GitHub Release, or
  active-pointer change without a separate explicit Owner authorization.
- Held-out result is **INVALID**; it cannot be cited as quality superiority or
  cost success. Descriptive ratios are recorded only as diagnostic readings.
- Local receipts are `TEST_ENV_ONLY` structural evidence, not cryptographic
  host authenticity or independent benchmark authority.
- Frozen historical evidence, tags/receipts and `main` remain unchanged.
