# Independent Review — AES Owner Policy Pack Research v0.2

Reviewer lane: `research/aes-owner-policy-pack-2026-12-26/lanes/REVIEWER` | Date: 2026-12-26 (Asia/Taipei) | Context: fresh, read-only | Claim ceiling: `TEST_ENV_ONLY` | `host_authenticity_verified=false`
Subject: `deliverables/aes-owner-policy-pack-2026-12-26` (16 files, SUBJECT digest `bb8555c0417a194a6ef8706309e3e283764bc7494af1ed1c251eb827373bdc0e`)

## Verdict: REJECT — 1 blocking, 5 advisory

### A. Digest & file integrity — PASS
- Recomputed 16/16 file sha256 + bytes: all match SUBJECT.json; aggregate `sha256(json.dumps(files,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8"))` = `bb8555c0…bdc0e` = declared `subject_digest`. No extra unlisted files in deliverable dir.
- 8/8 JSON files parse (`policy_pack.schema.json`, `policy_pack.v0.2.draft.json`, `SOURCES.json`, `SUBJECT.json`, `UPGRADE_BACKLOG.json`, `evidence/prototype-receipt.json`, `evidence/prototype-receipts.json`, `evidence/verification/claims.json`).
- jsonschema 4.26.0: `check_schema` OK; policy pack validates with 0 errors; mutation `effective=true` → 1 error; `status="ADMITTED"` → 1 error; top-level unknown field → 1 error; `decision_classes[0].extra` → 1 error. (Nested closure caveat = A-01.)
- Pack: `status=AI_ADOPTED_DEFAULT_DRAFT_NOT_ADMITTED`, `effective=false`, `policy_version=0.2.0-draft`. Counts: decision_classes=14 (AUTO 11 / ESCALATE 3 / FORBID 0), forbid_list=14, terminology_map=18, exception_classes=4, all `hard_caps` null, `calibration.status=PENDING_G0_CONVERGENCE_RECEIPT`. Matches prose.

### B. Prototype — PASS
- `python -B -m unittest discover -s tests -t .` (prototype cwd, `PYTHONDONTWRITEBYTECODE=1`): `Ran 35 tests in 0.240s / OK`; no `__pycache__` created.
- Tests genuinely cover fail-closed (missing required fact, bad enum, missing evidence, budget null-vs-calibrated), deny-overrides (14 forbid cases, all-evidence-true FORBID, forbid beats AUTO, public release escalates), hash-chain tamper/broken prev/seq/reorder/wrong policy digest, deterministic replay + changed-facts digest change, schema mutation rejection.
- Stored evidence re-derived read-only by importing `pdp_reference` + `run_prototype` (no writes): `verify_chain(stored 10 receipts, policy digest)` = `{ok:true, errors:[], count:10, head:6467d7c0cd3fe2bd6cb7e0cd249bd72559b9ea43a1d63d26ee1877c775da5e8e}`; all 10 stored receipts byte-identical to fresh re-evaluation; receipt input sha256 4/4 match actual files; replay 10/10 match; tamper detected; missing fact → ESCALATE/`R-ESC-FACTS-INCOMPLETE`/owner_facing=false. Counts AUTO 4 / FORBID 2 / ESCALATE 4; owner_facing 3 (`unclassified_new_action`, `public_release_request`, `intent_conflict`); exceptions seen {INTENT_CONFLICT, IRREVERSIBLE_ACTION, POLICY_NOT_COVERED}. Matches receipt + report.

### C. Status honesty / boundaries — PASS
- Scanned all deliverables + run dir for positive claims of effective/admitted/ratified, r21 admitted, D2–D6 decided, runtime modified, host hook present/enforced, Cedar/OPA tested locally, thresholds verified: zero real overclaims; every hit is a negation or quote (“非已生效政策”, “不成立（PENDING／NOT ADMITTED）”, “本機未安裝、未實測”).
- Labels: report has `TEST_ENV_ONLY`, `RESEARCH_AND_PLANNING_ONLY`, `PROTOTYPE_NOT_RUNTIME`, `host_authenticity_verified=false`; pack JSON/schema/draft MD carry `TEST_ENV_ONLY`/`host_authenticity_verified=false`; receipt `status=RESEARCH_PROTOTYPE_NOT_RUNTIME`. (INTEGRATION_MAP/OWNER_SUMMARY omit the literal labels but state PROPOSED_NOT_IMPLEMENTED / 未生效未准入.)
- “Five content-layer items” appear only as AI-adopted defaults (report §9, draft MD §10); no pending-decision list/questions to Owner; 4 exception classes are presented as rare plain-language clause proposals as allowed.

### D. Consistency vs lane evidence — PASS (2 minor discrepancies = A-04)
- L1 anchors spot-checked in AES 1.1.2: `orchestrator.py:597` def verify_grant, `:669` `ALLOW`/`DENY`, `:670-676` inputs_digest, `:701-707` receipt insert, `:708` return; `record_result` `:831-911`; `jit_v1.py:277,295,296,749,750` policy_ref free string; `aes-joint.json:69-70` tasks_max=12/wall_seconds_max=3600; `authority.md:11-12` UNENFORCED_NATIVE_DIRECT + hook needs Owner CR; PA `gate.py:333,361,387-389,394-404,442,460,470`. In AES/src+scripts: `policy_digest/escalat/hook/pre-tool/PreToolUse/PEP|PDP/hash-chain/prev_receipt/decision_receipt` = 0 hits; `policy_ref` = 5 hits only jit_v1.py.
- Git: AES HEAD `037a561499bea62a4024773ab6c2d337cf3d64bd`, `status --porcelain` 0 lines; AES-CKRS `b6f53da9…3414`; AES-PA-ASES `fa3b4639…fe2`; source doc 19,130 bytes sha `e27d61c3…d299`; matches report/snapshot.
- L2 `mapping.json`: wps=29 → 25 EXTEND / 4 KEEP; conflicts=16 (3 marked true conflicts C-02/C-03/C-12); rule_catalogue=16; upgrades=14; handoff_constraints=12; d_reconciliation=6; owner_decision_required true=17. Report numbers match.
- L3 `sources.json`: 62 contiguous S01–S62 (47 dated after 2026-12-01, 8 unknown-date); SOURCES.json external_count=62; quota disclosure present (6-query batch, limit hit at 3, no usable text; preprints/vendor caveats).
- L4 REPORT.md + decision_classes.draft.json present; integrated as five-items→defaults.

### E. Security / hygiene — PASS
- 43 text files scanned (deliverable + run dir, excluding this lane): 0 hits for `github_pat_`, `ghp_`/`gho_`/`ghs_`/`ghu_`, `GITHUB-REPO_SHW097`, `sk-`/`AKIA`/private-key blocks, URL userinfo, credential-folder paths. Only benign: phrase “產生或撤銷 API key” in `lanes/L4-owner-policy/decision_classes.draft.json`; long-token hits were test/comment separator lines. Credential file not opened. No pycache.

### F. Completeness — PASS with advisories
- GOAL/PLAN/TASKS exist; `control/dag.json` T00–T13 (T00–T11 DONE, T12/T13 PENDING); `evidence/jit-orchestration-state.json` same; brief `READY_FOR_RESEARCH`; jit-state `IN_PROGRESS` O0–O8. HARNESS/LOOP recorded only as profile strings + `loop {max_rounds:3, family_limit:2, current_round:1}` (no separate harness/loop artifact).
- L1–L4 lanes all written; D1–D6 reconciliation, 3 conflicts, 29-WP mapping, JIT three factors (WP-JH/JF/JS-01) covered in report §5, INTEGRATION_MAP, UPGRADE_BACKLOG (14 WP-PP, all PROPOSED_NOT_IMPLEMENTED, top-level owner_decision_required=false).
- Deliverable under AES_Workspace. T13 push/readback/MANIFEST/SECRET-SCAN/REMOTE_READBACK/CLOSEOUT/HANDOFF/evidence/review absent at review time — expected, not blocking; report §14 already indexes them.

## Blocking

**B-01 — Canonical policy JSON contradicts the human draft and main report on RELAX / amendment pre-delegation.**
- Evidence (canonical, declared 正本): `policy_pack.v0.2.draft.json` `amendment.classes.RELAX = {"version_bump":"major","requires_owner_visible_plain_language_approval":true,"reason_zh":"放寬權限是最高的權威變動；以白話批次摘要呈報一次（屬不可逆/對外承諾類例外），Owner 可一鍵否決。"}`; no pre-delegation field anywhere in the JSON; `silence_is_consent` 0 hits in JSON.
- Contradicting prose: `POLICY_PACK_DRAFT.md` §7 (“有限預先委派僅覆蓋「既有 ODD 內、無 forbid/上限/外部異動、不減義務的內部安全 AUTO 新增」→ guardian review＋回放通過可自動採用並批次通知；其餘高影響放寬…需 Owner 一次明文確認”; `silence_is_consent=false`), §10.5; `research-report.md` lines 66, 199 (§6.1 item 7), 290 (§9 row 5). JSON instead requires Owner-visible approval for *all* RELAX including safe internal AUTO additions.
- Required fix: either encode the limited pre-delegation carve-out + `silence_is_consent=false` in the JSON `amendment.classes.RELAX` (and schema/tests), or align `POLICY_PACK_DRAFT.md` §7/§10.5 and report lines 66/199/290 to the JSON; then regenerate dependent digests/receipts/SUBJECT.

## Advisory (not blocking)

- **A-01 — “Closed schema” only partial at nested levels.** jsonschema mutations on `escalation.extra`, `escalation.package.extra`, `amendment.extra`, `amendment.classes.RELAX.extra`, `receipt_model.extra`, `terminology_map[0].extra`, `provenance.extra` → 0 errors and `pdp.validate_policy` accepts; `owner_model.extra`/`odd.extra`/`facts_model.extra`/`budget_model.extra` → schema 1 error but `pdp.validate_policy` accepts. `validate_policy` docstring “Any unknown field is rejected” overbroad. Add `additionalProperties:false` recursively + validator parity, or scope the wording (schema title already says “machine-evaluated fields”).
- **A-02 — Terminology naming drift.** JSON `versioning_convention="AUTHORITY_SCOPED_SEMVER"` / terminology_map “authority-scoped semver” vs draft MD §7/§11 & report “authority-monotonic-policy-semver”; terminology_map `break-glass` entry omits “不得繞 forbid／硬上限” caveat present in §6/§8. Pick one label, add caveat.
- **A-03 — Run-dir bookkeeping stale.** `TASKS.md` shows T03–T06 IN_PROGRESS, T07–T13 PENDING while `control/dag.json` + `evidence/jit-orchestration-state.json` show T00–T11 DONE (T12/T13 PENDING); TASKS T11 and PLAN O7 still cite `OWNER_DECISION_CARD.md` (actual: `OWNER_SUMMARY.md`); PLAN O9 `REMOTE_READBACK.json` vs dag T13 `REMOTE-READBACK.json`. Reconcile before closeout.
- **A-04 — Minor anchor/evidence mismatches.** Report line 54 cites `FORMAL-BASIS.json:59-69` but the file has 60 lines (cited facts live at 41-57, 59); S27 note in `lanes/L3-external/sources.json` says “1,571 valid runs” while L3 REPORT/main report say “1,608 scheduled runs” (cite both if both are in the abstract); `report-audit.json` is `ok=true` with warnings (LOCATOR_COUNT_BELOW_MIN 9<12, SOURCE_COVERAGE_BELOW_MIN 0.0014<0.25, SOURCE_SCAN_INCOMPLETE 1) not mentioned in the report.
- **A-05 — Prototype hardening.** `facts_problems` only checks `budget` is a dict; `budget_overruns` silently ignores malformed/non-numeric usage values rather than internal fail-closed hold; `validate_policy` does not enforce `status`/`policy_version` pattern like schema; `run_prototype.py` docstring says writes `evidence/prototype/receipt.json` but writes `evidence/prototype-receipt.json`.
