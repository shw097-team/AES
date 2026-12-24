#!/usr/bin/env python3
"""Build feature crosswalk JSON/CSV and a redacted current-state evidence file."""
from __future__ import annotations
import csv, hashlib, json, subprocess
from pathlib import Path

LANE = Path(__file__).resolve().parents[1]
WS = LANE.parents[3]

def sh(args):
    p = subprocess.run(args, cwd=WS, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout + p.stderr).strip()

rows = [
 dict(feature_id="F01", feature="Knowledge single-source RAW→STRUCTURE→SEMANTICS→JIT / AIKD / Evidence / RRR / semantic ledger",
      expected_owner="AES-CKRS", historical_intent_refs="H111;H115;H116;H117;H123;H215;S16:2669",
      authority_mix="Owner capability questions + AI package placement proposals",
      v0_6_status="PARTIAL_BASELINE", v0_0_7_status="CHILD_RUNTIME_AIKD_PRESENT",
      v1_s0_status="ABSORBED_IN_AES", v1_s1_status="MOVED_TO_CHILD",
      s1_evidence="AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py (1284 lines); AES/src/aes/knowledge_v1.py (527B adapter); commit 7104d26 tag v0.7.0; 01a2a379#o6648,#o6641; 01a2a5c2#o380",
      residual_gap="Child commit/tag is local-only (no child remote configured; no child push command post-cutoff). AES adapter resolves workspace-adjacent CKRS or installed cache; packaging/mount depends on resolver."),
 dict(feature_id="F02", feature="Knowledge Search / Research / Technical Investigation / Evidence Verification / RCA handoff",
      expected_owner="AES-CKRS", historical_intent_refs="H023;H087;H088;H094;H101;H215;S13:9,159,543-545",
      authority_mix="Owner explicit full-stack scope; AI handoff/contract design",
      v0_6_status="PARTIAL_BASELINE", v0_0_7_status="BASELINE_PLUS_HANDOFF_RUNTIME",
      v1_s0_status="BASELINE_AT_CHILD_V1_KNOWLEDGE_IN_AES", v1_s1_status="CHILD_CANONICAL_PLUS_V1_KNOWLEDGE",
      s1_evidence="CKRS plugin skills research/knowledge-search/technical-investigation remain; knowledge_v1.py adds ACL/store/receipt validators; 124 passed (01a2a379#o6641,#o6434)",
      residual_gap="Research/technical-investigation skills were pre-existing; v1 S1 proof centers on knowledge_v1 contract, not a full semantic revision of all research skills."),
 dict(feature_id="F03", feature="OIRP original-intent reconstruction / Owner-explicit vs AI-proposal authority classification",
      expected_owner="PA-ASES Blueprint Compiler", historical_intent_refs="H045-H055;H102;H105;H116;H117;H120-H123;H151-H155;H157;S11:344,425",
      authority_mix="Owner asked capability; OIRP package placement was revised by AI proposals",
      v0_6_status="ABSENT_AT_COMPILER_TAG", v0_0_7_status="OLDER_OIRP_RUNTIME_PRESENT",
      v1_s0_status="ABSORBED_IN_AES", v1_s1_status="MOVED_TO_CHILD",
      s1_evidence="AES-PA-ASES/src/pa_ases/oirp_v1.py (237 lines); AES/src/aes/oirp_v1.py (522B adapter); commit 6333584; tag pa-ases-blueprint-compiler-v0.5.0; 01a2a379#o6578,#o6585",
      residual_gap="Older oirp.py (764 lines) also exists; v1 adds a parallel *_v1 contract module at the correct owner, not a deletion of older paths. PA ZIP remains skills/reference-only."),
 dict(feature_id="F04", feature="Blueprint Compiler / AMBP 2.0 bundle / four PACK / six payload / legacy projection / Delta",
      expected_owner="PA-ASES Blueprint Compiler", historical_intent_refs="H077;H081-H083;H140;H142;H144;H193;H213;S16:195",
      authority_mix="Owner explicit compiler-upgrade question + AI architecture proposals",
      v0_6_status="BASELINE_COMPILER_PRESENT", v0_0_7_status="BASELINE_PLUS_OIRP_SBB_RCA",
      v1_s0_status="V1_COMPILER_LAYER_ABSORBED_IN_AES", v1_s1_status="MOVED_TO_CHILD",
      s1_evidence="AES-PA-ASES/src/pa_ases/compiler_v1.py (244 lines); AES/src/aes/compiler_v1.py (526B adapter); commit 6333584; 01a2a379#o6578; PA tests 756 passed/1 skip (01a2a379#o6535)",
      residual_gap="Compiler/FDE plugin-dist ZIPs carry 8/10 skills/reference files, not Python runtime; host use requires adjacent PA package/PYTHONPATH or environment resolver."),
 dict(feature_id="F05", feature="CEE comparative-evaluation reusable skill / comparison contracts",
      expected_owner="PA-ASES Blueprint Compiler (historical proposal)", historical_intent_refs="H077;H081;H082;H140;H142;H144;H248;H250",
      authority_mix="Owner explicit question about comparative evaluation; AI design and FDE-no-change boundary",
      v0_6_status="NOT_VERIFIED_AS_SHIPPED", v0_0_7_status="NOT_VERIFIED_AS_SHIPPED",
      v1_s0_status="RETAINED_IN_AES_DESCRIPTIVE", v1_s1_status="RETAINED_IN_AES_DESCRIPTIVE",
      s1_evidence="AES/src/aes/cee_v1.py (992 lines) docstring: AES v1.0.0 CEE descriptive three-convergence contracts; AMBP r14 CR-V1-13 CLOSED_V1_LOCAL_TESTED; not among six HIGH-confidence moved modules (RCA-OWNERSHIP.md:9)",
      residual_gap="Historical CEE-as-Compiler comparison skill vs current AES descriptive ledger is unresolved. Not moved in S1; do not equate DESCRIPTIVE_ONLY ledger with original comparative-evaluation capability. v0.6/v0.7 shipped CEE not independently verified in this lane."),
 dict(feature_id="F06", feature="SBB shared decision record / discovery-qualification / Compiler pre-admission + FDE TRC consumer",
      expected_owner="PA-ASES FDE Stack (runtime/TRC) + Blueprint Compiler (pre-COMPILE gate)", historical_intent_refs="H001;H004;H007;H052;H128;H129;H134;H135;H137;H214",
      authority_mix="Owner explicit SBB-before-AMBP and package placement questions; AI two-consumer design",
      v0_6_status="ABSENT_AT_TAG", v0_0_7_status="OLDER_SBB_RUNTIME_PRESENT",
      v1_s0_status="ABSORBED_IN_AES", v1_s1_status="MOVED_TO_CHILD",
      s1_evidence="AES-PA-ASES/src/pa_ases/sbb_v1.py (630 lines); AES/src/aes/sbb_v1.py (521B adapter); commit 6333584 tags compiler 0.5.0/FDE 0.4.0; 01a2a379#o6578,#o6585",
      residual_gap="S1 puts shared record validator in PA package; proof that both Compiler pre-admission and FDE TRC consume the same digest at runtime is weaker than module ownership. CR-V1-07 closure still cites AES src/aes/sbb_v1.py."),
 dict(feature_id="F07", feature="FDE RCA Specialist / bounded RCA and nine-gate contract",
      expected_owner="PA-ASES FDE Stack (CKRS consulted for evidence)", historical_intent_refs="H087;H088;H094;H095;H098;H101;H214",
      authority_mix="Owner explicit RCA/compiler questions + AI thin-RCA/handoff design",
      v0_6_status="ABSENT_AT_TAG", v0_0_7_status="OLDER_RCA_RUNTIME_PRESENT",
      v1_s0_status="ABSORBED_IN_AES", v1_s1_status="MOVED_TO_CHILD",
      s1_evidence="AES-PA-ASES/src/pa_ases/fde_v1.py (78 lines: validate_rca, nine_gate_receipt); AES/src/aes/fde_v1.py (521B adapter); commit 6333584; 01a2a379#o6578",
      residual_gap="Module ownership fixed; the canonical v1 module is compact and does not by itself prove full RCA Specialist behavior beyond contract validation."),
 dict(feature_id="F08", feature="FDE Execute / effect state machine / TRC / Oracle Lock",
      expected_owner="AES thin control plane for grant/lease/effect; FDE Stack for Execute/RCA lifecycle", historical_intent_refs="H023;H214;H212;H015;H039",
      authority_mix="Owner explicit full-stack loop; AI control/runtime split",
      v0_6_status="BASELINE_EXECUTION_ASSURE_DELIVER", v0_0_7_status="BASELINE_PLUS_RCA_SBB",
      v1_s0_status="RETAINED_AES_CONTROL_BOUNDARY", v1_s1_status="RETAINED_AES_CONTROL_BOUNDARY",
      s1_evidence="AES/src/aes/effects_v2.py remains in AES; AMBP/blueprint/03-architecture-contracts.md:15-18 assigns AES thin control plane vs FDE Execute/Assure/Deliver; RCA-OWNERSHIP.md:43 cites control-plane boundary",
      residual_gap="Boundary is a deliberate split, not a HIGH-confidence relocation. Ambiguity between 'FDE owns Execute' and AES effect/lease control remains a governance clarification item."),
 dict(feature_id="F09", feature="FDE Assure A1/A2 pytest-summary parser hardening",
      expected_owner="PA-ASES FDE Stack", historical_intent_refs="H023;H214; AMBP r14 CR-V1-09 (A1/A2 pytest summary hardening)",
      authority_mix="v1 design/contract; not a standalone Owner SemVer instruction",
      v0_6_status="OLD_ASSURE_PRESENT_NO_A1_A2_V1", v0_0_7_status="OLD_ASSURE_PRESENT_NO_A1_A2_V1",
      v1_s0_status="LOCAL_PARSER_IN_AES_TRUST_ANCHORS", v1_s1_status="MOVED_TO_CHILD",
      s1_evidence="AES-PA-ASES/src/pa_ases/assure_v1.py (60 lines: _undecorate, pytest_summary_allowed); AES/src/aes/trust_anchors.py delegates to assure_v1; commit 6333584; 01a2a5c2#o380",
      residual_gap="A1/A2 fix is at child owner; AES keeps trust-anchor orchestration/verification, which is control-plane work."),
 dict(feature_id="F10", feature="FDE Deliver install / SHA256SUMS / readback / rollback / LKG",
      expected_owner="PA-ASES FDE Stack", historical_intent_refs="H023;H214;H039;H068 (version compatibility/install/LKG); AMBP PACK03:18",
      authority_mix="Owner explicit install/verify loop; AI delivery contract",
      v0_6_status="BASELINE_DELIVER_PRESENT", v0_0_7_status="BASELINE_DELIVER_PRESENT",
      v1_s0_status="ABSORBED_IN_AES_DELIVERY_V1", v1_s1_status="MOVED_TO_CHILD",
      s1_evidence="AES-PA-ASES/src/pa_ases/delivery_v1.py (282 lines); AES/src/aes/delivery_v1.py (526B adapter); commit 6333584; CKRS isolated install probe and LKG rollback (01a2a379#o6467,#o6482)",
      residual_gap="CKRS probe covers CKRS plugin; no equivalent official isolated install probe for PA plugin runtime was found in new window. PA ZIP still lacks Python runtime."),
 dict(feature_id="F11", feature="JIT seven duties / prefab lifecycle shared harness",
      expected_owner="Shared/AES control plane; no single child owner in AMBP (spec ambiguity)", historical_intent_refs="H023;H039;H161;H214;H215",
      authority_mix="Owner explicit JIT orchestration and full-loop goals; AI harness design",
      v0_6_status="NOT_CENTRAL_NOT_VERIFIED", v0_0_7_status="NOT_CENTRAL_NOT_VERIFIED",
      v1_s0_status="AES_SHARED_IMPLEMENTATION", v1_s1_status="RETAINED_AES_SHARED_IMPLEMENTATION",
      s1_evidence="AES/src/aes/jit_v1.py (844 lines), AES/src/aes/prefab_v1.py (600 lines); AMBP r14 PACK03:10,20 calls JIT shared; RCA-OWNERSHIP.md:7,43 says no single child owner",
      residual_gap="Spec must assign/confirm shared ownership. Retaining in AES is not by itself the ownership bug, but these modules cannot serve as evidence of child execution."),
 dict(feature_id="F12", feature="AES thin control plane: activation/grant/lease/effect/acceptance/binding/stage/security/host/scope/tools/governance/audit",
      expected_owner="AES main thin control plane", historical_intent_refs="H069;H211;H212;S16:194-198;H255;H257",
      authority_mix="AI architecture + Owner integration/private-use constraints",
      v0_6_status="AES_CONTROL_PLANE_EXISTED", v0_0_7_status="AES_CONTROL_PLANE_EXISTED",
      v1_s0_status="AES_CONTROL_IMPLEMENTED", v1_s1_status="RETAINED_AES_CORRECT_BOUNDARY",
      s1_evidence="AES/src/aes/binding_v1.py, stages_v1.py, host_v1.py, security_v1.py, scope_v1.py, tools_v1.py, governance_v1.py, v1_audit.py; child_runtime.py fail-closed resolver (159 lines); 01a2a5c2#o380",
      residual_gap="Correctly retained. Residual issue is AMBP write_scope/CR closure still naming AES files for moved domain capabilities (F13)."),
 dict(feature_id="F13", feature="Version/ownership governance: AMBP write_scope, CR closure evidence, r14 mirror consistency",
      expected_owner="AES canonical governance + Owner; child scopes under three owners", historical_intent_refs="H226;H230;H231;H015;H040;H041;H042;H249",
      authority_mix="Owner explicit full-stack scope and no-shrink rule; AI/AMBP governance detail; REQ-018 permits candidate child version branches",
      v0_6_status="HISTORICAL_CHILD_PROMOTION_REAL", v0_0_7_status="HISTORICAL_CHILD_PROMOTION_REAL",
      v1_s0_status="OVERBROAD_AND_ABSORPTION_ALLOWED", v1_s1_status="STILL_OVERBROAD_GOVERNANCE_DEBT",
      s1_evidence="AES/AMBP/dag.tsv:139-150 (T138-T149 wide scopes), :187-198 (CORE src/aes), :199-209 (checks/evidence/delivery; no v1/tests); AES/AMBP/governance/CR-REGISTER.tsv:8,9,10,11,16 still cite src/aes/*_v1.py; AMBP/r14/governance/CR-REGISTER.tsv contains 20 MUST_CLOSE_BEFORE_GATE while root has 20 CLOSED_V1_LOCAL_TESTED; 01a2a5c2#o380 AF-05; RCA-OWNERSHIP.md:63",
      residual_gap="S1 code moved back to owners, but canonical AMBP scopes/closure/mirror contradiction remain. Root cause not fully closed at governance layer."),
]

out = LANE / "feature-crosswalk.json"
out.write_text(json.dumps({"schema_version": 1, "task": "T05 feature crosswalk",
    "status_key": {"ABSORBED_IN_AES": "v1 domain implementation existed only/primarily in AES repo rather than expected child",
                   "MOVED_TO_CHILD": "canonical domain implementation committed/tagged in expected child; AES thin adapter",
                   "RETAINED_IN_AES": "deliberately left in AES control/shared plane; boundary rationale recorded",
                   "STILL_OVERBROAD_GOVERNANCE_DEBT": "runtime fixed but write_scope/closure/mirror not fully reconciled"},
    "features": rows}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
cols = list(rows[0].keys())
with (LANE / "feature-crosswalk.csv").open("w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)

# Current-state read-only evidence (redacted; no env files read)
ev = ["# Direct read-only current-state verification (T05; no writes to repos)\n"]
for repo in ["AES", "AES-CKRS", "AES-PA-ASES"]:
    ev.append(f"\n## {repo}\n")
    for args in (["git","-C",repo,"status","--short","--branch"], ["git","-C",repo,"log","-3","--oneline","--decorate"],
                 ["git","-C",repo,"tag","--list"], ["git","-C",repo,"remote","-v"]):
        rc, out = sh(args); ev.append(f"$ {' '.join(args)} (rc={rc})\n{out[:2500]}\n")
for rel in ["AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py",
            "AES-PA-ASES/src/pa_ases/oirp_v1.py","AES-PA-ASES/src/pa_ases/compiler_v1.py",
            "AES-PA-ASES/src/pa_ases/sbb_v1.py","AES-PA-ASES/src/pa_ases/fde_v1.py",
            "AES-PA-ASES/src/pa_ases/delivery_v1.py","AES-PA-ASES/src/pa_ases/assure_v1.py",
            "AES/src/aes/knowledge_v1.py","AES/src/aes/oirp_v1.py","AES/src/aes/compiler_v1.py",
            "AES/src/aes/sbb_v1.py","AES/src/aes/fde_v1.py","AES/src/aes/delivery_v1.py",
            "AES/src/aes/child_runtime.py"]:
    p = WS / rel
    if p.exists():
        b = p.read_bytes(); ev.append(f"{rel}: bytes={len(b)} lines={len(b.splitlines())} sha256={hashlib.sha256(b).hexdigest()[:16]}\n")
for rel in ["AES-CKRS/releases/ckrs-0.7.0-release-receipt.json",
            "AES-CKRS/releases/ckrs-0.7.0-package-report.json",
            "AES-CKRS/releases/ckrs-0.7.0-install-probe.json",
            "AES-PA-ASES/delivery/evidence/v1-owner-runtime-2026-12-24/release-receipt.json",
            "AES/evidence/v1/delivery/remote-readback.json"]:
    p = WS / rel
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8"))
        keep = {k: d[k] for k in d if k in ("version","release_tag","release_status","archive_sha256","plugin_tree_sha256",
                "plugin_manifest_sha256","tree_match","passed","failed","skipped","main_matches","tag","remote_main_sha",
                "github_release_url","assets","claim_ceiling","host_authenticity_verified")}
        if "assets" in keep: keep["assets"] = [a.get("name") for a in keep["assets"]]
        ev.append(f"\n## {rel}\n"+json.dumps(keep, ensure_ascii=False, indent=2)[:4000]+"\n")
ev.append("\n## Scan-time cache note\n"
          "C:/Users/user/.codex/plugins/cache/aes-current-v100-20261224 mtime=02:19:20Z (after session cutoff 02:18:00Z); "
          "versions AES 1.0.0 / CKRS 0.7.0 / Compiler 0.5.0 / FDE 0.4.0; cache CKRS readback tree=0b37a6ee... matches S1 receipt. "
          "This is host filesystem evidence, not a session-recorded install command.\n"
          "\n## Remote child refs observed at 02:10:56Z (`01a2a379#o7140`)\n"
          "aes-series/aes-ckrs/main=1323841667cacc78aa30caf397e5c3415c32b1af (old CKRS 0.6.0); "
          "aes-series/aes-pa-ases/main=cca5fbe2df2130d5de97e0afd8ecfcdbbe5ba0e7 (old PA 0.4.0/0.2.0). "
          "No post-cutoff child push command observed; launch push at #o7156 pushed only AES main/tag/research branch.\n")
(LANE / "evidence" / "direct-current-state.txt").write_text("".join(ev), encoding="utf-8", newline="\n")
print("wrote crosswalk", len(rows), "rows")
