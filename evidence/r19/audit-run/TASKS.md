# TASKS — AES v1.1.0 Full-Stack Audit & Remediation

Status legend: `OPEN`, `IN_PROGRESS`, `BLOCKED`, `FIXED_UNTESTED`, `VERIFIED`, `HANDOFF`.

| ID | Phase | Owner lane | Depends | Deliverable / acceptance | Status |
|---|---|---|---|---|---|
| T01 | P0 | Main | — | Freeze baseline: repo HEAD/tree/status, artifact hashes, source/HANDOFF/RCA digests, raw logs | VERIFIED |
| T02 | P0 | Main | T01 | Create local marketplace and mount all four plugins via official Codex CLI; read back cache (v110 baseline then final v111) | VERIFIED |
| T03 | P1 | Subagent L1 (read-only) | T01 | Intent/IC-01..08 fidelity audit + false-green probes | VERIFIED |
| T04 | P1 | Subagent L2 (read-only) | T01 | Runtime/package/mount/installed-only/rollback audit | VERIFIED |
| T05 | P1 | Subagent L3 (read-only) | T01 | Destructive/portability/source-reverse audit | VERIFIED |
| T06 | P1 | Subagent L4 (read-only) | T01 | Requirements/governance/tools/docs/residual audit | VERIFIED |
| T07 | P1 | Main | T03–T06 | Deduplicate findings; produce register/RCA; classify blocking vs advisory | VERIFIED |
| T08 | P2 | Main | T02,T07 | Repair all blocking gaps in owner-correct additive branches, tests-first | VERIFIED |
| T09 | P2 | Main | T08 | Rebuild affected package/release/AMBP/docs/evidence additively; preserve history | VERIFIED |
| T10 | P3 | Main | T09 | Full regression: tests, validators, negative suite, installed E2E, gate, secret scan | VERIFIED |
| T11 | P3 | Fresh independent reviewer | T10 | Independent review `ACCEPT` with 0 blocking (`fresh-fsar-r19-audit-20261226-04`) | VERIFIED |
| T12 | P3 | Main | T11 | Commit/push, remote readback, closeout/handoff/delivery manifest | VERIFIED |
