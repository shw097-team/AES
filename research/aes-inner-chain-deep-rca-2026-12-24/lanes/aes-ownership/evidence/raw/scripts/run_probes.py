#!/usr/bin/env python3
"""Empirical probes for S1 facade delegation, fail-closed behavior, and host cache resolution.

All files created here live under the lane evidence directory only. Product
repos and host caches are read-only; subprocesses run with -B and
PYTHONDONTWRITEBYTECODE=1 so no bytecode/cache is written to product paths.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent  # lanes/aes-ownership/evidence/raw
LANE = RAW.parent  # lanes/aes-ownership
PROBES = RAW / "probes"
WS = RAW.parents[4]  # AES_Workspace (raw -> evidence -> aes-ownership -> lanes -> dir -> AES_Workspace)
if not (WS / "AES").is_dir():
    WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
HOME = Path(os.environ.get("USERPROFILE", str(Path.home())))
CACHE = HOME / ".codex" / "plugins" / "cache"
PY = sys.executable


def run(argv, *, cwd, env=None, timeout=120):
    e = os.environ.copy()
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    e["PYTHONUTF8"] = "1"
    for k in ("AES_CKRS_ROOT", "CKRS_PLUGIN_ROOT", "CKRS_HOME",
              "AES_PA_ASES_ROOT", "PA_ASES_ROOT", "PA_ASES_HOME"):
        e.pop(k, None)
    if env:
        e.update(env)
    cp = subprocess.run(argv, cwd=str(cwd), env=e, capture_output=True, text=True,
                        timeout=timeout, encoding="utf-8", errors="replace")
    return {
        "argv": argv,
        "cwd": str(cwd),
        "returncode": cp.returncode,
        "stdout": cp.stdout,
        "stderr": cp.stderr,
    }


results = {}

# Build sandbox workspace with copied S1 AES src + v1 tests + extracted child runtime pieces
SB = PROBES / "sandbox_ws"
if SB.exists():
    shutil.rmtree(SB)
shutil.copytree(RAW / "s1" / "src", SB / "AES" / "src")
shutil.copytree(RAW / "s1" / "v1" / "tests", SB / "AES" / "v1" / "tests")
ckrs_rt_dst = SB / "AES-CKRS" / "plugin-dist" / "ckrs" / "scripts"
ckrs_rt_dst.mkdir(parents=True)
shutil.copytree(RAW / "children" / "ckrs-0.7.0" / "plugin-dist" / "ckrs" / "scripts" / "ckrs_runtime",
                ckrs_rt_dst / "ckrs_runtime")
shutil.copy2(RAW / "children" / "ckrs-0.7.0" / "plugin-dist" / "ckrs" / "plugin.json",
             ckrs_rt_dst.parent / "plugin.json")
pa_src_dst = SB / "AES-PA-ASES" / "src" / "pa_ases"
pa_src_dst.parent.mkdir(parents=True)
shutil.copytree(RAW / "children" / "pa-ases-0.5.0-0.4.0" / "src" / "pa_ases", pa_src_dst)

env_sb = {"PYTHONPATH": str(SB / "AES" / "src"), "USERPROFILE": str(PROBES / "empty_home")}
(PROBES / "empty_home").mkdir(parents=True, exist_ok=True)

# Probe 1: delegation identity through facades
probe1_code = r"""
import json
from aes import (oirp_v1, compiler_v1, knowledge_v1, sbb_v1, fde_v1,
                 delivery_v1, trust_anchors)
out = {}
for name, mod in (("oirp_v1", oirp_v1), ("compiler_v1", compiler_v1),
                  ("knowledge_v1", knowledge_v1), ("sbb_v1", sbb_v1),
                  ("fde_v1", fde_v1), ("delivery_v1", delivery_v1)):
    impl = getattr(mod, "_impl", None)
    out[name] = {"impl_file": getattr(impl, "__file__", None),
                 "impl_name": getattr(impl, "__name__", None),
                 "sample_symbol_module": None}
out["oirp_v1"]["sample_symbol_module"] = oirp_v1.route_request.__module__
out["fde_v1"]["sample_symbol_module"] = fde_v1.validate_rca.__module__
out["delivery_v1"]["sample_symbol_module"] = delivery_v1.build_sha256sums.__module__
out["trust_anchors"] = {
    "sample_symbol_module": trust_anchors.pytest_summary_allowed.__module__,
    "impl_file": getattr(getattr(trust_anchors, "_assure_v1", None), "__file__", None),
}
out["calls"] = {
    "oirp_route": oirp_v1.route_request("NATIVE_DIRECT", "CREATE"),
    "fde_validate_rca_ok": fde_v1.validate_rca({
        "depth": "R2", "classification": "CODE", "evidence_refs": ["r1"],
        "counterevidence": ["c1"], "hypotheses": ["h1"]})["ok"],
    "trust_parser_ok": trust_anchors.pytest_summary_allowed(
        "2 passed, 1 skipped in 0.20s\n", ["2 passed, 1 skipped"]),
}
print(json.dumps(out, ensure_ascii=False, indent=2))
"""
results["p1_facade_delegation_sandbox"] = run(
    [PY, "-B", "-c", probe1_code], cwd=SB / "AES", env=env_sb
)

# Probe 2: run the new AES ownership regression test inside the sandbox only
results["p1b_ownership_test_sandbox"] = run(
    [PY, "-B", "-m", "pytest", "-o", "addopts=", "-q", "-p", "no:cacheprovider",
     str(SB / "AES" / "v1" / "tests" / "test_ownership_inner_chain.py")],
    cwd=SB / "AES", env=env_sb,
)

# Probe 3: fail-closed simulation (no owner runtime reachable)
probe3_code = r"""
import importlib
import json
import aes.child_runtime as cr
cr._ancestors = lambda: []
out = {"resolve_ckrs_root": cr.resolve_ckrs_root(),
       "resolve_pa_root": cr.resolve_pa_root()}
try:
    cr.load_ckrs_module("knowledge_v1")
    out["load_ckrs"] = "NO_ERROR"
except Exception as exc:
    out["load_ckrs"] = {"type": type(exc).__name__,
                        "code": getattr(exc, "code", None),
                        "message": str(exc)}
try:
    cr.load_pa_module("oirp_v1")
    out["load_pa"] = "NO_ERROR"
except Exception as exc:
    out["load_pa"] = {"type": type(exc).__name__,
                      "code": getattr(exc, "code", None),
                      "message": str(exc)}
import importlib as _il
try:
    _il.import_module("aes.knowledge_v1")
    out["import_aes_knowledge_v1"] = "NO_ERROR"
except Exception as exc:
    out["import_aes_knowledge_v1"] = {"type": type(exc).__name__,
                                     "code": getattr(exc, "code", None),
                                     "message": str(exc)}
try:
    _il.import_module("aes.oirp_v1")
    out["import_aes_oirp_v1"] = "NO_ERROR"
except Exception as exc:
    out["import_aes_oirp_v1"] = {"type": type(exc).__name__,
                                 "code": getattr(exc, "code", None),
                                 "message": str(exc)}
print(json.dumps(out, ensure_ascii=False, indent=2))
"""
results["p2_fail_closed_simulated_empty_host"] = run(
    [PY, "-B", "-c", probe3_code], cwd=SB / "AES", env=env_sb
)

# Probe 4: host cache (new/current) imported from a non-workspace cwd
new_aes_src = CACHE / "aes-current-v100-20261224" / "aes" / "1.0.0" / "runtime" / "src"
old_aes_src = CACHE / "aes-fullstack-v100" / "aes" / "1.0.0" / "runtime" / "src"
probe4_code = r"""
import importlib
import json
import aes.child_runtime as cr
out = {"status": cr.owner_runtime_status()}
for modname in ("aes.knowledge_v1", "aes.oirp_v1", "aes.trust_anchors"):
    try:
        m = importlib.import_module(modname)
        out[modname] = {"ok": True,
                        "file": getattr(m, "__file__", None),
                        "impl": getattr(getattr(m, "_impl", None), "__file__", None)}
    except Exception as exc:
        out[modname] = {"ok": False, "type": type(exc).__name__,
                        "code": getattr(exc, "code", None), "message": str(exc)}
print(json.dumps(out, ensure_ascii=False, indent=2))
"""
if new_aes_src.is_dir():
    results["p4_new_cache_nonworkspace_cwd"] = run(
        [PY, "-B", "-c", probe4_code], cwd=HOME,
        env={"PYTHONPATH": str(new_aes_src)},
    )

probe5_code = r"""
import json, sys
import aes
out = {"aes_init_file": aes.__file__, "version": aes.__version__}
import aes.knowledge_v1 as kv
out["knowledge_v1_file"] = kv.__file__
out["has_internal_KnowledgeStore"] = hasattr(kv, "KnowledgeStore")
out["has_child_runtime_attr"] = hasattr(kv, "_impl")
print(json.dumps(out, ensure_ascii=False, indent=2))
"""
if old_aes_src.is_dir():
    results["p5_old_cache_runtime"] = run(
        [PY, "-B", "-c", probe5_code], cwd=HOME,
        env={"PYTHONPATH": str(old_aes_src)},
    )

# Probe 6: current marketplace dir (workspace) AES runtime -> PA resolution from non-workspace cwd
cur_mkt_aes_src = WS / "codex-local-plugins" / "current-v100-20261224" / "aes" / "runtime" / "src"
if cur_mkt_aes_src.is_dir():
    results["p6_current_marketplace_nonworkspace_cwd"] = run(
        [PY, "-B", "-c", probe4_code], cwd=HOME,
        env={"PYTHONPATH": str(cur_mkt_aes_src)},
    )

# Probe 7: list cache ckrs candidate dirs for fallback analysis
ck_dirs = []
for p in sorted(CACHE.glob("*/ckrs/*")):
    ck_dirs.append({"path": str(p), "has_runtime_init": (p / "scripts" / "ckrs_runtime" / "__init__.py").is_file()})
results["p7_cache_ckrs_candidate_dirs_sorted_desc"] = sorted(
    ck_dirs, key=lambda x: x["path"], reverse=True
)

out_path = PROBES / "probe_results.json"
out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print(str(out_path))
