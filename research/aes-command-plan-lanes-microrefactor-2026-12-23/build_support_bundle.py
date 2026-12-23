#!/usr/bin/env python3
"""Build deterministic R0 support artifacts from local receipts (no source edits)."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

RUN = Path(__file__).resolve().parent
CREATED_AT = "2026-12-23T10:20:00+00:00"
PLAN_SHA = "15d5410b97b820697e4424831318b67eb91adfc95c2e7064771401e6a2afbbe2"


def read_json(name: str) -> dict:
    return json.loads((RUN / name).read_text(encoding="utf-8"))


def write_json(name: str, obj: dict) -> None:
    (RUN / name).write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


def write_csv(name: str, rows: list[dict], cols: list[str]) -> None:
    with (RUN / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def sha256(name: str) -> str:
    return hashlib.sha256((RUN / name).read_bytes()).hexdigest()


inventory = read_json("source-inventory.json")

packages = [
    {
        "id": "CORE-01",
        "parent": "R0-01",
        "depends_on": [],
        "question": "Authority/Capability",
        "artifact": "authority register; exact locator/consumer/conflict disposition",
        "consumers": ["CORE-02", "CORE-03", "CORE-05"],
        "negative": "old blueprint overrides current authorization; unapproved scope",
        "research_status": "PARTIAL_LOCAL",
        "next_action": "pin current Owner authorization and reconcile plugin/version/authority register",
    },
    {
        "id": "CORE-02",
        "parent": "R0-04",
        "depends_on": ["CORE-01"],
        "question": "Native overlap",
        "artifact": "KEEP/MERGE/RETIRE register with counterevidence and actual consumer",
        "consumers": ["CORE-04", "CORE-09"],
        "negative": "new scheduler or resident Commander",
        "research_status": "PARTIAL",
        "next_action": "build native call-site overlap inventory and measure duplicate reasoning",
    },
    {
        "id": "CORE-03",
        "parent": "R0-05",
        "depends_on": ["CORE-01"],
        "question": "Lifecycle",
        "artifact": "state-transition table and sole-terminal proof; guards/raw per edge",
        "consumers": ["CORE-06", "CORE-07", "CORE-10"],
        "negative": "direct ACCEPT; resume reset; second ACCEPTED state",
        "research_status": "PARTIAL_OPEN_P0",
        "next_action": "fix/decide RoundGuard ACCEPTED guard and unify mission/effect state transitions",
    },
    {
        "id": "CORE-04",
        "parent": "R0-04",
        "depends_on": ["CORE-02", "CORE-03"],
        "question": "Planning boundary",
        "artifact": "single plan revision contract; L0/L1/L2 applicability",
        "consumers": ["CORE-09", "CORE-10"],
        "negative": "second ACTIVE plan; child canonical write; coarse invalidation",
        "research_status": "PARTIAL_OPEN_P0",
        "next_action": "implement affected-only invalidation or record approved global fail-closed CR; test CAS race",
    },
    {
        "id": "CORE-05",
        "parent": "R0-03",
        "depends_on": ["CORE-01"],
        "question": "Host qualification",
        "artifact": "host matrix (supported/unsupported/unknown) with raw hashes",
        "consumers": ["CORE-06", "CORE-08", "CORE-11"],
        "negative": "fabricated child; TOML as sandbox; caller token as host proof",
        "research_status": "PARTIAL",
        "next_action": "bind real host raw export and explicit LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED claim ceiling",
    },
    {
        "id": "CORE-06",
        "parent": "R0-05",
        "depends_on": ["CORE-03", "CORE-05"],
        "question": "RRR",
        "artifact": "RRR profile; ADMITTED_FOR_AMBP/HOLD; fresh review",
        "consumers": ["CORE-07", "CORE-12"],
        "negative": "report existence grants admission; no fresh reviewer",
        "research_status": "MISSING_BLOCKED",
        "next_action": "define/compile RRR schema/verdict/consumer and exact tests; currently absent",
    },
    {
        "id": "CORE-07",
        "parent": "R0-05",
        "depends_on": ["CORE-03", "CORE-06"],
        "question": "ABAR",
        "artifact": "ABAR profile; preconstruction admission; reject FSAR substitution",
        "consumers": ["CORE-08", "CORE-12"],
        "negative": "missing AC/stale digest still granted; FSAR substituted for ABAR",
        "research_status": "MISSING_BLOCKED",
        "next_action": "define/compile ABAR profile and pre-grant reviewer receipt; currently absent",
    },
    {
        "id": "CORE-08",
        "parent": "R0-15",
        "depends_on": ["CORE-05", "CORE-07"],
        "question": "FSAR/Task",
        "artifact": "shared reviewer profile; Task/Phase local vs FSAR global distinct",
        "consumers": ["CORE-12"],
        "negative": "partial PASS used as full; same maker; Oracle edit; self-declared isolation",
        "research_status": "PARTIAL",
        "next_action": "add shared reviewer profiles and real isolation/stale-invalidation evidence; only FSAR exists",
    },
    {
        "id": "CORE-09",
        "parent": "R0-13",
        "depends_on": ["CORE-02", "CORE-04", "CORE-05"],
        "question": "JIT composition",
        "artifact": "seven-duty applicability matrix; consumer receipt; retirement conditions",
        "consumers": ["CORE-11", "CORE-12"],
        "negative": "unconsumed artifact; hardcoded unknown semantics; stale prefab",
        "research_status": "PARTIAL",
        "next_action": "add context/skill/prefab/trajectory/harness composition; routing alone is not composition",
    },
    {
        "id": "CORE-10",
        "parent": "R0-12",
        "depends_on": ["CORE-03", "CORE-04", "CORE-08"],
        "question": "Recovery/invalidation",
        "artifact": "earliest-affected stage graph; preserve unaffected outcomes",
        "consumers": ["CORE-11", "CORE-12"],
        "negative": "blind retry; fourth round; third strategy; persisted review never invalidated",
        "research_status": "PARTIAL_OPEN_P0",
        "next_action": "add persisted review invalidation and affected-only plan recovery",
    },
    {
        "id": "CORE-11",
        "parent": "R0-17",
        "depends_on": ["CORE-05", "CORE-09", "CORE-10"],
        "question": "Convergence",
        "artifact": "CEE descriptive ledger; missing telemetry=null; no superiority claim",
        "consumers": ["CORE-12"],
        "negative": "zero-accepted division; omitted reviewer cost; benchmark as local evidence",
        "research_status": "OPEN",
        "next_action": "collect matched Native/r12/candidate telemetry under same host/model/budget/holdout",
    },
    {
        "id": "CORE-12",
        "parent": "R0-18",
        "depends_on": ["CORE-01..CORE-11"],
        "question": "SBB/handoff",
        "artifact": "canonical report section + AMBP candidate requirements; fresh global RRR",
        "consumers": ["global R0-18"],
        "negative": "self-approve construction; duplicate AMBP; subdomain treated as global PASS",
        "research_status": "NOT_RUN_FOR_V1",
        "next_action": "after CORE01-11 and external R0 inputs, perform fresh global RRR; no v1 construction",
    },
]

gates = [
    ("G01", "authority exact", "unauthorized scope", "NOT_RUN", "baseline authority observed; no v1 Owner CR"),
    ("G02", "one active plan CAS", "stale revision / second plan", "PARTIAL_LOCAL", "plan_registry single ACTIVE + CAS; race untested"),
    ("G03", "proposal only", "child canonical write", "PARTIAL", "Main writer rule; no dedicated planner role schema"),
    ("G04", "valid applicability", "file exists but stale", "PARTIAL_OPEN_P0", "digest rejection exists; revise invalidation is global"),
    ("G05", "RRR critical gaps resolved", "missing feasibility/source", "MISSING_BLOCKED", "no RRR module/schema/verdict in AES repo"),
    ("G06", "ABAR exact approved design", "missing Oracle/DAG/SBB", "MISSING_BLOCKED", "no ABAR module/schema/verdict in AES repo"),
    ("G07", "review isolation verified", "same maker or mutated snapshot", "PARTIAL_LOCAL", "receipt booleans + digest checks; no host/sandbox proof"),
    ("G08", "task exact raw", "wrong case or fake PASS", "PARTIAL_LOCAL", "existing tests collect only; no formal run"),
    ("G09", "FSAR full outcome universe", "partial phase substituted", "PARTIAL_OLD_SUBJECT", "r12 FSAR only; old subject/7 advisory"),
    ("G10", "grant/lease/scope exact", "expired or overlapping", "PARTIAL_LOCAL", "orchestrator/grant code exists; no live host run"),
    ("G11", "bounded recovery", "fourth round / third strategy", "PARTIAL_LOCAL", "RoundGuard tests exist; not executed"),
    ("G12", "effect reconciliation", "blind retry UNKNOWN", "PARTIAL_LOCAL", "RoundGuard/effects_v2 code; no live crash matrix"),
    ("G13", "host claim truthful", "fabricated child/attestation", "PARTIAL_LOCAL", "host_adapter raw parser; AES_HOST_RAW_ROOT unset"),
    ("G14", "JIT prefab applicability", "stale prefab or omitted constraint", "MISSING_BLOCKED", "routing/TRC only; no prefab/harness composition"),
    ("G15", "sole terminal", "RoundGuard direct ACCEPT", "SOURCE_OPEN_P0", "round_guard.finish writes own missions.state=ACCEPTED without terminal/scope guard"),
    ("G16", "package and readback exact", "manifest/version mismatch", "NOT_RUN_FOR_V1", "no v1 package or authorized target readback"),
    ("G17", "history preserved", "old evidence/tag overwritten", "OBSERVED_LOCAL", "history untouched in read-only audit; formal gate not run"),
    ("G18", "CEE descriptive", "relative superiority gate", "PARTIAL_CONFIG_ONLY", "aes-joint.json DESCRIPTIVE_ONLY; no matched telemetry"),
]

gates_json = [
    {"id": gid, "pass": p, "fail": f, "formal_status": "NOT_RUN", "observed_status": obs, "evidence_note": note}
    for gid, p, f, obs, note in gates
]

crs = [
    ("CR-01", "Real Codex+Flash host capability untested", "HOLD strict native; serial/LIMITED"),
    ("CR-02", "PLAN role schema/dispatch untested", "do not enable specialized planner role"),
    ("CR-03", "RRR receipt schema uncompiled", "no AMBP admission claim"),
    ("CR-04", "ABAR receipt schema uncompiled", "no v1 construction admission"),
    ("CR-05", "Cross-stage invalidation untested", "conservatively invalidate affected artifacts"),
    ("CR-06", "CAS race untested", "do not accept new proposal race"),
    ("CR-07", "Reviewer actual sandbox unproven", "no host independence claim"),
    ("CR-08", "New FSAR anchor/raw/seal not generated", "no new release"),
    ("CR-09", "pytest A1/A2 unpatched", "do not accept ambiguous raw"),
    ("CR-10", "106 outcome old-new mapping uncompiled", "do not shrink denominator"),
    ("CR-11", "Full attachment semantic coverage not independently proven", "research candidate only"),
    ("CR-12", "Historical raw tool outputs missing", "do not invent history"),
    ("CR-13", "Tutorial external videos not checked one by one", "SUPPORT index only"),
    ("CR-14", "Per-claim two independent external origins incomplete", "UNVERIFIED not promoted"),
    ("CR-15", "Community popularity/compatibility unmeasured", "do not install new wheels"),
    ("CR-16", "CKRS CLI not run at original authoring", "no full toolchain claim; this run ran some CLI only at LIMITED"),
    ("CR-17", "Real A/B/C cost unmeasured", "CEE descriptive only"),
    ("CR-18", "GitHub ruleset contexts not read back", "do not change required checks"),
    ("CR-19", "Candidate API integration not executed", "pure function is not runtime PASS"),
    ("CR-20", "Owner did not authorize construction", "do not edit repo for v1 construction"),
    ("CR-21", "Historical ZIP/external originals missing", "no complete provenance claim"),
    ("CR-22", "New release remote readback absent", "do not claim v1 release"),
]
cr_json = [
    {"id": cid, "risk": r, "block_or_degrade": b, "status": "OPEN", "severity": "UNCLASSIFIED_IN_PLAN"}
    for cid, r, b in crs
]

dag = {
    "schema_version": 1,
    "kind": "AesCommandPlanReviewLanesR0DAG",
    "created_at": CREATED_AT,
    "subject": inventory["baseline_commit"],
    "plan_version": "AES-R0-Core plan.1",
    "main_plan_sha256": PLAN_SHA,
    "status": "LIMITED",
    "claim_ceiling": "PLAN_ONLY",
    "construction_authorized": False,
    "host_authenticity_verified": False,
    "plan_status": "FAIL-CLOSED",
    "architecture": {
        "recommendation": "Thin Commander / single Native Plan / shared independent reviewer",
        "native_first": True,
        "no_fourth_runtime": True,
        "single_writer": "AES Main",
        "single_active_plan": True,
        "sole_terminal": "orchestrator.verify_accept(MISSION)",
        "review_profiles": ["RRR", "ABAR", "TASK_PHASE", "FSAR"],
        "background_plan_machine_status": "FAIL-CLOSED / research_status NOT_RUN",
    },
    "packages": packages,
    "required_research_gates": [
        {"id": "inventory", "status": "DONE_LOCAL"},
        {"id": "semantic_coverage", "status": "PARTIAL"},
        {"id": "independent_evidence", "status": "INSUFFICIENT"},
        {"id": "challenge_if_triggered", "status": "RESISTED_LOCAL"},
        {"id": "consumer_mapping", "status": "OPEN"},
        {"id": "fresh_global_RRR", "status": "NOT_RUN"},
    ],
    "candidate_construction_gates": gates_json,
    "tt_nodes": {
        "range": "TT-01P..TT-18N",
        "count": 36,
        "path": "tests/test_core_lane_admission.py",
        "exists_in_repo": False,
        "status": "NOT_RUN",
    },
    "cr_risks": cr_json,
    "cj_obligations": {"range": "CJ-01..CJ-40", "count": 40, "status": "INDEXED_NOT_INDIVIDUALLY_ADJUDICATED"},
    "four_core_gaps": [
        "CORE_RRR_ABAR_ROLE_PROFILES_MISSING",
        "CORE_SOLE_TERMINAL_ROUNDGUARD_SECOND_ACCEPTED",
        "CORE_PLAN_INVALIDATION_GLOBAL_AND_NO_PERSISTED_REVIEW_INVALIDATION",
        "CORE_HOST_JIT_COMPOSITION_CONVERGENCE_EVIDENCE",
    ],
    "release_blocked": True,
    "version_facts": {
        "aes": "0.11.0 / 2026.12.22-r12",
        "ckrs_mounted": "0.7.0 tree 5419ce27... (expected product pin 0.6.0 tree 6ec12a4d...) BINDING_MISMATCH",
        "pa_plugin_dist": "Blueprint Compiler 0.4.0 / FDE 0.2.0; AES labels 0.5.0 / 0.4.0",
        "pa_repo": "HEAD cca5fbe...; pre-existing dirty src/pa_ases/compiler.py (+6 lines)",
    },
}
write_json("core-plan-dag.json", dag)

done_local = [
    ("CORE-ENV-01", "AES/CKRS version, doctor (with ckrs-root), loop status, manifest verify", "aes-version.json; aes-doctor-ckrs.json; aes-loop-status.json; aes-manifest-verify.json"),
    ("CORE-ENV-02", "PA/CKRS/AES head, plugin-dist versions, ZIP hashes, cache bindings", "paases-head.txt; paases-repo-status.txt; ckrs-version.json; aes-head.txt"),
    ("CORE-ENV-03", "pre-existing PA compiler.py dirty preserved", "paases-repo-status.txt"),
    ("CORE-METHOD-01", "CKRS brief->jit-init O0-O8; exact searches CORE-12 15 hits / ABAR 749 hits", "brief.json; jit-state.json; searches/core12/query-ledger.json; searches/abar/query-ledger.json"),
    ("CORE-LANE-01", "3 native read-only subagents: plan, cross-doc/prior, repo/runtime", "native-plan/native-plan.json; native-plan/lane-1.md; native-plan/lane-2.md; native-plan/lane-3.md"),
    ("CORE-EXT-01", "2026-11-01+ web search and attachment-cited support/counterevidence", "external-research.md"),
    ("CORE-CODE-01", "source/runtime audit and pytest --collect-only 279 collected/27 files (no pytest run)", "pytest-collect-only.txt; coverage-outline.md"),
    ("CORE-CANON-01", "canonical research-report.md and strict report audit", "research-report.md; report-audit.json"),
    ("CORE-EVID-01", "evidence-verify 2 claims/8 records->1 origin/2 INSUFFICIENT; challenge 4 candidates RESISTED", "evidence-case.json; evidence/evidence-result.json; challenge-case.json; challenges/o6/challenge-result.json"),
    ("CORE-GAP-01", "four core gaps -> O1b/O3b targeted re-read; residual gaps OPEN", "gap-closure.md"),
    ("CORE-PLAN-01", "CORE01-12 DAG, gates, CRs, coverage/gap matrices", "core-plan-dag.json; PLAN.md; TASKS.md; coverage-matrix.csv; current-state-gap-matrix.csv"),
    ("CORE-DELIV-01", "source manifest, evidence ledger, reverse audit, manifest verify", "source-manifest.json; evidence-ledger.md; reverse-audit.md; delivery-manifest.json"),
]
done_tasks = [{"id": i, "action": a, "status": "DONE_LOCAL", "evidence": e} for i, a, e in done_local]

actions = [
    ("LOCAL-CR-01", "RoundGuard.finish(ACCEPTED) writes own missions.state=ACCEPTED without terminal/scope check; decide/fix sole-terminal guard", "P0", "CORE-03/G15", "BLOCKED_OWNER_DECISION"),
    ("LOCAL-CR-02", "plan_registry.revise_plan revokes all old plan_revision tickets/grants/leases/results instead of affected set", "P0", "CORE-04/CORE-10/G04", "OPEN"),
    ("LOCAL-CR-03", "reviewer_receipts/acceptance_bindings have no persisted invalidation; add affected review invalidation", "P0", "CORE-10/G07/G09", "OPEN"),
    ("LOCAL-CR-04", "RRR/ABAR profile/schema/verdict/consumer and test_core_lane_admission.py missing", "P0", "CORE-06/CORE-07/G05/G06", "BLOCKED_OWNER_DECISION"),
    ("LOCAL-CR-05", "Reviewer/host isolation relies on caller boolean; real host raw sandbox evidence absent", "P0", "CORE-05/CORE-08/G07/G13", "OPEN"),
    ("LOCAL-CR-06", "JIT composition is routing/TRC receipts only; no context/skill/prefab/harness implementation", "P1", "CORE-09/G14", "OPEN"),
    ("LOCAL-CR-07", "Version identity and cross-core bindings still inconsistent; resolve before ABAR", "P0", "CORE-01/CORE-07", "BLOCKED_OWNER_DECISION"),
    ("CR-01", "Real Codex+Flash host capability untested", "UNCLASSIFIED", "CORE-05", "OPEN"),
    ("CR-02", "PLAN role schema/dispatch untested", "UNCLASSIFIED", "CORE-02/CORE-04", "OPEN"),
    ("CR-03", "RRR receipt schema uncompiled", "UNCLASSIFIED", "CORE-06", "OPEN"),
    ("CR-04", "ABAR receipt schema uncompiled", "UNCLASSIFIED", "CORE-07", "OPEN"),
    ("CR-05", "Cross-stage invalidation untested", "UNCLASSIFIED", "CORE-10", "OPEN"),
    ("CR-06", "CAS race untested", "UNCLASSIFIED", "CORE-04", "OPEN"),
    ("CR-07", "Reviewer actual sandbox unproven", "UNCLASSIFIED", "CORE-08", "OPEN"),
    ("CR-09", "pytest A1/A2 unpatched", "UNCLASSIFIED", "CORE-08", "OPEN"),
    ("CR-10", "106 outcome old-new mapping uncompiled", "UNCLASSIFIED", "CORE-12", "OPEN"),
    ("CR-16", "CKRS CLI not run at original authoring; this run only local research CLI", "UNCLASSIFIED", "CORE-01", "PARTIAL_LOCAL"),
    ("CR-18", "GitHub ruleset contexts not read back", "UNCLASSIFIED", "CORE-12", "OPEN"),
    ("CR-20", "Owner did not authorize construction", "UNCLASSIFIED", "CORE-12", "OPEN"),
    ("CR-22", "New release remote readback absent", "UNCLASSIFIED", "CORE-12", "OPEN"),
]
actions_json = [
    {"id": i, "action": a, "priority": p, "owner_package": o, "status": s}
    for i, a, p, o, s in actions
]
future_blocked = [
    {"id": "CORE-BUILD-01", "action": "Owner CR -> AMBP compile -> fresh ABAR -> AES Grant", "status": "BLOCKED_NOT_AUTHORIZED"},
    {"id": "CORE-BUILD-02", "action": "implement RRR/ABAR shared reviewer profiles with exact tests", "status": "BLOCKED_NOT_AUTHORIZED"},
    {"id": "CORE-BUILD-03", "action": "fix sole-terminal RoundGuard gap and persisted invalidation", "status": "BLOCKED_NOT_AUTHORIZED"},
    {"id": "CORE-BUILD-04", "action": "real host raw qualification/E2E and matched telemetry", "status": "BLOCKED_NOT_AUTHORIZED"},
    {"id": "CORE-BUILD-05", "action": "fresh FSOC/Oracle/FSAR, unique Mission acceptance, separate release grant", "status": "BLOCKED_NOT_AUTHORIZED"},
]
tasks = {
    "schema_version": 1,
    "kind": "AesCommandPlanReviewLanesR0Tasks",
    "created_at": CREATED_AT,
    "research_status": "LIMITED",
    "claim_ceiling": "PLAN_ONLY",
    "construction_authorized": False,
    "host_authenticity_verified": False,
    "done_local": done_tasks,
    "packages": [
        {"id": p["id"], "status": p["research_status"], "artifact": p["artifact"], "next_action": p["next_action"]}
        for p in packages
    ],
    "open_actions": actions_json,
    "future_blocked": future_blocked,
    "summary": {
        "done_local_count": len(done_tasks),
        "package_count": len(packages),
        "open_action_count": len(actions_json),
        "future_blocked_count": len(future_blocked),
        "formal_research_gates_passed": 0,
        "formal_engineering_gates_passed": 0,
        "formal_tt_nodes_passed": 0,
    },
}
write_json("tasks.json", tasks)

goal_plan_tasks = {
    "schema_version": 1,
    "kind": "GoalPlanTasks",
    "created_at": CREATED_AT,
    "goal": {
        "objective": "完成「指揮官／PLAN LANE／各審查 LANE」微重構 R0 研究整合、CORE01-CORE12 DAG、現況/意圖/需求/痛點/選型/反證/RCA/限制、PLAN/TASKS、證據與 GitHub 推送；施工與 Release 保持未授權。",
        "status": "LIMITED",
        "claim_ceiling": "PLAN_ONLY",
        "construction_authorized": False,
        "host_authenticity_verified": False,
        "canonical_report": "research-report.md",
    },
    "plan": dag,
    "tasks": tasks,
}
write_json("goal-plan-tasks.json", goal_plan_tasks)

gap_rows = [
    ("G01", "Single ACTIVE Plan/CAS", "plan_registry import rejects second ACTIVE; partial unique index; expected_revision/base_digest CAS", "AES/src/aes/plan_registry.py:224-228,321-339; AES/src/aes/control_ledger.py:90-91", "add CAS race/stale/delete-revive exact tests; do not assume race proven", "P0", "PARTIAL_LOCAL"),
    ("G02", "Plan revise invalidation scope", "revise_plan revokes all old plan_revision tickets/grants/leases/results even though invalidated_tasks computed", "AES/src/aes/plan_registry.py:300-318,345,367-381", "affected-set closure/downstream or explicit approved global fail-closed CR; positive preserved unaffected tests", "P0", "OPEN"),
    ("G03", "RoundGuard second ACCEPTED", "finish(ACCEPTED) updates own missions.state to ACCEPTED on any matching accepted binding without terminal/scope guard; returns mission_terminal=false", "AES/src/aes/round_guard.py:368-401; AES/AGENTS.md:27; AES/tests/test_ambp_r11_upgrade.py:238-252", "guard binding terminal=true and scope MISSION or unify state writer; add dual-table regression", "P0", "SOURCE_OPEN_P0"),
    ("G04", "Dual mission/effect state families", "missions/effects (RoundGuard) vs mission_states/effect_attempts (orchestrator); stop doesn't sync RoundGuard; lane lease no active unique", "AES/src/aes/control_ledger.py:112-166,185-197,272-291; AES/src/aes/orchestrator.py:1191-1213", "single canonical transition owner or enforced mirror; stale/reconcile tests", "P0", "OPEN"),
    ("G05", "RRR profile missing", "No RRR/ADMITTED_FOR_AMBP symbols in src/tests/scripts/.codex/core; no rrr module/profile/schema/consumer", "repo search NO_MATCH; AES/src/aes/research_adapter.py:443; CORE plan:128-134", "compile RRR schema/verdict/criteria/negative cases; fresh review consumer", "P0", "MISSING_BLOCKED"),
    ("G06", "ABAR profile missing", "No ABAR/ADMITTED_FOR_CONSTRUCTION symbols; only FSAR reviewer TOML; no preconstruction profile", "repo search NO_MATCH; AES/.codex/agents/aes_scope_reviewer.toml:1-13; AES/src/aes/full_scope.py:1145-1147", "implement ABAR and forbid FSAR substitution; pre-grant readback", "P0", "MISSING_BLOCKED"),
    ("G07", "PLAN role/profile unimplemented", "allowed_roles only researcher/implementer/reviewer/verifier_readonly; .codex/agents only FSAR; no planner role schema", "AES/core/profiles/aes-joint.json:28-33; AES/src/aes/orchestration.py:27,639-640; .codex/agents listing", "Owner CR for role schema/dispatch; do not enable specialized role before probe", "P0", "MISSING_OR_OPEN"),
    ("G08", "Reviewer isolation self-declared", "verify_reviewer_receipt trusts fresh_context/read_only/no_repair booleans and context ID; full_scope only rejects empty/PROMPT_ONLY/SELF_DECLARED", "AES/src/aes/orchestrator.py:949-975; AES/src/aes/full_scope.py:1179-1223", "OS/session/snapshot isolation evidence or keep LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED", "P0", "PARTIAL_LOCAL"),
    ("G09", "Persisted review invalidation missing", "reviewer_receipts/acceptance_bindings no state/stale/invalidated; revise_plan does not update; stale rejected only at use by digest", "AES/src/aes/control_ledger.py:225-251; AES/src/aes/plan_registry.py:367-381; AES/src/aes/orchestrator.py:965-970,1060-1070", "persist invalidation + affected re-review queue; add stale/revised tests", "P0", "OPEN"),
    ("G10", "CAS race untested", "BEGIN IMMEDIATE serializes local writes but no concurrency race raw", "AES/src/aes/control_ledger.py:333-351; CORE plan CR-06", "run concurrent CAS/plan revision and stale revision regression", "P1", "NOT_RUN"),
    ("G11", "No true host raw", "AES_HOST_RAW_ROOT unset; probe_host uses caller tool-name tokens for goal/plan/spawn/send/wait/close; host_adapter claim ceiling TEST_ENV_ONLY_NOT_ATTESTATION", "AES/src/aes/orchestration.py:170-234; AES/src/aes/host_adapter.py:24-31,80-166", "actual host export/model/provider/version/plan/subagent/sandbox/time-overlap raw", "P0", "PARTIAL_LIMITED"),
    ("G12", "Parallel/worktree only structural", "delegation verifies declared child IDs/worktrees/overlap, no host session identity; worktree isolation check; no actual native child raw", "AES/src/aes/delegation.py:195-242; AES/tests/test_vnext_parallel.py:50", "real Native children and worktree verification or SERIAL_NATIVE/LIMITED", "P0", "PARTIAL_LOCAL"),
    ("G13", "JIT composition beyond routing", "14 capability routing/TRC receipts exist; no context compilation, skill loading, verified prefab, trajectory or harness generation", "AES/src/aes/capability_routing.py:19-64,67-110,134-263; AES/src/aes/loop_audit.py:169-192; CORE plan CORE-09", "function-by-function fit-gap and SBB before adding; no fourth runtime", "P1", "PARTIAL"),
    ("G14", "CEE/no telemetry", "aes-joint CEE DESCRIPTIVE_ONLY; no matched Native/r12/candidate tokens/wall/retries/accepted", "AES/core/profiles/aes-joint.json:214; CORE plan CORE-11; external-research.md", "paired same host/model/task/budget/heldout telemetry; null when absent", "P1", "NOT_MEASURED"),
    ("G15", "Version identity unresolved", "AES local/mounted 0.11.0 metadata matches; CKRS mounted 0.7.0 vs pin 0.6.0 BINDING_MISMATCH; PA local 0.4.0/0.2.0 vs AES labels 0.5.0/0.4.0", "aes-doctor-ckrs.json; AES/core/profiles/aes-joint.json:11-16; AES/core/AES.lock.json:53-59; PA plugin.json", "resolve version matrix and canonical source before v1 ABAR", "P0", "OPEN"),
    ("G16", "PA dirty compiler.py preserved", "AES-PA-ASES working tree M src/pa_ases/compiler.py +6 lines; HEAD cca5fbe...; not committed, no digest consumer tests", "paases-repo-status.txt; paases-head.txt; prior BC/FDE reports", "do not reset/commit as research; owner feature review or rollback", "P0", "PRESERVED"),
    ("G17", "Core TT nodes missing", "tests/test_core_lane_admission.py does not exist; TT-01P..18N 36 candidate nodes none run", "Test-Path false; CORE plan:344-419", "create approved exact test nodes with raw subject/case bindings", "P0", "NOT_RUN"),
    ("G18", "Existing tests not executed", "pytest --collect-only: 279 collected/27 test files EXIT 0; no actual pytest execution in this research", "pytest-collect-only.txt", "do not treat collected/skip/old green as v1 acceptance; run under authorized execution", "P1", "COLLECTED_ONLY"),
    ("G19", "106 denominator", "AMBP full-scope scope.json has committed_outcome_count=106; outcomes=14 active EXECUTION plus inherited_outcomes=92; no v1 mapping", "AES/AMBP/full_scope/scope.json; CORE plan:299", "preserve 106 universe; new v1 REQ/AC mapping via CR; never shrink", "P0", "OPEN"),
    ("G20", "CI/ruleset context not read back", "validate.yml has top-level workflow name AES candidate validation, job validate; official required context/ruleset absent locally; P8 candidate non-required", "AES/.github/workflows/validate.yml:1-51; CORE plan CR-18", "do not modify/rename required checks; separate Owner CR/readback", "P1", "OPEN"),
    ("G21", "RRR/ABAR verdict schema absent", "Only FSAR kind AES_FULL_SCOPE_REVIEW; orchestrator acceptance_scope only TASK/PHASE/MISSION; no RRR/ABAR verdict schema", "AES/src/aes/full_scope.py:1145-1147; AES/src/aes/orchestrator.py:1004-1006", "compile common reviewer receipt with profile-specific verdict in CR", "P0", "OPEN"),
    ("G22", "No v1 fresh RRR/ABAR/FSAR", "r12 FSAR old subject, 7 advisory, host false; no new v1 pre/post review or Grant/FSAR/release", "AES/evidence/r12/full-scope/fsar-review.json", "fresh same-subject review after CR; no substitution ABAR/FSAR", "P0", "BLOCKED"),
    ("G23", "External claims are SUPPORT only", "2026-11-01+ web results and attachment-cited papers are SEARCH_SURFACED/ATTACHMENT_CITED; no direct U1 bytes hash or local matched experiment", "external-research.md", "keep SUPPORT; no VERIFIED/superiority; require two independent origins + semantic alignment", "P1", "SUPPORT_ONLY"),
    ("G24", "Repo history and clean baseline preserved", "AES main clean at 6a11fa98...; source/PA/CKRS not modified; only research run dir written; no history edits", "aes-head.txt; git status; source-inventory.json", "keep preserve; no clean/reset/commit/force tags", "P0", "PRESERVED"),
]
write_csv(
    "current-state-gap-matrix.csv",
    [
        dict(zip(["id", "domain", "observed", "evidence", "target_or_action", "priority", "status"], row))
        for row in gap_rows
    ],
    ["id", "domain", "observed", "evidence", "target_or_action", "priority", "status"],
)

dimensions = [
    "original_intent",
    "design_intent",
    "requirements",
    "pain_points",
    "goals",
    "comparison",
    "counterevidence",
    "root_cause",
    "recommendation",
    "evidence",
    "limitations",
]
coverage = [
    {"item_type": "dimension", "item": d, "covered_in": "research-report.md", "status": "COVERED", "notes": "strict report audit"}
    for d in dimensions
]
for entry in inventory["files"]:
    if entry["group"] == "attachments":
        coverage.append({
            "item_type": "source_file", "item": Path(entry["path"]).name, "covered_in": "source-manifest.json; research-report.md",
            "status": "REFERENCED", "notes": f"lines={entry['lines']}; sha256={entry['sha256'][:20]}…"
        })
for p in packages:
    coverage.append({
        "item_type": "CORE_package", "item": p["id"], "covered_in": "core-plan-dag.json; PLAN.md; TASKS.md; research-report.md",
        "status": p["research_status"], "notes": f"parent={p['parent']}; deps={','.join(p['depends_on'])}"
    })
for rg in dag["required_research_gates"]:
    coverage.append({
        "item_type": "research_gate", "item": rg["id"], "covered_in": "core-plan-dag.json; research-report.md",
        "status": rg["status"], "notes": "not formal research PASS unless explicit"
    })
for g in gates_json:
    coverage.append({
        "item_type": "candidate_gate", "item": g["id"], "covered_in": "core-plan-dag.json; PLAN.md",
        "status": g["observed_status"], "notes": f"formal={g['formal_status']}; not a GitHub required check"
    })
for c in cr_json:
    coverage.append({
        "item_type": "cr", "item": c["id"], "covered_in": "core-plan-dag.json; PLAN.md; TASKS.md",
        "status": c["status"], "notes": c["risk"][:120]
    })
coverage.append({
    "item_type": "test_tracking", "item": "TT-01P..TT-18N", "covered_in": "core-plan-dag.json; TASKS.md",
    "status": "NOT_RUN", "notes": "36 candidate nodes; tests/test_core_lane_admission.py absent"
})
coverage.append({
    "item_type": "external", "item": "2026-11-01..2026-12-23 web research", "covered_in": "external-research.md; research-report.md",
    "status": "SEARCH_SURFACED_ONLY", "notes": "SUPPORT only; no direct U1 bytes hash"
})
write_csv("coverage-matrix.csv", coverage, ["item_type", "item", "covered_in", "status", "notes"])

external = [
    ("WEB-01", "Beyond Division of Labor: How Roles Shape Feedback and Recovery in Multi-Agent Systems", "2026-11", None, "role differentiation feedback/recovery"),
    ("WEB-02", "Typed Plans, Lightweight Judges: A Type System for AI Workflow Generation", "2026-12-11", None, "typed plans + lightweight judge"),
    ("WEB-03", "Intent Contracts: Taking Tools Away from Agents", "2026-11-18", None, "intent contracts/tool restriction"),
    ("WEB-04", "Rethinking Verification in Agent Harnesses", "2026-11-12", None, "verification harness design"),
    ("WEB-05", "From Agent Loops to Structured Graphs: A Scheduler-Theoretic Framework", "2026-12-11", None, "loop/graph theory; no new scheduler authorization"),
    ("WEB-06", "Agent Workflows: Architecture, Frameworks, and Optimization", "2026-12-02", "https://arxiv.org/abs/2612.03811", "workflow survey"),
    ("WEB-07", "HarnessTax", "2026-12-03", "https://arxiv.org/abs/2612.05657", "harness cost caution"),
    ("WEB-08", "More Agents, More Samples, or More Thinking?", "2026-11", "https://arxiv.org/abs/2611.17610", "more agents != independent review"),
    ("WEB-09", "SkillRSI", "2026-12-04", "https://arxiv.org/abs/2612.07398", "verified prefab candidate"),
    ("WEB-10", "HarnessFlow", "2026-11", "https://arxiv.org/abs/2611.06254", "bounded improvement method"),
    ("WEB-11", "SpecBench", "2026-12-08", "https://arxiv.org/abs/2612.13254", "independent Oracle/exact cases"),
    ("WEB-12", "Coding Agents (Don't) Adhere to Process Requirements", "2026-12-08", "https://arxiv.org/abs/2612.12229", "runtime gates/receipts"),
    ("WEB-13", "LLM Wiki vs Raw", "2026-12-21", "https://arxiv.org/abs/2612.35420", "raw+AIKD+JIT query"),
    ("WEB-14", "Thoughtworks Technology Radar Vol.35", "2026-11", "https://www.thoughtworks.com/technology-radar/2026/11/", "engineering trend SUPPORT"),
    ("WEB-15", "AWS SpecLens production case", "2026-12-08", "https://aws.amazon.com/blogs/migration-and-modernization/agentic-validation-for-specification-driven-development-with-a-production-case-study/", "spec-derived validation case"),
    ("WEB-16", "OpenSpec Radar Trial", "2026-11-04", "https://www.thoughtworks.com/en-de/radar/tools/openspec", "existing OpenSpec reuse"),
]
source_manifest = {
    "schema_version": 1,
    "kind": "AesCommandPlanReviewLanesR0SourceManifest",
    "created_at": CREATED_AT,
    "canonical_report": "research-report.md",
    "baseline": {
        "aes_main": inventory["baseline_commit"],
        "paases_head": inventory["paases_head"],
        "ckrs_head": inventory["ckrs_head"],
        "main_plan": inventory["main_plan"],
    },
    "source_inventory_ref": "source-inventory.json",
    "source_inventory_sha256": sha256("source-inventory.json"),
    "date_policy": "freshness=2026-12-23 for local inspection; original file dates may be unavailable",
    "entries": [
        {
            "path": f["path"], "role": f["role"], "group": f["group"], "bytes": f["bytes"],
            "lines": f["lines"], "sha256": f["sha256"], "date": "2026-12-23", "provenance": "LOCAL_READ_ONLY"
        }
        for f in inventory["files"]
    ],
    "external_support": [
        {
            "id": i, "title": t, "date": d, "url": u, "status": "SEARCH_SURFACED_ATTACHMENT_CITED",
            "support": s, "claim_ceiling": "SUPPORT_ONLY_NOT_DIRECT_U1"
        }
        for i, t, d, u, s in external
    ],
    "limits": [
        "142 files inventory; strict report-audit covers 11 attachment/plan markdown files",
        "tutorials are mechanical SUPPORT only, not semantic PASS",
        "external entries are not DIRECT_U1; no external claim is VERIFIED",
        "all local receipts are TEST_ENV_ONLY and host_authenticity_verified=false",
    ],
}
write_json("source-manifest.json", source_manifest)

print(json.dumps({
    "ok": True, "packages": len(packages), "gates": len(gates_json), "crs": len(cr_json),
    "gap_rows": len(gap_rows), "coverage_rows": len(coverage),
    "inventory_entries": len(source_manifest["entries"]), "external_entries": len(external)
}, ensure_ascii=False))
