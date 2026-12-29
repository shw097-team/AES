"""Build and freeze the pre-registered census universe (R02).

Reads only; writes universe/UNIVERSE.jsonl + DENOMINATOR.json.
The universe is frozen by SHA-256 of the sorted JSONL content. Any later
addition must go to UNIVERSE-ADDENDUM.jsonl and is excluded from the frozen
denominator.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WS = ROOT.parents[1]
AES = WS / "AES"
U = ROOT / "universe"


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


rows: list[dict] = []


def add(surface: str, kind: str, component: str, capability: str, *,
        legacy_ref: str = "NEW", gap_hint: str = "", seed_refs: list[str] | None = None,
        source_locator: str = "", extra: dict | None = None) -> None:
    n = sum(1 for r in rows if r["surface"] == surface) + 1
    sid = f"HCS-{surface.split('_')[0]}-{n:03d}"
    row = {
        "stable_id": sid,
        "dedup_key": f"{surface}|{kind}|{capability.lower().replace(' ', '_')}|{legacy_ref}",
        "legacy_ref": legacy_ref,
        "surface": surface,
        "row_kind": kind,
        "component": component,
        "capability": capability,
        "gap_hint": gap_hint,
        "seed_refs": seed_refs or [],
        "source_locator": source_locator,
        "pre_registered_at": now(),
    }
    if extra:
        row.update(extra)
    rows.append(row)


# ---------------------------------------------------------------- S1 toolchain
S1 = "S1_TOOLCHAIN"
caps = load(ROOT / "receipts/ckrs-capabilities-mounted.stdout.txt")["capabilities"]
for c in caps:
    st = c.get("status", "")
    gap = "" if st in ("AVAILABLE", "AVAILABLE_CONFIGURED") else f"CKRS capability status={st}: {c.get('basis','')[:180]}"
    add(S1, "ckrs_capability", "AES-CKRS 0.9.0", c["capability"],
        gap_hint=gap or c.get("basis", ""), source_locator="receipts/ckrs-capabilities-mounted.stdout.txt",
        extra={"ckrs_status": st, "ckrs_basis": c.get("basis", "")})

for cap, loc in [
    ("QMD doctor (qmd-doctor)", "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/qmd.py"),
    ("QMD sectionize/init/index/update/search pipeline", "AES-CKRS/plugin-dist/ckrs/scripts/ckrs.py"),
    ("Parser parse-mature (pdfplumber/pypdfium2/docx/openpyxl/pptx/OCR)", "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/parsing.py"),
    ("U1 GET-only public web channel + operator-fed intake", "AES-CKRS/plugin-dist/ckrs/config/ckrs/knowledge/connectors/u1-policy.json"),
    ("Native host receipt / native-plan / fanout fixture separation", "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/builtin.py"),
    ("KnowledgeStore RAW/STRUCTURE/ACL/EvidenceSpan persistent journal", "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py"),
    ("evidence-verify / evidence-challenge / report-audit / manifest tools", "receipts/ckrs-plugins-mounted.stdout.txt"),
    ("AES-CKRS runtime module identity / plugin tree hash", "AES-CKRS/plugin-dist/ckrs/scripts/ckrs.py"),
]:
    add(S1, "ckrs_route", "AES-CKRS 0.9.0", cap, gap_hint="Route availability must be bound to actual invocation receipt", source_locator=loc)

for comp, ver, rev, loc in [
    ("AES plugin", "1.1.2", "p2-20261229", "AES/plugin-dist/aes/plugin.json"),
    ("AES-CKRS plugin", "0.9.0", "p1-20261228", "AES-CKRS/plugin-dist/ckrs/plugin.json"),
    ("PA Blueprint Compiler plugin", "0.6.1", "r23-20261227", "AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler/plugin.json"),
    ("PA FDE Stack plugin", "0.5.1", "r23-20261227", "AES-PA-ASES/plugin-dist/pa-ases-fde-stack/plugin.json"),
]:
    add(S1, "plugin_component", comp, f"{comp} {ver} build {rev}", source_locator=loc,
        extra={"declared_version": ver, "declared_build_revision": rev})

for cap, loc, gap in [
    ("AES goal-to-deliverable run facade (aes run / r23 run)", "AES/src/aes/r23/run_facade.py", "Live PDP/PEP depth and real host rollout remain TEST_ENV_ONLY"),
    ("AES P2 Wave0/Wave3/Tuned/U1/lane pipeline (aes p2)", "AES/src/aes/p2/p2_cli.py", "Ten p2 subcommands are reachable only via CLI; not every action auto-invoked"),
    ("AES r23 gate/registry/transition validation (aes r23)", "AES/src/aes/r23/ambp_r23.py", "Structural validation only; not host attestation"),
    ("AES policy pack PDP/explain (aes policy)", "AES/src/aes/r21/policy_engine.py", "Evaluator works; not proven to be the PEP for every runtime action"),
    ("AIKD runtime (facts-only, never decision authority)", "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/aikd.py", "AVAILABLE_CANDIDATE_PARTIAL_PREVIEW; transition AIKD_DECISION disabled"),
    ("CEE v1 (DESCRIPTIVE_ONLY description layer)", "AES/src/aes/cee_v1.py", "Declared descriptive only; never relative-advantage/release gate"),
    ("SBB v1 (side-effect-free library layer)", "AES/src/aes/sbb_v1.py", "Library only; no install/authority"),
    ("OPA/Cedar evaluator boundary (stdlib policy engine; no OPA/Cedar runtime)", "AES/src/aes/r21/policy_runtime.py", "OPA shadow only / Cedar not installed; dependency-free guard"),
]:
    add(S1, "aes_control_surface", "AES 1.1.2 p2", cap, gap_hint=gap, source_locator=loc)
add(S1, "excluded_phase", "AES 1.1.2 p2", "Wave5 eval set (pass^k / preamble budget / semantic mutants)",
    gap_hint="Explicitly excluded/deferred to later phase; not claimed complete",
    seed_refs=["SEED-WAVE5"], source_locator="AES/evidence/p2/TRANSITION-GUARD-RECEIPT.json")

# ------------------------------------------- S2 installed/repo/tag/remote gap
S2 = "S2_INSTALLED_REPO_TAG_REMOTE"
for cap, loc, gap in [
    ("Codex active marketplace AES 1.1.2 build r23-20261227 (824 files) vs frozen repo P2 build p2-20261229 (901 files)",
     "codex-local-plugins/fullstack-v112-20261226/aes/plugin.json", "INSTALLED_DRIFT: active plugin is r23, not frozen P2; missing P2 modules/tests/files"),
    ("Codex active marketplace CKRS 0.9.0 build r23-20261227 (71 files) vs repo plugin-dist p1-20261228 (73 files)",
     "codex-local-plugins/fullstack-v112-20261226/ckrs/plugin.json", "INSTALLED_DRIFT: tree 1588e306.../61aad57f... != pinned c3c33712...; doctor --ckrs-root cache fails"),
    ("Codex active marketplace PA Blueprint Compiler 0.6.1 r23-20261227 (62 files)",
     "codex-local-plugins/fullstack-v112-20261226/pa-ases-blueprint-compiler/plugin.json", "Exact match with repo plugin-dist"),
    ("Codex active marketplace PA FDE Stack 0.5.1 r23-20261227 (64 files)",
     "codex-local-plugins/fullstack-v112-20261226/pa-ases-fde-stack/plugin.json", "Exact match with repo plugin-dist"),
    ("Stale duplicate Codex cache: created-by-me-remote/ckrs/0.9.0 build r20-20261226 (59 files, tree f7a86329...)",
     "C:/Users/user/.codex/plugins/cache/created-by-me-remote/ckrs/0.9.0/plugin.json", "DUPLICATE_STALE_INSTALL: old CKRS r20 still present and indexed in skill list r4/r7"),
    ("Claude Code seat stable mount AES 1.1.2 build r20-20261226 (766 files)",
     "fleet/seat2-claude-code/mount/aes-stable-1.1.2/aes/plugin.json", "INSTALLED_DRIFT: seat mount is r20; no parity claim; P2 e2e records drift"),
    ("Hermes trial install AES 1.1.2 r20 zip (766 files) + CKRS/PA inner chain",
     "hermes-aes-fullstack-trial-2026-12-26-final/README.md", "HISTORICAL_HOST_INSTALL: 2026-12-26 selftest 29/29; not refreshed to P1/P2"),
    ("Muse VM edition (2026-12-24 local-folder overlay + bridge muse.2)",
     "MUSE-EDITION-2026-12-24/AES_MUSE版_本地資料夾安裝_2026-12-24.md", "REMOTE_UNVERIFIED: no authorized channel; historical doctor PASS via local-folder overlay; loop anchor defect noted"),
    ("AES git tag v1.1.2-p2-20261229 points to sealed code b21af0e; HEAD 5556779 is 2 post-seal evidence commits",
     "receipts/git-state.json", "EXPLAINED_BY_SEAL_POLICY: post-seal evidence commits (Owner acceptance / standing authorization) do not change sealed code tag"),
    ("AES-CKRS git tag v0.9.0-r23-20261227 = 07f8187, but HEAD a5395c0 is 4 commits later; AES.lock source_commit=a5395c0 while release_tag=v0.9.0-r23-20261227",
     "receipts/git-state.json", "TAG_COMMIT_DRIFT: lock text pairs tag with commit that tag does not point to; tag v0.9.0 points b6f53da (older)"),
    ("AES-PA-ASES git tag v0.1.0-r23-20261228-p0r8 points at HEAD 9e1dbb5; no remote",
     "receipts/git-state.json", "TAG_HEAD_MATCH; upstream_remote removed per AES.lock"),
    ("AES origin remote https://github.com/shw097-team/AES.git; AES-CKRS and AES-PA-ASES have no remote",
     "receipts/git-state.json", "REMOTE_CONFIGURED_FOR_AES_ONLY; no network/push performed in this census"),
]:
    add(S2, "installed_drift", "Multi-host install", cap, gap_hint=gap, source_locator=loc,
        seed_refs=["SEED-TUNED-ROUTING"] if "Tuned" in cap else [])

# ------------------------------------------------------------ S3 doc claims
S3 = "S3_DOC_CLAIMS"
for cap, loc, gap in [
    ("AES README says Current release AES 1.1.2 build r20-20261226 · tag v1.1.2",
     "AES/README.md:7-9", "STALE_DOC: frozen subject is P2 build p2-20261229 / tag v1.1.2-p2-20261229; README not updated"),
    ("AES README says CKRS 0.9.0 GPT package 58-file zip / tree 7ed12f... / manifest c49a420b...",
     "AES/README.md:13-16", "STALE_DOC: repo plugin-dist CKRS now p1-20261228 73 files, manifest 0e34cf9d..., tree c3c33712..."),
    ("AES README carries r23 additive revision and r22 closure, no P2 section",
     "AES/README.md:5-10", "MISSING_CURRENT_DOC: P2 seal/owner acceptance not reflected in AES README/AGENTS"),
    ("AES AGENTS.md status table: r23 additive revision, AMBP r20, inner chain versions; claim ceiling TEST_ENV_ONLY",
     "AES/AGENTS.md:38-50", "STALE_DOC: r23/P1/P2 state not reflected; claim ceiling honest"),
    ("AES GLOSSARY: TEST_ENV_ONLY/public_release semantics",
     "AES/GLOSSARY.md:1-15", "DECLARED_HONEST: no overclaim; definitions match policy"),
    ("AES-CKRS README: 0.9.0 build r20-20261226, 58 files, tree 7ed12f..., tag v0.9.0",
     "AES-CKRS/README.md:3-12", "STALE_DOC: plugin-dist is build p1-20261228 73 files, tree c3c33712...; tag v0.9.0 points older commit"),
    ("AES-CKRS STATUS/RELEASE-STATUS: 0.9.0 build r20-20261226; regression 153 passed; tree 7ed12f...",
     "AES-CKRS/STATUS.md:1-12", "STALE_DOC: not matching current repo plugin-dist or lock source_commit"),
    ("AES-CKRS VERSION.json current_release 0.9.0 build r20-20261226 / plugin_tree 7ed12f...; updated_at 2026-12-26",
     "AES-CKRS/VERSION.json", "STALE_VERSION_FILE: does not record r23/p1-20261228 build or current tree"),
    ("PA Blueprint Compiler / FDE README + QUALIFICATION-STATUS declarations",
     "AES-PA-ASES/README.md; AES-PA-ASES/QUALIFICATION-STATUS.md", "DECLARED_LOCAL_TESTED: qualification/release boundaries declared; verify against plugin-dist"),
    ("Plugin manifests (AES/CKRS/Compiler/FDE) buildRevision values",
     "AES/plugin-dist/aes/plugin.json; AES-CKRS/plugin-dist/ckrs/plugin.json; AES-PA-ASES/plugin-dist/*/plugin.json", "MANIFEST_TRUTH: actual plugin-dist revisions are p2-20261229 / p1-20261228 / r23-20261227; docs lag"),
    ("Evidence TSV / index claim rows (EVIDENCE-INDEX-PEV3.tsv, AMBP/r23/generated/acceptance.tsv)",
     "AES/evidence/p1-pev3/EVIDENCE-INDEX-PEV3.tsv; AES/AMBP/r23/generated/acceptance.tsv", "STALE_STATUS: r23 generated acceptance.tsv still NOT_RUN while P1 closeout marks DONE; evidence index hashes may be stale"),
]:
    add(S3, "doc_claim", "Documentation claim surface", cap, gap_hint=gap, source_locator=loc)

# ------------------------------------------------------------- S4 host adapt
S4 = "S4_HOST_ADAPTATION"
for cap, loc, gap in [
    ("Codex native host: config marketplace aes-fullstack-v112-20261226 loaded; plugin cache r23; host-probe structural only",
     "C:/Users/user/.codex/config.toml; receipts/aes-doctor.stdout.txt", "INSTALLED_DRIFT + no host attestation; host_authenticity_verified=false"),
    ("Claude Code seat thin adapter (aes-adapter/aes_thin_adapter.py, read-only CLI wrapper, mount r20)",
     "fleet/seat2-claude-code/aes-adapter/aes_thin_adapter.py; fleet/seat2-claude-code/specs/ADAPTER-SPEC.md", "PARTIAL: adapter exists; mount stale r20; no P2 installed"),
    ("Hermes host bridge (tools/hermes_aes_host_bridge.py + skills) tested 2026-12-26",
     "hermes-aes-fullstack-trial-2026-12-26-final/tools/hermes_aes_host_bridge.py", "HISTORICAL_TESTED; not P2; host authenticity false"),
    ("Muse VM host bridge (aes-muse-bridge-1.0.0-muse.2) local-folder overlay",
     "MUSE-EDITION-2026-12-24/aes-muse-bridge-1.0.0-muse.2.manifest.json", "REMOTE_UNVERIFIED; historical bridge only; loop anchor defect"),
    ("AES host-probe (tools list -> capability observation; portable fallback; never host auth)",
     "AES/src/aes/host_adapter.py; AES/src/aes/host_v1.py", "STRUCTURAL_ONLY: probe not attestation; requires tools json"),
    ("AES child_runtime resolver (pinned CKRS/PA owner runtime; fail-closed ambiguity)",
     "AES/src/aes/child_runtime.py", "ACTUAL_RUN: doctor resolved repo CKRS; cache r23 rejected BINDING_MISMATCH"),
]:
    add(S4, "host_adapter", "Host adaptation", cap, gap_hint=gap, source_locator=loc)

# -------------------------------------------------------- S5 Orca/second seat
S5 = "S5_ORCA_SECOND_SEAT"
for cap, loc, gap in [
    ("Orca Manual + read-only worker profile (static 51/51 pass; live apply BLOCKED_OWNER_MUST_OPEN)",
     "fleet/seat2-claude-code/specs/ORCA-READONLY-PROFILE.md", "STATIC_ONLY: no live Orca profile/worker-start verification"),
    ("R-P1-02 Orca V5 live apply/worker-start (BLOCKED_OWNER_MUST_OPEN; T13 Orca V5 not done)",
     "AES/AMBP/governance/P1-BACKLOG.tsv; construction/AES-P2-UPGRADE-2026-12-29-01/TASKS.tsv", "OWNER_BOUNDARY; T13 direct harness closure; not in residual ledger"),
    ("Direct Claude Code 2.1.314 read-only harness via OpenCode Go deepseek-v4.1-flash-1214",
     "AES/evidence/p2/DIRECT-REVIEW-HARNESS.json; fleet/seat2-claude-code/receipts/TRIAL-RECEIPT.json", "CROSS_HARNESS_READ_ONLY; unsigned, same model family as reviewer, not independent OS principal"),
    ("Seat2 isolated trial V1-V6 (version/config invariants/headless read-only trial)",
     "fleet/seat2-claude-code/trial/raw/V1..V6", "TESTED_HISTORICAL: V6 PASS; V5 live owner blocker"),
    ("Seat3 OpenCode standby (fleet/seat3-opencode) + OMP isolated trial (localhost mock only)",
     "fleet/seat3-opencode/STANDBY-RULES.md; fleet/l1l2-lite/omp-isolated-trial/README.md", "STANDBY/TRIAL_ONLY: no real L2 dispatch; R-FLEET-06 boundary"),
    ("Second-seat dual-run T02 / model chain Tuned candidate (router fallback only, active_routing_changed=false)",
     "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/evidence/T02/DUAL-RUN-DIFF.json; AES/evidence/p2/TUNED-PACKAGE.json", "CANDIDATE_PENDING_OWNER_ACCEPTANCE; no active routing change"),
]:
    add(S5, "second_seat", "Orca / second seat", cap, gap_hint=gap, source_locator=loc,
        seed_refs=["SEED-T11-T12", "SEED-TUNED-ROUTING"] if "R-P1-02" in cap or "T02" in cap else [])

# ------------------------------------------------------------ S6 policy pack
S6 = "S6_POLICY_PACK"
pp = load(AES / "core/policies/aes-owner-policy-pack.v1.0.json")
for dc in pp["decision_classes"]:
    add(S6, "policy_decision_class", "Owner Policy Pack 1.0.0", f"{dc['class_id']} — {dc.get('title_zh','')}",
        legacy_ref=f"POLICY-DC:{dc['class_id']}", source_locator="AES/core/policies/aes-owner-policy-pack.v1.0.json",
        extra={"policy_rule_id": dc["rule_id"], "policy_default_verdict": dc["default_verdict"],
               "policy_match": dc.get("match")})
for fb in pp["forbid_list"]:
    add(S6, "policy_forbid", "Owner Policy Pack 1.0.0", f"{fb['rule_id']} — {fb.get('title_zh','')}",
        legacy_ref=f"POLICY-FB:{fb['rule_id']}", source_locator="AES/core/policies/aes-owner-policy-pack.v1.0.json",
        extra={"policy_rule_id": fb["rule_id"], "policy_match": fb.get("when"),
               "policy_default_verdict": "FORBID"})
for k, v in pp["escalation"]["exception_classes"].items():
    add(S6, "policy_escalation", "Owner Policy Pack 1.0.0", f"exception_class {k}",
        legacy_ref=f"POLICY-ESC:{k}", source_locator="AES/core/policies/aes-owner-policy-pack.v1.0.json",
        extra={"policy_rule_id": v.get("rule_id"), "policy_default_verdict": "ESCALATE"})
for k, v in pp["amendment"]["classes"].items():
    add(S6, "policy_amendment", "Owner Policy Pack 1.0.0", f"amendment class {k}",
        legacy_ref=f"POLICY-AMD:{k}", source_locator="AES/core/policies/aes-owner-policy-pack.v1.0.json",
        extra={"policy_default_verdict": v.get("version_bump")})
for key, desc in [
    ("budget_model", "budget hard caps / reserve-charge / anti-splitting"),
    ("facts_model", "facts PIP schema; self-report never authorizes; unknown fail-closed"),
    ("receipt_model", "AES_POLICY_DECISION_V1 receipt hash-chain"),
    ("odd", "ODD-AES-PRIVATE-SINGLE-OWNER-1 in/out of scope"),
]:
    add(S6, "policy_core_block", "Owner Policy Pack 1.0.0", desc,
        legacy_ref=f"POLICY-BLOCK:{key}", source_locator=f"AES/core/policies/aes-owner-policy-pack.v1.0.json#{key}")
add(S6, "policy_gap", "Owner Policy Pack 1.0.0", "CLASS-R-01 release/outward action class (public repo branch push visibility gap)",
    legacy_ref="CLASS-R-01", gap_hint="P1-BACKLOG DISPOSITIONED_P1 but no policy change/ledger entry; GIT_PUSH_BRANCH OWNER_BRANCH with evidence -> AUTO even for public visibility (probe)",
    seed_refs=["SEED-CLASS-R-01"], source_locator="AES/AMBP/governance/P1-BACKLOG.tsv:12; AES/core/policies/aes-owner-policy-pack.v1.0.json")
add(S6, "policy_boundary", "AES policy engine", "OPA/Cedar evaluator boundary (shadow only; no runtime install; dependency-free guard)",
    gap_hint="OPA SHADOW_ONLY, Cedar NOT_INSTALLED; require_policy_dependency_free",
    seed_refs=["SEED-OPA-CEDAR"], source_locator="AES/src/aes/r21/policy_runtime.py:4411-4434; AES/AMBP/governance/FOUR-TRANSITION-POINTS.json")

# -------------------------------------------------------- S7 AMBP governance
S7 = "S7_AMBP_GOVERNANCE"
reqs = load(AES / "AMBP/r23/bindings/requirements.json")["requirements"]
for r in reqs:
    add(S7, "r23_requirement", "AMBP r23", f"{r['requirement_id']} — {r.get('text','')[:120]}",
        legacy_ref=r["requirement_id"], source_locator="AES/AMBP/r23/bindings/requirements.json",
        extra={"wp_ids": r.get("wp_ids"), "acceptance_case_ids": r.get("acceptance_case_ids"),
               "oracle_ids": r.get("oracle_ids"), "policy_binding_ids": r.get("policy_binding_ids")})
for g in load(AES / "AMBP/r23/bindings/policy-bindings.json")["gate_bindings"]:
    add(S7, "r23_gate_binding", "AMBP r23", f"{g['gate_id']} policy binding {g['policy_rule_id']}",
        legacy_ref=g["gate_id"], source_locator="AES/AMBP/r23/bindings/policy-bindings.json",
        extra={"policy_rule_id": g["policy_rule_id"], "policy_default_verdict": g.get("default_verdict")})
for cap, loc, gap in [
    ("AMBP r23 denominator.json frozen sets (acceptance 14, bootstrap 15, gates 8, neg 16, oracles 14, policy_rules 8, req 14, transitions 4, wp 14)",
     "AES/AMBP/r23/denominator.json", "Denominator frozen with digest; generated acceptance.tsv still NOT_RUN"),
    ("AMBP r23 manifest.json (17 files, sha256 each)",
     "AES/AMBP/r23/manifest.json", "Manifest exists; verify file hashes vs current tree"),
    ("AMBP r23 INTENT-LEDGER / OWNER-INTENT-ANCHOR",
     "AES/AMBP/r23/intent/INTENT-LEDGER.json", "Verify intent atom coverage vs requirements"),
    ("AMBP r23 independent-spec-verifier receipt (unsigned external different harness, second-seat)",
     "AES/AMBP/r23/review/independent-spec-verifier.json", "UNSIGNED; authors=AES-main; not separate OS principal; R-P1-01 residual"),
    ("P1-BACKLOG.tsv / .json (47 rows; AE-P1/P2, R-01..R-14, R-P1-01..05, WP-PEV3, T-01..05)",
     "AES/AMBP/governance/P1-BACKLOG.tsv", "Statuses partly stale; CLASS-R-01 DISPOSITIONED_P1 without policy change; R-P1-02 not in ledger"),
    ("P1-P2-THREE-AXIS.tsv (47 rows) and P1-P2-CLASSIFICATION.tsv",
     "AES/AMBP/governance/P1-P2-THREE-AXIS.tsv", "Cross-check priority/stage/grade/status vs ledger"),
    ("RESIDUAL-LEDGER.jsonl (8 events, 4 residual ids; chain_ok=true) + P1-RESIDUAL-LEDGER-SUMMARY.json",
     "AES/AMBP/governance/RESIDUAL-LEDGER.jsonl", "Active 4 ids includes R-P1-03; effective after Owner amendment 3; R-P1-02 absent; no reopened/expired records"),
    ("RESIDUAL-PREAUTH.json + residual preauth digest pin",
     "AES/AMBP/governance/RESIDUAL-PREAUTH.json", "Check acceptor/level caps and preauth policy digest match"),
    ("P2-POLICY-PACK-STANDING.json / POLICY-PACK-STANDING.md (T11/T12 7-day standing authorization, expiry 2027-01-05)",
     "AES/evidence/p2/P2-POLICY-PACK-STANDING.json", "Standing authorization stored in evidence/policy; T11/T12 WAITING_TRIGGER_AUTHORIZED"),
    ("OWNER-ACCEPTANCE-2026-12-29.json / FIVE-CONDITIONS-RECONCILIATION.json",
     "AES/evidence/p2/OWNER-ACCEPTANCE-2026-12-29.json", "owner_acceptance=ACCEPTED; public_release=false; future_change_policy textual only"),
]:
    add(S7, "amBP_artifact", "AMBP r23 governance", cap, gap_hint=gap, source_locator=loc)

disp = (AES / "AMBP/governance/R-01..R-14-DISPOSITION.tsv").read_text(encoding="utf-8").splitlines()
for line in disp[1:]:
    if not line.strip():
        continue
    cols = line.split("\t")
    rid = cols[0]
    add(S7, "r_disposition", "AMBP governance R-01..R-14", f"{rid} — {cols[1] if len(cols)>1 else ''} ({cols[3] if len(cols)>3 else ''})",
        legacy_ref=rid, source_locator="AES/AMBP/governance/R-01..R-14-DISPOSITION.tsv",
        seed_refs=[f"SEED-{rid}"], extra={"disposition_status": cols[3] if len(cols)>3 else "",
                                           "disposition_text": cols[4] if len(cols)>4 else ""})

for sid, cap, gap, loc in [
    ("SEED-T11", "T11 conditional push tail (6 conditions; WAITING_TRIGGER_AUTHORIZED; expiry 2027-01-05 or next subject change)",
     "Not executed; gh not logged in (remote facts unresolved); no push", "construction/AES-P2-UPGRADE-2026-12-29-01/evidence/T11/CONDITIONAL-PUSH-RESULT.json"),
    ("SEED-T12", "T12 one-shot UAC elevation tail (WAITING_TRIGGER_AUTHORIZED; owner presence required; expiry 2027-01-05)",
     "Not executed; Owner did not press in window; admin receipt absent", "construction/AES-P2-UPGRADE-2026-12-29-01/evidence/T12/UAC-TAIL-RESULT.json"),
    ("SEED-PATCH-RULES", "patch rule mechanical enforcement (fake-completion-class only patches baseline + delta revalidation)",
     "Only textual future_change_policy in OWNER-ACCEPTANCE-2026-12-29.json; no runtime validator/gate found",
     "AES/evidence/p2/OWNER-ACCEPTANCE-2026-12-29.json:15"),
]:
    add(S7, "seed_governance", "AMBP/P2 governance seed", cap, gap_hint=gap, seed_refs=[sid], source_locator=loc)

fleet = load(WS / "fleet/l1l2-lite/residual-append/PACKET.json")["records"]
for rec in fleet:
    rid = rec["residual_id"]
    add(S7, "fleet_residual_boundary", "SWNF fleet ticket (out-of-AES-subject boundary)", f"{rid} ({rec['level']}) — {rec['residual_class']}",
        legacy_ref=rid, gap_hint=f"STAGED_NOT_APPENDED_TO_AES_LEDGER; global_ledger_admissible={rec['global_ledger_admissible']}; {rec['reason'][:180]}",
        seed_refs=[rid], source_locator="fleet/l1l2-lite/residual-append/PACKET.json",
        extra={"fleet_level": rec["level"], "fleet_deadline": rec["deadline_absolute"],
               "fleet_owner_ticket": rec["owner_ticket"], "fleet_admissible": rec["global_ledger_admissible"]})

# ------------------------------------------------- S8 evidence / ledger / claims
S8 = "S8_EVIDENCE_LEDGER"
for cap, loc, gap in [
    ("Subject digest 34feeb09... (1118 files) re-computed from AES root with official exclusions",
     "receipts/subject-recompute.stdout.txt", "ACTUAL_RUN match"),
    ("P2-CLOSURE.json closure digest f33ef21a... / freeze 47d2c1df... / file_count 1118",
     "AES/evidence/p2/P2-CLOSURE.json", "Verify closure/freeze digests recompute or match receipts"),
    ("Sealed pytest log PYTEST-FULL.log (969 passed / 0 failed / 5 skipped) sha256 e4e739fd...",
     "AES/evidence/p2/PYTEST-FULL.log", "TESTED_EXISTING; this census re-collects and re-runs targeted/full tests to compare"),
    ("External review round5 PASS blocking=0 (unsigned cross-harness; deepseek-v4.1-flash / Claude Code 2.1.314)",
     "AES/evidence/p2/EXTERNAL-REVIEW-DELTA.json", "UNSIGNED_REVIEW; same model family (DeepSeek) as reviewer; independence downgraded"),
    ("Residual ledger hash chain (8 events, head 9f46e1bb..., chain_ok=true)",
     "AES/AMBP/governance/RESIDUAL-LEDGER.jsonl", "Chain verified by summary; no append for P2; R-P1-03 closed outside ledger"),
    ("U1 evidence store (U1-CHANNEL-REPORT / U1-FETCH-RECEIPTS.jsonl / U1-EVIDENCE-STORE)",
     "AES/evidence/p2/U1-CHANNEL-REPORT.json", "u1_hit_claimed=false; local CKRS bridge acknowledged; no real U1 HIT"),
    ("EDL claim: r14 report status IMPROVED / same_oracle true / version 1.1.0 / ambp r18; r10 hardcodes same_oracle=True",
     "AES/evidence/r14/dogfood/edl-r14-report.json; AES/scripts/edl_r10_report.py:54-55", "EDL_CLAIM_STALE: r14 report version/revision older than subject; loop status returns STRUCTURAL_PASS_ONLY"),
    ("MODEL-CHAIN-DECISION.json candidate pending Owner acceptance (active_routing_changed=false, owner_acceptance=PENDING)",
     "AES/evidence/p2/MODEL-CHAIN-DECISION.json", "NOT_WRITTEN_BACK to active routing/policy; TUNED-PACKAGE independent_review null / PENDING while review receipt exists"),
    ("TUNED-PACKAGE.json candidate package digest 0e8c9b1b... active_routing_changed=false; provider_pin observed_receipt_sha256",
     "AES/evidence/p2/TUNED-PACKAGE.json", "Candidate only; R1-A1 provider pin not source-hash-bound; R1-A2 paired eval build trust"),
    ("PROVIDER-PIN.json source_ref fleet/.../observed-go-model-deepseek-v4.1-flash.json; source_sha256 12d643e1...",
     "AES/evidence/p2/PROVIDER-PIN.json", "Check source file exists and hash matches; R1-A1 says not resolved by validator"),
    ("PAIRED-EVAL.json (1 paired task, DESCRIPTIVE_ONLY, router fallback, no active routing decision)",
     "AES/evidence/p2/PAIRED-EVAL.json", "n=1 descriptive only; not causality/formal qualification"),
]:
    add(S8, "evidence_artifact", "Evidence/ledger surface", cap, gap_hint=gap, source_locator=loc)

for adv in [
    ("R1-A1", "Provider pin/capability_inputs not evidence-bound (tuned.py 671-672/710-711/1120-1122)"),
    ("R1-A2", "build_tuned_package stores caller paired_eval without recompute (tuned.py)"),
    ("R1-A3", "TRANSITION-GUARD-RECEIPT static all-true; transition_points.py producer not in packet"),
    ("R1-A4", "aes p2 tuned-build accepts caller --subject-digest override (p2_cli.py 205-221)"),
    ("R1-A5", "blocking severity recount case-sensitive exact lowercase (tuned.py 973-975/997-998)"),
    ("R1-A6", "P1-DISPOSITION-AUDIT declarative prose/booleans without per-claim hashes/producer"),
]:
    add(S8, "round5_advisory", "P2 external review round5 advisory", f"{adv[0]} — {adv[1]}",
        legacy_ref=adv[0], gap_hint="Non-blocking advisory; preserved for later additive hardening; not in residual ledger",
        seed_refs=["SEED-R1-A1..A6"], source_locator="AES/evidence/p2/EXTERNAL-REVIEW-DELTA.json")

for rid, desc in [
    ("R-P1-01", "AMBP r23 independent spec verifier is fresh-context local subagent (not separate OS principal)"),
    ("R-P1-02", "Seat-2 V5 Orca live apply/worker-start pending Owner opening Orca (static 51/51 pass)"),
    ("R-P1-03", "Orca dispatch unavailable; P1 delta review uses direct Claude Code read-only harness via OpenCode Go (unsigned cross-harness)"),
    ("R-P1-04", "StoryForge public repo shw097-team/StoryForge Owner-authorized public reference; trademark/LICENSE cleanup before commercialization"),
    ("R-P1-05", "Consolidated single-UAC trust-root package preverified but not elevated in P1 (thin signing frozen standby)"),
]:
    add(S8, "residual_p1", "P1 residual", f"{rid} — {desc}", legacy_ref=rid,
        gap_hint="See residual ledger/status; check expiry 2027-01-15/2027-06-26 and ledger/report drift",
        seed_refs=[f"SEED-{rid}"], source_locator="AES/AMBP/governance/RESIDUAL-LEDGER.jsonl; AES/AMBP/governance/P1-BACKLOG.tsv")

# ----------------------------------------------------------- S9 seal / restore
S9 = "S9_SEAL_RESTORE"
for cap, loc, gap in [
    ("AES tag v1.1.2-p2-20261229 -> b21af0e; release zip aes-1.1.2-p2-20261229-plugin.zip sha256 0ea19c24...; plugin tree 99b32550...; 901 files",
     "AES/core/p2-delivery-pin.json; AES/plugin-dist/aes/plugin.json", "Verify ZIP hash/tree/file_count via actual recompute"),
    ("AES P2 plugin-dist tree 901 files hash 99b32550... matches pin; cache r23 824 files differs",
     "receipts/installed-inventory (see audit script)", "INSTALLED_DRIFT: installed Codex cache is r23 (824 files) not P2 pin"),
    ("Restore drill / local sealed readback / rollback P1 LKG (P1 pin 882 files)",
     "AES/evidence/p2/INSTALLED-FINGERPRINT-E2E.json; construction/AES-P2-UPGRADE-2026-12-29-01/evidence/T10/LOCAL-SEALED-READBACK.json", "TESTED_EXISTING; verify evidence file hashes vs receipt"),
    ("Worktree clean=true; sealed code tag b21af0e; HEAD 5556779 two evidence commits after",
     "receipts/git-state.json", "EXPLAINED_BY_SEAL_POLICY"),
    ("Doctor LF/CRLF tree variant handling (expected raw c3c33712... and LF 656278...; cache r23 61aad57f fails)",
     "receipts/aes-doctor-ckrs-repo.stdout.txt; receipts/aes-doctor-ckrs-cache-v112.stdout.txt",
     "ACTUAL_RUN: repo plugin-dist accepted exact; cache r23 BINDING_MISMATCH; LF conversion probe pending"),
    ("Superseded pointer / ledger entry after B acceptance (not yet entered)",
     "research/aes-half-census-2026-12-29/ENTRY-INPUT.json (to be written)", "PENDING_ENTRY: no ledger append in research-only census; superseded=null"),
]:
    add(S9, "seal_restore", "Seal/restore surface", cap, gap_hint=gap, source_locator=loc)
add(S9, "seed", "Seal/restore seed", "doctor LF-hash seed current-state check",
    gap_hint="Probe raw vs LF-normalized CKRS tree against doctor; determine if LF defect remains",
    seed_refs=["SEED-DOCTOR-LF-HASH"], source_locator="MUSE-EDITION-2026-12-24/AES_MUSE版_本地資料夾安裝_2026-12-24.md; AES/src/aes/cli.py:112-150")

# ---------------------------------------------------------------- write/freeze
U.mkdir(parents=True, exist_ok=True)
rows.sort(key=lambda r: (r["surface"], r["stable_id"]))
jsonl = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows)
(U / "UNIVERSE.jsonl").write_text(jsonl, encoding="utf-8", newline="\n")
universe_sha = hashlib.sha256(jsonl.encode("utf-8")).hexdigest()
by_surface: dict[str, int] = {}
by_kind: dict[str, int] = {}
for r in rows:
    by_surface[r["surface"]] = by_surface.get(r["surface"], 0) + 1
    by_kind[r["row_kind"]] = by_kind.get(r["row_kind"], 0) + 1
seed_refs = sorted({s for r in rows for s in r.get("seed_refs", [])})
den = {
    "schema_version": 1,
    "kind": "AES_HALF_CENSUS_FROZEN_DENOMINATOR",
    "created_at": now(),
    "subject": {
        "tag": "v1.1.2-p2-20261229",
        "sealed_commit": "b21af0ed2a2554ba186b1cab2a4f4b4900dbc223",
        "subject_digest": "34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1",
        "file_count": 1118,
        "closure_digest": "f33ef21a0965b1ae8d9d7a626a426d3878dab44571058628d46fda34414ce6ec",
        "freeze_digest": "47d2c1df1a312cb1d7d6af1e0e01c18250bac13c699a896a6caa518d6fa716aa"
    },
    "universe_rows": len(rows),
    "universe_sha256": universe_sha,
    "by_surface": dict(sorted(by_surface.items())),
    "by_kind": dict(sorted(by_kind.items())),
    "seed_refs_in_universe": seed_refs,
    "seed_ref_count": len(seed_refs),
    "freeze_policy": "UNIVERSE.jsonl lines sorted by (surface, stable_id); frozen before census; additions only in UNIVERSE-ADDENDUM.jsonl excluded from denominator",
    "claim_ceiling": "TEST_ENV_ONLY",
    "host_authenticity_verified": False
}
(U / "DENOMINATOR.json").write_text(json.dumps(den, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                     encoding="utf-8", newline="\n")
print(json.dumps(den, ensure_ascii=False, indent=2))
