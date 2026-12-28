#!/usr/bin/env python3
"""Real local TRC qualification + downstream consumption receipts (r14/v1.0.0).

Qualification probes version/executable integrity; separate consumer receipts
prove a downstream task actually used the tool and produced an effect.  All
results are TEST_ENV_ONLY; nothing is installed or changed globally here.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from aes import AMBP_REVISION, __version__, tool_realization  # noqa: E402

WORKSPACE = ROOT.parent
TOOLS = WORKSPACE / "tools"
NODE_DIR = TOOLS / "node-v24.24.0-win-x64"
NODE_EXE = NODE_DIR / ("node.exe" if os.name == "nt" else "node")
MISE_EXE = TOOLS / "mise" / "bin" / ("mise.exe" if os.name == "nt" else "mise")
NPM_PREFIX = Path(os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming"))) / "npm"
OPENSPEC_JS = NPM_PREFIX / "node_modules" / "@fission-ai" / "openspec" / "bin" / "openspec.js"
REA_JS = NPM_PREFIX / "node_modules" / "rea-agents" / "scripts" / "rea.mjs"
ZIZMOR = Path(sys.executable).parent / "Scripts" / "zizmor.exe"
if not ZIZMOR.is_file():
    found = shutil.which("zizmor")
    ZIZMOR = Path(found) if found else ZIZMOR

AUTH = "OWNER-AUTHORIZATION-2026-12-23-r14-construction.md"
INSTALL_TASK = "T138"
CONSUMER_TASK = "T206"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()


def _run(argv: list[str], *, prefix: list[str] | None = None,
         cwd: Path | None = None) -> dict:
    q = tool_realization.execute_qualification_command(
        [str(x) for x in argv], env_path_prefix=prefix, timeout=180,
        cwd=str(cwd or ROOT))
    q["argv"] = [str(x) for x in argv]
    q["cwd"] = str(cwd or ROOT)
    q["returncode"] = q.get("returncode")
    return q


def _specs() -> list[tuple[str, dict]]:
    node, py = str(NODE_EXE), sys.executable
    return [
        ("openspec", {"selected": "2.4.1", "policy": "BEFORE_USE",
          "provider": "npm @fission-ai/openspec", "license": "MIT",
          "version_argv": [node, str(OPENSPEC_JS), "--version"], "regex": r"(\d+\.\d+\.\d+)",
          "prefix": [str(NODE_DIR)],
          "install_ref": "npm:@fission-ai/openspec@2.4.1", "rollback": "npm install -g @fission-ai/openspec@2.0.0",
          "consumer": [node, str(OPENSPEC_JS), "list", "--json"], "cwd": ROOT / "AMBP" / "openspec",
          "effect": "AMBP r14 design/scope change inventory consumed by Compiler task"}),
        ("mise", {"selected": "2026.12.14", "policy": "BEFORE_USE",
          "provider": "github jdx/mise release zip", "license": "MIT",
          "version_argv": [str(MISE_EXE), "--version"], "regex": r"(\d{4}\.\d{2}\.\d{2})",
          "prefix": [str(MISE_EXE.parent)],
          "install_ref": "github:jdx/mise v2026.12.14 windows-x64 zip", "rollback": "remove tools/mise",
          "consumer": [str(MISE_EXE), "ls", "--json"], "cwd": ROOT,
          "effect": "locked local runtime inventory consumed by tool realization rehearsal"}),
        ("rea", {"selected": "7.2.0", "policy": "CONDITIONAL_JIT",
          "provider": "npm rea-agents", "license": "MIT",
          "version_argv": [node, str(REA_JS), "--version"], "regex": r"(\d+\.\d+\.\d+)",
          "prefix": [str(NODE_DIR)],
          "install_ref": "npm:rea-agents@7.2.0 + node 24.24.0", "rollback": "npm uninstall -g rea-agents",
          "consumer": [node, str(REA_JS), "capabilities"], "cwd": ROOT,
          "effect": "authorized local reverse-analysis capabilities consumed by SBB-LI decision review"}),
        ("zizmor", {"selected": "1.33.1", "policy": "BEFORE_USE",
          "provider": "pypi zizmor wheel", "license": "MIT",
          "version_argv": [str(ZIZMOR), "--version"], "regex": r"(\d+\.\d+\.\d+)",
          "prefix": [],
          "install_ref": "pypi:zizmor==1.33.1", "rollback": "python -m pip uninstall -y zizmor",
          "consumer": [str(ZIZMOR), ".github/workflows"], "cwd": ROOT,
          "effect": "actual CI workflow security scan consumed by release gate"}),
        ("node", {"selected": "24.24.0", "policy": "REQUIRED_BOOTSTRAP",
          "provider": "nodejs.org official zip", "license": "MIT",
          "version_argv": [node, "--version"], "regex": r"v?(\d+\.\d+\.\d+)",
          "prefix": [str(NODE_DIR)],
          "install_ref": "nodejs.org v24.24.0 win-x64 zip", "rollback": "remove tools/node-v24.24.0",
          "consumer": [node, "-e", "process.stdout.write(process.version)"], "cwd": ROOT,
          "effect": "Node runtime consumed by executable JS toolchain bridge"}),
        ("python", {"selected": "3.11.9", "policy": "REQUIRED_BOOTSTRAP",
          "provider": "system python", "license": "PSF-2.0",
          "version_argv": [py, "--version"], "regex": r"(\d+\.\d+\.\d+)",
          "prefix": [],
          "install_ref": "existing system python 3.11.9", "rollback": "existing system runtime (no change)",
          "consumer": [py, "-B", "-c", "import aes; print(aes.__version__, aes.AMBP_REVISION)"], "cwd": ROOT,
          "effect": "AES v1.0.0 runtime imported and version read through qualified Python"}),
        ("pytest", {"selected": "9.1.1", "policy": "REQUIRED_BOOTSTRAP",
          "provider": "pypi pytest", "license": "MIT",
          "version_argv": [py, "-m", "pytest", "--version"], "regex": r"pytest\s+(\d+\.\d+\.\d+)",
          "prefix": [],
          "install_ref": "pypi pytest 9.1.1", "rollback": "python -m pip uninstall pytest",
          "consumer": [py, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                       "v1/tests/test_req_124_positive.py::test_req_124_positive"],
          "cwd": ROOT, "effect": "r14/v1 final audit regression actually executed by pytest"}),
        ("git", {"selected": "2.53.0", "policy": "REQUIRED_BOOTSTRAP",
          "provider": "system git", "license": "GPL-2.0-only",
          "version_argv": ["git", "--version"], "regex": r"(\d+\.\d+\.\d+)",
          "prefix": [],
          "install_ref": "existing system git", "rollback": "existing system runtime (no change)",
          "consumer": ["git", "status", "--short"], "cwd": ROOT,
          "effect": "r14/v1 working-tree inventory consumed by release gate"}),
    ]


def main() -> int:
    out_dir = ROOT / "evidence" / "r14" / "toolchain"
    out_dir.mkdir(parents=True, exist_ok=True)
    obligations, realizations, raw_index, errors = {}, {}, {}, []
    for tool_id, spec in _specs():
        prefix = [str(p) for p in spec["prefix"]]
        q = _run(spec["version_argv"], prefix=prefix, cwd=spec["cwd"])
        text = (q.get("stdout") or "") + (q.get("stderr") or "")
        m = re.search(spec["regex"], text)
        observed = m.group(1) if m else None
        q["resolved_executable"] = shutil.which(Path(spec["version_argv"][0]).name,
                                               path=(os.pathsep.join(prefix) + os.pathsep + os.environ.get("PATH", ""))
                                               if prefix else os.environ.get("PATH"))
        q["executable_sha256"] = None
        if q.get("resolved_executable"):
            try:
                q["executable_sha256"] = tool_realization.sha256_path(q["resolved_executable"])
            except OSError:
                pass
        probe_rel = f"evidence/r14/toolchain/{tool_id}-probe.json"
        probe = {"schema_version": 1, "tool_id": tool_id, "captured_at": _now(),
                 "qualification": q, "observed_version": observed,
                 "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False}
        (ROOT / probe_rel).write_text(json.dumps(probe, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf-8")
        raw_index[tool_id] = {"probe_ref": probe_rel, "output_sha256": q.get("output_sha256"),
                              "executable_sha256": q.get("executable_sha256")}
        ob = tool_realization.normalize_obligation({
            "tool_id": tool_id, "source_requirement": "REQ-AES-101",
            "selected_version": spec["selected"], "selection": "Selected",
            "realization_policy": spec["policy"], "target_environment": "Windows x64 authorized local host",
            "install_provider": spec["provider"], "install_task_id": INSTALL_TASK,
            "required_before": [CONSUMER_TASK], "consumer_tasks": [CONSUMER_TASK],
            "qualification_command": [str(x) for x in spec["version_argv"]],
            "capability_probe": [str(x) for x in spec["consumer"]],
            "authorization_ref": AUTH, "fallback_policy": "scoped block; no silent replacement",
            "rollback_ref": spec["rollback"],
        })
        if not observed or observed != spec["selected"] or not q.get("ok"):
            errors.append(f"{tool_id}:QUALIFICATION_FAILED observed={observed} ok={q.get('ok')}")
            continue
        consumer = _run(spec["consumer"], prefix=prefix, cwd=spec["cwd"])
        consumer_rel = f"evidence/r14/toolchain/{tool_id}-consumer.json"
        consumer_payload = {
            "schema_version": 1, "kind": "AES_TOOL_CONSUMPTION_RECEIPT",
            "tool_id": tool_id, "pin": observed, "task_id": CONSUMER_TASK,
            "consumer": CONSUMER_TASK, "effect": spec["effect"],
            "input_digest": q.get("output_sha256"), "output_digest": consumer.get("output_sha256"),
            "command": consumer.get("argv"), "exit": consumer.get("returncode"),
            "cwd": consumer.get("cwd"), "captured_at": _now(),
            "consumer_ref": consumer_rel, "claim_ceiling": "TEST_ENV_ONLY",
        }
        (ROOT / consumer_rel).write_text(json.dumps(consumer_payload, ensure_ascii=False, indent=2) + "\n",
                                         encoding="utf-8")
        consumer_item = {k: consumer_payload[k] for k in
                         ("tool_id", "pin", "task_id", "effect", "input_digest",
                          "output_digest")}
        consumer_item["receipt_ref"] = consumer_rel
        rec = tool_realization.build_qualification_receipt(
            ob, q, observed_version=observed, install_ref=spec["install_ref"],
            rollback_ref=spec["rollback"], consumed_by=[CONSUMER_TASK],
            raw_ref=probe_rel, consumption_ref=consumer_rel,
            consumer_receipts=[consumer_item])
        rec.update({"license": spec["license"], "probe_path": probe_rel})
        check = tool_realization.evaluate_realization(
            ob, rec, [CONSUMER_TASK], base_dir=ROOT, strict=True)
        if not check["ok"] or not consumer.get("ok"):
            errors.extend(f"{tool_id}:CONSUMER:{e}" for e in check["errors"] or ["CONSUMER_EXIT_NONZERO"])
        obligations[tool_id] = ob
        realizations[tool_id] = rec
    doc = {
        "schema_version": 1, "kind": "AES_TOOLCHAIN_REALIZATION",
        "product": "AES", "version": __version__, "ambp_revision": AMBP_REVISION,
        "as_of": _now(), "obligations": obligations, "realizations": realizations,
        "raw_index": raw_index, "errors": sorted(set(errors)),
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
    }
    (ROOT / "core" / "toolchains" / "r14-toolchain.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": not errors, "tools": len(obligations), "errors": sorted(set(errors)),
                      "registry": "core/toolchains/r14-toolchain.json"}, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
