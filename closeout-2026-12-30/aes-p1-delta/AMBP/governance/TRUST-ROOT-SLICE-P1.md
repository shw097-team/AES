# Trust-Root Slice (P1, S-grade)

- **Signing ACL chain:** reviewer accounts, CNG nonexportable keys, protected trust-store/pin and guardian/custody tasks are covered by deterministic preflight and ACL readback; Main cannot sign or write reviewer launch paths.
- **Credential/account convergence:** one consolidated preverified install package; no credential values are read, printed, moved or written by P1; key material stays non-exportable.
- **Single UAC:** at most one elevation; Phase 0 read-only verifies package digest, source/target hashes, current ACLs/SDDLs, task XML/principals, Codex SHA, trust-store/pin before the first write; any mismatch aborts pre-write.
- **Blocking classification + fingerprint drift + freeze-before-review:** unknown classification/closure fails closed; repo/plugin-dist/installed/cache/bootstrap/trust-store drift is a blocker; review requires pre-review freeze subject + self-check binding and post-review subject recomputation.
- **Dispositions:** see `R-04..R-14-DISPOSITION.tsv`; forbidden/owner-boundary items are not laundered into residual acceptance.
