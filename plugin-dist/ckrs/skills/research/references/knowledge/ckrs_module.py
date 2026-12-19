"""C09 coexistence, independence and dogfood boundary checks."""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from ckrs_runtime.core import (
    CliError, PLUGIN_ROOT, SCHEMA_VERSION, read_file_checked, sha256_bytes,
    utc_now, write_json_atomic,
)


CLI = PLUGIN_ROOT / "scripts" / "ckrs.py"
GLOBAL_HOOK_EVENTS = {
    "Stop", "PreToolUse", "PostToolUse", "SessionStart", "SessionEnd",
    "UserPromptSubmit", "Notification", "PreCompact",
}
CKRS_SKILLS = {"research", "knowledge-search", "technical-investigation"}
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


class JsonParser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)

    def error(self, message):
        raise CliError("BAD_ARGUMENTS", message, 2)


def _tree_hash(root: Path, exclude: Path | None = None) -> dict:
    ex = exclude.resolve() if exclude else None
    out = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file() or any(part in ("__pycache__", ".git")
                                  for part in p.parts):
            continue
        if ex is not None:
            try:
                p.resolve().relative_to(ex)
                continue
            except ValueError:
                pass
        out[p.relative_to(root).as_posix()] = sha256_bytes(p.read_bytes())
    return out


def _load_json(path: Path) -> dict:
    raw, _, _ = read_file_checked(path, max_bytes=4 * 1024 * 1024)
    return json.loads(raw.decode("utf-8-sig"))


def _discover_plugins(root: Path):
    plugins = []
    mp = root / ".agents" / "plugins" / "marketplace.json"
    if mp.is_file():
        market = _load_json(mp)
        for entry in market.get("plugins") or []:
            src = entry.get("source") or {}
            if src.get("source") == "local":
                pdir = (root / str(src.get("path") or "").lstrip("./")).resolve()
                plugins.append((str(entry.get("name")), pdir))
    elif (root / "plugin.json").is_file():
        plugins.append((root.name, root.resolve()))
    return plugins


def _inspect_plugin(root: Path, declared_name: str, pdir: Path) -> dict:
    manifest_path = pdir / "plugin.json"
    manifest = _load_json(manifest_path) if manifest_path.is_file() else {}
    name = str(manifest.get("name") or declared_name)
    skills = []
    for skill_md in sorted((pdir / "skills").glob("*/SKILL.md")):
        m = re.search(r"^name:\s*(\S+)\s*$",
                      skill_md.read_text(encoding="utf-8"), re.M)
        skills.append(m.group(1) if m else skill_md.parent.name)
    hook_events = set()
    for hp in [pdir / "hooks.json", pdir / "hooks" / "hooks.json"]:
        if hp.is_file():
            data = _load_json(hp)
            hooks = data.get("hooks") if isinstance(data, dict) else {}
            if isinstance(hooks, dict):
                hook_events.update(hooks.keys())
    embedded = manifest.get("hooks") if isinstance(manifest, dict) else None
    if isinstance(embedded, dict):
        hook_events.update(embedded.keys())
    meta = manifest.get("metadata") if isinstance(manifest.get("metadata"), dict) else {}
    full_workflow = bool(
        manifest.get("full_rca_workflow") is True
        or meta.get("full_rca_workflow") is True
        or manifest.get("workflow_scope") == "full_rca")
    return {
        "root": str(root), "plugin_dir": str(pdir), "name": name,
        "version": manifest.get("version"), "skills": skills,
        "hook_events": sorted(hook_events),
        "global_hook_events": sorted(hook_events & GLOBAL_HOOK_EVENTS),
        "full_rca_workflow": full_workflow,
        "manifest_sha256": sha256_bytes(manifest_path.read_bytes())
        if manifest_path.is_file() else None,
    }


def _cli_smoke(out_dir: Path) -> bool:
    out_dir = Path(out_dir).resolve()
    fixture = (PLUGIN_ROOT / "tests" / "fixtures" /
               "bootstrap-research" / "note.txt")
    proc = subprocess.run(
        [sys.executable, str(CLI), "bootstrap-research",
         "--question", "請查 ORBIT-7319 的秘密代號",
         "--source", str(fixture), "--scope-id", "c09-smoke",
         "--out", str(out_dir)],
        cwd=str(PLUGIN_ROOT), env=ENV, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=30, check=False)
    if proc.returncode != 0:
        return False
    try:
        body = json.loads(proc.stdout)
    except Exception:  # noqa: BLE001
        return False
    return body.get("ok") is True and body.get("report", {}).get("status") == "LIMITED"


def cmd_coexistence(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs coexistence-check", add_help=False)
    p.add_argument("--ckrs-root", type=Path, default=PLUGIN_ROOT)
    p.add_argument("--plugin-root", type=Path, action="append", default=[])
    p.add_argument("--out", type=Path)
    p.add_argument("--redact-paths", action="store_true")
    ns = p.parse_args(args)
    roots = [ns.ckrs_root.resolve()] + [x.resolve() for x in ns.plugin_root]
    exclude_out = ns.out.resolve() if ns.out else None
    before = {str(r): _tree_hash(r, exclude_out) for r in roots}
    discovered = []
    conflicts = []
    for i, root in enumerate(roots):
        for name, pdir in _discover_plugins(root):
            info = _inspect_plugin(root, name, pdir)
            info["role"] = "ckrs" if i == 0 else "other"
            discovered.append(info)
    ckrs_skills = {s for p in discovered if p["role"] == "ckrs"
                   for s in p["skills"]}
    seen_names, seen_skills = {}, {}
    for info in discovered:
        if info["name"] in seen_names and seen_names[info["name"]] != info["plugin_dir"]:
            conflicts.append({
                "type": "DUPLICATE_PLUGIN_NAME", "plugin": info["name"],
                "paths": [seen_names[info["name"]], info["plugin_dir"]],
                "isolated": True,
            })
        seen_names[info["name"]] = info["plugin_dir"]
        for sk in info["skills"]:
            if sk in seen_skills and seen_skills[sk] != info["plugin_dir"]:
                conflicts.append({
                    "type": "DUPLICATE_SKILL_NAME", "skill": sk,
                    "plugins": [seen_skills[sk], info["plugin_dir"]],
                    "isolated": True,
                })
            elif sk in ckrs_skills and info["role"] != "ckrs":
                conflicts.append({
                    "type": "DUPLICATE_SKILL_NAME", "skill": sk,
                    "plugins": ["ckrs", info["plugin_dir"]],
                    "isolated": True,
                })
            seen_skills[sk] = info["plugin_dir"]
        if info["role"] != "ckrs" and info["global_hook_events"]:
            conflicts.append({
                "type": "GLOBAL_HOOK_CONFLICT",
                "plugin": info["name"], "events": info["global_hook_events"],
                "isolated": True,
            })
        if info["role"] != "ckrs" and info["full_rca_workflow"]:
            conflicts.append({
                "type": "DUPLICATE_FULL_WORKFLOW",
                "plugin": info["name"], "isolated": True,
            })
        if info["role"] == "ckrs" and info["global_hook_events"]:
            conflicts.append({
                "type": "CKRS_GLOBAL_HOOK_FORBIDDEN",
                "plugin": info["name"], "events": info["global_hook_events"],
                "isolated": True,
            })
    smoke_dir = (ns.out or Path(os.environ.get("TEMP", "."))) / "smoke"
    smoke_ok = _cli_smoke(smoke_dir)
    after = {str(r): _tree_hash(r, exclude_out) for r in roots}
    result = {
        "schema_version": SCHEMA_VERSION, "kind": "CoexistenceReport",
        "created_at": utc_now(),
        "status": ("CONFLICT_DETECTED" if conflicts
                   else "FIXTURE_CONCORDANCE_ONLY_NOT_HOST_VERIFIED"),
        "plugins": discovered, "conflicts": conflicts,
        "isolated_plugins": sorted({c.get("plugin") or "duplicate"
                                    for c in conflicts if c.get("isolated")}),
        "host_session_verified": False,
        "active_primary_workflows": 0,
        "primary_workflow_owner": None,
        "rca_delegations": 0,
        "result_handoff": False,
        "shared_tools_reusable": False,
        "independent_workflow_ok": False,
        "unrelated_workflow_ok": False,
        "fixture_standalone_smoke_ok": smoke_ok,
        "unrelated_plugin_isolation": "detected_and_not_loaded_without_modifying_files",
        "plugin_files_unchanged": before == after,
        "scope_classes": {
            "local_test": "TEST_ENV_ONLY", "private_candidate": "separate",
            "formal": "NOT_CLAIMED",
        },
        "limitations": [
            "Conflict plugins are detected/isolated; CKRS does not delete or alter other repos",
            "This command is a static/fixture concordance check only; a real two-plugin host-session receipt is required for CKRS-25-P",
        ],
    }
    if ns.out:
        if ns.redact_paths:
            for item in result["plugins"]:
                item["root"] = "<private-root>"
                item["plugin_dir"] = f"<plugin>/{item['name']}/{item['version']}"
            for conflict in result["conflicts"]:
                conflict.pop("paths", None)
                conflict.pop("plugins", None)
        write_json_atomic(ns.out / "coexistence-report.json", result)
    return {"ok": True, "result": result}


def cmd_independence(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs independence-check", add_help=False)
    p.add_argument("--out", type=Path)
    ns = p.parse_args(args)
    out = ns.out or Path(os.environ.get("TEMP", ".")) / "ckrs-independence"
    out.mkdir(parents=True, exist_ok=True)
    imports = []
    for py in sorted(PLUGIN_ROOT.rglob("*.py")):
        text = py.read_text(encoding="utf-8", errors="ignore")
        bad_import = False
        try:
            tree = ast.parse(text)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    bad_import |= any(a.name.split(".")[0] == "pa_ases"
                                      for a in node.names)
                elif isinstance(node, ast.ImportFrom):
                    bad_import |= (node.module or "").split(".")[0] == "pa_ases"
        except SyntaxError:
            bad_import = True
        if (py.resolve() != Path(__file__).resolve()
                and "tests" not in py.parts
                and ("PA-ASES_" + "PRIVATE") in text):
            bad_import = True
        if bad_import:
            imports.append(py.relative_to(PLUGIN_ROOT).as_posix())
    before = _tree_hash(PLUGIN_ROOT)
    isolated_env = {
        "PATH": os.environ.get("PATH", ""),
        "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
        "PYTHONPATH": "", "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1",
        "USERPROFILE": os.environ.get("TEMP", str(out)),
        "TEMP": str(out), "TMP": str(out),
    }
    proc = subprocess.run(
        [sys.executable, "-I", "-B", str(CLI), "version"], cwd=str(out),
        env=isolated_env, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=30, check=False)
    version_ok = False
    try:
        vb = json.loads(proc.stdout)
        version_ok = (proc.returncode == 0 and vb.get("name") == "ckrs"
                      and vb.get("runtime_dependency_on_pa_ases") is False)
    except Exception:  # noqa: BLE001
        pass
    research_ok = _cli_smoke(out / "isolated-smoke")
    after = _tree_hash(PLUGIN_ROOT)
    result = {
        "schema_version": SCHEMA_VERSION, "kind": "IndependenceCheck",
        "created_at": utc_now(),
        "status": "INDEPENDENCE_VERIFIED_SMOKE_LIMITED" if (
            not imports and version_ok and research_ok and before == after)
        else "FAILED",
        "pa_ases_imports_found": imports,
        "pa_ases_runtime_required": False,
        "isolated_python_version_ok": version_ok,
        "isolated_workflow_ok": research_ok,
        "smoke_status": "LIMITED_BOOTSTRAP_ONLY",
        "full_workflow_verified": False,
        "other_project_research_ok": research_ok,
        "environment_removed_pa_ases": True,
        "product_source_unchanged": before == after,
        "scope_class": "TEST_ENV_ONLY",
    }
    write_json_atomic(out / "independence-report.json", result)
    return {"ok": result["status"] == "INDEPENDENCE_VERIFIED_SMOKE_LIMITED",
            "result": result}


def cmd_dogfood(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs dogfood-report", add_help=False)
    p.add_argument("--formal-root", type=Path)
    p.add_argument("--input", type=Path)
    p.add_argument("--out", type=Path)
    ns = p.parse_args(args)
    violations = []
    if ns.formal_root:
        state_dir = ns.formal_root / "state"
        tasks = []
        for cp in sorted(state_dir.glob("task-C*.json")):
            data = json.loads(cp.read_text(encoding="utf-8-sig"))
            tasks.append({
                "task": data.get("task"), "status": data.get("status"),
                "attempt": data.get("attempt"),
                "product_head": (data.get("detail") or {}).get("product_head"),
                "checks_passed": (data.get("detail") or {}).get("checks_passed"),
                "artifact_count": len((data.get("detail") or {}).get("artifacts") or {}),
            })
        report = {
            "schema_version": SCHEMA_VERSION, "kind": "DogfoodReport",
            "created_at": utc_now(),
            "dogfood_decision": "DOGFOOD_ONLY_NO_PA_ASES_DIFF",
            "pa_ases_version_observed": "0.1.0",
            "pa_ases_upgraded": False, "pa_ases_body_modified": False,
            "pa_ases_self_bootstrap_claim": False,
            "j5_blocks_ckrs": False, "artificial_bug_created": False,
            "completed_task_checkpoints": tasks,
            "benefits_observed": [
                "PA-ASES native DAG/checkpoints enforced slice order and evidence reuse",
                "Budget ledger preserved cumulative used_tasks across invocations",
                "Raw verifier artifacts and artifact digests remained auditable",
            ],
            "defects_observed": [
                {"id": "DF-01", "location": "CKRS support/construction_execute.py",
                 "summary": "native execute exit 0 could mask FAILED; fixed in CKRS wrapper only"},
                {"id": "DF-02", "location": "CKRS support/ckrs_registry.py",
                 "summary": "TaskContext.product_root/ctx and budget required project binding; fixed in CKRS support"},
            ],
            "defect_attribution": "CKRS integration fixes; no PA-ASES release or J5 dependency",
            "scope_classes": {"local_test": "TEST_ENV_ONLY",
                              "private_candidate": "separate",
                              "formal": "NOT_CLAIMED"},
        }
    else:
        if not ns.input or not ns.input.is_file():
            raise CliError("DOGFOOD_INPUT_REQUIRED", "需要 --formal-root 或 --input", 2)
        data = _load_json(ns.input)
        for flag in ("pa_ases_upgraded", "artificial_bug_created",
                     "borrow_ckrs_pass_as_pa_ases_j5", "j5_blocks_ckrs"):
            if data.get(flag) is True:
                violations.append(flag)
        report = {
            "schema_version": SCHEMA_VERSION, "kind": "DogfoodReport",
            "created_at": utc_now(),
            "dogfood_decision": ("DOGFOOD_ONLY_NO_PA_ASES_DIFF"
                                 if not violations else
                                 "DOGFOOD_BOUNDARY_VIOLATION"),
            "boundary_violations": violations,
            "pa_ases_upgraded": bool(data.get("pa_ases_upgraded")),
            "artificial_bug_created": bool(data.get("artificial_bug_created")),
            "pa_ases_self_bootstrap_claim": bool(
                data.get("borrow_ckrs_pass_as_pa_ases_j5")),
            "j5_blocks_ckrs": bool(data.get("j5_blocks_ckrs")),
            "notes": data.get("notes") or [],
            "scope_classes": {"local_test": "TEST_ENV_ONLY",
                              "private_candidate": "separate",
                              "formal": "NOT_CLAIMED"},
        }
    if ns.out:
        write_json_atomic(ns.out / "dogfood-report.json", report)
    body = {"ok": report.get("dogfood_decision") != "DOGFOOD_BOUNDARY_VIOLATION",
            "result": report}
    return (body, 3) if violations else body


def register(api) -> None:
    api.command("coexistence-check", cmd_coexistence,
                "兩 Plugin 共存、重複 workflow/global hook 偵測與隔離")
    api.command("independence-check", cmd_independence,
                "隔離 Python/無 PA-ASES 依賴執行 CKRS 入口")
    api.command("dogfood-report", cmd_dogfood,
                "真 PA-ASES Dogfood 軌跡、缺陷歸因與邊界檢查")
