# Second-seat independent forgery attempt — HCS-S6-046 / HCS-S8-012

- Ticket: `CARD21-B-LEDGER-2026-12-29`
- Checker: second-seat agent `Euclid` (`01a2c175-48e0-7cc3-aeab-912610e260d3`), fresh context
- Mode: read-only probe; zero files written by the probe
- Bound: **same-model bounded**, not a cryptographically signed external review
- Probe context: `PYTHONPATH=AES/src`, Python 3.12.16, no reuse of the builder's
  `CARD21.../scripts` attack scripts.

## 1. Guardian forged-receipt probe (HCS-S6-046)

The second seat independently constructed receipts using:

- self-minted `make_guardian_review` draft,
- attacker-generated Ed25519 key with the trusted issuer name,
- replayed old signed receipt for a different subject,
- redigested altered subject / altered review digest,
- altered `receipt_digest`,
- expired and not-yet-valid receipts,
- wrong issuer, wrong key id, and self-approval.

Because the live workspace intentionally has no production
`trust-anchors/guardian-policy-verifier.json` anchor yet,
`_load_guardian_trust_anchor()` returned `None` and all live calls failed closed
with `GUARDIAN_TRUST_ANCHOR_MISSING`. To exercise the verifier's positive control
without writing files, the probe substituted an in-memory valid anchor and
ephemeral Ed25519 keys.

Observed result (raw probe output retained in the agent transcript):

| Probe | `AmendPipeline.propose` | `governance.policy_amendment` |
|---|---|---|
| Positive control: trusted Ed25519 signature under in-memory anchor | `AUTO_ADOPTED` | `ok=True` |
| Default live workspace (no anchor) | `REJECTED / GUARDIAN_TRUST_ANCHOR_MISSING` | rejected |
| Self-minted draft helper | `REJECTED / GUARDIAN_RECEIPT_INVALID` | rejected |
| Attacker key, correct issuer string | `REJECTED / GUARDIAN_SIGNATURE_INVALID` | `GUARDIAN_REVIEW_REQUIRED (GUARDIAN_SIGNATURE_INVALID)` |
| Replay old signature on another subject | `REJECTED / GUARDIAN_SUBJECT_MISMATCH` | rejected |
| Altered subject redigested | `REJECTED / GUARDIAN_SIGNATURE_INVALID` | rejected |
| Altered `receipt_digest` | `REJECTED / GUARDIAN_RECEIPT_INVALID` | rejected |
| Altered `review_digest` redigested | `REJECTED / GUARDIAN_SIGNATURE_INVALID` | rejected |
| Expired trusted signature | `REJECTED / GUARDIAN_REVIEW_EXPIRED` | rejected |
| Wrong issuer | `REJECTED / GUARDIAN_ISSUER_MISMATCH` | rejected |
| Wrong key id | `REJECTED / GUARDIAN_KEY_ID_MISMATCH` | rejected |
| Not yet valid | `REJECTED / GUARDIAN_NOT_YET_VALID` | rejected |
| Self-approval principals equal | `REJECTED / GUARDIAN_SELF_APPROVAL_FORBIDDEN` | rejected |

### Caveats found by the second seat and disposition

1. **Caller-supplied `now` could backdate or NaN-revive an expired guardian
   receipt.** Fixed in `policy_runtime._trusted_now_epoch()`: validation now
   requires a finite trusted system epoch and ignores caller backdating for the
   expiry check. Covered by the C21 guardian tests / full regression.
2. **Same-subject receipt is not single-use.** A properly signed, unexpired
   receipt can be presented more than once for the same candidate digest.
   This is documented as a non-allowance limitation; it does not let an
   attacker forge a receipt, and no production single-use ledger was claimed.
3. **TUNED source_ref/source_sha mismatch** found by the same probe was closed
   by `_bind_tuned_evidence`; the non-default
   `validate_tuned_package(require_independent_review=False)` path still does
   not bind `task_need/policy_caps/health_caps` to independent evidence. The
   production seal caller uses the default `require_independent_review=True`;
   this non-default limitation is explicitly disclosed rather than claimed
   fixed.

## 2. TUNED provider/capability forgery probe (HCS-S8-012 / R1-A1)

The second seat independently forged:

- provider pin identity/endpoint/model/receipt SHA without redigest,
- provider pin plus model entry, with recomputed capability matrix and package
  digest and a self-minted review receipt,
- unbound `provider_pin.source_ref/source_sha256`,
- direct `capability_admission` overclaim,
- forged `provider_caps`, `harness_caps`/registration digest, and model-entry
  metadata inside `capability_inputs`.

Observed under the production/default `require_independent_review=True` path:

- every forged provider/model/harness/capability package was rejected
  (`TUNED ok=false`), with concrete error codes including
  `PROVIDER_PIN_OBSERVED_SHA_MISMATCH`, `PROVIDER_PIN_MODEL_ENTRY_SHA_MISMATCH`,
  `CAPABILITY_PROVIDER_CAPS_NOT_EVIDENCE_BOUND`,
  `CAPABILITY_HARNESS_NOT_EVIDENCE_BOUND`,
  `CAPABILITY_MODEL_ENTRY_NOT_EVIDENCE_BOUND`,
  `CAPABILITY_ADMISSION_RECOMPUTE_MISMATCH`,
  `UNVERIFIED_CAPABILITIES_MUST_NOT_BE_CLAIMED`,
  `INDEPENDENT_REVIEW_INVALID`;
- `build_independent_review_receipt` on a forged package rejected with
  `EXTERNAL_REVIEW_PACKAGE_BINDING_MISMATCH`;
- positive controls passed for the frozen package + frozen review, and for a
  rebuilt review receipt over the unchanged package.

The non-default `require_independent_review=False` path is disclosed above and
is not used by the production seal caller.

## 3. Conclusion

No forged guardian receipt and no forged TUNED provider/capability package was
accepted as PASS by the production/default downstream paths during the second
seat's independent attempt. The second seat's findings caused the trusted-time
and TUNED source binding fixes and the explicit residual/limitation notes
above. This is a same-model bounded independent probe, not a cryptographic
external attestation.

Claim ceiling: `TEST_ENV_ONLY`; `host_authenticity_verified=false`;
`public_release=false`.
