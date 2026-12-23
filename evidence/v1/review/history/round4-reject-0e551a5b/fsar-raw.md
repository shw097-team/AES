# Fresh Independent FSAR Raw — AES v1.0.0 / AMBP 2026.12.23-r14

- Reviewer context: `fresh-fsar-r14-v1-final-2026-12-24`
- Maker context: `main-aes-v1`
- Repo: `C:\Projects\Agent_Workspace\AES_Workspace\AES`
- Review role: independent FSAR, read-only/no-repair/no-terminal, write scope limited to this raw file and `reviewer-output.json`.
- Claim ceiling: `TEST_ENV_ONLY`; `host_authenticity_verified=false`; `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`; CEE `DESCRIPTIVE_ONLY`; external evaluation/J5/license remain non-blocking optional.
- Independent verdict: **REJECT** — one blocking code defect reproduced against canonical inputs.

## 1. Recomputed trust identities

Commands ran with `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1`, `PYTHONPATH=AES\src`.

```python
from pathlib import Path
from aes import full_scope
root = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\AES")
print(full_scope._subject_from_root(root))
```

Observed:
- `subject_digest` = `0e551a5bd3fe8e52ab7e17e7b88d1b01046d0199209a52ef20d4beb17de0fd06` (325 subject files). Matches the Main-referenced expected digest.
- Cross-check `scripts/full_scope_gate.py::subject_digest(root)` returned the same `0e551a5b...fd06`, 325 files.
- `plan_digest` = sha256 bytes of `AMBP/sources.json` = `4c43ee634f0f9babfef81de5518892c8ca9f230bc42274365c6e3a7a5c328b96`.
- `scope_digest` = `b5c7b5894be9470d624d41e133d5c66302dba5b6b86b0cfce6b64adef8bccc1a`.
- `oracle_digest` = `full_scope.oracle_digest(json.loads(AMBP/full_scope/oracle-lock.json))` = `45ddf0b75f57eada7da5201ee2daeff3bef3e4e6ba48739cbe23861a7f57ad3f` (file bytes sha256 `9a011866edc239ea96260fb30a934d9687c535c2b01bd3d1c8dff71be499f3d9`).
- No `__pycache__` directory or `.pyc/.pyo` file was found under the repo root.

## 2. Scope, AMBP, full-scope canonical inputs, and lineage

- `scope_v1.validate_scope_counts(AMBP)` returned `ok: true`, `errors: []`, counts exactly:
  `requirements=130`, `dag=208`, `acceptance=228`, `workstream_rows=89`, `named_workstreams=78`, `gates=11`, `tools=229`, `cr=20`, `adr=30`.
- Cross-file counts: `AMBP/sources.json` requirements 130, dag 208, acceptance_cases 228, requirement_traceability 130; `AMBP/dag.tsv` 208 rows, `AMBP/TRACEABILITY.tsv` 130 rows, `AMBP/WORKSTREAMS.tsv` 89 rows, `AMBP/acceptance/cases.tsv` 228 rows; `AMBP/r14/sources.json` equals canonical `AMBP/sources.json`.
- Workstream families: R0 18, E 12, K 12, BC 12, FDE 12, CORE 12, GATE 11; no workstream references an unknown DAG task.
- 228/228 acceptance rows have status `PASS_TESTED` or `DOC_CONTRACT_TESTED`; source-reverse audit recomputation verified 130 requirements, 130 trace rows, 208 covered tasks, 228 cases, 0 unresolved file refs.
- Bundle validation (`compiler_v1.validate_bundle_v1`): `ok: true`, bundle digest `3bfb9bf05124b225904afa37799c16b7329733fbdec2563c053c5d0099d4dde4`, content digest `911fe03d0b23c23d9cd2c82988c2a55271b7d5ebfa61f7045c88b5c665407b39`, 6 members, 208 DAG tasks, scope_state `OPEN`.
- `AMBP/full_scope_spec.json` reconstruction using the `full_scope_gate.py` build transform produced objects exactly equal (`==`) to `AMBP/full_scope/scope.json` and `AMBP/full_scope/oracle-lock.json`; `validate_scope_contract` and `validate_oracle_lock` returned `[]`.
- Revision/authority: `scope_revision=13` (spec and scope), `committed_outcome_count=130`, 24 active REQUIRED outcomes for REQ-AES-107..130 plus 106 inherited outcomes; sources sha matches spec/scope; owner authority `AMBP/OWNER-AUTHORIZATION-2026-12-23-r14-construction.md` sha `776df041...69e8` matches spec/scope; cases sha `f0121e59...ff3f`.
- Parent baseline `evidence/r14/full-scope/parent-scope-baseline.json`: revision 12, digest `317968a9...b60bf` matching `scope.parent_scope_digest`; `check_scope_preservation(parent, scope, root=root)` returned `ok: true`, `checked: 14`; revision increment 12→13; oracle baseline comparison `ok: true`, no downgrades.
- Inherited lineage: 106 outcomes mapped as r10 72 (`REQ-AES-001..072`), r11 20 (`073..092`), r12 14 (`093..106`); `scope_v1.verify_lineage(AMBP/r12/history/sources.json, AMBP/sources.json)` returned `ok: true`, r12 106 REQ/119 DAG/177 AC, r14 130 REQ, additive IDs `REQ-AES-107..130`. All `parent_evidence_ref` files exist (`evidence/r10/SELF-CHECK.json`, `evidence/r11/full-scope/acceptance-result.json`, `evidence/r12/full-scope/acceptance-result.json`).
- `src/aes/full_scope.py` inspected around the fixes: separate r10/r11/r12 parent specs, r10/r11 evidence existence checks without misapplying r12 scope digest, r12 parent scope-digest check, and `parent_scope_rev_ok` allowing scope_revision 13 to supersede the r13 baseline line only when parent preservation is valid.
- Current stale ledger evaluation (`full_scope.evaluate_execution(..., require_review=False)`) returned only:
  `PLAN_REVISION_SCOPE_MISMATCH` (stale ledger/binding plan_revision 14 vs scope 13), `SUBJECT_TREE_DIGEST_MISMATCH` (stale subject), and anchor mismatch errors (`ANCHOR_CANDIDATE_MISMATCH`, `ANCHOR_PLUGIN_TREE_MISMATCH`, `ANCHOR_RELEASE_MISMATCH`, `ANCHOR_EVIDENCE_MISMATCH:evidence/v1/security/secret-scan.json`, TCB mismatches for `scripts/full_scope_gate.py`, `src/aes/full_scope.py`, `src/aes/tools_v1.py`, `src/aes/v1_audit.py`). No scope/spec/preservation/inheritance errors were emitted. This matches the brief's expected pre-review stale-ledger condition.

## 3. BLOCKING FINDING BF-01 — `oirp_v1.delta_impact` corrupts task/case impact on canonical string traceability

Location:
- `src/aes/oirp_v1.py:174-180` iterates `row.get("tasks")` and `row.get("acceptance_cases")` directly.
- Canonical `AMBP/sources.json` stores these fields as comma-separated strings. Python iterates a string character-by-character, so affected task IDs and case IDs become single characters instead of IDs.
- `src/aes/compiler_v1.py:190-218` calls this function for `REVISE`, `DELTA`, and `RCA_REBUILD` compile-path receipts on `AMBP/sources.json`.

Direct reproducible probe against canonical sources:

```python
from aes import oirp_v1, compiler_v1
import json
src = json.loads(open("AMBP/sources.json", encoding="utf-8").read())
impact = oirp_v1.delta_impact(src, {"requirement_ids": ["REQ-AES-107"]})
print(impact["affected_tasks"][:25], impact["affected_cases"][:25])
```

Observed:
- `affected_tasks` = `[',', '0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'T']` (12 character elements).
- `affected_cases` = `[',', '-', '1', '7', '8', '9', 'A', 'C', 'E', 'S']` (10 character elements).
- `REQ-AES-107` canonical trace row has `tasks = "T121,T150,T151,T152,T153,T154,T155,T156,T157,T158,T159,T160,T161,T208"` and `acceptance_cases = "AC-AES-178,AC-AES-179"`; sources ACs for that requirement are `AC-AES-178`, `AC-AES-179`. None of the real task/case IDs appear in the result.
- `compiler_v1.compile_path_receipt(AMBP/bundle, route="NATIVE_DIRECT", compile_path="REVISE"|"DELTA"|"RCA_REBUILD", change={"requirement_ids":["REQ-AES-107"]})` returned `ok: true` while emitting the same corrupted `delta_impact.affected_tasks/affected_cases` for all three paths.

Why existing tests missed it:
- `v1/tests/test_req_109_positive.py` calls `delta_impact` with a synthetic `requirement_traceability: []` and only asserts an added requirement's `requires_recompile`/`affected_requirements`.
- `v1/tests/test_req_112_positive.py` only asserts `r["delta_impact"]["affected_requirements"]` is truthy; it does not assert affected task/case IDs.

Impact: violates `REQ-AES-109` (Delta Revision provenance/impact) and `REQ-AES-112` (requirement↔DAG↔acceptance affected cases/tasks). A real delta revision on the canonical AMBP produces invalid impact lists and cannot drive correct recompile/rerun scope.

Required repair (by Main, not reviewer): normalize `tasks`/`acceptance_cases` (and list aliases) by splitting comma/semicolon strings before adding IDs; add a regression using the real canonical `AMBP/sources.json` row and assert real task/case IDs (plus dependency propagation). Rebuild affected evidence/digests after repair.

## 4. Other prior-blocker checks

- **Audits bound to current subject**: independently called every `v1_audit.AUDIT_FUNCTIONS[name]` in memory and rebuilt the receipt including current binding/digest. All 13 recomputed objects were byte-identical (`==`) to stored `evidence/v1/audits/*.json`; all `ok: true`, 0 blocking; summary digest valid and bound to `0e551a5b...` / `4c43ee63...` / `45ddf0b7...`. Stored `final-gate.json` currently fails if recomputed because `evidence/v1/review/review.json` is a stale prior-round receipt (`REVIEW_SUBJECT_MISMATCH`) — expected pre-finalization staleness per brief.
- **CR-V1-01..20**: `AMBP/governance/CR-REGISTER.tsv` 20/20 `CLOSED_V1_LOCAL_TESTED`, all `OWNER_DECISION_RECORDED`, owner ref `AMBP/OWNER-AUTHORIZATION-2026-12-23-v1-loop.md` exists, all closure evidence refs exist; `evidence/v1/cr-closure/CR-CLOSURE.json` status `ALL_20_CR_CLOSED_LOCAL_TESTED`, 20 entries; `governance_v1.validate_cr_register` and blocker-linkage recompute pass.
- **Plan revision invalidation**: source inspection of `plan_registry.revise_plan` plus a temp-dir probe changing only `t2` produced `invalidated=['t2']`, `unaffected=['t1']`, `carried_forward_results=1`, `invalidated_results=1`, `applied_effects_preserved=1`, policy `EARLIEST_AFFECTED_STAGE_CLOSURE`; DB showed `t1` original `DONE` plus rev-2 `CARRIED_FORWARD` row with lineage metadata/result digest, `t2` old row `REVISION_INVALIDATED`, `eff-...` remained `APPLIED`, reviewer and acceptance rows became `STALE`.
- **Prefab real replay + strict consumer provenance**: `prefab_v1._validate_replays` executes the workload for positive cases and executes negative cases expecting rejection; `_validate_consumer` enforces prefab kind/id/version/digest, non-empty effect, protocol, receipt digest, valid non-self consumer allowlist (`fde_assure`/`fde_execute`/`fde_deliver`), `executed=true`, matching consumer/task, actual workload output equality, and input/output digests. `v1/tests/test_req_119_*` passed. Forged/unknown/non-executed receipt probes are covered in the negative test.
- **Added requirement delta**: probe `delta_impact(src, {"added_requirements":["REQ-AES-131"]})` returned `requires_recompile=True`, affected requirement `REQ-AES-131`, `unmapped_added_requirements=['REQ-AES-131']`; empty change returned `False`. This fix is present, but canonical existing-requirement impact remains broken as BF-01.
- **Tool evidence reconciliation**: `evidence/v1/tools/tool-coverage-receipt.json` recomputes to `mandatory_qualified_consumed=8`, `mandatory_qualified_consumed_display='8/8'`, `mandatory_status_note='QUALIFIED_ACTIVE_CONSUMED: live r14 toolchain receipts (8/8)'`, `verified_claim=false`, 820 inventory placeholders not counted as verified, 30 ADR bound to all 229 tools. Independently inspected `core/toolchains/r14-toolchain.json` (8 obligations/realizations, errors=[]), all 8 probe/consumer receipt files, SHA-256 of `r14-toolchain.json` = `0864f0aa...c45d6`, and each row's tool_id/pin/exit/input/output digest correspondence; all match. AMBP registry PENDING fields remain inventory-only, not receipts.
- **Docs**: searched `README.md`, `AGENTS.md`, `RELEASE-v1.0.0.md`, `HANDOFF.md`, `AMBP/README.md`, `AMBP/IMPLEMENTATION-ENTRY.md`, `AMBP/TRACEABILITY.md`, `AMBP/TOOL-COVERAGE.md`, `AMBP/MASTER-BLUEPRINT.md`, `CR-REGISTER.md` for `CANDIDATE|UNIMPLEMENTED|PLANNED|HOLD|PENDING|TODO|TBD|NOT_RUN|STALE|MVP`. No blocking stale/unimplemented/planned/HOLD claim for a required capability was found. Hits are intentional registry `CANDIDATE_EVAL` rows, anti-pattern `REJECTED` rows, or explicit honesty boundaries; docs point fresh review/acceptance to receipts. Previous AF-01/AF-02 doc/tool drift is fixed.

## 5. v1 runtime modules and security/claims

- AST inspection confirmed real code (no `NotImplemented`/TODO stubs) in all requested modules: `binding_v1`, `oirp_v1`, `stages_v1`, `compiler_v1`, `jit_v1`, `prefab_v1`, `cee_v1`, `knowledge_v1`, `tools_v1`, `sbb_v1`, `governance_v1`, `fde_v1`, `host_v1`, `security_v1`, `evidence_v1`, `scope_v1`, `delivery_v1`, `v1_audit`, plus core `round_guard`, `orchestrator`, `plan_registry`, `trust_anchors`, `full_scope`. BF-01 is a real-behavior defect in `oirp_v1` despite other functions being substantive.
- `security_v1.scan_files(ROOT)` in-memory scan: 1291 files, 0 findings; stored `evidence/v1/security/secret-scan.json` (`AES_SECRET_SCAN`) says 1290 files (script's UTF-8-readable count differs by one), `findings: []`, `exact_token_check: CHECKED`, 0 findings. No credential/token leakage found. A tracked nested stray file `AES/evidence/v1/security/secret-scan.json` exists (hygiene advisory).
- Claim ceilings verified in runtime/evidence/config: profile `claim_ceiling`/`full_scope` `TEST_ENV_ONLY`, `host_authenticity_verified=false`, `cee_claim=DESCRIPTIVE_ONLY`, nonblocking list exactly `OWNER_WORK_LICENSE_SELECTION`, `EXTERNAL_INDEPENDENT_EVALUATION`, `J5_HOST_SIGNATURE`; no external eval/J5/license treated as blocking.
- `binding_v1.check_live_bindings(ROOT, ROOT.parent, require_release_zip=True)` returned `ok: true`, errors `[]`; AES version/profile/lock/revision `1.0.0`/r14, three plugins declared/dist/archive versions consistent, Release sha `71c8aa68...`.

## 6. Tests actually run

1) Requested v1 subset (environment `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1`, `PYTHONPATH=AES\src`):

```text
python -B -m pytest -o addopts='' -q -p no:cacheprovider v1/tests --ignore=v1/tests/test_req_130_positive.py --ignore=v1/tests/test_ambp_v1_final_audit.py
```

Result: **51 passed in 8.12s**. The two ignored tests are post-review-dependent (`test_req_130_positive` runs audits/checker writes/final gate; final-audit reads final-gate/review/remote readback). No other v1 test was excluded.

2) Bounded/full legacy suite was also executed before the interruption instruction:

```text
python -B -m pytest -o addopts='' -q -p no:cacheprovider tests
```

Result: **267 passed, 3 skipped, 9 failed in 82.87s**. The 9 failures were all post-review/pre-finalization dependent, not source-behavior failures:
- `test_r10_loop_audit_integrated` and `test_r10_loop_audit_fail_closed` expect missing `evidence/r14/loop-audit.json` (post-review output).
- `test_r10_dop_and_no_hold`, `test_loop_audit_is_structural_only`, and four r12 anchor tests fail on the intentionally stale r14 external anchor (subject/pin mismatch) and missing final loop audit/evidence.
- `test_ci_workflow_and_readback_contract` fails on stale `DELIVERY-MANIFEST.json` hashes (63 rows differ from current tree; manifest must be rebuilt after finalization).

No code/test defects beyond BF-01 were inferred from these expected failures.

## 7. Release/package/install/LKG/trust-anchor

- `release/aes-1.0.0-plugin.zip`: 830,696 bytes, sha `71c8aa68b217ef7d2fdd5b4e9bab0c9aadd9393f1b86b7d36bbcc668fea8d77b`, exact match to root `core/release-pin.json`; 149 zip members exactly equal `plugin-dist/aes` tree byte-for-byte (tree digest `5049f376836f61993f680afbac000a8e9a61f903670be5d418d5c3c84358cc53`).
- GPT upgrade dir: 4 ZIPs + README + SHA256SUMS; all 5 SHA256SUMS entries match; AES zip matches release zip; PA compiler/FDE/CKRS zips match their source release archives. PA/FDE/CKRS dist-vs-zip content checks are consistent (CKRS uses root-level archive paths vs dist, content equal).
- `delivery_v1` inspection: archive path traversal/drive/`..` guards, version match, temp extraction, install receipt/readback hashes, LKG move/rollback, entrypoint `version` check. Existing receipts: install-readback verify initial/rollback/final all `ok:true` (149/83/149 files; versions 1.0.0/0.11.0/1.0.0), rollback receipt says rolled back to 0.11.0, install-probe records install 0.11.0 → install 1.0.0 → rollback → reinstall. Research `delivery/install-root` contains installed/installed.lkg/rolled-back state.
- `build_anchor_v1.py` inspected: builds TCB from all `src/aes/*.py` + `scripts/full_scope_gate.py` + `scripts/secret_scan.py`, pins contract/candidate/release/ledger/raw/evidence/snapshot/review, writes external `trust-store/r14-anchor.json`. Current anchor is prior-round/stale (`candidate=971df84a...`, reviewer `fresh-fsar-r14-v1-round3`) and must be rebuilt after this review; expected pre-finalization. Advisory: builder silently omits explicit evidence paths that do not exist instead of failing nonzero, so missing non-raw evidence pins could be missed by a future run; finalization should run only after all listed outputs exist and verify the resulting anchor.

## 8. Advisory findings (non-blocking, expected or hygiene only)

- **AF-01 (expected post-review staleness)**: `DELIVERY-MANIFEST.json` currently has 63 hash/size mismatches against the live tree (including docs, release-pin, audits, capability evidence, and review files); `evidence/v1/delivery/manifest-verify.json` still reports 1316/1316. `DELIVERY-MANIFEST` includes `evidence/v1/review/fsar-raw.md` and `reviewer-output.json`, so it necessarily must be rebuilt after this review. Also stale/missing pre-finalization outputs: `trust-store/r14-anchor.json`, `evidence/v1/review/review.json`, `evidence/v1/audits/final-gate.json`, `evidence/r14/loop-audit.json`, full-scope ledger/binding/acceptance/E2E/remote readback.
- **AF-02 (package metadata hygiene)**: `plugin-dist/aes/runtime/core/release-pin.json` contains prior pin sha `d8d56105...fa6b` / 830691 bytes while root `core/release-pin.json` and the packaged zip are `71c8aa68...d77b` / 830696 bytes. The zip matches plugin-dist byte-for-byte, so this is an internal stale metadata copy caused by build copy-before-write order; nevertheless it does not match root metadata and should be corrected/omitted from the bundled runtime in a future package build.
- **AF-03 (validator hardening)**: `tools_v1.qualified_realizations` validates r14-toolchain JSON fields but does not open/hash the referenced probe/consumer receipt files; current independent checks confirmed the 8 referenced files exist and match, so the current 8/8 claim is truthful, but a future forged toolchain JSON could pass coverage unless receipt files are cross-verified.
- **AF-04 (hygiene)**: tracked nested duplicate `AES/evidence/v1/security/secret-scan.json` exists inside the repo and contributes to the subject tree.
- **AF-05 (post-review test dependencies)**: `v1/tests/test_req_130_positive.py` and `v1/tests/test_ambp_v1_final_audit.py` depend on Main's post-review artifacts and were not used to judge current correctness.

## 9. Conclusion

Verdict remains **REJECT** solely due to blocking finding **BF-01**. All other mandatory areas checked here (identity/digests, no-scope-shrink, bundle/full-scope canonical alignment, r10/r11/r12 lineage, audit bindings, CR closure, plan invalidation, prefab replay/provenance, tool evidence reconciliation, docs, security/claims, release/package/install-LKG mechanics, v1 test subset) passed or are explicitly expected pre-finalization states/advisories. The blocking defect is a real code bug, reproducible from the canonical repo with no repair authority exercised by this reviewer.

Claim boundary: `TEST_ENV_ONLY`; `host_authenticity_verified=false`; `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`; optional external evaluation/J5/license non-blocking.
