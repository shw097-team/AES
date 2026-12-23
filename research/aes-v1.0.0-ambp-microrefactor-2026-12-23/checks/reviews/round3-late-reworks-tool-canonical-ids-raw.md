# Fresh Independent Review — AES v1.0.0 AMBP (2026.12.23-r13)

## Verdict

**REWORK** — 1 blocking finding (`IR-BLOCK-001`). Core bundle/count/coverage checks otherwise PASS.

- **Reviewer context:** `FRESH_INDEPENDENT` (read-only; no repair)
- **Subject:** `deliverable/AMBP` at revision `2026.12.23-r13`, bundle created `2026-12-23T21:12:14+0800`
- **Bundle digest recomputed:** `dc3d83e0bed291fe93b405e235cb722d661ab7967e57b780e88aa87518dfed69` (matches `bundle.json`)
- **Content digest:** `53179397f97214863359ecd15a918ae292c5e0ebc52dc6839a09067ec2078c0a` (recomputed match)
- **Claim boundary:** `TEST_ENV_ONLY; LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED; host_authenticity_verified=false`
- **Review timestamp (UTC):** `2026-12-23T13:18:53.553375Z`

## Independent Python recomputation

### (a) Bundle exact payload, 6 member SHA, digest

Bundle directory contains exactly `bundle.json` plus the six declared members:

| Member | SHA-256 | Match |
|---|---|---|
| `packs/01-intent-outcomes.md` | `17a571afad535ea38410d77337fec527a9a86a33f36f44e39d26d221ce13d3da` | YES |
| `packs/02-domain-requirements.md` | `85ef5a3ee32d747fd02d3434601ee5f8182c8b0a7b6b6622aedad340c112738a` | YES |
| `packs/03-architecture-contracts.md` | `969a8648a8da81ff7ca663d1971039b7baa0f9bbb7ad239d835065de676ce16c` | YES |
| `packs/04-implementation-verification.md` | `708b11d29a249ce88ad9398e51def1224531ad3a2ecbe72c6fe64c3fc936c7f4` | YES |
| `dag.tsv` | `4af1db137266b23e06a8ff3f28f121d48e748c3f63a59084ed61a48d8e101323` | YES |
| `discovery.json` | `ed9149e07c72365430640a72f7157db4cc7c674d5bc85413492b3f8ff41a9e1e` | YES |

- Member SHA recomputation: **6/6 match**.
- `bundle_digest`: declared `dc3d83e0bed291fe93b405e235cb722d661ab7967e57b780e88aa87518dfed69`; independent canonical-JSON recomputation `dc3d83e0bed291fe93b405e235cb722d661ab7967e57b780e88aa87518dfed69` — **match**.
- `content_digest`: independent recomputation — **match** (`53179397f97214863359ecd15a918ae292c5e0ebc52dc6839a09067ec2078c0a`).
- `scope_state=OPEN`, `revision=2026.12.23-r13`, mission=`AES`.

### (b) Counts and r12 full-text preservation

- Requirements: **130** unique (`REQ-AES-001..130`).
- DAG: **208** unique (`T01..T208`); unknown dependencies **0**; topological traversal **208/208**; co-reachable to FINAL T208 **208/208**.
- Acceptance: **228** unique (`AC-AES-01..228`); all 228 have non-empty `requirement`, `expected`, `verification`.
- r12 baseline comparison against `snapshot-r12-round21/AMBP`:
  - 106 r12 requirements: **106/106 exact** (id + text).
  - 119 r12 DAG rows: **119/119 exact** (all fields).
  - 177 r12 AC: **177/177 exact** for id + expected; `acceptance/cases.tsv` additionally preserves r12 requirement/expected/verification **177/177 each**.
- `requirement_traceability`: **130 rows**, all non-empty `tasks`, `acceptance_cases`, `source_refs`; new 24 rows reconcile exactly with WORKSTREAMS mappings and AC sets.

### (c) Workstreams, gates, new-REQ coverage

- WORKSTREAMS rows: **89** = 78 workstreams + 11 gates.
- Families: `R0=18, E=12, K=12, BC=12, FDE=12, CORE=12, GATE=11` — exact.
- Gates: `G00..G09` + `FINAL` = **11**.
- New `REQ-AES-107..130`: **24/24 covered** by at least one workstream (minimum 12 workstream mappings); **24/24 have >=2 AC** (minimum 2, with 124/129/130 having 3).
- All workstream `required_reqs` tokens resolve to canonical requirements; all task IDs exist in DAG; workstream dependency cells equal DAG dependencies.

### (d) Toolchain

- `tool_count=229`, actual tools **229**, unique ids/names **229/229**.
- Dispositions: `ACTIVE_REQUIRED=88, JIT_ON_DEMAND=59, CANDIDATE_EVAL=44, SUPPORT_ONLY=18, REJECTED=17, NOT_APPLICABLE=3`.
- Mandatory toolchain: **8/8** (`openspec`, `mise`, `rea`, `zizmor`, `nodejs`, `python`, `pytest`, `git`), all **ACTIVE_REQUIRED**; no mandatory tool downgraded. All entries have the 11 structured fields, 30 ADR definitions close, 8 anti-patterns are `REJECTED`, 10 `not_covered` entries explicit.
- **BLOCKING anomaly:** 31 entries contain **42** non-canonical `required_by` tokens (bare numbers such as `114`, `120`, `128`). The duplicate column in `TOOL-COVERAGE.md` repeats them. The current checker uses `re.findall(r"REQ-AES-\d+", ...)`, so it silently ignores all 42 tokens and reports PASS. Canonical parsing loses 42 tool→requirement links across 17 requirements (e.g., REQ-AES-128 loses 10, REQ-AES-120 loses 5, REQ-AES-122 loses 4).

### (e) Honest boundaries and structural checks

- Master/README/blueprint consistently preserve: `TEST_ENV_ONLY`, `host_authenticity_verified=false`, `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`, CEE `DESCRIPTIVE_ONLY`, no v1 runtime/release claim.
- Source index: **354/354** files exist and SHA-256/size match; total bytes **10,753,261**.
- CR register: **20** unique rows (17 P0, 3 P1); all linked REQ/gate references valid, all rows have owner/closure/status.
- Self-check snapshot: **17/17 structural checks PASS, 0 blocking**, final-gate PASS in `checks/summary.json` at 13:15:26Z (subject digest `dc3d83e0bed291fe93b405e235cb722d661ab7967e57b780e88aa87518dfed69`). This review does not claim the self-checks are wrong about what they test; it identifies a contract/traceability defect outside their regex.

## Blocking finding

### IR-BLOCK-001 — Non-canonical `required_by` tokens in tool registry (P1)

**Affected files:** `deliverable/AMBP/TOOLCHAIN-REGISTRY.json`, `deliverable/AMBP/TOOL-COVERAGE.md`, `scripts/run_checks.py` (missed by current check), `checks/remediation-log.md` (inaccurate canonical-alignment statement).

**Examples:**
- `T-Codex-Native`: `REQ-AES-108,114,122` (tokens 114, 122 are bare)
- `T-AES`: `REQ-AES-108,115,117`
- `W-SBB`: `REQ-AES-111,120`
- `W-AMBP`: `REQ-AES-112,125`

**Impact:** Only 198/229 entries have fully canonical comma-separated `REQ-AES-NNN` references. A downstream parser or reverse-coverage query that uses canonical IDs misses 42 links for 17 requirements, including mandatory anti-degradation/privacy links (`REQ-AES-120`, `REQ-AES-128`). The check suite nevertheless returns PASS because its regex searches only for prefixed matches and never rejects remaining tokens.

**Required fix:** Normalize all 31 entries (42 tokens) in `TOOLCHAIN-REGISTRY.json` to `REQ-AES-NNN`, regenerate `TOOL-COVERAGE.md`, and tighten the check to split on commas and reject any token not matching the canonical pattern. Recompile/re-run and update the digest.

## Advisory findings

1. **IR-ADV-001 (P2):** `destructive-gap-tests` has 5 real bundle/compiler negative mutations, but 3 of its 8 labels (`drop-new-req`, `duplicate-task`, `dangling-dep`) are self-assertions over mutated Python lists rather than validator calls. Add real negative harness invocations.
2. **IR-ADV-002 (P2):** `checks/remediation-log.md` still stops at Loop 3 / pending review and was not appended after the 13:12Z recompile and 13:15Z SELF-CHECK-REPORT refresh. Append the final remediation/recompile record.

## ABAR 12-axis + Owner-axis disposition

- **PASS:** source authority/legal position; Owner intent; current state/RCA; scope non-shrink; requirements/acceptance bidirectional trace; architecture/sovereignty; security/honest boundary; implementation feasibility; testing/negative coverage (with IR-ADV-001); governance/convergence; delivery/rollback design; destructive-gap; source-reverse; regression; drift (with IR-ADV-002); coverage; single Owner; Native E2E autonomy (blueprint boundary only); unattended resume (contract boundary only); internal conflict; blocker linkage; governance weight; full non-shrink.
- **FAIL:** tool/SBB/TRC anti-degradation axis and owner tool-named anti-degradation axis, solely because of IR-BLOCK-001. Counts, dispositions, mandatory status, ADR closure, and anti-pattern rejection themselves pass.

## Boundary

This is a local, read-only, fresh-context structural/blueprint review. It is **not** a host-attested attestation, not a v1 runtime/release acceptance, and does not alter any artifact other than the two review files required by the task. `TEST_ENV_ONLY; LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED; host_authenticity_verified=false`.
