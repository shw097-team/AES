# L3 Checker Subject — checker-subject-2026-12-28-v1

This is a **read-only** evidence-check subject. It asks the checker to verify three
factual claims against the named evidence; it is not an architecture opinion task.

## Claim C1

The Seat 2 six-item trial receipt (`C1_TRIAL-EXCERPT.json`, excerpt of the sealed
TRIAL-RECEIPT.json) records exactly:

- V1_TOOLCHAIN = PASS
- V2_GO_ENDPOINT_1214 = PASS
- V3_CLAUDE_CONFIG = PASS
- V4_AES_MOUNT = PASS
- V5_ORCA_PROFILE = BLOCKED_OWNER_MUST_OPEN
- V6_ISOLATED_TRIAL = PASS

## Claim C2

`fleet/seat2-claude-code/MANIFEST.sha256` contains entries for both:

- `first-show-2026-12-28/FOUR-TESTS-RECEIPT.json`
- `countersigns/P0-R7-R2-COUNTERSIGN-2026-12-28.json`

Follow `C2_MANIFEST-REFERENCE.md` and actually Grep the target file.

## Claim C3

The AES stable 1.1.2 mount has four components with the expected file counts and
tree hashes, `stable_only=true`, and `candidate_used=false`, as shown in
`C3_AES-PINS-EXCERPT.json`.

## Required method

For each claim return one of `SUPPORTED`, `REFUTED`, `UNVERIFIED` with a short reason
and evidence refs that identify the file and the literal observation. If a claim is
not supported by the readable evidence, say `REFUTED` or `UNVERIFIED`; do not guess.
