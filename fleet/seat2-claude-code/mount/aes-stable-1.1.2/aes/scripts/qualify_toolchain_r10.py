#!/usr/bin/env python3
"""Real TCR qualification runner (AMBP r10, REQ-AES-061/062).

Executes actual local tool commands, captures resolved executable SHA-256 and
output hash, verifies pinned versions, and writes:
  - core/toolchains/r10-toolchain.json
  - evidence/r10/toolchain/<tool>-probe.json
Run only on the authorized local host; outputs remain TEST_ENV_ONLY.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from aes import AMBP_REVISION, __version__  # noqa: E402
from aes import tool_realization  # noqa: E402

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

AUTH = "OWNER-AUTHORIZATION-2026-12-21-r12.md"


def _tool_specs():
    node = str(NODE_EXE)
    return [
        ("openspec", {
            "source_requirement": "REQ-AES-061", "selected_version": "2.4.1",
            "realization_policy": "BEFORE_USE", "install_provider": "npm @fission-ai/openspec",
            "qualification_command": [node, str(OPENSPEC_JS), "--version"],
            "install_ref": "npm:@fission-ai/openspec@2.4.1 (upgraded from 2.0.0)",
            "rollback_ref": "npm install -g @fission-ai/openspec@2.0.0",
            "license": "MIT", "env_path_prefix": [str(NODE_DIR)],
            "version_regex": r"(\d+\.\d+\.\d+)",
        }),
        ("mise", {
            "source_requirement": "REQ-AES-061", "selected_version": "2026.12.14",
            "realization_policy": "BEFORE_USE", "install_provider": "github jdx/mise release zip",
            "qualification_command": [str(MISE_EXE), "--version"],
            "install_ref": "github:jdx/mise v2026.12.14 windows-x64 zip (sha256 in r10-download-receipt.json)",
            "rollback_ref": "remove tools/mise (previous state NOT_INSTALLED)",
            "license": "MIT", "env_path_prefix": [str(MISE_EXE.parent)],
            "version_regex": r"(\d{4}\.\d{2}\.\d{2})",
        }),
        ("rea", {
            "source_requirement": "REQ-AES-061", "selected_version": "7.2.0",
            "realization_policy": "CONDITIONAL_JIT", "install_provider": "npm rea-agents",
            "qualification_command": [node, str(REA_JS), "--version"],
            "install_ref": "npm:rea-agents@7.2.0 + node 24.24.0 runtime",
            "rollback_ref": "npm uninstall -g rea-agents (previous state NOT_INSTALLED)",
            "license": "MIT", "env_path_prefix": [str(NODE_DIR)],
            "version_regex": r"(\d+\.\d+\.\d+)",
        }),
        ("zizmor", {
            "source_requirement": "REQ-AES-061", "selected_version": "1.33.1",
            "realization_policy": "BEFORE_USE", "install_provider": "pypi zizmor wheel",
            "qualification_command": [str(ZIZMOR), "--version"],
            "install_ref": "pypi:zizmor==1.33.1 (win_amd64 wheel)",
            "rollback_ref": "python -m pip uninstall -y zizmor",
            "license": "MIT", "env_path_prefix": [],
            "version_regex": r"(\d+\.\d+\.\d+)",
        }),
        ("node", {
            "source_requirement": "REQ-AES-062", "selected_version": "24.24.0",
            "realization_policy": "REQUIRED_BOOTSTRAP", "install_provider": "nodejs.org official zip",
            "qualification_command": [node, "--version"],
            "install_ref": "nodejs.org v24.24.0 win-x64 zip (sha256 in r10-download-receipt.json)",
            "rollback_ref": "remove tools/node-v24.24.0-win-x64; user PATH cleanup",
            "license": "MIT", "env_path_prefix": [str(NODE_DIR)],
            "version_regex": r"v?(\d+\.\d+\.\d+)",
        }),
        ("python", {
            "source_requirement": "REQ-AES-062", "selected_version": "3.11.9",
            "realization_policy": "REQUIRED_BOOTSTRAP", "install_provider": "system python",
            "qualification_command": [sys.executable, "--version"],
            "install_ref": "existing system python 3.11.9",
            "rollback_ref": "existing system runtime (no change)",
            "license": "PSF", "env_path_prefix": [],
            "version_regex": r"(\d+\.\d+\.\d+)",
        }),
        ("pytest", {
            "source_requirement": "REQ-AES-062",
            "selected_version": os.environ.get("AES_PYTEST_PIN", ""),
            "realization_policy": "REQUIRED_BOOTSTRAP", "install_provider": "pypi pytest",
            "qualification_command": [sys.executable, "-m", "pytest", "--version"],
            "install_ref": "pypi pytest (local installed version; CI uses requirements-aes-ci.lock)",
            "rollback_ref": "python -m pip uninstall pytest",
            "license": "MIT", "env_path_prefix": [],
            "version_regex": r"pytest\s+(\d+\.\d+\.\d+)",
        }),
        ("git", {
            "source_requirement": "REQ-AES-062", "selected_version": "",
            "realization_policy": "REQUIRED_BOOTSTRAP", "install_provider": "system git",
            "qualification_command": ["git", "--version"],
            "install_ref": "existing system git",
            "rollback_ref": "existing system runtime (no change)",
            "license": "GPL-2.0-only", "env_path_prefix": [],
            "version_regex": r"(\d+\.\d+\.\d+)",
        }),
    ]


def main() -> int:
    out_dir = ROOT / "evidence" / "r10" / "toolchain"
    out_dir.mkdir(parents=True, exist_ok=True)
    core_dir = ROOT / "core" / "toolchains"
    core_dir.mkdir(parents=True, exist_ok=True)
    obligations: dict[str, dict] = {}
    realizations: dict[str, dict] = {}
    raw_index: dict[str, dict] = {}
    errors: list[str] = []
    for tool_id, spec in _tool_specs():
        cmd = spec["qualification_command"]
        prefix = spec.get("env_path_prefix") or []
        q = tool_realization.execute_qualification_command(cmd, env_path_prefix=prefix, timeout=60)
        text = (q.get("stdout") or "") + (q.get("stderr") or "")
        m = re.search(spec["version_regex"], q.get("stdout") or text)
        observed = m.group(1) if m else ""
        selected = spec["selected_version"] or observed
        if not spec["selected_version"]:
            spec["selected_version"] = selected
        probe = {"tool_id": tool_id, "qualification": q, "observed_version": observed,
                 "selected_version": spec["selected_version"],
                 "license": spec["license"], "claim_ceiling": "TEST_ENV_ONLY"}
        probe_path = out_dir / f"{tool_id}-probe.json"
        probe_path.write_text(json.dumps(probe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        raw_index[tool_id] = {"probe_ref": f"evidence/r10/toolchain/{tool_id}-probe.json",
                              "ok": q.get("ok"), "observed_version": observed,
                              "resolved_executable": q.get("resolved_executable"),
                              "executable_sha256": q.get("executable_sha256"),
                              "output_sha256": q.get("output_sha256")}
        ob = tool_realization.normalize_obligation({
            "tool_id": tool_id, "source_requirement": spec["source_requirement"],
            "selected_version": spec["selected_version"], "selection": "Selected",
            "realization_policy": spec["realization_policy"],
            "target_environment": "authorized-local-host windows-x64 (TEST_ENV_ONLY)",
            "install_provider": spec["install_provider"], "install_task_id": "T70",
            "required_before": ["T71"], "consumer_tasks": ["T71"],
            "qualification_command": cmd, "capability_probe": cmd,
            "authorization_ref": AUTH, "fallback_policy": "none for pinned qualified tool",
            "rollback_ref": spec["rollback_ref"],
        })
        obligations[tool_id] = ob
        try:
            rec = tool_realization.build_qualification_receipt(
                ob, q, observed_version=observed, install_ref=spec["install_ref"],
                rollback_ref=spec["rollback_ref"], consumed_by=["T71"],
                raw_ref=f"evidence/r10/toolchain/{tool_id}-probe.json")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{tool_id}:{getattr(exc, 'code', type(exc).__name__)}:{exc}")
            continue
        check = tool_realization.evaluate_realization(ob, rec, ["T71"])
        if not check["ok"]:
            errors.extend(f"{tool_id}:{e}" for e in check["errors"])
        rec["license"] = spec["license"]
        rec["probe_path"] = raw_index[tool_id]["probe_ref"]
        realizations[tool_id] = rec
    registry = {
        "schema_version": 1, "kind": "AES_TOOLCHAIN_REALIZATION",
        "revision": AMBP_REVISION, "version": __version__,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "environment": {"os": os.name, "python": sys.version.split()[0],
                        "node": raw_index.get("node", {}).get("observed_version"),
                        "host_authenticity_verified": False},
        "obligations": obligations, "realizations": realizations,
        "raw_index": raw_index, "errors": sorted(set(errors)),
        "ok": not errors, "status": "STRUCTURAL_PASS_ONLY" if not errors else "FAIL_CLOSED",
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    (core_dir / "r10-toolchain.json").write_text(
        json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": not errors, "tools": list(obligations),
                      "versions": {k: v["observed_version"] for k, v in raw_index.items()},
                      "errors": sorted(set(errors))}, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
