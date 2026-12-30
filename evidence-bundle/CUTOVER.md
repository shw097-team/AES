# Evidence Cutover — Ticket 73

- **Cutover authority line:** `2026-12-30 — pre-cutover legacy directories are authoritative; post-cutover bundle+CAS is authoritative; any conflicting same logical path fails closed and freezes that retirement batch.`
- **Cutover date:** `2026-12-30` (UTC+8).
- **Authority rule:** from the cutover date forward, new evidence is authoritative only through the bundle + CAS; before the cutover date, legacy directories remain authoritative; if the same logical path disagrees between the two sides, fail closed and freeze that batch from retirement.
- **Repo rule:** new raw evidence is not committed to Git; only `evidence-bundle/` metadata (bundle JSONL, root hash, tombstone ledger, state ledger, manifests) is committed. `.gitignore` enforces default exclusion for `/evidence/`, `/closeout-*/`, `/evidence-cas/`, `/evidence-staging/`, and `/raw-evidence/`; already tracked historical files stay tracked until an Owner-approved retirement gate.
- **Boundary:** copy-only during collection; no move/delete of old directories in this ticket; `release/`, historical `AMBP/r*`, `evidence/`, `closeout-2026-12-30/`, `plugin-dist/`, and v1.1.2-p2 anchors are protection paths.
