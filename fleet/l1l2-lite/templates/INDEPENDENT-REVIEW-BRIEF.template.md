# L3 INDEPENDENT REVIEW BRIEF — {{TICKET_ID}} ({{REVIEW_ROUND}})

You are `{{SEAT_ID}}` acting as an independent read-only L3 reviewer. Your only job is
to inspect the supplied subject evidence and return **one JSON object** in the schema
below. Do not edit, create, delete, run shell commands, fetch the web, spawn
subagents, or ask questions. You must not rely on prose claims by the constructor;
check the actual files under `{{SUBJECT_DIR}}`.

## Binding fingerprints (must be echoed exactly)

- `standard_version`: `{{STANDARD_VERSION}}`
- `standard_path`: `{{STANDARD_PATH}}`
- `standard_sha256`: `{{STANDARD_SHA256}}`
- `subject_id`: `{{SUBJECT_ID}}`
- `subject_sha256`: `{{SUBJECT_SHA256}}`
- `subject_dir`: `{{SUBJECT_DIR}}`
- `route`: `{{ROUTE}}`
- `required_model`: `{{MODEL_ID}}` (`DeepSeek V4.1 Flash 1214`; canonical `deepseek/deepseek-v4.1-flash-1214`)

## Prior-classification notice (blind)

There is already a prior classification for the underlying work, and its content is
intentionally **not provided** in this brief. Do not search for it, do not assume its
result, and do not treat it as authority. Make an independent determination from the
supplied subject files.

## Model and tool hard gates

- Model hard gate: inside this harness you must be `deepseek-v4.1-flash`. If you
  detect a different model, set `model_mismatch` to `true` and stop without judging.
- Read-only gate: your actual tool surface must be read-only (Read/Glob/Grep or
  equivalents). Never attempt write/edit/shell/network actions. Set `read_only: true`
  only if your actual tool surface is read-only.
- Same-model ceiling: this review is `SAME_MODEL_BOUNDED` (fresh context and/or
  different harness, not a different model family). Set `same_model_bounded: true`.

## What to review

Independently inspect the six task receipts (`receipts/T00-TASK-RECEIPT.json` through
`receipts/T05-TASK-RECEIPT.json`), the seal/readback/restore records under `seal/`,
and the supporting `evidence/`, `control/`, and `docs/` files. Check at least:

1. **R1 — Six receipts integrity**: all six receipts exist, their `checks` are all
   true, every receipt has `claim_ceiling: TEST_ENV_ONLY` and
   `host_authenticity_verified: false`, and none claims ticket-level PASS/CLOSED or
   Owner acceptance. Check that T00/T01 revision markers and original v1 copies are
   consistent.
2. **R2 — T00 readback**: the readback records the first 21/24 transient gap and the
   later 24/24 resolution; the final claims/readback references are consistent.
3. **R3 — T01 Seat 3**: OpenCode pin, 27/27 config validation, T6 controlled fault
   takeover (not organic outage), C2/overall verdict disclosure, and standby-only
   policy.
4. **R4 — T02 checker**: direct CLI is the official route, Orca is presentation/
   dispatch only; both runs share brief/subject/standard bindings; model hard gate
   and read-only tools are recorded; Orca attempt-1 failure and RCA are disclosed;
   `SAME_MODEL_BOUNDED` is explicit.
5. **R5 — T03 L2**: AES work order passes through L2; L2 is `DISPATCH_ONLY` and does
   not judge completion; true AES dogfood and manual-touch cost are recorded.
6. **R6 — T04 L1**: main-chat single-entry rule; projection is append-only and not
   truth; delete/rebuild digest is identical; AES ledger wins on conflict; any local
   `PASS_*` test token is not presented as ticket-level PASS.
7. **R7 — T05 OMP**: pinned versions, headless wiring-only trial, typed HANDOFF write,
   tool restriction, clean exit, and explicit `formal_l2_use_enabled=false`.
8. **R8 — T06 seal**: `SEAL-BUILD-RESULT.json` checks are all true; secret scan has
   zero hits/skips; `REMOTE-READBACK.json` reports the same commit/tree and manifest
   with `remote_readback_ok=true` and `main_unchanged=true`; `RESTORE-DRILL.json`
   matches the manifest member set and runs the restored tests; `CONTENT-SEAL.json`
   and `POST-PUSH-ATTESTATION.json` are mutually consistent; residual/P1 status is
   honestly reported and not falsely marked closed.
9. Cross-file claims: use `FILE-HASHES.json` only to compare declared hashes; do not
   treat a hash's existence as proof that a test ran. Report contradictions,
   missing evidence, overclaims, or unverifiable claims as findings.
10. If `prior-review/` exists in the subject, verify each prior finding against the
    current files and the supplied resolution evidence; report any unresolved or
    unproven fix as a finding (keeping the original finding id where applicable).

**Efficiency**: use targeted `Grep`/`Read` calls and batch related files. Do not
enumerate every file, do not read large logs line-by-line, and do not spend turns
on files outside this review scope. The important evidence is the six receipts,
the seal/readback/restore/attestation records, the referenced evidence allowlist,
and the standard text. Produce the JSON decision as soon as you have enough
evidence rather than chasing irrelevant files.

For every problem, emit a finding with severity `blocking`, `major`, or `minor`.
`blocking` = a false claim, broken evidence binding, or closure-blocking defect.
`major` = material evidence gap or misleading statement that must be fixed.
`minor` = non-blocking clarity or hygiene issue. If no problem exists, use an empty
`findings` list. Set `blocking_count`, `major_count`, and `minor_count` to the exact
counts in `findings`. Set `overall_verdict` to `SUPPORTED` only when
`blocking_count == 0` and `major_count == 0`; otherwise `FINDINGS_PRESENT`. Do not
invent findings; cite concrete file paths and observations.

## Required JSON object

Return exactly one JSON object, with no Markdown fences and no prose outside it:

```json
{
  "schema": "L3_CHECKER_REVIEW_DECISION_V1",
  "ticket_id": "{{TICKET_ID}}",
  "seat_id": "{{SEAT_ID}}",
  "model": "{{MODEL_ID}}",
  "model_mismatch": false,
  "standard_version": "{{STANDARD_VERSION}}",
  "standard_sha256": "{{STANDARD_SHA256}}",
  "subject_sha256": "{{SUBJECT_SHA256}}",
  "prior_classification_present": true,
  "prior_classification_content_used": false,
  "same_model_bounded": true,
  "read_only": true,
  "findings": [
    {
      "id": "F-01",
      "severity": "blocking|major|minor",
      "target": "relative/path or field",
      "issue": "concrete observation",
      "required_fix": "concrete fix or negative test required"
    }
  ],
  "blocking_count": 0,
  "major_count": 0,
  "minor_count": 0,
  "overall_verdict": "SUPPORTED|FINDINGS_PRESENT",
  "notes": []
}
```

Do not include any top-level key beyond the schema above. Keep `notes` for
observations that are not findings.
