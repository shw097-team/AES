# AES Evidence Bundle (Ticket 73)

This directory is the small, Git-tracked hot index for the ticket-73 evidence
lifecycle. Raw evidence bytes live in the CAS cold store (and, when gate① is
approved, a verified offsite copy), not in this repository.

- `bundle.jsonl` — canonical ASCII JSONL: one header + sorted claim rows.
- `root.json` / `roots.jsonl` — flat root hash over sorted canonical row hashes
  plus leaf count and previous-root chain.
- `tombstones.jsonl` — append-only tombstone ledger (no sensitive content).
- `state-ledger.jsonl` — three-state ledger: `UNMIGRATED` / `VERIFIED` / `RETIRED`.
- `manifest-a-grade.json` — A-grade three-copy manifest (repo/CAS/offsite).
- `CUTOVER.md` — cutover date and authoritative rule.

One-command query:

```text
PYTHONPATH=src python -B -m aes.evidence_lifecycle query \
  --bundle-dir evidence-bundle --claim-id T73-C001 --cas <CAS_ROOT>
```

Canonical fail-closed closeout (ingests CAS and builds/verifies bundle in one
operation):

```text
PYTHONPATH=src python -B -m aes.evidence_lifecycle closeout \
  --repo . --cas <CAS_ROOT> --bundle-dir evidence-bundle \
  --claims <claims.json> --sealed-version dff052d9...
```

Claim ceiling: `TEST_ENV_ONLY`; `host_authenticity_verified=false`.
