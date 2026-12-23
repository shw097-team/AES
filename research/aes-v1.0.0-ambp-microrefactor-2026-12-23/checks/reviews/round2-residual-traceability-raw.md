# Independent Fresh Re-Review — AES v1.0.0 AMBP r13

- Subject: `C:/Projects/Agent_Workspace/AES_Workspace/research/aes-v1.0.0-ambp-microrefactor-2026-12-23`
- Reviewer context: fresh independent, read-only, no repair
- Verdict: **REJECT**
- Re-computed bundle digest: `42725f7aded8b5cdab8e5cb63cb56d18ae818240b1c27a593097c3598d408af6` (matches)
- Re-computed content digest: `53179397f97214863359ecd15a918ae292c5e0ebc52dc6839a09067ec2078c0a` (matches)
- Claim boundary: `TEST_ENV_ONLY; LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`

## Verdict

**REJECT** — 1 residual blocking finding (`IR-B-03-RESIDUAL`). The earlier `IR-B-01` and structural `IR-B-02` findings are closed. `IR-B-03` is not fully closed because 106/130 traceability rows cite a source path that does not exist.

## Blocking finding

### IR-B-03-RESIDUAL — legacy traceability source path is dangling

- Locations: `deliverable/AMBP/sources.json#requirement_traceability` rows `REQ-AES-001`..`REQ-AES-106`; `deliverable/AMBP/TRACEABILITY.tsv` first 106 data rows; `deliverable/AMBP/TRACEABILITY.md`; `scripts/build_ambp.py:371-394`.
- Evidence: independent Python file-existence checks from the subject root, `deliverable/AMBP`, and workspace root returned **NO_MATCH** for `AES/AMBP/r7-r12/BLUEPRINT-TRACEABILITY.tsv`. All 106 legacy rows contain the same `source_refs` string:
  `AES/AMBP/r7-r12/BLUEPRINT-TRACEABILITY.tsv; AES/AMBP/acceptance/cases.tsv`.
- The workspace has six separate files `AES/AMBP/r7/BLUEPRINT-TRACEABILITY.tsv`, `r8/...`, `r9/...`, `r10/...`, `r11/...`, `r12/...`; there is no `r7-r12` file or directory. Only the companion `AES/AMBP/acceptance/cases.tsv` resolves.
- Impact: the source end of the claimed 130-REQ bidirectional trace cannot be resolved from the cited artifact for 106 requirements. Existing tasks and AC IDs are valid, but source validity fails for those rows.
- Required repair: cite the actual existing revision trace paths (or create a real aggregate trace artifact inside the subject), regenerate, and rerun full-universe trace validation.

## Independent checks completed

### 1. DAG closure — PASS (IR-B-01 closed)

- 208 nodes / 208 unique; 0 unknown dependencies; acyclic; topological visit 208/208.
- Roots exactly `T01, T13, T19, T28, T120, T121, T122` (the r12 roots plus T120/T121/T122).
- Coreachability to FINAL `T208`: **208/208**; forward reachability from roots: **208/208**.
- T120/T121/T122 are roots; T123 depends on T120,T121,T122; all R0 tasks T123..T137 have in-graph dependencies.
- E01 `T138` depends on `T205` (G07).
- G08 `T206` depends on `T205` and `T149` (E12).
- All legacy r12, E, K, BC, FDE, CORE and gate tasks are ancestors of T208.

### 2. Requirements / DAG / AC / source traceability — PARTIAL, residual blocking above

- 130 requirements / 130 unique; 130 traceability rows / 130 unique; `TRACEABILITY.tsv` matches `sources.json` row-for-row.
- 0 rows missing task/AC/source components; all referenced task IDs (208-task universe) and AC IDs (228-AC universe) are valid.
- 228 AC / 228 unique; 0 missing `requirement`; 0 missing `verification`; all 228 requirement fields reference valid `REQ-AES-NNN` IDs.
- AC backreferences: 0 ACs missing from their requirement trace row; 0 trace-listed ACs failing to reference that requirement.
- r12 preservation: 106 requirements and 119 DAG rows are exact prefixes; all 177 baseline acceptance objects preserve all four core fields (`id`, `requirement`, `expected`, `verification`) with **0 field differences**.
- Source resolution defect: all 106 legacy trace rows cite nonexistent `AES/AMBP/r7-r12/BLUEPRINT-TRACEABILITY.tsv` (see blocking finding).

### 3. Tools / ADR / mandatory anti-degradation — PASS structurally (IR-B-02 closed)

- 229 tools / 229 unique IDs / 229 unique names.
- All 229 entries have non-empty `probe`, `probe_receipt`, `authorization`, `rollback`, `version_pin`, `sha256`, `license`, `consumer_receipt`, `trigger`, `expiry`, `source_refs` (missing counts all 0).
- 30 ADR definitions, exact `ADR-01..ADR-30`; every definition has rule, disallowed substitutions, enforcement point and source refs; all tool ADR references resolve; all 30 definitions are referenced; 0 undefined ADR references.
- Mandatory toolchain is 8/8 `ACTIVE_REQUIRED`: OpenSpec, mise, REA, zizmor, Node.js, Python, pytest, Git; 0 downgraded.
- Advisory: 191/229 tools use uniform `PENDING_*` / requirement markers in TRC fields and 38 are `NOT_APPLICABLE`; `TOOL-COVERAGE.md` honestly states v1 receipts are pending/absent, so this is not a false qualification claim, but these are schema placeholders rather than actual receipts.

### 4. Bundle — PASS

- Exact 6 members: 4 PACKs, `dag.tsv`, `discovery.json`.
- All 6 member SHA-256 values match; `dag.tsv` is byte-identical to deliverable `dag.tsv`.
- Recomputed `bundle_digest` and `content_digest` both match declarations.
- `checks/summary.json` reports structural checks passing; `final-gate.json` remains `FAIL_CLOSED` pending independent review and is not treated as a defect.

## Advisory findings

1. **IR-R2-A-01 (P3):** TRC fields are structurally present but 191 active entries carry uniform pending placeholders rather than actual probe/authorization/rollback/hash/license/consumer receipts. Honest boundary wording in `TOOL-COVERAGE.md` prevents this from being a false claim, but it cannot be cited as qualified+consumed evidence.
2. **IR-R2-A-02 (P3):** 31/229 tools mix canonical and short REQ tokens in `required_by` (e.g. `REQ-AES-108,114,122`; 42 unprefixed numeric tokens). Normalize all IDs to `REQ-AES-NNN`.
