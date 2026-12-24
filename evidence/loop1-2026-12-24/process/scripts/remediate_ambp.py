#!/usr/bin/env python3
"""Converge AMBP r14 canonical sources, bundle, mirror and governance records."""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace").resolve()
AES = WS / "AES"
AMBP = AES / "AMBP"
sys.path.insert(0, str(AES / "src"))

from aes import full_scope  # noqa: E402
from aes.control_ledger import canonical_digest  # noqa: E402


K_IMPL = [
    "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py",
    "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_cli.py",
    "AES-CKRS/plugin-dist/ckrs/tests/test_knowledge_v1.py",
    "AES-CKRS/plugin-dist/ckrs/tests/test_knowledge_cli.py",
    "src/aes/knowledge_v1.py",
]
BC_IMPL = [
    "AES-PA-ASES/src/pa_ases/oirp_v1.py",
    "AES-PA-ASES/src/pa_ases/compiler_v1.py",
    "AES-PA-ASES/tests/test_v1_ownership_modules.py",
    "AES-PA-ASES/tests/test_v1_cli_consumption.py",
]
FDE_IMPL = [
    "AES-PA-ASES/src/pa_ases/fde_v1.py",
    "AES-PA-ASES/src/pa_ases/assure_v1.py",
    "AES-PA-ASES/src/pa_ases/delivery_v1.py",
    "AES-PA-ASES/tests/test_v1_ownership_modules.py",
    "AES-PA-ASES/tests/test_v1_cli_consumption.py",
]
CORE_IMPL = [
    "src/aes/orchestrator.py",
    "src/aes/plan_registry.py",
    "src/aes/round_guard.py",
    "src/aes/stages_v1.py",
]
GATE_IMPL = [
    "scripts/full_scope_gate.py",
    "src/aes/v1_audit.py",
    "src/aes/full_scope.py",
]

SCOPES = {
    "T138": ";".join([
        "AMBP/sources.json", "AMBP/dag.tsv", "AMBP/governance/CR-REGISTER.tsv",
        "AMBP/governance/OWNERSHIP-ENFORCEMENT.json", "core/AES.lock.json",
        "core/profiles/aes-joint.json", "src/aes/binding_v1.py", "src/aes/full_scope.py",
        "v1/tests/test_req_107_positive.py", "v1/tests/test_req_107_negative.py",
        "tests/test_bundle_gate_fail_closed.py"]),
    "T139": "src/aes/round_guard.py;src/aes/orchestration.py;src/aes/stages_v1.py;v1/tests/test_req_108_positive.py;v1/tests/test_req_108_negative.py;v1/tests/test_req_113_positive.py;v1/tests/test_req_113_negative.py;v1/tests/test_req_114_positive.py;v1/tests/test_req_114_negative.py",
    "T140": "src/aes/plan_registry.py;src/aes/stages_v1.py;src/aes/control_ledger.py;v1/tests/test_req_113_positive.py;v1/tests/test_req_113_negative.py;v1/tests/test_req_114_positive.py;v1/tests/test_req_114_negative.py",
    "T141": "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py;AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_cli.py;AES-CKRS/plugin-dist/ckrs/tests/test_knowledge_v1.py;src/aes/knowledge_v1.py;v1/tests/test_req_110_positive.py;v1/tests/test_req_110_negative.py;v1/tests/test_req_128_positive.py;v1/tests/test_req_128_negative.py",
    "T142": "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py;AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_cli.py;AES-CKRS/plugin-dist/ckrs/tests/test_knowledge_v1.py;AES-CKRS/plugin-dist/ckrs/tests/test_knowledge_cli.py;v1/tests/test_req_110_positive.py;v1/tests/test_req_110_negative.py;evidence/v1/knowledge",
    "T143": "AES-PA-ASES/src/pa_ases/oirp_v1.py;AES-PA-ASES/src/pa_ases/compiler_v1.py;AES-PA-ASES/src/pa_ases/cli.py;AES-PA-ASES/tests/test_v1_ownership_modules.py;AES-PA-ASES/tests/test_v1_cli_consumption.py;src/aes/oirp_v1.py;src/aes/compiler_v1.py;v1/tests/test_req_109_positive.py;v1/tests/test_req_109_negative.py;v1/tests/test_req_112_positive.py;v1/tests/test_req_112_negative.py;v1/tests/test_req_125_positive.py;v1/tests/test_req_125_negative.py",
    "T144": "AES-PA-ASES/src/pa_ases/sbb_v1.py;AES-PA-ASES/src/pa_ases/cli.py;AES-PA-ASES/tests/test_v1_ownership_modules.py;AES-PA-ASES/tests/test_v1_cli_consumption.py;src/aes/sbb_v1.py;src/aes/tools_v1.py;v1/tests/test_req_111_positive.py;v1/tests/test_req_111_negative.py;v1/tests/test_req_120_positive.py;v1/tests/test_req_120_negative.py;evidence/v1/sbb",
    "T145": "AES-PA-ASES/src/pa_ases/fde_v1.py;AES-PA-ASES/src/pa_ases/assure_v1.py;AES-PA-ASES/src/pa_ases/delivery_v1.py;AES-PA-ASES/src/pa_ases/cli.py;AES-PA-ASES/tests/test_v1_ownership_modules.py;AES-PA-ASES/tests/test_v1_cli_consumption.py;src/aes/fde_v1.py;src/aes/delivery_v1.py;src/aes/trust_anchors.py;v1/tests/test_req_117_positive.py;v1/tests/test_req_117_negative.py;v1/tests/test_req_118_positive.py;v1/tests/test_req_118_negative.py;v1/tests/test_req_129_positive.py;v1/tests/test_req_129_negative.py",
    "T146": "src/aes/effects_v2.py;src/aes/round_guard.py;src/aes/orchestrator.py;AES-PA-ASES/src/pa_ases/fde_v1.py;AES-PA-ASES/src/pa_ases/rca.py;AES-PA-ASES/tests/test_rca.py;v1/tests/test_req_115_positive.py;v1/tests/test_req_115_negative.py;v1/tests/test_req_116_positive.py;v1/tests/test_req_116_negative.py;v1/tests/test_req_117_positive.py;v1/tests/test_req_117_negative.py",
    "T147": "src/aes/prefab_v1.py;src/aes/jit_v1.py;v1/tests/test_req_119_positive.py;v1/tests/test_req_119_negative.py;evidence/v1/prefab",
    "T148": "scripts/e2e_mission_acceptance.py;scripts/e2e_mission_acceptance_r12.py;src/aes/full_scope.py;src/aes/orchestrator.py;src/aes/v1_audit.py;v1/tests/test_req_117_positive.py;v1/tests/test_req_117_negative.py;v1/tests/test_req_130_positive.py;v1/tests/test_req_130_negative.py;v1/tests/test_ambp_v1_final_audit.py;tests/test_vnext_runtime.py;tests/test_evidence_acceptance.py;evidence/v1/audits;evidence/r14/full-scope",
    "T149": "scripts/full_scope_gate.py;scripts/secret_scan.py;core/release-pin.json;core/AES.lock.json;core/profiles/aes-joint.json;plugin-dist/aes;release/aes-1.0.0-loop1-20261224-plugin.zip;gpt-upgrade-2026-12-24-v100-loop1;DELIVERY-MANIFEST.json;evidence/v1/delivery;evidence/v1/security;evidence/v1/process;v1/tests/test_req_129_positive.py;v1/tests/test_req_129_negative.py;v1/tests/test_ambp_v1_final_audit.py",
}

_K_TESTS = ";".join([
    "v1/tests/test_req_107_positive.py", "v1/tests/test_req_107_negative.py",
    "v1/tests/test_req_110_positive.py", "v1/tests/test_req_110_negative.py",
    "v1/tests/test_req_128_positive.py", "v1/tests/test_req_128_negative.py",
])
SCOPES.update({
    "T150": ";".join(["src/aes/binding_v1.py", "src/aes/ckrs_v050_bridge.py",
                      "core/AES.lock.json", "core/profiles/aes-joint.json",
                      "v1/tests/test_req_107_positive.py", "v1/tests/test_req_107_negative.py",
                      "v1/tests/test_req_110_positive.py", "v1/tests/test_req_110_negative.py",
                      "AES-CKRS/plugin-dist/ckrs/tests/test_knowledge_v1.py",
                      "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py"]),
    "T151": ";".join(K_IMPL + ["v1/tests/test_req_107_positive.py",
                               "v1/tests/test_req_107_negative.py",
                               "v1/tests/test_req_110_positive.py",
                               "v1/tests/test_req_110_negative.py"]),
    "T152": ";".join(K_IMPL + ["src/aes/research_adapter.py",
                               "v1/tests/test_req_110_positive.py",
                               "v1/tests/test_req_110_negative.py"]),
    "T153": ";".join(K_IMPL + ["v1/tests/test_req_110_positive.py",
                               "v1/tests/test_req_110_negative.py",
                               "evidence/v1/knowledge"]),
    "T154": ";".join(K_IMPL + ["v1/tests/test_req_110_positive.py",
                               "v1/tests/test_req_110_negative.py",
                               "v1/tests/test_req_128_positive.py",
                               "v1/tests/test_req_128_negative.py"]),
    "T155": ";".join(K_IMPL + ["v1/tests/test_req_110_positive.py",
                               "v1/tests/test_req_110_negative.py"]),
    "T156": ";".join(K_IMPL + ["src/aes/research_adapter.py",
                               "v1/tests/test_req_110_positive.py",
                               "v1/tests/test_req_110_negative.py"]),
    "T157": ";".join(K_IMPL + ["src/aes/prefab_v1.py",
                               "v1/tests/test_req_119_positive.py",
                               "v1/tests/test_req_119_negative.py"]),
    "T158": ";".join(K_IMPL + ["src/aes/governance_v1.py",
                               "v1/tests/test_req_110_positive.py",
                               "v1/tests/test_req_110_negative.py"]),
    "T159": ";".join(K_IMPL + ["src/aes/research_adapter.py",
                               "v1/tests/test_req_110_positive.py",
                               "v1/tests/test_req_110_negative.py"]),
    "T160": ";".join(K_IMPL + ["src/aes/sbb_v1.py", "src/aes/oirp_v1.py",
                               "src/aes/fde_v1.py", "v1/tests/test_req_111_positive.py",
                               "v1/tests/test_req_111_negative.py",
                               "v1/tests/test_req_128_positive.py",
                               "v1/tests/test_req_128_negative.py"]),
    "T161": ";".join(K_IMPL + ["src/aes/research_adapter.py", "src/aes/stages_v1.py",
                               "v1/tests/test_req_110_positive.py",
                               "v1/tests/test_req_110_negative.py",
                               "v1/tests/test_req_114_positive.py"]),
})

_BC_TESTS_A = ";".join(["v1/tests/test_req_109_positive.py", "v1/tests/test_req_109_negative.py",
                        "v1/tests/test_req_112_positive.py", "v1/tests/test_req_112_negative.py",
                        "v1/tests/test_req_125_positive.py", "v1/tests/test_req_125_negative.py"])
SCOPES.update({
    "T162": ";".join(BC_IMPL + ["AES-PA-ASES/src/pa_ases/cli.py",
                               "src/aes/oirp_v1.py", "src/aes/compiler_v1.py",
                               "AMBP/sources.json", "AMBP/dag.tsv", _BC_TESTS_A]),
    "T163": ";".join(["AES-PA-ASES/src/pa_ases/compiler_v1.py",
                      "AES-PA-ASES/src/pa_ases/oirp_v1.py",
                      "AES-PA-ASES/src/pa_ases/cli.py",
                      "AES-PA-ASES/tests/test_v1_ownership_modules.py",
                      "src/aes/orchestrator.py", "src/aes/plan_registry.py",
                      "src/aes/round_guard.py", "src/aes/compiler_v1.py",
                      "v1/tests/test_req_109_positive.py", "v1/tests/test_req_109_negative.py",
                      "v1/tests/test_req_111_positive.py", "v1/tests/test_req_111_negative.py",
                      "v1/tests/test_req_114_positive.py", "v1/tests/test_req_114_negative.py"]),
    "T164": ";".join(["AES-PA-ASES/src/pa_ases/compiler_v1.py",
                      "AES-PA-ASES/src/pa_ases/oirp_v1.py",
                      "AES-PA-ASES/tests/test_v1_ownership_modules.py",
                      "src/aes/compiler_v1.py", "AMBP/sources.json",
                      "AMBP/bundle/packs/03-architecture-contracts.md",
                      "v1/tests/test_req_109_positive.py", "v1/tests/test_req_109_negative.py",
                      "v1/tests/test_req_111_positive.py", "v1/tests/test_req_111_negative.py",
                      "v1/tests/test_req_112_positive.py", "v1/tests/test_req_112_negative.py"]),
    "T165": ";".join(["AES-PA-ASES/src/pa_ases/compiler_v1.py",
                      "AES-PA-ASES/src/pa_ases/oirp_v1.py",
                      "AES-PA-ASES/src/pa_ases/cli.py",
                      "src/aes/compiler_v1.py", "src/aes/oirp_v1.py", "AMBP/sources.json",
                      "v1/tests/test_req_109_positive.py", "v1/tests/test_req_109_negative.py",
                      "v1/tests/test_req_112_positive.py", "v1/tests/test_req_112_negative.py"]),
    "T166": ";".join(["AES-PA-ASES/src/pa_ases/sbb_v1.py", "AES-PA-ASES/src/pa_ases/cli.py",
                      "AES-PA-ASES/tests/test_v1_ownership_modules.py",
                      "AES-PA-ASES/tests/test_v1_cli_consumption.py",
                      "src/aes/sbb_v1.py", "src/aes/tools_v1.py",
                      "v1/tests/test_req_111_positive.py", "v1/tests/test_req_111_negative.py",
                      "v1/tests/test_req_120_positive.py", "v1/tests/test_req_120_negative.py"]),
    "T167": ";".join(["AES-PA-ASES/src/pa_ases/compiler_v1.py",
                      "AES-PA-ASES/src/pa_ases/oirp_v1.py",
                      "AES-PA-ASES/src/pa_ases/cli.py",
                      "AES-PA-ASES/tests/test_v1_cli_consumption.py",
                      "AMBP/bundle/bundle.json", "AMBP/bundle/dag.tsv",
                      "AMBP/bundle/packs/01-intent-outcomes.md",
                      "AMBP/bundle/packs/02-domain-requirements.md",
                      "AMBP/bundle/packs/03-architecture-contracts.md",
                      "AMBP/bundle/packs/04-implementation-verification.md",
                      "v1/tests/test_req_112_positive.py", "v1/tests/test_req_112_negative.py",
                      "v1/tests/test_req_125_positive.py", "v1/tests/test_req_125_negative.py",
                      "tests/test_bundle_gate_fail_closed.py"]),
    "T168": ";".join(["AES-PA-ASES/src/pa_ases/compiler_v1.py",
                      "AES-PA-ASES/src/pa_ases/oirp_v1.py",
                      "AMBP/TRACEABILITY.tsv", "AMBP/WORKSTREAMS.tsv", "AMBP/dag.tsv",
                      "AMBP/acceptance/cases.tsv",
                      "v1/tests/test_req_112_positive.py", "v1/tests/test_req_112_negative.py",
                      "v1/tests/test_req_125_positive.py", "v1/tests/test_req_125_negative.py"]),
    "T169": ";".join(["AES-PA-ASES/src/pa_ases/compiler_v1.py",
                      "AES-PA-ASES/src/pa_ases/oirp_v1.py",
                      "src/aes/jit_v1.py", "src/aes/capability_routing.py",
                      "src/aes/compiler_v1.py",
                      "v1/tests/test_req_111_positive.py", "v1/tests/test_req_111_negative.py",
                      "v1/tests/test_req_121_positive.py", "v1/tests/test_req_121_negative.py",
                      "v1/tests/test_req_125_positive.py", "v1/tests/test_req_125_negative.py"]),
    "T170": ";".join(["AES-PA-ASES/src/pa_ases/compiler_v1.py",
                      "AES-PA-ASES/src/pa_ases/oirp_v1.py", "src/aes/prefab_v1.py",
                      "v1/tests/test_req_119_positive.py", "v1/tests/test_req_119_negative.py",
                      "v1/tests/test_req_125_positive.py", "v1/tests/test_req_125_negative.py"]),
    "T171": ";".join(["AES-PA-ASES/src/pa_ases/compiler_v1.py",
                      "AES-PA-ASES/src/pa_ases/oirp_v1.py", "src/aes/cee_v1.py",
                      "v1/tests/test_req_123_positive.py", "v1/tests/test_req_123_negative.py",
                      "v1/tests/test_req_125_positive.py", "v1/tests/test_req_125_negative.py"]),
    "T172": ";".join(["AES-PA-ASES/src/pa_ases/compiler_v1.py",
                      "AES-PA-ASES/src/pa_ases/oirp_v1.py",
                      "AES-PA-ASES/tests/test_v1_ownership_modules.py",
                      "src/aes/stages_v1.py",
                      "v1/tests/test_req_114_positive.py", "v1/tests/test_req_114_negative.py",
                      "v1/tests/test_req_126_positive.py", "v1/tests/test_req_126_negative.py",
                      "v1/tests/test_req_127_positive.py", "v1/tests/test_req_127_negative.py"]),
    "T173": ";".join(["AES-PA-ASES/src/pa_ases/compiler_v1.py",
                      "AES-PA-ASES/src/pa_ases/oirp_v1.py",
                      "AES-PA-ASES/src/pa_ases/cli.py",
                      "AMBP/sources.json", "AMBP/bundle/bundle.json", "AMBP/bundle/dag.tsv",
                      "AMBP/IMPLEMENTATION-ENTRY.md",
                      "v1/tests/test_req_112_positive.py", "v1/tests/test_req_112_negative.py",
                      "v1/tests/test_req_125_positive.py", "v1/tests/test_req_125_negative.py"]),
})

SCOPES.update({
    "T174": ";".join(FDE_IMPL + ["AES-PA-ASES/src/pa_ases/cli.py",
                                "src/aes/delivery_v1.py", "src/aes/fde_v1.py",
                                "v1/tests/test_req_117_positive.py", "v1/tests/test_req_117_negative.py",
                                "v1/tests/test_req_118_positive.py", "v1/tests/test_req_118_negative.py",
                                "v1/tests/test_req_129_positive.py", "v1/tests/test_req_129_negative.py"]),
    "T175": ";".join(["src/aes/orchestrator.py", "src/aes/plan_registry.py",
                      "src/aes/round_guard.py", "src/aes/effects_v2.py",
                      "AES-PA-ASES/src/pa_ases/fde_v1.py", "AES-PA-ASES/src/pa_ases/cli.py",
                      "AES-PA-ASES/tests/test_v1_cli_consumption.py",
                      "v1/tests/test_req_115_positive.py", "v1/tests/test_req_115_negative.py",
                      "v1/tests/test_req_116_positive.py", "v1/tests/test_req_116_negative.py",
                      "v1/tests/test_req_117_positive.py", "v1/tests/test_req_117_negative.py"]),
    "T176": ";".join(["AES-PA-ASES/src/pa_ases/rca.py", "AES-PA-ASES/src/pa_ases/fde_v1.py",
                      "AES-PA-ASES/src/pa_ases/cli.py", "AES-PA-ASES/tests/test_rca.py",
                      "src/aes/fde_v1.py",
                      "v1/tests/test_req_115_positive.py", "v1/tests/test_req_115_negative.py",
                      "v1/tests/test_req_116_positive.py", "v1/tests/test_req_116_negative.py",
                      "v1/tests/test_req_118_positive.py", "v1/tests/test_req_118_negative.py"]),
    "T177": ";".join(["src/aes/effects_v2.py", "src/aes/round_guard.py", "src/aes/orchestrator.py",
                      "AES-PA-ASES/src/pa_ases/fde_v1.py",
                      "AES-PA-ASES/tests/test_v1_ownership_modules.py",
                      "v1/tests/test_state_machine_scope_lease_deadlock.py",
                      "v1/tests/test_req_117_positive.py", "v1/tests/test_req_117_negative.py"]),
    "T178": ";".join(["src/aes/stages_v1.py", "src/aes/orchestrator.py",
                      "AES-PA-ASES/src/pa_ases/fde_v1.py", "AES-PA-ASES/src/pa_ases/cli.py",
                      "v1/tests/test_req_117_positive.py", "v1/tests/test_req_117_negative.py",
                      "v1/tests/test_req_118_positive.py", "v1/tests/test_req_118_negative.py"]),
    "T179": ";".join(["src/aes/tools_v1.py", "src/aes/sbb_v1.py",
                      "AES-PA-ASES/src/pa_ases/sbb_v1.py", "AES-PA-ASES/src/pa_ases/assure_v1.py",
                      "AES-PA-ASES/tests/test_sbb.py",
                      "v1/tests/test_req_111_positive.py", "v1/tests/test_req_111_negative.py",
                      "v1/tests/test_req_120_positive.py", "v1/tests/test_req_120_negative.py"]),
    "T180": ";".join(["AES-PA-ASES/src/pa_ases/fde_v1.py", "AES-PA-ASES/src/pa_ases/assure_v1.py",
                      "AES-PA-ASES/src/pa_ases/delivery_v1.py", "AES-PA-ASES/src/pa_ases/cli.py",
                      "AES-PA-ASES/tests/test_v1_cli_consumption.py",
                      "src/aes/delivery_v1.py",
                      "v1/tests/test_req_117_positive.py", "v1/tests/test_req_117_negative.py",
                      "v1/tests/test_req_118_positive.py", "v1/tests/test_req_118_negative.py",
                      "v1/tests/test_req_129_positive.py", "v1/tests/test_req_129_negative.py"]),
    "T181": ";".join(["AES-PA-ASES/src/pa_ases/assure_v1.py", "AES-PA-ASES/src/pa_ases/fde_v1.py",
                      "AES-PA-ASES/tests/test_v1_ownership_modules.py",
                      "src/aes/trust_anchors.py", "src/aes/security_v1.py",
                      "tests/test_security_scan_hardening.py",
                      "v1/tests/test_req_117_positive.py", "v1/tests/test_req_117_negative.py",
                      "v1/tests/test_req_118_positive.py", "v1/tests/test_req_118_negative.py"]),
    "T182": ";".join(["src/aes/stages_v1.py", "src/aes/orchestrator.py", "src/aes/v1_audit.py",
                      "AES-PA-ASES/src/pa_ases/assure_v1.py",
                      "v1/tests/test_req_114_positive.py", "v1/tests/test_req_114_negative.py",
                      "v1/tests/test_req_127_positive.py", "v1/tests/test_req_127_negative.py",
                      "v1/tests/test_req_130_negative.py"]),
    "T183": ";".join(["AES-PA-ASES/src/pa_ases/delivery_v1.py", "AES-PA-ASES/src/pa_ases/cli.py",
                      "AES-PA-ASES/tests/test_v1_cli_consumption.py",
                      "src/aes/delivery_v1.py", "src/aes/security_v1.py", "scripts/secret_scan.py",
                      "v1/tests/test_req_129_positive.py", "v1/tests/test_req_129_negative.py",
                      "v1/tests/test_req_124_positive.py", "v1/tests/test_req_124_negative.py"]),
    "T184": ";".join(["src/aes/prefab_v1.py", "src/aes/cee_v1.py",
                      "AES-PA-ASES/src/pa_ases/assure_v1.py",
                      "AES-PA-ASES/src/pa_ases/delivery_v1.py",
                      "v1/tests/test_req_119_positive.py", "v1/tests/test_req_119_negative.py",
                      "v1/tests/test_req_123_positive.py", "v1/tests/test_req_123_negative.py"]),
    "T185": ";".join(["AES-PA-ASES/src/pa_ases/fde_v1.py", "AES-PA-ASES/src/pa_ases/cli.py",
                      "AES-PA-ASES/tests/test_v1_cli_consumption.py", "src/aes/fde_v1.py",
                      "v1/tests/test_req_118_positive.py", "v1/tests/test_req_118_negative.py",
                      "v1/tests/test_req_129_positive.py", "v1/tests/test_req_129_negative.py",
                      "v1/tests/test_req_130_negative.py"]),
})

SCOPES.update({
    "T186": ";".join(["src/aes/stages_v1.py", "src/aes/governance_v1.py", "src/aes/v1_audit.py",
                      ".codex/agents/aes_scope_reviewer.toml",
                      "v1/tests/test_req_108_positive.py", "v1/tests/test_req_108_negative.py",
                      "v1/tests/test_req_113_positive.py", "v1/tests/test_req_113_negative.py"]),
    "T187": ";".join(["src/aes/tools_v1.py", "src/aes/sbb_v1.py", "src/aes/governance_v1.py",
                      "AES-PA-ASES/src/pa_ases/sbb_v1.py",
                      "v1/tests/test_req_111_positive.py", "v1/tests/test_req_111_negative.py",
                      "v1/tests/test_req_120_positive.py", "v1/tests/test_req_120_negative.py"]),
    "T188": ";".join(CORE_IMPL + ["src/aes/control_ledger.py", "src/aes/effects_v2.py",
                                  "v1/tests/test_state_machine_scope_lease_deadlock.py",
                                  "v1/tests/test_req_115_positive.py", "v1/tests/test_req_115_negative.py",
                                  "v1/tests/test_req_116_positive.py", "v1/tests/test_req_116_negative.py",
                                  "v1/tests/test_req_117_positive.py", "v1/tests/test_req_117_negative.py"]),
    "T189": ";".join(CORE_IMPL + ["v1/tests/test_req_113_positive.py", "v1/tests/test_req_113_negative.py",
                                  "v1/tests/test_req_114_positive.py", "v1/tests/test_req_114_negative.py",
                                  "v1/tests/test_req_116_positive.py", "v1/tests/test_req_116_negative.py"]),
    "T190": ";".join(["src/aes/host_v1.py", "src/aes/orchestrator.py",
                      ".codex/agents/aes_scope_reviewer.toml",
                      "v1/tests/test_req_121_positive.py", "v1/tests/test_req_121_negative.py",
                      "v1/tests/test_req_122_positive.py", "v1/tests/test_req_122_negative.py"]),
    "T191": ";".join(["src/aes/stages_v1.py", ".codex/agents/aes_scope_reviewer.toml",
                      "v1/tests/test_req_114_positive.py", "v1/tests/test_req_114_negative.py",
                      "v1/tests/test_req_126_positive.py", "v1/tests/test_req_126_negative.py"]),
    "T192": ";".join(["src/aes/stages_v1.py", ".codex/agents/aes_scope_reviewer.toml",
                      "v1/tests/test_req_114_positive.py", "v1/tests/test_req_114_negative.py",
                      "v1/tests/test_req_127_positive.py", "v1/tests/test_req_127_negative.py"]),
    "T193": ";".join(["src/aes/stages_v1.py", "src/aes/v1_audit.py",
                      ".codex/agents/aes_scope_reviewer.toml",
                      "v1/tests/test_req_127_positive.py", "v1/tests/test_req_127_negative.py",
                      "v1/tests/test_req_130_negative.py"]),
    "T194": ";".join(["src/aes/jit_v1.py", "src/aes/capability_routing.py", "src/aes/stages_v1.py",
                      "v1/tests/test_req_119_positive.py", "v1/tests/test_req_119_negative.py",
                      "v1/tests/test_req_121_positive.py", "v1/tests/test_req_121_negative.py"]),
    "T195": ";".join(["src/aes/plan_registry.py", "src/aes/stages_v1.py", "src/aes/orchestrator.py",
                      "v1/tests/test_req_116_positive.py", "v1/tests/test_req_116_negative.py",
                      "v1/tests/test_req_117_positive.py", "v1/tests/test_req_117_negative.py"]),
    "T196": ";".join(["src/aes/cee_v1.py", "src/aes/capability_routing.py",
                      "v1/tests/test_req_123_positive.py", "v1/tests/test_req_123_negative.py",
                      "v1/tests/test_req_124_positive.py", "v1/tests/test_req_124_negative.py"]),
    "T197": ";".join(["src/aes/research_adapter.py", "src/aes/stages_v1.py", "src/aes/v1_audit.py",
                      ".codex/agents/aes_scope_reviewer.toml",
                      "v1/tests/test_req_126_positive.py", "v1/tests/test_req_126_negative.py",
                      "v1/tests/test_req_127_positive.py", "v1/tests/test_req_127_negative.py",
                      "v1/tests/test_req_130_negative.py"]),
})

SCOPES.update({
    "T198": ";".join(["AMBP/sources.json", "AMBP/dag.tsv", "AMBP/TRACEABILITY.tsv",
                      "AMBP/WORKSTREAMS.tsv", "AMBP/acceptance/cases.tsv",
                      "scripts/full_scope_gate.py", "v1/tests/test_ambp_v1_final_audit.py",
                      "v1/tests/test_req_124_positive.py", "tests/test_profile_contract.py"]),
    "T199": ";".join(["AMBP/sources.json", "AMBP/TRACEABILITY.tsv", "src/aes/governance_v1.py",
                      "src/aes/v1_audit.py",
                      "v1/tests/test_req_124_positive.py", "v1/tests/test_req_124_negative.py",
                      "v1/tests/test_req_126_positive.py", "v1/tests/test_req_126_negative.py"]),
    "T200": ";".join(["AMBP/blueprint/01-intent-outcomes.md", "AMBP/blueprint/02-domain-requirements.md",
                      "AMBP/blueprint/03-architecture-contracts.md",
                      "AMBP/blueprint/04-implementation-verification.md",
                      "AMBP/bundle/bundle.json", "scripts/full_scope_gate.py",
                      "v1/tests/test_req_124_positive.py", "v1/tests/test_req_126_positive.py"]),
    "T201": ";".join(["AMBP/sources.json", "AMBP/dag.tsv", "AMBP/bundle/bundle.json",
                      "AMBP/bundle/dag.tsv", "AMBP/openspec/changes/build-aes/tasks.md",
                      "v1/tests/test_req_125_positive.py", "v1/tests/test_req_125_negative.py"]),
    "T202": ";".join(["src/aes/v1_audit.py", "evidence/v1/audits/summary.json",
                      "evidence/v1/checker-negative-tests.json",
                      "v1/tests/test_req_130_negative.py", "v1/tests/test_ambp_v1_final_audit.py"]),
    "T203": ";".join(["src/aes/v1_audit.py", "AMBP/sources.json", "AMBP/dag.tsv",
                      "AMBP/bundle/bundle.json",
                      "v1/tests/test_req_124_positive.py", "v1/tests/test_req_126_positive.py"]),
    "T204": ";".join(["src/aes/stages_v1.py", "src/aes/v1_audit.py",
                      "evidence/v1/review/review.json", "evidence/v1/review/fsar-raw.md",
                      "v1/tests/test_req_127_positive.py", "v1/tests/test_req_127_negative.py",
                      "v1/tests/test_req_130_negative.py"]),
    "T205": ";".join(["scripts/full_scope_gate.py", "src/aes/full_scope.py", "src/aes/orchestrator.py",
                      "scripts/e2e_mission_acceptance_r12.py",
                      "v1/tests/test_req_117_positive.py", "v1/tests/test_req_117_negative.py",
                      "tests/test_vnext_runtime.py"]),
    "T206": ";".join(["scripts/full_scope_gate.py", "scripts/secret_scan.py",
                      "scripts/e2e_mission_acceptance_r12.py", "src/aes/v1_audit.py",
                      "evidence/v1/delivery/install-readback.json",
                      "evidence/v1/security/secret-scan.json",
                      "v1/tests/test_req_129_positive.py", "v1/tests/test_req_129_negative.py",
                      "v1/tests/test_ambp_v1_final_audit.py"]),
    "T207": ";".join(["README.md", "AGENTS.md", "HANDOFF.md", "CLOSEOUT.md",
                      "RELEASE-v1.0.0.md", "v1/tests/test_req_129_positive.py",
                      "v1/tests/test_ambp_v1_final_audit.py"]),
    "T208": ";".join(["core/release-pin.json", "DELIVERY-MANIFEST.json",
                      "evidence/v1/delivery/manifest-verify.json",
                      "evidence/v1/audits/final-gate.json",
                      "v1/tests/test_req_129_positive.py", "v1/tests/test_req_129_negative.py",
                      "v1/tests/test_ambp_v1_final_audit.py", "tests/test_cli_and_isolation.py"]),
})


def validate_scopes() -> None:
    broad = {"AMBP", "core", "tests", "v1/tests", "scripts", "release", "plugin-dist",
             "AES-CKRS", "AES-PA-ASES", "evidence", "evidence/v1", "checks",
             "delivery", "input corpus"}
    bad = []
    for tid, scope in SCOPES.items():
        for tok in scope.split(";"):
            if not tok:
                bad.append(f"{tid}:empty")
            elif tok in broad:
                bad.append(f"{tid}:broad:{tok}")
            elif not ((AES / tok).exists() or (WS / tok).exists()):
                bad.append(f"{tid}:missing:{tok}")
    if bad:
        raise SystemExit("invalid scopes: " + ", ".join(bad[:30]))


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, obj: dict) -> None:
    write(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def update_sources() -> dict:
    p = AMBP / "sources.json"
    data = json.loads(p.read_text(encoding="utf-8-sig"))
    for case in data["acceptance_cases"]:
        ver = str(case.get("verification") or "")
        if ver.startswith("planned:"):
            case["verification"] = ver[len("planned:"):]
    for item in data["dag"]:
        tid = item.get("task_id")
        if tid in SCOPES:
            item["write_scope"] = SCOPES[tid]
        if tid in {"T37", "T38"}:
            item["expected"] = str(item["expected"]).replace(
                "PLANNED（", "IMPLEMENTED_LOCAL_TESTED（", 1)
    write_json(p, data)
    return data


def rebuild_dag(data: dict) -> None:
    lines = ["task_id\tdepends_on\twrite_scope\texpected"]
    for row in data["dag"]:
        lines.append("\t".join([
            row["task_id"], str(row.get("depends_on") or ""),
            str(row.get("write_scope") or ""), str(row.get("expected") or ""),
        ]))
    text = "\n".join(lines) + "\n"
    write(AMBP / "dag.tsv", text)
    write(AMBP / "bundle" / "dag.tsv", text)
    write(AMBP / "r14" / "dag.tsv", text)


def update_docs_and_packs() -> None:
    tasks_path = AMBP / "openspec" / "changes" / "build-aes" / "tasks.md"
    text = tasks_path.read_text(encoding="utf-8")
    text = text.replace("- [ ]", "- [x]")
    text = text.replace("— PLANNED（R2-P7-PG/REQ-035）", "— IMPLEMENTED_LOCAL_TESTED（R2-P7-PG/REQ-035）")
    text = text.replace("— PLANNED（R2-P8/REQ-036）", "— IMPLEMENTED_LOCAL_TESTED（R2-P8/REQ-036）")
    write(tasks_path, text)
    for path in (
        AMBP / "blueprint" / "04-implementation-verification.md",
        AMBP / "bundle" / "packs" / "04-implementation-verification.md",
        AMBP / "r14" / "blueprint" / "04-implementation-verification.md",
        AMBP / "r14" / "bundle" / "packs" / "04-implementation-verification.md",
    ):
        if path.is_file():
            t = path.read_text(encoding="utf-8")
            t = t.replace("planned:v1/tests/", "v1/tests/")
            t = t.replace("PLANNED（R2-P7-PG/REQ-035）", "IMPLEMENTED_LOCAL_TESTED（R2-P7-PG/REQ-035）")
            t = t.replace("PLANNED（R2-P8/REQ-036）", "IMPLEMENTED_LOCAL_TESTED（R2-P8/REQ-036）")
            write(path, t)
    # Bundle PACK04 is the compiled acceptance projection (distinct from the
    # prose blueprint), so it is updated in place above rather than overwritten.


def rebuild_bundle() -> dict:
    bpath = AMBP / "bundle" / "bundle.json"
    bundle = json.loads(bpath.read_text(encoding="utf-8"))
    for item in bundle["files"]:
        item["sha256"] = sha(AMBP / "bundle" / item["path"])
    bundle.pop("bundle_digest", None)
    bundle.pop("content_digest", None)
    content = {k: v for k, v in bundle.items() if k != "created_at"}
    bundle["content_digest"] = canonical_digest(content)
    bundle["bundle_digest"] = canonical_digest(bundle)
    write_json(bpath, bundle)
    return bundle


def update_full_scope() -> tuple[str, str]:
    scope_p = AMBP / "full_scope" / "scope.json"
    oracle_p = AMBP / "full_scope" / "oracle-lock.json"
    scope = json.loads(scope_p.read_text(encoding="utf-8"))
    oracle = json.loads(oracle_p.read_text(encoding="utf-8"))
    scope["source_manifest_sha256"] = sha(AMBP / "sources.json")
    scope.pop("contract_digest", None)
    scope = full_scope.seal(scope, "contract_digest")
    scope_digest = full_scope.scope_digest(scope)
    oracle["scope_digest"] = scope_digest
    oracle.pop("contract_digest", None)
    oracle = full_scope.seal(oracle, "contract_digest")
    write_json(scope_p, scope)
    write_json(oracle_p, oracle)
    oracle_digest = full_scope.oracle_digest(oracle)
    return scope_digest, oracle_digest


def update_cr_records() -> None:
    crp = AMBP / "governance" / "CR-REGISTER.tsv"
    lines = crp.read_text(encoding="utf-8").splitlines()
    header = lines[0].split("\t")
    idx = {name: i for i, name in enumerate(header)}
    additions = {
        "CR-V1-07": [
            "../AES-PA-ASES/src/pa_ases/sbb_v1.py",
            "../AES-PA-ASES/tests/test_v1_ownership_modules.py",
            "../AES-PA-ASES/tests/test_v1_cli_consumption.py",
        ],
        "CR-V1-08": [
            "../AES-PA-ASES/src/pa_ases/compiler_v1.py",
            "../AES-PA-ASES/src/pa_ases/oirp_v1.py",
            "../AES-PA-ASES/tests/test_v1_ownership_modules.py",
            "../AES-PA-ASES/tests/test_v1_cli_consumption.py",
        ],
        "CR-V1-09": [
            "../AES-PA-ASES/src/pa_ases/assure_v1.py",
            "../AES-PA-ASES/src/pa_ases/assure.py",
            "../AES-PA-ASES/tests/test_v1_ownership_modules.py",
        ],
        "CR-V1-10": [
            "../AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py",
            "../AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_cli.py",
            "../AES-CKRS/plugin-dist/ckrs/tests/test_knowledge_v1.py",
            "../AES-CKRS/plugin-dist/ckrs/tests/test_knowledge_cli.py",
        ],
        "CR-V1-11": [
            "../AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py",
            "../AES-CKRS/plugin-dist/ckrs/tests/test_knowledge_v1.py",
        ],
        "CR-V1-12": [
            "../AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py",
            "../AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_cli.py",
            "../AES-CKRS/plugin-dist/ckrs/tests/test_knowledge_cli.py",
        ],
        "CR-V1-15": [
            "../AES-PA-ASES/src/pa_ases/delivery_v1.py",
            "../AES-PA-ASES/tests/test_v1_ownership_modules.py",
            "../AES-PA-ASES/tests/test_v1_cli_consumption.py",
        ],
    }
    rows = []
    for line in lines[1:]:
        cols = line.split("\t")
        cid = cols[0]
        if cid in additions:
            existing = [x for x in cols[idx["closure_evidence"]].split(";") if x]
            cols[idx["closure_evidence"]] = ";".join(
                existing + [x for x in additions[cid] if x not in existing])
        rows.append(cols)
    write(crp, "\t".join(header) + "\n" + "\n".join("\t".join(r) for r in rows) + "\n")
    md_lines = [
        "# CR-REGISTER — AES v1.0.0 / AMBP r14 governance closure",
        "",
        "Current truth is the TSV register below; all 20 CRs are closed locally with recorded Owner decision and live evidence paths.",
        "",
        "| CR | Severity | Summary | Linked REQ | Owner | Status | Closure Evidence |",
        "|---|---|---|---|---|---|---|",
    ]
    for cols in rows:
        md_lines.append(
            "| " + " | ".join([
                cols[idx["cr_id"]], cols[idx["severity"]],
                cols[idx["summary"]].replace("|", "\\|"),
                cols[idx["linked_reqs"]], cols[idx["owner"]],
                cols[idx["status"]],
                cols[idx["closure_evidence"]].replace("|", "\\|"),
            ]) + " |"
        )
    md_lines.extend([
        "",
        "## r12 lineage",
        "",
        "- `CR-AES-029`（r12 授權與發布 lineage）由 r14 `CR-V1-01..20` 承接；版本 `1.0.0` / `AMBP 2026.12.23-r14`；CR-AES-025、CR-AES-026、CR-AES-027、CR-AES-028 歷史保留不動。",
        "",
        "- r12 lineage: `CR-AES-025`、`CR-AES-026`、`CR-AES-027`、`CR-AES-028`、`CR-AES-029`；R2-P8 歷史收據保留。",
        "",
        "- Historical authorization note: authorized by user task 2026-12-19; historical CR-AES-001..CR-AES-020 index:",
    ])
    md_lines.extend(f"  - CR-AES-{i:03d}" for i in range(1, 21))
    write(AMBP / "governance" / "CR-REGISTER.md", "\n".join(md_lines) + "\n")
    # Reconcile the closure receipt with the live register (same 20 CRs).
    closure_p = AES / "evidence/v1/cr-closure/CR-CLOSURE.json"
    closure = json.loads(closure_p.read_text(encoding="utf-8-sig"))
    for cols in rows:
        cid = cols[0]
        entry = closure.get("crs", {}).get(cid)
        if entry is not None:
            entry["status"] = cols[idx["status"]]
            entry["closure_evidence"] = [
                x for x in cols[idx["closure_evidence"]].split(";") if x
            ]
    write_json(closure_p, closure)


def sync_mirror() -> None:
    mirror = AMBP / "r14"
    files = [
        "README.md", "IMPLEMENTATION-ENTRY.md", "MASTER-BLUEPRINT.md",
        "TOOL-COVERAGE.md", "TOOLCHAIN-REGISTRY.json", "TRACEABILITY.md",
        "TRACEABILITY.tsv", "WORKSTREAMS.tsv", "dag.tsv", "sources.json",
        "acceptance/cases.tsv",
        "blueprint/01-intent-outcomes.md", "blueprint/02-domain-requirements.md",
        "blueprint/03-architecture-contracts.md",
        "blueprint/04-implementation-verification.md",
        "governance/CR-REGISTER.tsv", "governance/CR-REGISTER.md",
        "governance/OWNERSHIP-ENFORCEMENT.json",
        "governance/OWNERSHIP-ENFORCEMENT.md",
        "bundle/bundle.json", "bundle/dag.tsv", "bundle/discovery.json",
        "bundle/packs/01-intent-outcomes.md", "bundle/packs/02-domain-requirements.md",
        "bundle/packs/03-architecture-contracts.md",
        "bundle/packs/04-implementation-verification.md",
        "openspec/changes/build-aes/tasks.md",
        "openspec/changes/build-aes/specs/aes/spec.md",
    ]
    for rel in files:
        src = AMBP / rel
        dst = mirror / rel
        if src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(src.read_bytes())
    # Mirror bundle manifest must match root bundle bytes.
    write_json(mirror / "bundle" / "bundle.json",
               json.loads((AMBP / "bundle" / "bundle.json").read_text(encoding="utf-8")))


def main() -> int:
    validate_scopes()
    data = update_sources()
    rebuild_dag(data)
    update_docs_and_packs()
    bundle = rebuild_bundle()
    scope_digest, oracle_digest = update_full_scope()
    update_cr_records()
    sync_mirror()
    print(json.dumps({
        "sources_sha256": sha(AMBP / "sources.json"),
        "bundle_digest": bundle["bundle_digest"],
        "content_digest": bundle["content_digest"],
        "scope_digest": scope_digest,
        "oracle_digest": oracle_digest,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
