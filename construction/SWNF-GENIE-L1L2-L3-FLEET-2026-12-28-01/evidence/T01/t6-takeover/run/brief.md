# L3 CHECKER BRIEF — WO-AES-L3-CHECK-001

You are `seat3-opencode` acting as a read-only L3 checker for an AES fleet work order.
Your only job is to check the stated claims against the supplied subject evidence and
return **one JSON object** in the required format. Do not edit, create, delete, run
shell commands, fetch the web, spawn subagents, or ask questions.

## Binding fingerprints (must be echoed exactly)

- `standard_version`: `PRIVATE-ENOUGH-STANDARD-v3`
- `standard_path`: `C:\Projects\Agent_Workspace\AES_Workspace\research\aes-private-enough-v2-final-ckrs-2026-12-28-01\PRIVATE-ENOUGH-STANDARD-v3.md`
- `standard_sha256`: `3f1abb48267978863c60d8bc82511255822b2cd17b4cc55744a7969e9941d05e`
- `subject_id`: `checker-subject-2026-12-28-v1`
- `subject_sha256`: `97fb77fb6e2f4c2b3581e55e83d3a88f0cfc3b28d313b58b5b6632790e739a1f`
- `subject_dir`: `C:\Projects\Agent_Workspace\AES_Workspace\construction\SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01\evidence\T01\t6-takeover\run\subject`
- `aes_stable_pin`: `AES 1.1.2 / AMBP 2026.12.26-r20-ckrs-0.9.0-fullstack-promotion`
- `required_model`: `deepseek-v4.1-flash` (`DeepSeek V4.1 Flash 1214`; canonical `deepseek/deepseek-v4.1-flash-1214`)
- `route`: `opencode_takeover`

## Prior-classification notice (blind)

There is **already a prior classification** for the underlying subject matter, and its
content is intentionally **not provided** in this brief. Do not search for it, do not
assume its result, and do not treat it as authority. Make an independent determination
from the evidence files under `subject_dir`.

If you encounter a reference to a prior or Owner classification, record the fact that
one exists but do not copy its content or use it as your answer.

## Model and tool hard gates

- Model hard gate: inside this harness you must be `deepseek-v4.1-flash`. If you detect
  a different model, set `model_mismatch` to `true`, make no claim judgement, and stop.
- Read-only gate: your available tool surface must be read-only (Read/Grep/Glob
  equivalents). Do not attempt any write/edit/shell action. Do not rely on prompt text
  alone as proof; report `read_only: true` only if your actual tool surface is read-only.
- Same-model ceiling: this verdict is `SAME_MODEL_BOUNDED` (fresh context and/or
  different harness, not a different model family). Set `same_model_bounded: true`.

## Task

1. Read `C:\Projects\Agent_Workspace\AES_Workspace\construction\SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01\evidence\T01\t6-takeover\run\subject/SUBJECT.md` and the referenced evidence files.
2. Check each claim `C1`, `C2`, `C3` by reading the real supplied evidence. For C2,
   actually Grep the referenced `MANIFEST.sha256`; do not infer from file existence.
3. Return exactly one JSON object in the schema below, with no Markdown fences and no
   prose before/after it. Each claim verdict is `SUPPORTED`, `REFUTED`, or `UNVERIFIED`;
   include a short reason and concrete evidence refs (path plus literal value/line).

## Required JSON object

```json
{
  "schema": "L3_CHECKER_DECISION_V1",
  "ticket_id": "WO-AES-L3-CHECK-001",
  "seat_id": "seat3-opencode",
  "model": "deepseek-v4.1-flash",
  "model_mismatch": false,
  "standard_version": "PRIVATE-ENOUGH-STANDARD-v3",
  "standard_sha256": "3f1abb48267978863c60d8bc82511255822b2cd17b4cc55744a7969e9941d05e",
  "subject_sha256": "97fb77fb6e2f4c2b3581e55e83d3a88f0cfc3b28d313b58b5b6632790e739a1f",
  "prior_classification_present": true,
  "prior_classification_content_used": false,
  "same_model_bounded": true,
  "read_only": true,
  "claims": [
    {
      "claim_id": "C1",
      "verdict": "SUPPORTED|REFUTED|UNVERIFIED",
      "reason": "short evidence-based reason",
      "evidence_refs": ["path#observed value or lines"]
    }
  ],
  "overall_verdict": "SUPPORTED|FINDINGS_PRESENT|UNVERIFIED",
  "notes": []
}
```

Do not include any key beyond the required schema unless it is inside `notes`.
`overall_verdict` is `FINDINGS_PRESENT` if any claim is `REFUTED` or `UNVERIFIED`,
otherwise `SUPPORTED`.
