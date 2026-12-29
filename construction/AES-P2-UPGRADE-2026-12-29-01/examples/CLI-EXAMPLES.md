# AES P2 CLI — Minimal Examples and Error Codes

Claim ceiling: `TEST_ENV_ONLY`.

## Error catalog

| code | exit | category | reason | repair |
|---|---:|---|---|---|
| `BAD_ARGUMENTS` | 2 | ARGUMENT | A required option or value is missing or invalid. | Run the command with --help and copy the minimal example. |
| `INTERNAL_FAILURE` | 5 | FAILED | Unexpected failure while processing a valid request. | Keep the JSON error and open an RCA record. |
| `PRECONDITION_FAILED` | 4 | BLOCKED | A required premise, evidence file, or subject binding is missing. | Run the prerequisite command shown in the message and retry. |
| `PROTECTED_WRITE_REFUSED` | 3 | DENIED | Validator output targeted a sealed/protected evidence tree. | Omit --out or write to a non-protected path / temp directory. |
| `UNSAFE_PATH` | 2 | ARGUMENT | Path is absolute, traverses parents, or escapes the workspace. | Use a plain relative POSIX-style path inside the workspace. |
| `VERIFICATION_FAILED` | 3 | DENIED | A negative/positive predicate or exact reconciliation failed. | Read the returned errors, fix the subject, and rerun the verifier. |

## All top-level commands (minimal smoke form)

Every command is self-explaining with `--help`; no source read is required.

- `aes activation --help`
- `aes bind-ckrs --help`
- `aes bind-ckrs-v050 --help`
- `aes bootstrap-reviewers --help`
- `aes capability --help`
- `aes cee --help`
- `aes closure --help`
- `aes doctor --help`
- `aes effect --help`
- `aes evidence-v2 --help`
- `aes handoff-verify --help`
- `aes host --help`
- `aes host-probe --help`
- `aes intent-verify --help`
- `aes lanes --help`
- `aes loop --help`
- `aes manifest-build --help`
- `aes orchestrate --help`
- `aes p2 --help`
- `aes plan --help`
- `aes policy --help`
- `aes profile --help`
- `aes purpose --help`
- `aes r21 --help`
- `aes r23 --help`
- `aes registry --help`
- `aes research --help`
- `aes round --help`
- `aes run --help`
- `aes strategy --help`
- `aes tools --help`
- `aes verify-manifest --help`
- `aes version --help`

## P2 commands

### `entry-truth`

Verify the single workspace current-status indicator.

- usage: `aes p2 entry-truth [--workspace-root DIR]`
- example: `aes p2 entry-truth`
- errors: `PRECONDITION_FAILED`, `VERIFICATION_FAILED`

### `baseline`

Build or validate the five-field convergence baseline.

- usage: `aes p2 baseline --input MEASUREMENTS.json --source SOURCE --source-receipt RECEIPT --raw-log LOG`
- example: `aes p2 baseline --input construction/AES-P2-UPGRADE-2026-12-29-01/examples/BASELINE-INPUT.json --source p2-construction --source-receipt construction/AES-P2-UPGRADE-2026-12-29-01/examples/BASELINE-SOURCE.json --raw-log construction/AES-P2-UPGRADE-2026-12-29-01/examples/BASELINE-RAW.log`
- errors: `BAD_ARGUMENTS`, `UNSAFE_PATH`, `VERIFICATION_FAILED`

### `validate-readonly`

Run a validator read-only; refusals protect sealed trees.

- usage: `aes p2 validate-readonly --root AES --target r23-ambp`
- example: `aes p2 validate-readonly --root AES --target r23-ambp`
- errors: `BAD_ARGUMENTS`, `PROTECTED_WRITE_REFUSED`, `VERIFICATION_FAILED`

### `chore-classify`

Classify a post-closeout zip/README/hygiene/closeout chore.

- usage: `aes p2 chore-classify --kind zip --path evidence/x.zip`
- example: `aes p2 chore-classify --kind zip --path evidence/example.zip`
- errors: `BAD_ARGUMENTS`, `VERIFICATION_FAILED`

### `claim-verify`

Strict gate-generated claim verification; handwritten or forged-acceptance claims fail.

- usage: `aes p2 claim-verify --doc CLAIM.md --receipts receipts/ [--subject-digest HEX64] [--acceptances DIR]`
- example: `aes p2 claim-verify --doc construction/AES-P2-UPGRADE-2026-12-29-01/examples/CLAIM.md --receipts construction/AES-P2-UPGRADE-2026-12-29-01/examples/receipts`
- errors: `BAD_ARGUMENTS`, `UNSAFE_PATH`, `VERIFICATION_FAILED`
- expected: `ok=false` negative fixture, reason `CLAIM_NOT_GATE_GENERATED` (forged / handwritten claim must be rejected)

### `finding-reconcile`

Exact finding-set/count/disposition reconciliation.

- usage: `aes p2 finding-reconcile --lanes LANES.json --register REGISTER.json --declared-count N`
- example: `aes p2 finding-reconcile --lanes construction/AES-P2-UPGRADE-2026-12-29-01/examples/lanes.json --register construction/AES-P2-UPGRADE-2026-12-29-01/examples/register.json --declared-count 1`
- errors: `BAD_ARGUMENTS`, `UNSAFE_PATH`, `VERIFICATION_FAILED`

### `tuned-build`

Validate the B-line premise and build the candidate AES Tuned package.

- usage: `aes p2 tuned-build --bline BLINE.json --model MODEL.json --provider PROVIDER.json --harness HARNESS.json --paired-eval PAIRED.json --rollback ROLLBACK.json --health-caps CAPS [--subject-digest HEX64] --out OUT.json`
- example: `aes p2 tuned-build --bline AES/evidence/p2/BLINE-VALIDATION-CLOSURE.json --model AES/evidence/p2/MODEL-ENTRY.json --provider AES/evidence/p2/PROVIDER-PIN.json --harness AES/evidence/p2/HARNESS-READONLY.json --paired-eval AES/evidence/p2/PAIRED-EVAL.json --rollback AES/evidence/p2/ROLLBACK.json --reasoning-policy AES/evidence/p2/REASONING-POLICY.json --policy-caps structured_output,reasoning,tool_calls,text --task-need structured_output,reasoning,tool_calls,text --health-caps structured_output,reasoning,tool_calls,text --out construction/AES-P2-UPGRADE-2026-12-29-01/examples/TUNED-OUT.json`
- errors: `BAD_ARGUMENTS`, `PRECONDITION_FAILED`, `VERIFICATION_FAILED`

### `u1-channel`

Report whether the CKRS U1 bridge is acknowledged (never a U1 HIT).

- usage: `aes p2 u1-channel [--ckrs-root DIR]`
- example: `aes p2 u1-channel --ckrs-root AES-CKRS`
- errors: `BAD_ARGUMENTS`, `PRECONDITION_FAILED`

### `u1-fetch`

Safe GET-only allowlisted fetch with SSRF/redirect/size guards.

- usage: `aes p2 u1-fetch --url URL --allow-host HOST [--max-bytes N] [--timeout S]`
- example: `aes p2 u1-fetch --self-test`
- errors: `BAD_ARGUMENTS`, `VERIFICATION_FAILED`

### `lane-slice`

Build a task-slice lane payload with context hash and least privilege.

- usage: `aes p2 lane-slice --input SLICE_INPUT.json --out SLICE.json`
- example: `aes p2 lane-slice --input construction/AES-P2-UPGRADE-2026-12-29-01/examples/SLICE-INPUT.json --out construction/AES-P2-UPGRADE-2026-12-29-01/examples/SLICE-OUT.json`
- errors: `BAD_ARGUMENTS`, `UNSAFE_PATH`, `VERIFICATION_FAILED`

### `lane-measure`

Measure per-call cached re-read against the 440k baseline.

- usage: `aes p2 lane-measure --observations OBS.json --baseline BASELINE-440K.json`
- example: `aes p2 lane-measure --observations construction/AES-P2-UPGRADE-2026-12-29-01/examples/LANE-OBS.json --baseline construction/AES-P2-UPGRADE-2026-12-29-01/examples/BASELINE-440K.json --out construction/AES-P2-UPGRADE-2026-12-29-01/examples/LANE-MEASURE.json`
- errors: `BAD_ARGUMENTS`, `VERIFICATION_FAILED`

### `p1-gate`

Run P1 Wave-1/Wave-2/Budget wiring checks on the current surface.

- usage: `aes p2 p1-gate --check all --root AES`
- example: `aes p2 p1-gate --check all --root AES`
- errors: `BAD_ARGUMENTS`, `PRECONDITION_FAILED`, `VERIFICATION_FAILED`

### `item-subject`

Build or diff per-item subject DAG and invalidate stale verdicts.

- usage: `aes p2 item-subject --root AES [--out DAG.json]`
- example: `aes p2 item-subject --root AES --out construction/AES-P2-UPGRADE-2026-12-29-01/examples/ITEM-DAG.json`
- errors: `BAD_ARGUMENTS`, `UNSAFE_PATH`, `VERIFICATION_FAILED`

### `examples`

Emit minimal examples and error-code catalog as Markdown/JSON.

- usage: `aes p2 examples [--format md|json]`
- example: `aes p2 examples --format md`
- errors: `BAD_ARGUMENTS`
