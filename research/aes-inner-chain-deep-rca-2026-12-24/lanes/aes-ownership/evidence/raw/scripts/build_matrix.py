#!/usr/bin/env python3
"""Assemble matrix.json for T04 (aes-ownership) from collected evidence JSON."""
import datetime
import json
import os
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent
BASE = RAW.parent
LANE = BASE.parent


def load(p):
    return json.load(open(p, encoding="utf-8-sig"))


mm = load(BASE / "module_metrics_s0_s1.json")
cat = load(BASE / "category_summary.json")
graph = load(BASE / "import_graph_s0_s1.json")
childv1 = load(BASE / "child_v1_metrics.json")
childdup = load(BASE / "child_duplicate_scan.json")
tests_overlap = load(BASE / "tests_and_overlap.json")
align = load(BASE / "alignment_audit.json")
xcheck = load(BASE / "cache_receipt_crosscheck.json")
probes = load(RAW / "probes/probe_results.json")

s0 = {f["rel_path"][:-3]: f for f in mm["s0"]["files"] if f["rel_path"].endswith(".py")}
s1 = {f["rel_path"][:-3]: f for f in mm["s1"]["files"] if f["rel_path"].endswith(".py")}

DOMAIN6 = ["knowledge_v1", "oirp_v1", "compiler_v1", "sbb_v1", "fde_v1", "delivery_v1"]
SHARED2 = ["jit_v1", "prefab_v1"]
CONTROL10 = ["binding_v1", "stages_v1", "host_v1", "security_v1", "evidence_v1",
             "scope_v1", "governance_v1", "tools_v1", "cee_v1", "v1_audit"]

EXPECTED_OWNER = {
    "knowledge_v1": "AES-CKRS (AMBP r14 components: Knowledge Search/AIKD/Adaptive Research/Evidence/RCA handoff)",
    "oirp_v1": "PA-ASES Blueprint Compiler (AMBP r14 components: OIRP/SBB/四 PACK/六 payload/OpenSpec/ABAR admission)",
    "compiler_v1": "PA-ASES Blueprint Compiler (AMBP r14 components: OIRP/SBB/四 PACK/六 payload/OpenSpec/ABAR admission)",
    "sbb_v1": "PA-ASES Blueprint Compiler (AMBP r14 components: SBB; shared decision record consumed by Compiler PACK03/04 and FDE TRC)",
    "fde_v1": "PA-ASES FDE Stack (AMBP r14 components: RCA Specialist/Execute/Assure/Deliver, TRC, Oracle Lock)",
    "delivery_v1": "PA-ASES FDE Stack (AMBP r14 components: Deliver/install/rollback)",
    "jit_v1": "Shared JIT harness (AMBP r14 components 'JIT harness': seven duties; no single child owner)",
    "prefab_v1": "Shared JIT/prefab harness (AMBP r14 BC/FDE/K/CORE lanes share prefab lifecycle; no single child owner)",
    "binding_v1": "AES thin control plane (version matrix/live binding)",
    "stages_v1": "AES thin control plane (RRR/ABAR/FSAR review separation)",
    "host_v1": "AES thin control plane (host matrix/routing)",
    "security_v1": "AES thin control plane (secret handling/supply chain)",
    "evidence_v1": "AES thin control plane (evidence receipt contract)",
    "scope_v1": "AES thin control plane (full-scope no-shrink invariants)",
    "governance_v1": "AES thin control plane (governance/CR crosswalk)",
    "tools_v1": "AES thin control plane (v1 tool/technology registry)",
    "cee_v1": "Shared descriptive CEE (AMBP r14 K/BC/FDE/CORE lanes; DESCRIPTIVE_ONLY; no single child owner)",
    "v1_audit": "AES thin control plane (13 audits/final gate)",
}

CLASS = {n: "domain_impl_misplaced_in_aes" for n in DOMAIN6}
CLASS.update({n: "shared_harness_runtime_in_aes" for n in SHARED2})
CLASS.update({n: "aes_thin_control_plane" for n in CONTROL10})

IMPL_TARGET = {
    "knowledge_v1": "ckrs_runtime.knowledge_v1 (AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py)",
    "oirp_v1": "pa_ases.oirp_v1 (AES-PA-ASES/src/pa_ases/oirp_v1.py)",
    "compiler_v1": "pa_ases.compiler_v1 (AES-PA-ASES/src/pa_ases/compiler_v1.py)",
    "sbb_v1": "pa_ases.sbb_v1 (AES-PA-ASES/src/pa_ases/sbb_v1.py)",
    "fde_v1": "pa_ases.fde_v1 (AES-PA-ASES/src/pa_ases/fde_v1.py)",
    "delivery_v1": "pa_ases.delivery_v1 (AES-PA-ASES/src/pa_ases/delivery_v1.py)",
}

rows = []
for name in DOMAIN6 + SHARED2 + CONTROL10:
    a, b = s0[name], s1[name]
    if name in DOMAIN6:
        s1_status = "facade_delegation_to_child_runtime"
        s1_detail = "11 LOC re-export facade; loads child module via child_runtime at import time; probe verified _impl file in child repo"
    elif name == "binding_v1":
        s1_status = "aes_control_plane_plus_lock_check"
        s1_detail = "stays AES control plane; S1 adds +58 LOC lock/tree/ZIP/commit/tag/dirty checks; legacy cache paths still hardcoded"
    else:
        s1_status = "unchanged_in_aes"
        s1_detail = "unchanged by a02ddca"
    rows.append({
        "module": name + ".py",
        "classification_s0": CLASS[name],
        "expected_owner_per_ambp_r14": EXPECTED_OWNER[name],
        "s0": {
            "loc": a["loc"], "lines": a["total_lines"],
            "functions_module_level": a["functions_module_level"],
            "functions_total": a["functions_total"], "classes": a["classes"],
            "aes_internal_imports": a["imports_categorized"]["aes_internal"],
            "child_static_imports": a["child_import_statements"],
            "sha256": a["sha256"],
        },
        "s1": {
            "loc": b["loc"], "lines": b["total_lines"],
            "functions_module_level": b["functions_module_level"],
            "functions_total": b["functions_total"], "classes": b["classes"],
            "aes_internal_imports": b["imports_categorized"]["aes_internal"],
            "child_static_imports": b["child_import_statements"],
            "sha256": b["sha256"],
            "status": s1_status,
            "impl_target": IMPL_TARGET.get(name),
            "detail": s1_detail,
        },
        "delta_loc": b["loc"] - a["loc"],
        "delta_functions_total": b["functions_total"] - a["functions_total"],
    })


def shrink(s):
    return {
        "files": s["files"], "loc": s["loc"], "total_lines": s["total_lines"],
        "functions_module_level": s["functions_module_level"],
        "functions_total": s["functions_total"], "classes": s["classes"],
        "child_static_imports": s["child_import_statements"],
    }


headline = {
    "s0_commit": "328e0e740a8ac20703828b97663ed23c6776b180",
    "s1_release_commit": "a02ddca31b84f4d6451a0c0fa1b5911e434773bc",
    "s1_main": "6d38d9628b62ee467151f026543fb2bc81f6372f",
    "s0_aes_src": shrink(cat["s0"]["all_src"]["summary"]),
    "s1_aes_src": shrink(cat["s1"]["all_src"]["summary"]),
    "v1_18_modules_s0": {
        "files": 18,
        "loc": cat["s0"]["domain_moved_6"]["summary"]["loc"] + cat["s0"]["shared_harness_2"]["summary"]["loc"] + cat["s0"]["aes_control_plane_10"]["summary"]["loc"],
        "functions_module_level": cat["s0"]["domain_moved_6"]["summary"]["functions_module_level"] + cat["s0"]["shared_harness_2"]["summary"]["functions_module_level"] + cat["s0"]["aes_control_plane_10"]["summary"]["functions_module_level"],
        "functions_total": cat["s0"]["domain_moved_6"]["summary"]["functions_total"] + cat["s0"]["shared_harness_2"]["summary"]["functions_total"] + cat["s0"]["aes_control_plane_10"]["summary"]["functions_total"],
    },
    "verdict_short": "S0 確實把 domain 實作吸收進 AES（6 個 HIGH 模組 2,488 LOC 皆 child import 0）。S1 的 6 個模組已真實改為 11-LOC facade，child 也新增同名 canonical 模組與 tag/commit/receipt（實質改善成立）；但修正只是『位置搬移 + facade』：(a) PA 兩個 plugin ZIP 與 host cache/marketplace 不封裝 pa_ases runtime，AES 從已安裝 cache 非 workspace cwd 匯入失敗；(b) child 自身 CLI 仍用舊 oirp.py/compiler.py/sbb.py/rca.py/gate.py/deliver.py，與搬入的 *_v1 並存成兩套模型；(c) AMBP write scope/CR closure/r14 mirror 未改；(d) binding_v1 仍硬編不存在的 legacy cache 路徑且不檢新 v1 runtime 檔；(e) host 同時存在舊 S0 cache 且 child_runtime cache 回退會先命中舊 ckrs-local 0.6.0。故所有權根因『只局部修』。",
}

s0_quant = {
    "commit": "328e0e740a8ac20703828b97663ed23c6776b180",
    "tree": "5810d563f548fd02e2c089f499f4747a1d496886",
    "tag_at_commit": None,
    "git_describe": "v0.11.0-5-g328e0e7",
    "authored_at": "2026-12-24 02:32:04 +0800",
    "aes_src_py_files": 43,
    "aes_src": shrink(cat["s0"]["all_src"]["summary"]),
    "categories": {
        "domain_misplaced_6": {
            **shrink(cat["s0"]["domain_moved_6"]["summary"]),
            "modules": cat["s0"]["domain_moved_6"]["modules"],
            "expected_owner": {"knowledge_v1": "AES-CKRS", "oirp_v1": "PA-ASES Blueprint Compiler",
                               "compiler_v1": "PA-ASES Blueprint Compiler", "sbb_v1": "PA-ASES Blueprint Compiler",
                               "fde_v1": "PA-ASES FDE Stack", "delivery_v1": "PA-ASES FDE Stack"},
        },
        "shared_harness_2": {**shrink(cat["s0"]["shared_harness_2"]["summary"]),
                             "modules": cat["s0"]["shared_harness_2"]["modules"],
                             "note": "JIT harness has no single child owner in AMBP r14; not counted as HIGH-confidence misplacement."},
        "aes_control_plane_10": {**shrink(cat["s0"]["aes_control_plane_10"]["summary"]),
                                  "modules": cat["s0"]["aes_control_plane_10"]["modules"]},
        "trust_anchors": {**shrink(cat["s0"]["trust_anchors"]["summary"]),
                          "note": "Contains A1/A2 pytest summary parser (59 LOC moved to PA assure_v1 at S1); module itself stays AES."},
        "other_src_24": shrink(cat["s0"]["other_src"]["summary"]),
    },
    "v1_18_share_of_src_loc": round(headline["v1_18_modules_s0"]["loc"] / cat["s0"]["all_src"]["summary"]["loc"], 4),
    "child_static_imports_in_whole_src": 0,
    "import_graph_edges": graph["s0"]["graph_edges"],
    "import_graph_note": "No src/aes module statically imports pa_ases/ckrs/ckrs_runtime at S0; domain modules import only stdlib + .control_ledger (compiler also .oirp_v1).",
    "s0_child_state_from_s0_lock": {
        "AES-CKRS": {"source_commit": "2ec70906a67aa7e7bd7c2b88079cc08d6fad53de",
                     "source_tree": "b48c57040af58b5ceaa9c2d0fba0f64e9c979052",
                     "product_version": "0.7.0", "plugin_tree_sha256": "25df2984125a6f44b1acd0c569fd29b9d84ce276bb901ff2dc119f47c79e8a7a",
                     "plugin_manifest_sha256": "690efbdc68d0843956a428adc2229af239dd1b11dd10b81d3a355efd1c35c50d",
                     "release_tag": "v0.7.0", "release_tag_existed_at_S0": False,
                     "note": "S0 lock carried release_tag v0.7.0 while tag v0.7.0 was only created 2026-12-24 09:50:48 +0800; source commit/tree were old baseline."},
        "AES-PA-ASES": {"source_commit": "8a9493e3491a76996825a6f9940ac4b7a7eb4cb8",
                        "source_tree": "54b886d660e1b492dedab09e69aae42ee5c0755f",
                        "plugins": {"pa-ases-blueprint-compiler": "0.5.0", "pa-ases-fde-stack": "0.4.0"},
                        "plugin_zip_sha256": {
                            "pa-ases-blueprint-compiler.zip": "44b57950f7ec9c6700c88c93bd1208c546a547366ceaf128034ab7117e239f8f",
                            "pa-ases-fde-stack.zip": "a51a2566f6e1ea027c501891e4402956ca4aba16b6e0e7f42ed40ae18a06b704"},
                        "release_tag": None,
                        "note": "source_commit/tree pointed to old baseline 8a9493e while versions claimed 0.5.0/0.4.0; zips were pre-S1 dirty/different bytes."},
    },
}

capabilities = [
    {
        "capability": "OIRP (source-authority ledger, route_request, delta impact)",
        "expected_owner": "PA-ASES Blueprint Compiler",
        "s0_actual_location": "AES src/aes/oirp_v1.py",
        "s0_aes_loc": s0["oirp_v1"]["loc"], "s0_aes_functions_module_level": s0["oirp_v1"]["functions_module_level"],
        "s0_child_static_imports": s0["oirp_v1"]["child_import_statements"],
        "s1_aes_location": "AES src/aes/oirp_v1.py facade (11 LOC, 0 funcs) -> child_runtime.load_pa_module('oirp_v1')",
        "s1_child_canonical": "AES-PA-ASES/src/pa_ases/oirp_v1.py (237 lines / 212 LOC / 6 top funcs, class OirpError)",
        "moved_evidence": "S0 AES oirp_v1 vs child pa_ases/oirp_v1: only docstring line 1 and import .control_ledger->.v1_common differ (2 lines). sha S0 177d7ad59633... vs child b579ed92c015...",
        "residual": "child product CLI still uses old pa_ases/oirp.py (695 LOC, 16 funcs) with different API; new oirp_v1 is consumed only by AES facade/tests.",
    },
    {
        "capability": "Compiler / AMBP 2.0 bundle (4 PACK, six payload, legacy reader/migration, compile-path receipt)",
        "expected_owner": "PA-ASES Blueprint Compiler",
        "s0_actual_location": "AES src/aes/compiler_v1.py",
        "s0_aes_loc": s0["compiler_v1"]["loc"], "s0_aes_functions_module_level": s0["compiler_v1"]["functions_module_level"],
        "s0_child_static_imports": s0["compiler_v1"]["child_import_statements"],
        "s1_aes_location": "AES src/aes/compiler_v1.py facade (11 LOC, 0 funcs) -> child_runtime.load_pa_module('compiler_v1')",
        "s1_child_canonical": "AES-PA-ASES/src/pa_ases/compiler_v1.py (244 lines / 220 LOC / 8 top funcs)",
        "moved_evidence": "only docstring line 1 and .control_ledger->.v1_common import differ (2 lines); sha S0 1be268d7a339... vs child e15ae18722c2...; child module imports pa_ases.oirp_v1.",
        "residual": "old pa_ases/compiler.py (250 LOC, 7 funcs) and bundle.py still drive PA CLI (compile_bundle/revise); two compiler models coexist.",
    },
    {
        "capability": "Knowledge / AIKD / EvidenceSpan / ACL / RRR / semantic ledger",
        "expected_owner": "AES-CKRS",
        "s0_actual_location": "AES src/aes/knowledge_v1.py",
        "s0_aes_loc": s0["knowledge_v1"]["loc"], "s0_aes_functions_module_level": s0["knowledge_v1"]["functions_module_level"],
        "s0_child_static_imports": s0["knowledge_v1"]["child_import_statements"],
        "s1_aes_location": "AES src/aes/knowledge_v1.py facade (11 LOC, 0 funcs) -> child_runtime.load_ckrs_module('knowledge_v1')",
        "s1_child_canonical": "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py (1284 lines / 1191 LOC / 18 top funcs, 2 classes)",
        "moved_evidence": "only docstring line 1 differs (1 line); sha S0 103f264b7426... vs child 8fed28d0926d...; CKRS release zip ships this runtime file.",
        "residual": "old ckrs_runtime aikd.py (1080 LOC) / r5_contracts.py (1405 LOC) / core.py still power CKRS builtin CLI; no CKRS src imports knowledge_v1 except tests.",
    },
    {
        "capability": "SBB shared decision registry + dual consumption (Compiler PACK03/04 + FDE TRC)",
        "expected_owner": "PA-ASES Blueprint Compiler",
        "s0_actual_location": "AES src/aes/sbb_v1.py",
        "s0_aes_loc": s0["sbb_v1"]["loc"], "s0_aes_functions_module_level": s0["sbb_v1"]["functions_module_level"],
        "s0_child_static_imports": s0["sbb_v1"]["child_import_statements"],
        "s1_aes_location": "AES src/aes/sbb_v1.py facade (11 LOC, 0 funcs) -> child_runtime.load_pa_module('sbb_v1')",
        "s1_child_canonical": "AES-PA-ASES/src/pa_ases/sbb_v1.py (630 lines / 535 LOC / 24 funcs)",
        "moved_evidence": "byte-identical to S0 AES sbb_v1 (sha 3e0f5549fc09... both).",
        "residual": "old pa_ases/sbb.py (395 LOC, 12 funcs, per-tool state machine) remains; AES full_scope.py validate_sbb_decision (~60 LOC) is a third SBB-shaped validator; not unified.",
    },
    {
        "capability": "FDE RCA validation + nine hard gates receipt",
        "expected_owner": "PA-ASES FDE Stack",
        "s0_actual_location": "AES src/aes/fde_v1.py",
        "s0_aes_loc": s0["fde_v1"]["loc"], "s0_aes_functions_module_level": s0["fde_v1"]["functions_module_level"],
        "s0_child_static_imports": s0["fde_v1"]["child_import_statements"],
        "s1_aes_location": "AES src/aes/fde_v1.py facade (11 LOC, 0 funcs) -> child_runtime.load_pa_module('fde_v1')",
        "s1_child_canonical": "AES-PA-ASES/src/pa_ases/fde_v1.py (78 lines / 72 LOC / 2 funcs)",
        "moved_evidence": "only docstring line 1 and .control_ledger->.v1_common differ (2 lines); sha S0 ab49b5af7653... vs child b7f696a569e6...",
        "residual": "old pa_ases/rca.py (497 LOC, 12 public funcs) + gate.py (439 LOC) remain; fde_v1 nine-gate receipt still only validates caller-provided 9 booleans (same model as S0, moved verbatim).",
    },
    {
        "capability": "Delivery install / readback / rollback / LKG / SHA256SUMS",
        "expected_owner": "PA-ASES FDE Stack",
        "s0_actual_location": "AES src/aes/delivery_v1.py",
        "s0_aes_loc": s0["delivery_v1"]["loc"], "s0_aes_functions_module_level": s0["delivery_v1"]["functions_module_level"],
        "s0_child_static_imports": s0["delivery_v1"]["child_import_statements"],
        "s1_aes_location": "AES src/aes/delivery_v1.py facade (11 LOC, 0 funcs) -> child_runtime.load_pa_module('delivery_v1')",
        "s1_child_canonical": "AES-PA-ASES/src/pa_ases/delivery_v1.py (282 lines / 258 LOC / 9 top funcs)",
        "moved_evidence": "only docstring line 1 and .control_ledger->.v1_common differ (2 lines); sha S0 b78569c40322... vs child 86be3882052e...",
        "residual": "old pa_ases/deliver.py (706 LOC, 21 funcs) remains the PA CLI delivery path; delivery_v1 is the moved AES model.",
    },
    {
        "capability": "Assure A1/A2 pytest summary parser (trust anchor gate)",
        "expected_owner": "PA-ASES FDE Stack (Assure)",
        "s0_actual_location": "AES src/aes/trust_anchors.py (pytest_summary_allowed + SUMMARY_RE/ANSI_RE/SUMMARYISH_RE + _undecorate)",
        "s0_aes_loc": 248, "s0_aes_functions_module_level": 6,
        "s0_child_static_imports": 0,
        "s1_aes_location": "AES src/aes/trust_anchors.py (212 LOC) aliases 5 symbols from child_runtime.load_pa_module('assure_v1')",
        "s1_child_canonical": "AES-PA-ASES/src/pa_ases/assure_v1.py (60 lines / 51 LOC / 2 funcs), re-exported by pa_ases/assure.py:428-436",
        "moved_evidence": "S0 trust_anchors.py removed regex/parser block (≈59 lines) and imports pa_ases.assure_v1; probe shows trust_anchors.pytest_summary_allowed.__module__ == 'pa_ases.assure_v1'.",
        "residual": "module remains AES trust anchor for anchor_path/host policy; only parser moved.",
    },
    {
        "capability": "JIT seven-duty routing / state / prefab lifecycle (shared harness)",
        "expected_owner": "Shared JIT harness (no single child owner in AMBP r14 components)",
        "s0_actual_location": "AES src/aes/jit_v1.py + src/aes/prefab_v1.py",
        "s0_aes_loc": s0["jit_v1"]["loc"] + s0["prefab_v1"]["loc"],
        "s0_aes_functions_module_level": s0["jit_v1"]["functions_module_level"] + s0["prefab_v1"]["functions_module_level"],
        "s0_child_static_imports": 0,
        "s1_aes_location": "unchanged in AES (jit_v1 772 LOC, prefab_v1 543 LOC)",
        "s1_child_canonical": "not moved; CKRS ckrs_runtime/jit.py (449 LOC, Outcome-Driven JIT research DAG O0-O8) is a separate pre-existing child JIT implementation",
        "moved_evidence": "no migration at S1",
        "residual": "ownership spec ambiguity remains (shared harness vs CKRS jit.py); prior RCA F6 acknowledges no single child owner; not resolved by S1.",
    },
    {
        "capability": "CEE descriptive convergence contracts",
        "expected_owner": "Shared descriptive CEE (AMBP r14 K/BC/FDE/CORE; DESCRIPTIVE_ONLY; no single child owner)",
        "s0_actual_location": "AES src/aes/cee_v1.py (917 LOC) + legacy src/aes/cee.py (678 LOC)",
        "s0_aes_loc": s0["cee_v1"]["loc"] + s0["cee"]["loc"] if "cee" in s0 else s0["cee_v1"]["loc"],
        "s0_aes_functions_module_level": s0["cee_v1"]["functions_module_level"] + (s0["cee"]["functions_module_level"] if "cee" in s0 else 0),
        "s0_child_static_imports": 0,
        "s1_aes_location": "unchanged in AES (cee_v1 + cee)",
        "s1_child_canonical": "not moved; PA-ASES src/pa_ases/research.py (106 LOC, preregister/record_trial/holdout) overlaps preregistration/holdout concepts",
        "moved_evidence": "no migration at S1",
        "residual": "two CEE models inside AES (cee.py vs cee_v1.py) plus PA research protocol remain; CEE owner adjudication not done.",
    },
    {
        "capability": "AES thin control plane: binding/stages/host/security/evidence/scope/governance/tools/v1_audit",
        "expected_owner": "AES thin control plane (owner authorization; AMBP component 'AES v1.0.0 thin control plane')",
        "s0_actual_location": "AES src/aes (10 modules, 4,126 LOC, 135 top funcs)",
        "s0_aes_loc": cat["s0"]["aes_control_plane_10"]["summary"]["loc"],
        "s0_aes_functions_module_level": cat["s0"]["aes_control_plane_10"]["summary"]["functions_module_level"],
        "s0_child_static_imports": 0,
        "s1_aes_location": "stays AES; binding_v1 +58 LOC (lock/tree/ZIP/commit/tag/dirty checks); other 9 unchanged",
        "s1_child_canonical": "n/a",
        "moved_evidence": "n/a",
        "residual": "binding_v1 still hardcodes legacy nonexistent cache paths and checks old child files (compiler.py/deliver.py/ckrs_runtime/__init__.py), not the v1 modules facades load.",
    },
]

s1_quants = {
    "release_commit": "a02ddca31b84f4d6451a0c0fa1b5911e434773bc",
    "release_commit_tree": "4d18ed7631f99f37e79d12ce126151c1fca2a7bb",
    "release_commit_date": "2026-12-24 10:09:34 +0800",
    "tag_v1_0_0": {"tag_object": "b814bdbb863242f507546df63d83c63ac93c5b5a", "peeled_commit": "a02ddca31b84f4d6451a0c0fa1b5911e434773bc",
                   "tagger_date": "2026-12-24 10:10:09 +0800", "subject": "AES v1.0.0 / AMBP 2026.12.23-r14 v1 ownership remediation release"},
    "main_current": {"commit": "6d38d9628b62ee467151f026543fb2bc81f6372f", "tree": "e9fe70ef1fc51df5ccdd6542c819913c98ee2897",
                     "date": "2026-12-24 10:13:20 +0800", "diff_from_release_commit": "only evidence/v1/delivery/remote-readback.json (+134/-13)"},
    "aes_src": shrink(cat["s1"]["all_src"]["summary"]),
    "categories": {
        "domain_moved_6": shrink(cat["s1"]["domain_moved_6"]["summary"]),
        "shared_harness_2": shrink(cat["s1"]["shared_harness_2"]["summary"]),
        "aes_control_plane_10": shrink(cat["s1"]["aes_control_plane_10"]["summary"]),
        "trust_anchors": shrink(cat["s1"]["trust_anchors"]["summary"]),
        "child_runtime": shrink(cat["s1"]["child_runtime_s1"]["summary"]),
        "other_src_24": shrink(cat["s1"]["other_src"]["summary"]),
    },
    "child_static_imports_in_whole_src": 0,
    "facade_dynamic_delegation_files": ["child_runtime.py", "knowledge_v1.py", "oirp_v1.py", "compiler_v1.py", "sbb_v1.py", "fde_v1.py", "delivery_v1.py", "trust_anchors.py"],
    "import_graph_edges": graph["s1"]["graph_edges"],
    "diff_328e0e7_to_a02ddca": {
        "raw": {"files_changed": 133, "insertions": 8009, "deletions": 13173},
        "ignore_cr_at_eol": {"files_changed": 133, "insertions": 1877, "deletions": 7041},
        "note": "Raw diff is inflated by CRLF/LF churn across ckrs_v050_bridge.py, orchestration.py, research_adapter.py and 3 tests. Real delta: facade replacement + child_runtime + binding lock checks + trust_anchors delegation + ownership test + docs/evidence/zip refresh.",
        "src_numstat_ignore_cr": {
            "binding_v1.py": "+58/-0", "child_runtime.py": "+159/-0 (new file)",
            "compiler_v1.py": "+11/-241", "delivery_v1.py": "+11/-279", "fde_v1.py": "+11/-75",
            "knowledge_v1.py": "+9/-1279", "oirp_v1.py": "+11/-234", "sbb_v1.py": "+9/-625",
            "trust_anchors.py": "+7/-59", "ckrs_v050_bridge.py": "+1/-1", "orchestration.py": "+1/-1",
            "research_adapter.py": "+2/-2",
        },
    },
    "s1_child_release_snapshots": {
        "AES-CKRS": {"tag": "v0.7.0", "tag_object": "cc453b0", "commit": "7104d26814309ac4635366db44775df5d9710447",
                     "tree": "c938a6024e82d118be66dcfaa8cb588fe8610d51", "date": "2026-12-24 09:50:47 +0800",
                     "commit_subject": "release: CKRS 0.7.0 v1 ownership runtime",
                     "commits_since_v0.6.0": 1, "diff_ignore_cr": {"files": 25, "insertions": 2226, "deletions": 484},
                     "runtime_added": {"plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py": "1284 lines / 1191 LOC / 18 top funcs / 2 classes",
                                       "plugin-dist/ckrs/tests/test_knowledge_v1.py": "59 lines / 51 LOC / 2 test funcs",
                                       "scripts/build_release.py": "120 lines (release builder)"},
                     "receipt": {"path": "releases/ckrs-0.7.0-release-receipt.json", "release_status": "FORMAL_RELEASED_PRIMARY",
                                 "release_tag": "v0.7.0", "rollback_lkg": "v0.6.0", "plugin_tree_sha256": "0b37a6eedb6fdf697f80bc5369d35e63719f40d1fb9f109c85b3e81466f32f7c",
                                 "plugin_manifest_sha256": "df8c3cb9807cb848250dba3309942f4fd126609a3aa7f7f661a66c171990cf73",
                                 "release_artifact_sha256": "ad804c388bfa6670fb051702078d80401e51269b54932dd2e3c525e66a8cfcea",
                                 "release_artifact_bytes": 265421, "release_artifact_files": 57,
                                 "product_tests": "124 passed", "ownership": {"knowledge_v1_owner": "CKRS plugin runtime", "aes_role": "thin adapter only"}},
                     "verified_against_repo": "tree digest 0b37a6... matches actual AES-CKRS/plugin-dist/ckrs; manifest sha df8c3c... matches plugin.json; release zip sha ad804c... matches gpt zip & receipt",
                     "remotes": "none configured (local tag/receipt only)"},
        "AES-PA-ASES": {"tags": ["pa-ases-blueprint-compiler-v0.5.0", "pa-ases-fde-stack-v0.4.0"],
                        "commit": "633358414f4d98318646799dda250a323e9d4008",
                        "tree": "625c1f6a5092f4e1eaa655deddb0d3e18fbf2a62", "date": "2026-12-24 09:48:49 +0800",
                        "commit_subject": "release: PA-ASES v1 ownership runtime 0.5.0/0.4.0",
                        "commits_since_cca5fbe": 1, "diff_ignore_cr": {"files": 35, "insertions": 1833, "deletions": 27},
                        "runtime_added": {
                            "src/pa_ases/oirp_v1.py": "237 lines / 212 LOC / 6 top funcs",
                            "src/pa_ases/compiler_v1.py": "244 lines / 220 LOC / 8 top funcs",
                            "src/pa_ases/sbb_v1.py": "630 lines / 535 LOC / 24 funcs",
                            "src/pa_ases/fde_v1.py": "78 lines / 72 LOC / 2 funcs",
                            "src/pa_ases/delivery_v1.py": "282 lines / 258 LOC / 9 top funcs",
                            "src/pa_ases/assure_v1.py": "60 lines / 51 LOC / 2 funcs",
                            "src/pa_ases/v1_common.py": "8 lines / 5 LOC / 1 func",
                            "tests/test_v1_ownership_modules.py": "103 lines / 88 LOC / 6 test funcs",
                        },
                        "receipt": {"path": "delivery/evidence/v1-owner-runtime-2026-12-24/release-receipt.json", "kind": "PAASESV1OwnerRuntimeReleaseReceipt",
                                    "owner_authorization": "AES v1.0.0 ownership RCA remediation: canonical v1 compiler/FDE capabilities landed in PA-ASES child runtime; AES thin adapters only",
                                    "plugins": {"pa-ases-blueprint-compiler": {"version": "0.5.0", "zip_sha256": "4fa8e6adff674cd91f176144d37e80b1f7fe0ef2ff337f7365d177e75a0e319b", "bytes": 8483, "files": 8, "manifest_sha256": "004213039a1a68df797b56ccf9c3e4cd1c171dad7f45b6ce7f3c8a53a71bda16", "runtime_under": "src/pa_ases"},
                                                "pa-ases-fde-stack": {"version": "0.4.0", "zip_sha256": "1b744e2876bd6bd8df3c63ff34b68ea42e655493b6750c4578764511a2251ee3", "bytes": 10830, "files": 10, "manifest_sha256": "bcd9bfcb7e5384cdceb3b2f6f61e1c953062449170e792c77e6c313a35f0ad95", "runtime_under": "src/pa_ases"}},
                                    "pytest": "756 passed, 1 skipped in 110.73s (0:01:50)",
                                    "release_class": "formal_release_primary_local",
                                    "rollback_lkg": {"pa-ases-blueprint-compiler": "0.4.0", "pa-ases-fde-stack": "0.2.0"}},
                        "verified_against_repo": "plugin zips sha 4fa8e6.../1b744e... match plugin-dist zips, gpt-upgrade zips, lock, receipt; plugin_json shas match receipt manifest_sha256; code files match receipt runtime_sha256",
                        "remotes": "none configured (local tag/receipt only)"},
    },
}

child_runtime_analysis = {
    "file": "AES/src/aes/child_runtime.py (159 lines / 137 LOC / 9 top funcs + 1 method / 1 class ChildRuntimeError)",
    "added_by": "a02ddca (new file)",
    "resolution_order_ckrs": [
        "env AES_CKRS_ROOT / CKRS_PLUGIN_ROOT / CKRS_HOME via _normalize_ckrs",
        "ancestors of child_runtime.py and cwd: base/AES-CKRS/plugin-dist/ckrs, base/codex-local-plugins/fullstack-v100/ckrs, base/ckrs; _normalize_ckrs checks base, base/plugin-dist/ckrs, base/ckrs, base/ckrs/0.7.0 then base/ckrs/<version dirs sorted by name reverse> for scripts/ckrs_runtime/__init__.py",
        "Path.home()/.codex/plugins/cache glob */ckrs/* and */ckrs, sorted(reverse=True) by path string",
    ],
    "resolution_order_pa": [
        "env AES_PA_ASES_ROOT / PA_ASES_ROOT / PA_ASES_HOME via _normalize_pa",
        "ancestors of child_runtime.py and cwd: base/AES-PA-ASES/src, base/src, base/AES-PA-ASES; _normalize_pa checks base, base/src, base/AES-PA-ASES/src for pa_ases/__init__.py",
        "NO home cache fallback for PA-ASES",
    ],
    "load_paths": {
        "load_ckrs_module(name)": "inserts root/scripts at sys.path[0]; imports f'ckrs_runtime.{name}'",
        "load_pa_module(name)": "inserts resolved root at sys.path[0]; imports f'pa_ases.{name}'",
        "facades": "6 modules call load_*_module once at import time, copy all non-underscore names into module globals via dir(_impl); no local functions/classes remain",
        "trust_anchors": "loads pa_ases.assure_v1 at import time and aliases SUMMARY_RE, ANSI_RE, SUMMARYISH_RE, _undecorate, pytest_summary_allowed",
    },
    "fail_closed_mechanism": {
        "when_owner_root_found_but_import_fails": "ChildRuntimeError CHILD_RUNTIME_LOAD_FAILED:<owner> wrapping exception",
        "when_owner_root_not_found": "tries ambient importlib.import_module(module_name); if that fails raises ChildRuntimeError CHILD_RUNTIME_MISSING:<owner>",
        "note": "fail-closed holds only when module is not importable from ambient sys.path; ambient import fallback can load an unintended copy if sys.path already contains one.",
    },
    "probe_results": {
        "sandbox_workspace": probes["p1_facade_delegation_sandbox"]["stdout"][:2000],
        "sandbox_ownership_test_rc": probes["p1b_ownership_test_sandbox"]["returncode"],
        "sandbox_ownership_test_stdout": probes["p1b_ownership_test_sandbox"]["stdout"].strip(),
        "simulated_empty_host": probes["p2_fail_closed_simulated_empty_host"]["stdout"][:2000],
        "real_new_cache_nonworkspace_cwd": probes.get("p4_new_cache_nonworkspace_cwd", {}).get("stdout", "")[:2000],
        "real_old_cache_runtime": probes.get("p5_old_cache_runtime", {}).get("stdout", "")[:1000],
        "current_marketplace_dir_nonworkspace_cwd": probes.get("p6_current_marketplace_nonworkspace_cwd", {}).get("stdout", "")[:1800],
        "cache_ckrs_candidates_sorted_desc": probes.get("p7_cache_ckrs_candidate_dirs_sorted_desc"),
    },
    "empirical_conclusion": "Facade delegation is real inside a workspace that has sibling AES-CKRS/plugin-dist/ckrs and AES-PA-ASES/src (probe: _impl files resolve to child repos; assertions pass). Fail-closed codes fire when no owner runtime is reachable. BUT from the installed new host cache with cwd outside workspace, resolve_ckrs_root picks stale cache/ckrs-local/ckrs/0.6.0 (lexicographic reverse sort) and resolve_pa_root returns null -> knowledge_v1 import fails CHILD_RUNTIME_LOAD_FAILED:AES-CKRS and oirp_v1/trust_anchors fail CHILD_RUNTIME_MISSING:AES-PA-ASES. From workspace marketplace dir, PA resolves only because workspace sibling AES-PA-ASES/src is an ancestor.",
}

s0s1 = {
    "aes_src_loc": {"s0": 18694, "s1": 16427, "delta": -2267, "pct": -12.13},
    "aes_src_lines": {"s0": 20485, "s1": 17979, "delta": -2506},
    "aes_src_files": {"s0": 43, "s1": 44, "delta": 1, "note": "+src/aes/child_runtime.py"},
    "aes_functions_module_level": {"s0": 499, "s1": 439, "delta": -60},
    "aes_functions_total": {"s0": 555, "s1": 482, "delta": -73},
    "aes_classes": {"s0": 14, "s1": 10, "delta": -4},
    "domain6_loc": {"s0": 2488, "s1": 66, "delta": -2422, "pct": -97.35},
    "domain6_functions_module_level": {"s0": 67, "s1": 0, "delta": -67},
    "domain6_functions_total": {"s0": 81, "s1": 0, "delta": -81},
    "domain6_share_of_aes_src_loc": {"s0": round(2488 / 18694, 4), "s1": round(66 / 16427, 4)},
    "shared_harness2_loc": {"s0": 1315, "s1": 1315, "delta": 0},
    "control_plane10_loc": {"s0": 4126, "s1": 4180, "delta": 54, "note": "binding_v1 +54 LOC (273->327); others unchanged"},
    "trust_anchors_loc": {"s0": 248, "s1": 212, "delta": -36, "functions": {"s0": 6, "s1": 4}},
    "child_runtime_loc": 137,
    "child_added_v1_runtime_loc": {
        "ckrs_knowledge_v1": 1191, "pa_oirp_v1": 212, "pa_compiler_v1": 220,
        "pa_sbb_v1": 535, "pa_fde_v1": 72, "pa_delivery_v1": 258,
        "pa_assure_v1": 51, "pa_v1_common": 5,
        "total": 1191 + 212 + 220 + 535 + 72 + 258 + 51 + 5,
        "pure_moved_domain6": 1191 + 212 + 220 + 535 + 72 + 258,
    },
    "moved_verbatim_check": {
        "knowledge_v1": {"diff_lines_vs_s0_aes": 1, "kind": "docstring first line only", "identical": False},
        "oirp_v1": {"diff_lines_vs_s0_aes": 2, "kind": "docstring + import .control_ledger->.v1_common", "identical": False},
        "compiler_v1": {"diff_lines_vs_s0_aes": 2, "kind": "docstring + import .control_ledger->.v1_common", "identical": False},
        "sbb_v1": {"diff_lines_vs_s0_aes": 0, "kind": "byte-identical", "identical": True},
        "fde_v1": {"diff_lines_vs_s0_aes": 2, "kind": "docstring + import .control_ledger->.v1_common", "identical": False},
        "delivery_v1": {"diff_lines_vs_s0_aes": 2, "kind": "docstring + import .control_ledger->.v1_common", "identical": False},
        "assure_v1": {"moved_from": "AES trust_anchors.py pytest_summary_allowed block", "note": "reformatted; same regex/A1-A2 logic"},
    },
    "child_added_release_churn": {
        "CKRS_7104d26_vs_1323841_ignore_cr": {"files": 25, "insertions": 2226, "deletions": 484},
        "PA_6333584_vs_cca5fbe_ignore_cr": {"files": 35, "insertions": 1833, "deletions": 27},
        "AES_a02ddca_vs_328e0e7_ignore_cr": {"files": 133, "insertions": 1877, "deletions": 7041},
        "AES_raw": {"files": 133, "insertions": 8009, "deletions": 13173},
    },
}

tests = {
    "aes_v1_tests": {
        "s0": {"files": 49, "test_functions": 55, "loc": 3809, "lines": 4353, "files_touching_six_domain_modules": 16},
        "s1": {"files": 50, "test_functions": 58, "loc": 3854, "lines": 4409, "files_touching_six_domain_modules": 17,
               "new_file": "v1/tests/test_ownership_inner_chain.py (56 lines, 3 test functions)"},
        "delta": {"files": 1, "test_functions": 3},
    },
    "aes_legacy_tests": {
        "s0_s1_same": {"files": 28, "test_functions": 265, "loc": 7329, "lines": 8436},
        "changed_files_at_s1": ["tests/test_ambp_r8_upgrade.py (tree pin 25df->0b37)", "tests/test_cli_and_isolation.py (tree pin)", "tests/test_orchestration.py (tree pin)"],
    },
    "child_tests": {
        "ckrs": {
            "v0.6.0_static": {"plugin_dist_tests": {"files": 5, "test_functions": 45}, "root_tests": {"files": 25, "test_functions": 79}},
            "v0.7.0_static": {"plugin_dist_tests": {"files": 6, "test_functions": 47}, "root_tests": {"files": 25, "test_functions": 79}},
            "delta": {"new_files": ["plugin-dist/ckrs/tests/test_knowledge_v1.py"], "new_test_functions": 2},
            "receipt": "releases/ckrs-0.7.0-pytest-receipt.json: 124 passed in 154.74s (raw log sha 5a6380...)",
            "new_tests_run_in_lane_copy": "2 passed in 0.11s",
        },
        "pa_ases": {
            "v0.4.0_static": {"tests": {"files": 37, "test_functions": 275}},
            "v0.5.0_0.4.0_static": {"tests": {"files": 38, "test_functions": 281}},
            "delta": {"new_files": ["tests/test_v1_ownership_modules.py"], "new_test_functions": 6},
            "receipt": "delivery/evidence/v1-owner-runtime-2026-12-24/pytest-receipt.json: 756 passed, 1 skipped in 110.73s (raw sha 896568...)",
            "new_tests_run_in_lane_copy": "6 passed in 0.18s",
        },
    },
    "do_s1_tests_call_child_runtime": {
        "answer": "YES indirectly for behavior tests, NO for explicit child-runtime/fail-closed/installed-mount coverage.",
        "details": [
            "16 pre-existing v1 requirement test files import aes.{oirp_v1,compiler_v1,knowledge_v1,sbb_v1,fde_v1,delivery_v1} and call their functions; after S1 those names are re-exported from child modules, so calls execute real child code (not mocks).",
            "No test file in v1/tests or tests/ uses unittest.mock/MagicMock around child_runtime; conftest only monkeypatches aes.orchestration shutil/subprocess for process-probe determinism.",
            "New v1/tests/test_ownership_inner_chain.py (3 tests) checks: _impl.__file__ contains 'AES-CKRS' or 'AES-PA-ASES'; facade source text lacks selected implementation tokens; trust_anchors.pytest_summary_allowed.__module__=='pa_ases.assure_v1'; expected child files exist in workspace sibling.",
            "No test asserts ChildRuntimeError/CHILD_RUNTIME_MISSING/CHILD_RUNTIME_LOAD_FAILED, isolated host without workspace siblings, or installed-cache resolution.",
            "Factual inconsistency: legacy tests/test_cli_and_isolation.py::test_runtime_has_no_pa_ases_or_ckrs_imports still asserts AES src has no static pa_ases/ckrs import; it passes only because delegation uses importlib strings.",
        ],
    },
    "child_stdout_surface": {
        "PA_new_v1_imported_by_src": ["assure.py re-exports assure_v1 only"],
        "PA_cli_still_uses": ["oirp.py", "compiler.py", "assure.py", "deliver.py", "rca.py", "gate.py", "chain.py", "tasks.py"],
        "CKRS_new_v1_imported_by_src": [],
        "CKRS_builtin_still_uses": ["aikd.py", "artifacts.py", "audit.py", "jit.py"],
    },
}

release_alignment = {
    "aes_release_pin": align["aes_release_pin"],
    "aes_release_zip": {k: align["aes_release_zip"].get(k) for k in ("sha256", "bytes", "file_count", "runtime_py_count", "runtime_total_files", "sha256_in_release_pin", "bytes_in_release_pin", "file_count_in_release_pin", "has_child_runtime_py", "has_knowledge_v1_py", "version_manifest")},
    "aes_src_vs_plugin_dist_runtime": align["aes_src_vs_plugin_dist_runtime"],
    "aes_core_vs_plugin_dist_core": align["aes_core_vs_plugin_dist_core"],
    "gpt_v100_sha256sums": align["gpt_v100"]["sha256sums_listed"],
    "gpt_zips": {k: {kk: align["gpt_v100"][k].get(kk) for kk in ("sha256", "bytes", "file_count", "matches_sums", "has_knowledge_v1_py", "has_pa_v1_py", "version_manifest")} for k in ("aes-1.0.0-plugin.zip", "ckrs-0.7.0-skills-plugin.zip", "pa-ases-blueprint-compiler-0.5.0.zip", "pa-ases-fde-stack-0.4.0.zip")},
    "lock_vs_children": align["lock_vs_child_repos"],
    "child_receipts_vs_repo_hashes": xcheck,
    "zip_runtime_presence": {
        "aes-1.0.0-plugin.zip": "contains runtime/src/aes (44 py incl child_runtime + 6 facades); no pa_ases/ckrs runtime inside (expected; separate plugin zips)",
        "ckrs-0.7.0-skills-plugin.zip": "57 files; contains scripts/ckrs_runtime/knowledge_v1.py (and other runtime py) -> child runtime distributable",
        "pa-ases-blueprint-compiler-0.5.0.zip": "8 files: plugin.json + references + skills only; NO src/pa_ases -> new oirp_v1/compiler_v1/sbb_v1/assure_v1 NOT packaged",
        "pa-ases-fde-stack-0.4.0.zip": "10 files: plugin.json + references + skills only; NO src/pa_ases -> new fde_v1/delivery_v1/assure_v1 NOT packaged",
        "consequence": "Installing the PA plugin ZIPs (or the new host cache/marketplace built from them) provides no pa_ases runtime; AES facades for 5 PA modules + trust_anchors cannot resolve owner runtime without env override or workspace sibling AES-PA-ASES/src.",
    },
    "child_tags_receipts": {
        "CKRS": {"tag": "v0.7.0", "commit": "7104d26", "receipt": "present, formal_release_primary_local, 124 passed"},
        "PA": {"tags": ["pa-ases-blueprint-compiler-v0.5.0", "pa-ases-fde-stack-v0.4.0"], "commit": "6333584", "receipt": "present PAASESV1OwnerRuntimeReleaseReceipt, 756 passed/1 skipped"},
        "remotes": "child repos have no remotes; cannot verify remote push/Release; receipts self-declare local only",
    },
    "binding_v1_s1": {
        "added_checks": ["lock manifest sha vs actual ckrs plugin.json", "lock PA zip sha vs actual plugin-dist zips", "git HEAD/tree vs lock source_commit/source_tree for CKRS & PA", "git status dirty -> CHILD_REPO_DIRTY", "lock release_tag exists in child git tags", "matrix_digest recompute check"],
        "still_hardcoded_legacy_cache_paths": [
            "~/.codex/plugins/cache/created-by-me-remote/pa-ases-blueprint-compiler/0.5.0",
            "~/.codex/plugins/cache/created-by-me-remote/pa-ases-fde-stack/0.4.0",
            "~/.codex/plugins/cache/ckrs-local/ckrs/0.7.0",
        ],
        "runtime_source_checked": ["AES-PA-ASES/src/pa_ases/compiler.py", "AES-PA-ASES/src/pa_ases/deliver.py", "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/__init__.py"],
        "gap": "does not check the v1 runtime files actually imported by facades (pa_ases/{oirp_v1,compiler_v1,sbb_v1,fde_v1,delivery_v1,assure_v1}.py, ckrs_runtime/knowledge_v1.py); does not observe the real v100 cache/marketplace; stale legacy cache paths remain empty.",
    },
}

host_cache = {
    "sources": "alignment_audit.json host_cache + cache_receipt_crosscheck.json + probes",
    "old_cache_aes_fullstack_v100": {
        "aes_runtime_src_files": 43, "has_child_runtime_py": False,
        "knowledge_v1_sha256": "103f264b7426... (same as S0 AES knowledge_v1, 54350 bytes, internal implementation)",
        "plugin_json_version": "1.0.0",
        "ckrs": {"files": 63, "tree_digest": "25df2984125a6f44b1acd0c569fd29b9d84ce276bb901ff2dc119f47c79e8a7a (old 0.6.0-based tree, != repo 0b37a6...)", "has_knowledge_v1": False, "plugin_json_version": "0.7.0"},
        "pa_compiler": {"files": 8, "has_src_or_runtime_dir": False, "has_pa_ases_py": False, "version": "0.5.0"},
        "pa_fde": {"files": 10, "has_src_or_runtime_dir": False, "has_pa_ases_py": False, "version": "0.4.0"},
        "meaning": "S0-era installed cache; old AES implementation still on host; stale CKRS tree.",
    },
    "new_cache_aes_current_v100_20261224": {
        "aes_runtime_src_files": 44, "matches_repo_src_44_of_44": True,
        "has_child_runtime_py": True, "facade_knowledge_v1_sha256": "e4df54d6cfe0... (527 bytes)",
        "plugin_json_version": "1.0.0",
        "ckrs": {"files": 65, "tree_digest": "0b37a6eedb6fdf697f80bc5369d35e63719f40d1fb9f109c85b3e81466f32f7c (== repo/lock)", "has_knowledge_v1": True, "knowledge_v1_sha256": "8fed28d0926d...", "plugin_json_version": "0.7.0"},
        "pa_compiler": {"files": 8, "has_src_or_runtime_dir": False, "has_pa_ases_py": False, "version": "0.5.0"},
        "pa_fde": {"files": 10, "has_src_or_runtime_dir": False, "has_pa_ases_py": False, "version": "0.4.0"},
        "marketplace_source": "codex-local-plugins/current-v100-20261224 matches cache for sampled key files; both enabled in ~/.codex/config.toml with old aes-fullstack-v100 and legacy marketplaces (enabled=true).",
        "probe_from_nonworkspace_cwd": "resolve_ckrs_root -> cache/ckrs-local/ckrs/0.6.0 (stale); resolve_pa_root -> null; knowledge_v1 import CHILD_RUNTIME_LOAD_FAILED:AES-CKRS; oirp_v1 and trust_anchors import CHILD_RUNTIME_MISSING:AES-PA-ASES.",
        "probe_from_workspace_marketplace_dir": "PA resolves to workspace AES-PA-ASES/src via ancestor; succeeds only because workspace repo siblings exist.",
    },
    "drift_summary": "Old cache = S0 runtime; new cache = S1 AES/CKRS but PA runtime absent; both coexist on host and config enables both. Legit host drift measurable; not modified by this lane.",
}

governance_gaps = [
    {"id": "GOV-1", "severity": "P1", "title": "AMBP r14 dag.tsv E01-E12 write_scope allows AES+children cross-repo and src/aes",
     "evidence": "AES/AMBP/dag.tsv lines 139-150 T138-T149 write_scope='src/aes; AES-PA-ASES; AES-CKRS; tests; plugin-dist; release'; T143 line 144 (OIRP/AMBP) and T144 line 145 (SBB/Tool) explicitly allow src/aes. Unchanged by a02ddca (only AMBP/r14/FULL-SCOPE-ACCEPTANCE.json changed under AMBP).",
     "impact": "Canonical governance still permits absorbing child capabilities into AES; code moved, contract not fixed."},
    {"id": "GOV-2", "severity": "P1", "title": "v1/tests has no write_scope in AMBP dag.tsv; T198-T208 use checks/evidence/v1/delivery",
     "evidence": "0 matches for 'v1/tests' in AES/AMBP/dag.tsv; lines 199-209 T198-T208 write_scope='checks; evidence/v1; delivery'; T186-T197 CORE scope='src/aes/plan_registry.py; ...' (line 187+); T174-T185 FDE includes src/aes/effects_v2.py (line 175+).",
     "impact": "v1 acceptance tests were delivered without an explicit write scope; ownership of test authority not fixed."},
    {"id": "GOV-3", "severity": "P1", "title": "CR-REGISTER closure evidence still cites AES src/aes/*_v1.py for moved domain capabilities",
     "evidence": "AES/AMBP/governance/CR-REGISTER.tsv lines 8,9,10,11,12,13,16: CR-V1-07 src/aes/sbb_v1.py; CR-V1-08 src/aes/compiler_v1.py; CR-V1-09 src/aes/trust_anchors.py; CR-V1-10/11/12 src/aes/knowledge_v1.py; CR-V1-15 src/aes/delivery_v1.py; all CLOSED_V1_LOCAL_TESTED. After S1 those AES files are 11-LOC facades (trust_anchors delegates parser). CR register unchanged by S1.",
     "impact": "Closure receipts now point at delegating stubs; audit trail no longer identifies canonical child implementation/test/receipts."},
    {"id": "GOV-4", "severity": "P1", "title": "AMBP/r14 mirror status contradicts canonical root",
     "evidence": "AES/AMBP/r14/README.md:4 says 'runtime v1.0.0 與 Release 尚未實作' while AES/AMBP/README.md:4 says v1 runtime implemented and CRs closed; AES/AMBP/r14/ lacks OWNER-AUTHORIZATION-2026-12-23-v1-loop.md (root has it); sources.json/dag.tsv/WORKSTREAMS.tsv/TRACEABILITY.tsv root vs r14 identical hashes. S1 changed only AMBP/r14/FULL-SCOPE-ACCEPTANCE.json.",
     "impact": "Mirror ambiguity remains; status truth depends on root vs r14 text."},
    {"id": "GOV-5", "severity": "P1", "title": "v1 single-owner audit checks only owner_count/canonical writer/plugins, not capability placement",
     "evidence": "AES/evidence/v1/audits/single-owner.json metrics {authority_sha256, canonical_writer:'main', owner_count:1, plugins:[ckrs, pa-ases-blueprint-compiler, pa-ases-fde-stack]}; PASS at S0 and S1 (summary.json all 13 PASS).",
     "impact": "Governance audits could not detect S0 absorption and do not verify S1 delegation/child packaging."},
    {"id": "GOV-6", "severity": "P1", "title": "v1/tests legacy runtime isolation test conflicts with delegation architecture",
     "evidence": "AES/tests/test_cli_and_isolation.py::test_runtime_has_no_pa_ases_or_ckrs_imports asserts no ^(from|import) (pa_ases|ckrs) lines in src/aes/*.py; S1 facades use importlib strings so it still passes, but test intent forbids explicit child dependency.",
     "impact": "Test suite encodes pre-remediation 'AES self-contained' assumption; not updated at S1."},
    {"id": "GOV-7", "severity": "P2", "title": "S1 docs updated only README.md / AGENTS.md / plugin-dist README; RELEASE-v1.0.0.md / CLOSEOUT.md / HANDOFF.md still S0 wording",
     "evidence": "git diff --ignore-cr-at-eol --name-only 328e0e7..a02ddca lists README.md/AGENTS.md/plugin-dist/aes/README.md but not RELEASE-v1.0.0.md/CLOSEOUT.md/HANDOFF.md; S0 RELEASE-v1.0.0.md lists '*_v1' as newly added AES runtime; S0 CLOSEOUT claims PA-ASES Compiler 0.5.0/FDE 0.4.0 CKRS 0.7.0 delivered; S0 HANDOFF says v1 runtime complete.",
     "impact": "Readers of release notes/handoff at S1 may still infer AES owns implementations."},
]

residual_dup = [
    {"id": "DUP-1", "severity": "P1", "title": "Moved v1 modules are not wired into child product runtime; child still runs old parallel implementations",
     "evidence": {
         "PA": "src/pa_ases/cli.py imports .oirp, .compiler, .deliver, .rca, .gate, .assure (old); chain.py imports .compiler/.deliver/.assure; tasks.py imports .compiler/.deliver; only reference to any new v1 module outside its own file is assure.py:429 re-exporting assure_v1. Old modules: oirp.py 695 LOC/16 fn, sbb.py 395/12, compiler.py 250/7, rca.py 497/12, gate.py 439/5, deliver.py 706/8, assure.py 402/7.",
         "CKRS": "no src module references knowledge_v1 (only tests + knowledge_v1 itself); builtin.py imports aikd, artifacts, audit, jit (old). Old: aikd.py 1080 LOC/25 funcs, r5_contracts.py 1405/31, core.py 478/24, jit.py 449/14.",
     },
     "impact": "Duplicate models remain inside each child with different APIs/semantics; canonicality of moved modules is only by file placement + AES facade/tests, not by child's own product consumption."},
    {"id": "DUP-2", "severity": "P1", "title": "AES still contains other domain-shaped/overlapping logic not migrated",
     "evidence": "AES S1: full_scope.py validate_sbb_decision (SBB-LI record validator ~60 LOC, third SBB validator), paases_bridge.py verify_bundle (166 LOC AMBP bundle verifier vs compiler_v1/compiler.py), cee.py 678 LOC + cee_v1.py 917 LOC two CEE models (and PA research.py 106 LOC preregister/trial/holdout overlap), ckrs_v050_bridge.py 535 LOC + research_adapter.py 604 LOC + ckrs_bridge.py 129 LOC CKRS artifact readers, jit_v1.py 772 LOC + prefab_v1.py 543 LOC shared harness alongside CKRS jit.py 449 LOC.",
     "impact": "Prior RCA labeled many of these AES control-plane adapters or spec ambiguity; S1 did not move/reconcile them. Whether they are duplicate implementations needs owner adjudication; risk of semantic drift remains."},
    {"id": "DUP-3", "severity": "P1", "title": "Binding_v1 verifies old child files, not the v1 runtime actually loaded by facades; real cache not observed",
     "evidence": "AES/src/aes/binding_v1.py: build_version_matrix runtime_source uses pa_root/src/pa_ases/compiler.py, pa_root/src/pa_ases/deliver.py, ckrs_root/plugin-dist/ckrs/scripts/ckrs_runtime/__init__.py; cache_dir hardcodes ~/.codex/plugins/cache/created-by-me-remote/... and ckrs-local/... (nonexistent). S1 added lock/dirty/tag checks but left these unchanged.",
     "impact": "Binding can PASS while new child v1 modules or installed cache are wrong/missing; drifts to real host cache undetected."},
]

old_s0_evidence = [
    {"source": "AES@328e0e7 README.md §2", "claim": "Maps OIRP v1 to oirp_v1.py, AMBP 2.0 to compiler_v1.py, knowledge to knowledge_v1.py, SBB to sbb_v1.py, RCA/9 gates to fde_v1.py, install/rollback to delivery_v1.py as AES v1 runtime capabilities; '版本綁定... local plugin-dist／archive bytes／live tree 對齊'.",
     "status_at_s0": "Misleading for ownership: implementations were in AES; child lock pointed old commits (CKRS 2ec7090/tree b48c..., PA 8a9493e/tree 54b8...) while claiming CKRS 0.7.0/Compiler 0.5.0/FDE 0.4.0 and release_tag v0.7.0 that did not exist yet.",
     "status_at_s1": "README.md/AGENTS.md corrected at a02ddca to thin control plane + delegation + child canonical owner table; plugin-dist/aes/README.md also corrected."},
    {"source": "AES@328e0e7 RELEASE-v1.0.0.md", "claim": "Lists '新增 runtime（v1 modules）：... oirp_v1, compiler_v1, ... knowledge_v1, ... sbb_v1 ... fde_v1 ... delivery_v1' as AES-added runtime.",
     "status_at_s0": "Accurate only as file list; misleads on ownership.",
     "status_at_s1": "UNCHANGED at a02ddca/6d38d96 (not in diff); still S0 wording."},
    {"source": "AES@328e0e7 CLOSEOUT.md", "claim": "Implementation includes 'v1 runtime 模組、... PA-ASES Compiler 0.5.0／FDE 0.4.0、CKRS 0.7.0 live binding' and full acceptance.",
     "status_at_s0": "Overstates child delivery: child versions were dirty/uncommitted; no tags/receipts.",
     "status_at_s1": "UNCHANGED at a02ddca (not in diff); at S1 child tags/receipts exist but CLOSEOUT still implies AES v1 modules."},
    {"source": "AES@328e0e7 HANDOFF.md", "claim": "v1 runtime complete with executable modules in repo, 24 REQs etc.",
     "status_at_s0": "Ownership-misleading; ignores child implementation absence.",
     "status_at_s1": "UNCHANGED at a02ddca."},
    {"source": "AES@328e0e7 AMBP (sources/dag/CR) + AMBP/r14 README", "claim": "Declarative child ownership (components lines 1168-1190) but write scopes allow src/aes; r14 README says runtime not yet implemented.",
     "status_at_s0": "Contradictory governance; enabled AES absorption.",
     "status_at_s1": "AMBP sources/dag/CR unchanged at a02ddca; r14 README still says not implemented while root README says implemented."},
    {"source": "research/aes-v1.0.0-release-2026-12-24/RCA-OWNERSHIP.md (line 9 '已採取的修正', F1-F6)", "claim": "6 HIGH modules moved to child runtime; AES thin adapters; PA assure_v1 added; child-owner tests + AES facade regression; AMBP scope/closure gaps documented but not rewritten.",
     "status": "Post-S1 candidate. Core ownership claims verified true for the 6 modules + assure_v1 + new tests. But it does not record: PA runtime absent from plugin ZIP/host cache, child product CLI still uses old modules (two models remain), cache fallback stale ckrs-local precedence, binding_v1 legacy cache paths/runtime_source gap. If read as 'complete closure' it is incomplete."},
    {"source": "research/aes-ckrs-loop-rca-2026-12-24/evidence/crosswalk.json (previous round)", "claim": "S0 snapshot 2026-12-24T01:15Z/01:33Z; AES v1.0.0 branch head 328e0e7; child repos uncommitted/narrow WIP; C05-C10 etc.",
     "status": "Accurate for S0 snapshot; explicitly labels later remediation as boundary evidence. Must not be presented as current S1 state without noting S1 commits."},
]

improvements = [
    "6 HIGH modules replaced by 11-LOC facades (66 LOC total, 0 functions/classes), loading child modules via child_runtime at import time; AES sandbox probe confirms _impl.__file__ in AES-CKRS/AES-PA-ASES and calls return child results.",
    "Child repos now have real commits/tags/receipts: AES-CKRS 7104d26 (v0.7.0, tree c938a60, plugin tree 0b37a6...), AES-PA-ASES 6333584 (Compiler 0.5.0 / FDE 0.4.0, tree 625c1f6); committed runtime modules exist and are byte/≈byte copies of S0 AES implementations.",
    "CKRS plugin dist/zip/release receipt align: tree digest 0b37a6... matches repo plugin-dist & new cache; manifest sha df8c3c... matches; release zip sha ad804c... matches gpt zip; knowledge_v1 packaged inside CKRS zip.",
    "PA plugin zips sha 4fa8e6.../1b744e... match plugin-dist, gpt zips, lock, receipt; plugin.json manifest hashes match receipt; build-plugins.py versions updated from 0.4.0/0.2.0 to 0.5.0/0.4.0.",
    "AES lock/profile/release-pin/AES zip/gpt SHA256SUMS align at S1: lock child commits/trees/manifest/zip hashes match actuals; plugin-dist/aes runtime 44/44 equals src; release zip sha ca0f814b... bytes 807458 files 148 match release-pin; gpt all 4 zips match SHA256SUMS.",
    "binding_v1 adds lock/ZIP/manifest/commit/tree/dirty/tag checks and matrix_digest recalc.",
    "New tests added: AES ownership regression 3 tests (passes in sandbox copy 3 passed), PA 6 ownership tests (passed in lane copy), CKRS 2 knowledge_v1 tests (passed in lane copy).",
    "AES src LOC reduced 18,694 -> 16,427 (-2,267, -12.1%); domain6 LOC 2,488 -> 66 (-97.4%); functions total 555 -> 482 (-73).",
]

rca = {
    "root_cause_restated": "R1 ownership/scope drift: declarative child ownership in AMBP was undermined by permissive E/CORE write scopes (src/aes allowed cross-repo), CR closure pointing to src/aes/*_v1.py, and c7fdb15 landing 18 v1 modules in AES; the implementation code for OIRP/Compiler/Knowledge/SBB/FDE/Delivery (2,488 LOC) lived in AES with zero child imports. R2 verification proxy: tests/receipts/version labels/binding treated AES self-contained green as child capability truth; 'single-owner' audit only counts owners.",
    "fixed_at_s1": [x["id"] if isinstance(x, dict) else x for x in []],
    "fixed": [
        "Location of the 6 HIGH domain implementations: AES facades 11 LOC each delegate to child runtime (verified).",
        "Child repo provenance for these modules: commits/tags/receipts and byte content exist at S1; CKRS tree/digest/receipt/zip align; PA zips/receipts/lock align.",
        "Assure A1/A2 parser moved to PA pa_ases.assure_v1 with AES trust_anchors delegating.",
        "Tests added at both owner and AES facade layers; child new tests pass; AES ownership test passes in sandbox.",
        "AES docs README/AGENTS/plugin-dist README updated; binding_v1 lock/dirty checks added.",
    ],
    "partial": [
        "Ownership root cause is only LOCATION-fixed. Duplication persists: child product CLI/runtime still uses old oirp.py/compiler.py/sbb.py/rca.py/gate.py/deliver.py/aikd.py/r5_contracts.py/jit.py; moved *_v1 modules are parallel, consumed only by AES facades/tests (except assure.py re-export).",
        "Distribution/mount: PA compiler/FDE plugin ZIPs and host cache/marketplace contain no pa_ases runtime; AES installed package cannot resolve PA runtime outside workspace sibling (probe verified failure).",
        "child_runtime cache resolution: lexicographic reverse sort picks stale cache/ckrs-local/ckrs/0.6.0 ahead of new caches; PA has no cache fallback; host config has old & new marketplaces enabled simultaneously.",
        "Governance contracts not updated: AMBP dag.tsv write scopes, CR-REGISTER closure evidence, r14 mirror status, single-owner audit semantics, legacy isolation test.",
        "binding_v1 still hardcodes legacy cache paths and checks old child files instead of v1 modules.",
    ],
    "residual_p0": [
        {"id": "P0-1", "title": "Installed-host delegation cannot resolve PA-ASES runtime (packaging/mount gap)",
         "detail": "PA compiler 0.5.0 & FDE 0.4.0 plugin zips (8/10 files) and new host cache/marketplace carry only plugin.json/skills/references; no src/pa_ases. child_runtime.resolve_pa_root has no cache fallback. From installed new cache with non-workspace cwd: aes.oirp_v1 and aes.trust_anchors fail CHILD_RUNTIME_MISSING:AES-PA-ASES. So AES 1.0.0 installed package is not self-contained for delegated capabilities."},
        {"id": "P0-2", "title": "Stale cache precedence: child_runtime picks old ckrs-local 0.6.0 before new caches; old S0 cache remains enabled on host",
         "detail": "probes: cache glob sorted(reverse=True) order is ckrs-local/ckrs/0.6.0 > aes-fullstack-v100/ckrs/0.7.0 > aes-current-v100-20261224/ckrs/0.7.0; from installed new cache non-workspace cwd resolve_ckrs_root -> 0.6.0 -> aes.knowledge_v1 raises CHILD_RUNTIME_LOAD_FAILED:AES-CKRS. Host config enables aes-fullstack-v100 (S0 runtime with internal implementations), aes-current-v100-20261224 and legacy marketplaces all at once; old cache CKRS tree 25df... vs repo 0b37...."},
    ],
    "residual_p1": [
        {"id": "P1-1", "title": "Child internal duplicate models remain (v1 moved modules not consumed by child product CLI)"},
        {"id": "P1-2", "title": "AMBP write scopes / CR closure / r14 mirror / single-owner audit not updated; contracts still permit AES absorption"},
        {"id": "P1-3", "title": "binding_v1 legacy cache paths + checks old child files not v1 runtime; live binding can pass while delegated files missing"},
        {"id": "P1-4", "title": "Other AES domain-shaped overlaps unadjudicated (full_scope.validate_sbb_decision, paases_bridge.verify_bundle, cee.py/cee_v1.py vs PA research.py, ckrs_v050_bridge/research_adapter, jit_v1/prefab_v1 vs CKRS jit.py)"},
        {"id": "P1-5", "title": "Tests lack explicit fail-closed/installed-mount coverage; legacy test forbids static child imports; S0 release notes/CLOSEOUT/HANDOFF stale at S1"},
    ],
    "recommendations": [
        "Package PA runtime: either include src/pa_ases in PA plugin dist/zip (and rebuild cache) or define explicit installed runtime path contract; add PA cache fallback consistent with CKRS.",
        "Fix child_runtime cache selection: sort by semver/version and prefer explicit/current marketplace or verify tree digest; remove dependency on stale ckrs-local; fail on ambiguous/multiple owners or pin expected commit/tree.",
        "Unify child implementation: point PA CLI/chain and CKRS builtin to the moved v1 modules (or retire one model) so child product runtime actually consumes canonical v1 code; add child regression for CLI path.",
        "Update AMBP r14 canonical contracts (additive CR): narrow E01-E12 write scopes to child owner repos, add v1/tests scope, update CR closure evidence to child files/tests/receipts, reconcile r14 mirror README/auth file, extend single-owner audit to check ownership placement.",
        "Update binding_v1 to inspect real v100 cache/marketplace paths and verify SHA256 of v1 runtime files (or child lock manifest listing them).",
        "Update S1 release notes/CLOSEOUT/HANDOFF and legacy isolation test; add tests for ChildRuntimeError paths and installed-cache-only execution.",
    ],
}

limitations = [
    "Claim ceiling TEST_ENV_ONLY; host_authenticity_verified=false. All findings are local read-only analysis + lane-local sandbox probes.",
    "Did not run full AES pytest suite (332/323 test functions) or child full suites (CKRS receipt 124 passed; PA receipt 756 passed/1 skipped); those counts are cited from committed receipts (UNVERIFIED locally). Only new ownership test files were executed in lane copies: AES 3 passed, PA 6 passed, CKRS 2 passed.",
    "Did not modify product repos/tags/caches/config; host cache drift measured read-only. Cache probes imported runtime from read-only paths with -B / PYTHONDONTWRITEBYTECODE=1.",
    "No network/remote verification: AES remote readback receipt claims tag v1.0.0 at a02ddca and main 6d38d96 (not independently re-fetched); CKRS/PA repos have no remotes, so child tags/receipts are local-only.",
    "S0 child worktree dirty state is taken from prior-round boundary evidence; this lane verified via S0 lock and commit timestamps that S0 lock pointed at old child commits while release tag v0.7.0/child commits were created at 09:48-09:50 +0800 (after S0 02:32).",
    "Static function counts include nested functions/methods; LOC = non-blank non-comment lines. Child test function static counts (126 CKRS functions vs receipt 124 passed) may differ due to collection/parametrization; receipts are cited as reported.",
    "Some classification judgments (CEE/jit/prefab shared ownership; AES bridges as legitimate adapters vs duplicate) are based on AMBP r14 component table + prior RCA; these remain owner-adjudication items, not settled runtime failures.",
    "Diff stats reported both raw and --ignore-cr-at-eol because S1 commit normalized CRLF/LF across several files (notably ckrs_v050_bridge.py, orchestration.py, research_adapter.py).",
]

matrix = {
    "schema_version": 1,
    "kind": "AES_INNER_CHAIN_DEEP_RCA_T04_AES_OWNERSHIP_MATRIX",
    "task": "T04",
    "lane": "aes-ownership",
    "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "claim_ceiling": "TEST_ENV_ONLY",
    "host_authenticity_verified": False,
    "workspace": "C:/Projects/Agent_Workspace/AES_Workspace",
    "headline_verdict": headline,
    "s0_quantitative": s0_quant,
    "module_ownership_matrix": rows,
    "capability_dispatch_matrix": capabilities,
    "s1_quantitative": s1_quants,
    "s1_facade_verification": {
        "summary": "6 HIGH domain modules are genuine 11-LOC delegation facades; 0 local functions/classes; import-time child load; verified by static diff + sandbox probe + ownership test. trust_anchors delegates parser to pa_ases.assure_v1.",
        "facades": {
            name: {
                "s1_loc": s1[name]["loc"], "s1_lines": s1[name]["total_lines"],
                "s1_functions_module_level": s1[name]["functions_module_level"],
                "s1_functions_total": s1[name]["functions_total"],
                "s1_classes": s1[name]["classes"],
                "s1_sha256": s1[name]["sha256"],
                "s0_sha256": s0[name]["sha256"],
                "s1_imports": s1[name]["imports_categorized"],
                "delegates_to": IMPL_TARGET[name],
            } for name in DOMAIN6
        },
        "s1_domain6_total": {"loc": 66, "lines": 84, "functions": 0, "classes": 0},
        "remaining_logic_in_domain6": "Only docstring + `from .child_runtime import ... as _load_owner_module` + `_impl = _load_owner_module(...)` + 3-line dir() re-export loop per module.",
        "residual_duplicate_implementation_elsewhere": residual_dup,
        "child_runtime_analysis": child_runtime_analysis,
        "sandbox_probes": {
            "workspace_layout_probe_rc": probes["p1_facade_delegation_sandbox"]["returncode"],
            "ownership_test_rc": probes["p1b_ownership_test_sandbox"]["returncode"],
            "ownership_test_stdout": probes["p1b_ownership_test_sandbox"]["stdout"].strip(),
            "fail_closed_probe_rc": probes["p2_fail_closed_simulated_empty_host"]["returncode"],
        },
    },
    "s0_to_s1_quantitative": s0s1,
    "tests_matrix": tests,
    "release_alignment": release_alignment,
    "host_cache_drift": host_cache,
    "governance_gaps": governance_gaps,
    "old_s0_evidence_assessment": old_s0_evidence,
    "s1_real_improvements": improvements,
    "rca": rca,
    "limitations": limitations,
    "evidence_index": {
        "module_metrics_s0_s1.json": "per-module LOC/functions/classes/imports/sha for all src/aes, v1/tests, tests at S0/S1",
        "module_table_s0_s1.txt": "human-readable metrics table",
        "category_summary.json": "aggregates by ownership category",
        "import_graph_s0_s1.json": "AES internal import graph + dynamic markers",
        "child_v1_metrics.json": "child moved module metrics",
        "child_duplicate_scan.json": "old vs new child module LOC/functions and name overlap",
        "tests_and_overlap.json": "test counts + cross-repo function name overlap",
        "alignment_audit.json": "ZIP/plugin-dist/lock/tags/receipt/cache hashes",
        "cache_receipt_crosscheck.json": "receipt hashes vs repo; cache vs repo byte equality",
        "raw/probes/probe_results.json": "empirical facade/fail-closed/cache probes",
        "raw/probes/child_pa_new_tests.txt": "6 passed (lane copy of PA new tests)",
        "raw/probes/child_ckrs_new_tests.txt": "2 passed (lane copy of CKRS new tests)",
        "raw/s0, raw/s1": "git archive extracts of src/aes, v1/tests, tests",
        "raw/children": "git archive extracts of CKRS 0.7.0 / PA 0.5.0-0.4.0 release trees + receipts + old test trees",
        "raw/scripts": "all analysis scripts (read-only; lane-local)",
    },
}

out = LANE / "matrix.json"
out.write_text(json.dumps(matrix, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("wrote", out, len(json.dumps(matrix, ensure_ascii=False)))
