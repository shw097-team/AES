# Independent Review — Round 2 — AES Owner Policy Pack v0.2

Reviewer lane: `research/aes-owner-policy-pack-2026-12-26/lanes/REVIEWER-R2`  
Date: 2026-12-26 (Asia/Taipei) | Fresh context, read-only | `TEST_ENV_ONLY` | `host_authenticity_verified=false`  
Subject: `deliverables/aes-owner-policy-pack-2026-12-26` (16 files)  
Reviewed digest: `715fc6db455a128b881d06176930fd6823b2e0a78b7eb5a56f78e4cf753c7c3a`

## Verdict: REJECT — 2 blocking, 1 advisory

Round-1 B-01 and advisories A-01 through A-05 are substantively remediated, but the revised subject still contains a stale test count in three current files (including the canonical report) and a conflict-ID cross-reference mismatch between lane JSON and prose. Both are factual/evidence-consistency defects, not style suggestions.

## Checks run and actual results

### A. Subject integrity and JSON — PASS
- Recomputed SHA-256 and byte size for **16/16** files in `SUBJECT.json`: all match. Recomputed aggregate = `715fc6db455a128b881d06176930fd6823b2e0a78b7eb5a56f78e4cf753c7c3a`, exactly matching `subject_digest`. Deliverable dir contains these 16 files plus `SUBJECT.json`; no extra unlisted file.
- Parsed **24/24** JSON files in deliverable + run dir (excluding this lane): 0 parse errors. Deliverable `research-report.md` and run-dir copy are byte-identical (`ce7ceeae…955d40`, 58,944 bytes).
- No stale content hashes: policy `654e712d…9eba5`, schema `5dccf533…639a`, PDP `23226890…18cb3`, chain head `f5da6baa…42bae`. Old `a4c62592` and `80ef81e1` are absent; old head `6467d7c0` occurs only in historical round-1 `lanes/REVIEWER`. Stale `35` test counts are the exception reported as B-01.

### B. Schema closure and validation — PASS
- `jsonschema` 4.26.0 Draft 2020-12 `check_schema` OK; `policy_pack.v0.2.draft.json` validates with **0 errors**.
- All **30/30** explicit `type:"object"` schema nodes have `additionalProperties:false`.
- All **31/31** nested paths enumerated by the author's test (`nested_paths`) reject an injected unknown key.
- Exhaustive instance-path probe: **162/162** dict object instances in the policy reject an unknown key (0 accepted).
- `pdp_reference.validate_policy` constant alignment: **11/11** checked sets match schema (`VERDICTS`, `EXCEPTION_CLASSES`, scope/reversibility/externality/evidence enums, `FACTS_REQUIRED`, `_POLICY_KEYS`, `_CLASS_REQUIRED`, `_CLASS_OPTIONAL`, `_FORBID_REQUIRED`). Docstring no longer overclaims full recursive validation.

### C. Prototype and stored receipts — PASS
- From `prototype/` with `PYTHONDONTWRITEBYTECODE=1`: `python -B -m unittest discover -s tests -t .` → **Ran 38 tests in 0.558s / OK**, exit 0; **0 `__pycache__`** before/after. Stored log also records 38 tests / OK.
- Read-only re-verification of stored 10 receipts: `verify_chain = {ok:true, errors:[], count:10, head:f5da6baa032ad4e3bd97ae7a3db1e76a6999146cd47e8fc9ece9f34823142bae}`. Recomputed counts **AUTO 4 / FORBID 2 / ESCALATE 4**; `owner_facing` **3** (`unclassified_new_action`, `public_release_request`, `intent_conflict`); exception classes 3 seen. All **10/10** replays match; `replay_all_match=true`.
- Receipt input hashes **4/4** match actual files: policy `654e712d…9eba5`, schema `5dccf533…639a`, PDP `23226890…18cb3`, tests `52b7fc79…e226`. `policy_digest` equals raw policy file SHA-256. Negative checks all true (tamper, unknown field, missing fact).
- Budget hardening tests reject non-numeric/negative/bool/unknown-shape values as `R-ESC-FACTS-INCOMPLETE` internal fail-closed holds; `run_prototype.py` docstring names the actual `evidence/prototype-receipt.json` path.

### D. Canonical JSON vs MD/report — PASS
- Canonical fields match prose: `status=AI_ADOPTED_DEFAULT_DRAFT_NOT_ADMITTED`, `effective=false`; classes **14 = 11 AUTO / 3 ESCALATE**; forbid rules **14**; terminology entries **18**; exception classes **4**; all budget `hard_caps` **null**; calibration pending.
- Round-1 B-01 fixed on all surfaces: `amendment.silence_is_consent=false`; `limited_pre_delegation` enabled with exact scope, 8 conditions, `owner_notice=BATCH_DIGEST_ONLY`, `revocable_by_owner=true`; `classes.RELAX.silence_is_consent=false`; `requires_owner_visible_plain_language_approval=HIGH_IMPACT_ONLY`; four high-impact triggers; `pre_delegated_subset`. Same semantics appear in `POLICY_PACK_DRAFT.md` §7/§10 and report §6.1 item 7 / §9 row 5.
- Versioning label is consistently `authority-monotonic-policy-semver` (JSON, schema, MD, report, L4). `break-glass` carries the “不得繞 forbid／硬上限” caveat.

### E. Status honesty, boundaries, Owner summary — PASS
- No affirmative overclaim found that the pack is effective/admitted/ratified, r21 is admitted, D2–D6 are decided, runtime was modified, a host hook exists/enforces, Cedar/OPA were tested locally, or thresholds were verified. Every hit is a negation, caveat, or test mutation.
- `TEST_ENV_ONLY`, `host_authenticity_verified=false`, draft/not-admitted/prototype-not-runtime labels are present in JSON, schema, report, draft MD, receipt, claims. `OWNER_SUMMARY.md` and `INTEGRATION_MAP.md` state draft/proposed/not implemented boundaries even where they omit the literal flags.
- Five content-layer items remain AI-adopted defaults, not questions. `OWNER_SUMMARY.md` explicitly has no todo list or multiple-choice questions.

### F. Lane evidence and run completeness — PASS on counts/anchors; FAIL on conflict IDs (B-02)
- L1 anchors verified directly in AES 1.1.2: `orchestrator.py:597-708` (`ALLOW/DENY` at `:669`, `inputs_digest` `:670-676`, receipt insert `:701-707`), `jit_v1.py:277,295,296,749-750`, `aes-joint.json:68-70` (`tasks_max=12`, `wall_seconds_max=3600`), `authority.md:11-12`. `policy_ref` = 5 token occurrences (4 lines) all in `jit_v1.py`; `policy_digest` = 0 hits in `src`+`scripts`. Git: AES `037a5614…64bd`, AES-CKRS `b6f53da9…3414`, PA `fa3b4639…fe2`; all `status --porcelain` empty. r21 candidate status = `AMBP_R21_CANDIDATE_NOT_ADMITTED`, admitted=false.
- L2 counts match: **29 WP → 25 EXTEND / 4 KEEP**; **16 conflicts**; `rule_catalogue=16`, `upgrades=14`, `handoff_constraints=12`, `d_reconciliation=6`, `owner_decision_required=true` = 17. However, conflict IDs do not match between `mapping.json` and prose (B-02).
- L3: `sources.json` = **62 contiguous S01–S62**, unique HTTPS URLs, copied exactly into `SOURCES.json` (`external_count=62`). Flags: 41 in-window=true, 13 false, 8 unknown. Quota limitation is disclosed at `L3-external/REPORT.md:7-10,74` and report §1.2/§13.
- Round-1 A-03/A-04: obsolete `OWNER_DECISION_CARD.md`, `REMOTE_READBACK.json`, `prototype/receipt.json` references are gone; `FORMAL-BASIS.json:41-48,51-59` is valid; S27 wording cites 1,608 scheduled / 1,571 valid runs; report §13 item 9 discloses report-audit warnings (`LOCATOR_COUNT_BELOW_MIN`, `SOURCE_COVERAGE_BELOW_MIN`, `SOURCE_SCAN_INCOMPLETE`).
- Completeness: GOAL/PLAN/TASKS, control DAG (T00–T11 DONE; T12/T13 PENDING), JIT orchestration state, toolchain/snapshot evidence, lanes L1–L4, 29-WP/HANDOFF reconciliation, D1–D6 reconciliation, three-factor JIT (`WP-JH-01`, `WP-JF-01`, `WP-JS-01`), 14 policy WPs (`PROPOSED_NOT_IMPLEMENTED`, `owner_decision_required=false`), and post-cutoff external research are present. T12 review and T13 push/readback/closeout are still pending as expected at review time.

### G. Security / hygiene — PASS
- Scanned **47** text files across deliverable + run dir (excluding this lane) without opening any credential file. **0** actual credential matches for `github_pat_`, `ghp_`/`gho_` etc., `sk-`, `AKIA`, private-key block, URL userinfo, or credential-folder path. The only hits for `GITHUB-REPO_SHW097`/`API KEY` are the scan-pattern source in `control/secret_scan.py` and historical reviewer prose; the known benign Chinese phrase “API key” is in `lanes/L4-owner-policy/decision_classes.draft.json`.

## Blocking

**B-01 — Stale “35 tests” count remains in three current files, including the canonical report.**
- Evidence: `deliverables/aes-owner-policy-pack-2026-12-26/research-report.md:338` says “固定場景鏈與 **35 測試**”; the same file line 23 and line 216 say 38. `deliverables/aes-owner-policy-pack-2026-12-26/UPGRADE_BACKLOG.json:21` says “prototype **35 tests** ported and green”. `research/aes-owner-policy-pack-2026-12-26/TASKS.md:16` says `evidence/prototype-unittest.log` “(**35 OK**)”. Actual current run/stored log = **38 tests OK** (verified above). The historical round-1 `lanes/REVIEWER/REPORT.md` may retain 35, but these three are current subject/run documents.
- Required fix: change all current 35 references to **38** (including run-dir copy of report and `TASKS.md`), then regenerate `report-audit.json` digest/bytes and `SUBJECT.json` hashes/aggregate. Re-verify the 38-test receipt inputs remain unchanged.

**B-02 — L2 conflict IDs in `mapping.json` disagree with L2 REPORT, main report, and INTEGRATION_MAP.**
- Evidence: `lanes/L2-convergence/mapping.json:443-444` defines **C-12 = “Budget duplicated in five places”** and `:450-451` defines **C-13 = five content-layer items vs corrected Owner status**. In contrast, `lanes/L2-convergence/REPORT.md:61-64` defines C-11=budget, **C-12=five items**, C-13=external terminology, C-14=ratification/double-sign. The shift starts at C-04 and leaves **11 of 16 IDs** describing different topics. `research-report.md:155` and `INTEGRATION_MAP.md:78` cite **C-12** for the five-item conflict, which in `mapping.json` is the budget conflict. The raw JSON and the prose register are therefore not one traceable conflict set.
- Required fix: establish one 16-entry register (prefer matching `mapping.json` to the numbering used by L2 REPORT/main report/INTEGRATION_MAP, or vice versa), include the D4-scope-drift and double-sign entries consistently, update every C-ID cross-reference, and regenerate affected `SUBJECT.json`/`report-audit.json` values.

## Advisory

**A-01 — T12 status is inconsistent across run bookkeeping during this review.**
- `TASKS.md` marks T12 `IN_PROGRESS`, while `control/dag.json` and `evidence/jit-orchestration-state.json` still mark T12/T13 `PENDING`. This is expected while round 2 is live, but reconcile TASKS/DAG/JIT state before T13 closeout.

## Claim ceiling

`TEST_ENV_ONLY`; `host_authenticity_verified=false`. This review proves only local file, schema, prototype, and document-consistency facts, not host authenticity or runtime admission.
