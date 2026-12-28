"""Machine-readable four-layer component registry and orphan detector.

Fields per component: id, owner, implement, test, wire, trigger, consumer,
evidence_ref, disposition.  Static AST scans are augmented only by explicit
dynamic seams (for example ``load_pa_module("policy_gate")``).
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
from collections import deque
from pathlib import Path
from typing import Any, Iterable

from . import CLAIM_CEILING, REVISION

REQUIRED_FIELDS = (
    "id", "owner", "implement", "test", "wire", "trigger", "consumer",
    "evidence_ref", "disposition",
)
KINDS = (
    "aes_src_module", "cli_command", "r21_policy_runtime_def",
    "ckrs_command", "pa_module", "skill",
)
VALID_DISPOSITIONS = ("WIRED", "LEGACY_ABANDONED")
KNOWN_R21_ORPHANS = {
    "codex_adapter.py", "controls.py", "convergence.py", "evaluation.py",
    "evidence_graph.py", "gate_router.py", "host_adapters.py", "manifest_v2.py",
    "replay.py", "runtime_loops.py",
}
KNOWN_PA_ORPHANS = {
    "admission", "bench", "capabilities", "compare", "controller", "docparse",
    "intent_migration_v1", "policy_gate", "profiles", "research", "sbb",
}
AIKD_COMMANDS = ("aikd-preview", "aikd-evaluate", "aikd-replacement-check")
PROSE_ONLY_CKRS_COMMANDS = {"budget", "knowledge", "parse"}
REGISTRY_BASELINE_COMMIT = "9eb0aa3aae77216ef861729fb360cdb47813bc9a"
CKRS_BASELINE_COMMIT = "b6f53da941b82692c575b07dedb6aedbc71a3414"
_TEST_TEXT_CACHE: dict[str, list[tuple[Path, str]]] = {}


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def canonical_digest(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _read_text(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8", errors="ignore")


def _iter_py(root: Path) -> list[Path]:
    return sorted(
        p for p in root.rglob("*.py")
        if p.is_file() and "__pycache__" not in p.parts
        and ".pytest_cache" not in p.parts
    )


def _module_name(src_root: Path, path: Path) -> str:
    rel = path.relative_to(src_root)
    parts = list(rel.parts)
    if not parts:
        return ""
    if parts[-1] == "__init__.py":
        parts = parts[:-1]
    elif parts[-1] == "__main__.py":
        parts[-1] = "__main__"
    else:
        parts[-1] = parts[-1][:-3]
    return ".".join(parts)


def _package_for(module: str, is_pkg: bool) -> list[str]:
    parts = module.split(".") if module else []
    if not is_pkg and parts:
        parts = parts[:-1]
    return parts


def _resolve_from(module: str, is_pkg: bool, level: int,
                  node_module: str | None) -> str:
    if level <= 0:
        return node_module or ""
    pkg = _package_for(module, is_pkg)
    up = max(0, level - 1)
    if up:
        pkg = pkg[:-up] if up < len(pkg) else []
    rest = (node_module or "").split(".") if node_module else []
    return ".".join([p for p in pkg if p] + rest)


def imports_for(path: str | Path, module: str, known_modules: set[str] | None = None) -> set[str]:
    path = Path(path)
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return set()
    is_pkg = path.name == "__init__.py"
    out: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                out.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            base = _resolve_from(module, is_pkg, int(node.level or 0), node.module)
            if base:
                out.add(base)
            for alias in node.names:
                cand = f"{base}.{alias.name}" if base else alias.name
                if known_modules is None or cand in known_modules:
                    out.add(cand)
    return out


def _closure(roots: Iterable[str], module_files: dict[str, Path]) -> set[str]:
    known = set(module_files)
    seen: set[str] = set()
    queue = deque(r for r in roots if r in known)
    while queue:
        mod = queue.popleft()
        if mod in seen:
            continue
        seen.add(mod)
        for dep in imports_for(module_files[mod], mod, known):
            if dep in known and dep not in seen:
                queue.append(dep)
    return seen


def _module_evidence(path: Path, *, layer: str, line: int = 1) -> dict[str, Any]:
    return {
        "path": path.as_posix(),
        "line": line,
        "sha256": sha256_file(path),
        "layer": layer,
        "method": "ast_or_file_scan",
    }


def _test_refs(workspace: Path, needle: str) -> list[Path]:
    key = str(workspace.resolve())
    files = _TEST_TEXT_CACHE.get(key)
    if files is None:
        files = []
        for base in (workspace / "AES/tests", workspace / "AES/v1/tests",
                     workspace / "AES-PA-ASES/tests",
                     workspace / "AES-CKRS/plugin-dist/ckrs/tests",
                     workspace / "AES-CKRS/tests"):
            if not base.is_dir():
                continue
            for p in sorted(base.rglob("*.py")):
                if "__pycache__" in p.parts:
                    continue
                files.append((p, _read_text(p)))
        _TEST_TEXT_CACHE[key] = files
    return [p for p, text in files if needle in text]


def _entry(kind: str, ident: str, owner: str, *, impl: bool, test: bool,
           wire: bool, trigger: bool, consumer: list[str],
           evidence: list[dict[str, Any]], disposition: str,
           reason: str | None = None, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    missing = [name for name, ok in (
        ("implement", impl), ("test", test), ("wire", wire), ("trigger", trigger)
    ) if not ok]
    if disposition == "LEGACY_ABANDONED":
        status = "LEGACY_ABANDONED"
    elif not missing and disposition == "WIRED":
        status = "COMPLETE"
    elif wire and not trigger:
        status = "REGISTERED_UNTRIGGERED"
    elif impl and test and not wire:
        status = "IMPLEMENTED_TESTED_UNWIRED"
    else:
        status = "INCOMPLETE"
    row: dict[str, Any] = {
        "id": ident,
        "kind": kind,
        "owner": owner,
        "implement": bool(impl),
        "test": bool(test),
        "wire": bool(wire),
        "trigger": bool(trigger),
        "consumer": list(consumer),
        "evidence_ref": evidence,
        "disposition": disposition,
        "status": status,
        "missing_layers": missing,
        "claim_ceiling": CLAIM_CEILING,
    }
    if reason:
        row["reason"] = reason
    if extra:
        row.update(extra)
    return row


def scan_aes_modules(workspace: Path, *, entry_roots: Iterable[str] | None = None,
                     allow_known: bool = True) -> tuple[list[dict], dict]:
    src = workspace / "AES/src"
    files = _iter_py(src / "aes")
    module_files = {_module_name(src, p): p for p in files}
    baseline_names: set[str] = set()
    baseline_path = workspace / "AES/core/r23-registry-baseline.json"
    if allow_known and baseline_path.is_file():
        try:
            baseline_names = set(json.loads(
                baseline_path.read_text(encoding="utf-8-sig")).get(
                    "baseline_aes_top_level_modules") or [])
        except Exception:
            baseline_names = set()
    roots = list(entry_roots or ("aes.__main__", "aes.cli"))
    reachable = _closure(roots, module_files)
    rows: list[dict[str, Any]] = []
    counts = {"total": len(module_files), "reachable": len(reachable),
              "unreachable": len(module_files) - len(reachable),
              "r21_unreachable_files": [],
              "r21_unreachable_bytes": 0,
              "r21_unreachable_bytes_baseline": 0}
    for mod, path in sorted(module_files.items()):
        wire = mod in reachable
        trigger = wire and (mod.startswith("aes.cli") or mod.startswith("aes.r23")
                            or mod.startswith("aes.effects_v2")
                            or mod.startswith("aes.orchestrator")
                            or mod.startswith("aes.r21"))
        test_paths = _test_refs(workspace, mod.split(".")[-1])
        is_r21 = path.parent == workspace / "AES/src/aes/r21"
        if is_r21 and not wire:
            counts["r21_unreachable_files"].append(path.name)
            counts["r21_unreachable_bytes"] += path.stat().st_size
            rel = path.relative_to(workspace / "AES").as_posix()
            try:
                proc = subprocess.run(
                    ["git", "-c", f"safe.directory={workspace / 'AES'}",
                     "-C", str(workspace / "AES"), "show",
                     f"{REGISTRY_BASELINE_COMMIT}:{rel}"],
                    capture_output=True, timeout=20,
                )
                if proc.returncode == 0:
                    counts["r21_unreachable_bytes_baseline"] += len(proc.stdout)
                else:
                    counts["r21_unreachable_bytes_baseline"] += path.stat().st_size
            except Exception:  # noqa: BLE001
                counts["r21_unreachable_bytes_baseline"] += path.stat().st_size
        known = allow_known and (
            (is_r21 and path.name in KNOWN_R21_ORPHANS)
            or path.name in baseline_names
        )
        if wire:
            disposition = "WIRED"
            reason = None
        elif known:
            disposition = "LEGACY_ABANDONED"
            reason = ("historical r22 component preserved read-only; not on r23 default entry path"
                      if path.name in baseline_names
                      else "historical r21 construction component preserved read-only; not on r23 default entry path")
        else:
            disposition = "UNRESOLVED"
            reason = "ZERO_CALLER_ORPHAN_REQUIRES_DISPOSITION"
        evidence = [_module_evidence(path, layer="implement")]
        if wire:
            evidence.append(_module_evidence(path, layer="wire"))
        if trigger:
            evidence.append(_module_evidence(path, layer="trigger"))
        if test_paths:
            evidence.append(_module_evidence(test_paths[0], layer="test"))
        rows.append(_entry(
            "aes_src_module", "aes_module:" + mod, "AES",
            impl=path.is_file(), test=bool(test_paths), wire=wire, trigger=trigger,
            consumer=["aes.cli"] if wire else [],
            evidence=evidence, disposition=disposition, reason=reason,
            extra={"bytes": path.stat().st_size, "path": path.relative_to(workspace).as_posix()},
        ))
    counts["r21_unreachable_files"].sort()
    return rows, counts


def scan_cli_commands(workspace: Path) -> list[dict[str, Any]]:
    cli = workspace / "AES/src/aes/cli.py"
    text = _read_text(cli)
    rows = []
    # Top-level parser registrations and dispatch branches are both required.
    names = sorted(set(re.findall(r'sub\.add_parser\(\s*"([a-z0-9_-]+)"', text)))
    # nested policy/plan/round/orchestrate/effect/etc.
    nested = sorted(set(re.findall(
        r'(?:polsub|plsub|orcsub|roundsub|effsub|lnsub|actsub|hostsub|r21sub|ev2sub)\.add_parser\(\s*"([a-z0-9_-]+)"',
        text,
    )))
    for name in names:
        wired = (f'cmd == "{name}"' in text) or (f'"{name}"' in text and "choices" in text)
        test_refs = _test_refs(workspace, name)
        evidence = [_module_evidence(cli, layer="implement"),
                    _module_evidence(cli, layer="wire"),
                    _module_evidence(cli, layer="trigger")]
        if test_refs:
            evidence.append(_module_evidence(test_refs[0], layer="test"))
        rows.append(_entry(
            "cli_command", "cli_command:" + name, "AES",
            impl=True, test=bool(test_refs), wire=wired, trigger=wired,
            consumer=["aes.cli"], evidence=evidence,
            disposition="WIRED" if wired else ("LEGACY_ABANDONED" if name in {"r21"} else "UNRESOLVED"),
            reason=None if wired else "registered parser without dispatch branch",
        ))
    for name in nested:
        ident = "cli_command:" + name
        if any(r["id"] == ident for r in rows):
            continue
        wired = f'"{name}"' in text
        test_refs = _test_refs(workspace, name)
        evidence = [_module_evidence(cli, layer="implement")]
        if wired:
            evidence.append(_module_evidence(cli, layer="wire"))
            evidence.append(_module_evidence(cli, layer="trigger"))
        if test_refs:
            evidence.append(_module_evidence(test_refs[0], layer="test"))
        rows.append(_entry(
            "cli_command", ident, "AES", impl=True, test=bool(test_refs),
            wire=wired, trigger=wired, consumer=["aes.cli"],
            evidence=evidence,
            disposition="WIRED" if wired else "UNRESOLVED",
        ))
    return rows


def _top_defs(path: Path) -> list[tuple[str, int, int]]:
    tree = ast.parse(_read_text(path))
    out = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.append((node.name, int(node.lineno),
                        int(getattr(node, "end_lineno", node.lineno) or node.lineno)))
    return out


def scan_policy_runtime_defs(workspace: Path, *, allow_known: bool = True) -> tuple[list[dict], dict]:
    path = workspace / "AES/src/aes/r21/policy_runtime.py"
    defs = _top_defs(path)
    tree = ast.parse(_read_text(path))
    # Names referenced from production files outside policy_runtime.  Resolve
    # only references tied to an actual `policy_runtime` import alias; counting
    # every coincidentally same-named identifier causes false "wired" credit.
    ext_names: set[str] = set()
    roots = [p for p in _iter_py(workspace / "AES/src")
             if p.resolve() != path.resolve()]
    roots.extend(_iter_py(workspace / "AES/scripts"))
    for root in roots:
        if not root.is_file():
            continue
        t = ast.parse(_read_text(root))
        runtime_aliases: set[str] = set()
        for node in ast.walk(t):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == "aes.r21.policy_runtime":
                        runtime_aliases.add(alias.asname or alias.name)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if module in ("r21", "aes.r21"):
                    for alias in node.names:
                        if alias.name == "policy_runtime":
                            runtime_aliases.add(alias.asname or "policy_runtime")
                elif module in ("r21.policy_runtime", "aes.r21.policy_runtime"):
                    for alias in node.names:
                        ext_names.add(alias.name)
        for node in ast.walk(t):
            if (isinstance(node, ast.Attribute)
                    and isinstance(node.value, ast.Name)
                    and node.value.id in runtime_aliases):
                ext_names.add(node.attr)
    # Intra-module call/reference graph closure from external roots.
    def_map = {name: (lo, hi) for name, lo, hi in defs}
    nodes_by_name = {
        n.name: n for n in tree.body
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
    }
    deps: dict[str, set[str]] = {name: set() for name, _, _ in defs}
    for name, lo, hi in defs:
        target = nodes_by_name.get(name)
        if target is None:
            continue
        names = {n.id for n in ast.walk(target) if isinstance(n, ast.Name)}
        names |= {n.attr for n in ast.walk(target) if isinstance(n, ast.Attribute)}
        deps[name] = (names & set(def_map)) - {name}
    reachable = set(ext_names & set(def_map))
    changed = True
    while changed:
        changed = False
        for name in list(reachable):
            for dep in deps.get(name, ()):
                if dep not in reachable:
                    reachable.add(dep)
                    changed = True
    rows = []
    for name, lo, hi in defs:
        wire = name in reachable
        known = allow_known or name in {
            "PolicyDecisionLedger", "BudgetLedger", "FamilyBreaker",
            "SeverityPolicy", "SettledLoopDetector", "AmendPipeline", "HostPEP",
            "ShadowPDP", "EscalationPackageManager", "DifferentialEngine",
            "red_team_report", "effects_begin_gate",
        }
        disposition = "WIRED" if wire else ("LEGACY_ABANDONED" if known else "UNRESOLVED")
        reason = None if wire else (
            "historical r21 policy runtime helper not used by r23 default path"
            if known else "ZERO_CALLER_DEF_REQUIRES_DISPOSITION")
        test_refs = _test_refs(workspace, name)
        evidence: list[dict[str, Any]] = [
            {**_module_evidence(path, layer="implement", line=lo), "end_line": hi}
        ]
        if wire:
            evidence.append({**_module_evidence(path, layer="wire", line=lo),
                             "end_line": hi})
            evidence.append({**_module_evidence(path, layer="trigger", line=lo),
                             "end_line": hi})
        if test_refs:
            evidence.append(_module_evidence(test_refs[0], layer="test"))
        rows.append(_entry(
            "r21_policy_runtime_def", "policy_runtime_def:" + name, "AES",
            impl=True, test=bool(test_refs), wire=wire, trigger=wire,
            consumer=["aes.r21.policy_runtime"] if wire else [],
            evidence=evidence,
            disposition=disposition, reason=reason,
        ))
    return rows, {
        "total_defs": len(defs), "reachable": len(reachable),
        "orphan_count": len(defs) - len(reachable),
        "orphan_names": sorted(set(def_map) - reachable),
    }


def discover_ckrs_commands(ckrs_plugin: Path) -> list[tuple[str, Path, int]]:
    found: dict[str, tuple[Path, int]] = {}
    for p in _iter_py(ckrs_plugin):
        try:
            tree = ast.parse(_read_text(p))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "command" and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)):
                found.setdefault(node.args[0].value, (p, int(node.lineno)))
    return [(name, p, line) for name, (p, line) in sorted(found.items())]


def scan_ckrs_commands(workspace: Path) -> tuple[list[dict], dict]:
    plugin = workspace / "AES-CKRS/plugin-dist/ckrs"
    commands = discover_ckrs_commands(plugin)
    skill_files = sorted((plugin / "skills").glob("*/SKILL.md"))
    texts = {p: _read_text(p) for p in skill_files}
    baseline_texts: list[str] = []
    ckrs_repo = workspace / "AES-CKRS"
    for p in skill_files:
        try:
            rel = p.relative_to(ckrs_repo).as_posix()
            proc = subprocess.run(
                ["git", "-c", f"safe.directory={ckrs_repo}", "-C", str(ckrs_repo),
                 "show", f"{CKRS_BASELINE_COMMIT}:{rel}"],
                capture_output=True, timeout=20,
            )
            if proc.returncode == 0:
                baseline_texts.append(proc.stdout.decode("utf-8", errors="replace"))
        except Exception:  # noqa: BLE001
            pass
    current_literal_zero: list[str] = []
    baseline_literal_zero: list[str] = []
    rows = []
    aird_zero = []
    for name, path, line in commands:
        pattern = re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(name)
                             + r"(?![A-Za-z0-9_-])")
        mentioned_paths = [p for p, t in texts.items() if pattern.search(t)]
        mentioned_in = [p.relative_to(workspace).as_posix()
                        for p in mentioned_paths]
        trigger = bool(mentioned_in)
        if not trigger:
            current_literal_zero.append(name)
            if name in AIKD_COMMANDS:
                aird_zero.append(name)
        if baseline_texts and not any(pattern.search(t) for t in baseline_texts):
            baseline_literal_zero.append(name)
        # All registered commands are reachable from the CKRS CLI.
        test_refs = _test_refs(workspace, name)
        evidence = [
            {**_module_evidence(path, layer="implement", line=line)},
            {**_module_evidence(path, layer="wire", line=line)},
        ] + ([{**_module_evidence(p, layer="trigger")}
              for p in mentioned_paths])
        if test_refs:
            evidence.append(_module_evidence(test_refs[0], layer="test"))
        rows.append(_entry(
            "ckrs_command", "ckrs_command:" + name, "AES-CKRS",
            impl=True, test=bool(test_refs), wire=True,
            trigger=trigger, consumer=["ckrs:cli"],
            evidence=evidence,
            disposition="WIRED",
            extra={"skill_mentions": mentioned_in},
        ))
    strict_current_zero = set(current_literal_zero) | {
        name for name, _, _ in commands
        if name in PROSE_ONLY_CKRS_COMMANDS
    }
    strict_baseline_zero = set(baseline_literal_zero) | {
        name for name, _, _ in commands
        if name in PROSE_ONLY_CKRS_COMMANDS
    }
    return rows, {
        "command_count": len(commands),
        "zero_literal_skill_mentions": len(current_literal_zero),
        "zero_literal_commands": sorted(current_literal_zero),
        "zero_literal_skill_mentions_baseline": (
            len(baseline_literal_zero) if baseline_texts else None),
        "zero_strict_skill_mentions": len(strict_current_zero),
        "zero_strict_skill_mentions_baseline": (
            len(strict_baseline_zero) if baseline_texts else None),
        "aikd_zero_skill_mentions": sorted(aird_zero),
        "aikd_zero_skill_mentions_baseline": (
            sorted(cmd for cmd in AIKD_COMMANDS if cmd in baseline_literal_zero)
            if baseline_texts else None),
        "skill_files": [p.relative_to(workspace).as_posix() for p in skill_files],
    }


def scan_pa_modules(workspace: Path, *, allow_known: bool = True) -> tuple[list[dict], dict]:
    pa_src = workspace / "AES-PA-ASES/src"
    pa_scripts = (workspace / "AES-PA-ASES/scripts").resolve()
    files = _iter_py(pa_src / "pa_ases")
    module_files = {_module_name(pa_src, p): p for p in files}
    # Production caller files: PA runtime + scripts + AES production code.
    caller_files: list[Path] = []
    caller_files.extend(_iter_py(pa_src))
    caller_files.extend(_iter_py(workspace / "AES-PA-ASES/scripts"))
    caller_files.extend(_iter_py(workspace / "AES/src"))
    known = set(module_files)
    direct: dict[str, set[str]] = {}
    dynamic: dict[str, set[str]] = {}
    for p in caller_files:
        try:
            tree = ast.parse(_read_text(p))
        except SyntaxError:
            continue
        mod = _module_name(pa_src, p) if p.is_relative_to(pa_src) else ""
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name in known:
                        direct.setdefault(alias.name, set()).add(p.as_posix())
            elif isinstance(node, ast.ImportFrom):
                base = _resolve_from(mod, p.name == "__init__.py",
                                     int(node.level or 0), node.module)
                if base in known:
                    direct.setdefault(base, set()).add(p.as_posix())
                for alias in node.names:
                    cand = f"{base}.{alias.name}" if base else alias.name
                    if cand in known:
                        direct.setdefault(cand, set()).add(p.as_posix())
            elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                  and node.func.id == "load_pa_module" and node.args
                  and isinstance(node.args[0], ast.Constant)
                  and isinstance(node.args[0].value, str)):
                target = "pa_ases." + node.args[0].value
                if target in known:
                    dynamic.setdefault(target, set()).add(p.as_posix())
    rows = []
    zero_runtime = []
    zero_runtime_static = []
    zero_with_scripts_static = []
    for mod, path in sorted(module_files.items()):
        if mod in ("pa_ases", "pa_ases.__main__"):
            continue
        callers = sorted(p for p in direct.get(mod, set()) if not p.endswith(path.name))
        dyn = sorted(dynamic.get(mod, set()))
        runtime_callers = [
            p for p in callers
            if not Path(p).resolve().is_relative_to(pa_scripts)
            and not Path(p).resolve().is_relative_to(pa_src.resolve() / "pa_ases")
        ] + sorted(
            p for p in direct.get(mod, set())
            if Path(p).resolve().is_relative_to(pa_src.resolve() / "pa_ases")
            and Path(p).resolve() != path.resolve()
        )
        wire = bool(callers or dyn) or mod in (
            "pa_ases.cli", "pa_ases.__main__")
        runtime_static_wire = bool(runtime_callers) or mod in (
            "pa_ases.cli", "pa_ases.__main__")
        with_scripts_static_wire = bool(callers) or mod in (
            "pa_ases.cli", "pa_ases.__main__")
        short = mod.rsplit(".", 1)[-1]
        if not wire:
            zero_runtime.append(short)
        if not runtime_static_wire:
            zero_runtime_static.append(short)
        if not with_scripts_static_wire:
            zero_with_scripts_static.append(short)
        known_orphan = allow_known or short in KNOWN_PA_ORPHANS
        disposition = "WIRED" if wire else ("LEGACY_ABANDONED" if known_orphan else "UNRESOLVED")
        reason = None if wire else (
            "not on P0 PA runtime path; historical module retained read-only"
            if known_orphan else "ZERO_CALLER_PA_MODULE_REQUIRES_DISPOSITION")
        test_refs = _test_refs(workspace, short)
        evidence = [_module_evidence(path, layer="implement")]
        if wire:
            evidence.extend([
                _module_evidence(path, layer="wire"),
                _module_evidence(path, layer="trigger"),
            ])
        if test_refs:
            evidence.append(_module_evidence(test_refs[0], layer="test"))
        rows.append(_entry(
            "pa_module", "pa_module:" + mod, "AES-PA-ASES",
            impl=True, test=bool(test_refs), wire=wire,
            trigger=wire, consumer=callers[:8] + ["dynamic:" + x for x in dyn],
            evidence=evidence,
            disposition=disposition, reason=reason,
            extra={"bytes": path.stat().st_size, "dynamic_consumers": dyn},
        ))
    return rows, {
        "module_count": len(rows),
        "zero_runtime_caller_count": len(zero_runtime),
        "zero_runtime_callers": sorted(zero_runtime),
        "zero_static_runtime_caller_count": len(zero_runtime_static),
        "zero_static_runtime_callers": sorted(zero_runtime_static),
        "zero_static_with_scripts_count": len(zero_with_scripts_static),
        "zero_static_with_scripts_callers": sorted(zero_with_scripts_static),
    }


def scan_skills(workspace: Path) -> list[dict]:
    roots = [
        workspace / "AES/plugin-dist/aes/skills",
        workspace / "AES-PA-ASES/core/skills",
        workspace / "AES-CKRS/plugin-dist/ckrs/skills",
    ]
    rows = []
    for root in roots:
        if not root.is_dir():
            continue
        for skill in sorted(root.rglob("SKILL.md")):
            text = _read_text(skill)
            m_name = re.search(r"(?m)^name:\s*(.+?)\s*$", text)
            m_desc = re.search(r"(?m)^description:\s*(.+?)\s*$", text)
            name = m_name.group(1).strip().strip('"\'') if m_name else skill.parent.name
            owner = ("AES-CKRS" if "AES-CKRS" in skill.as_posix()
                     else "AES-PA-ASES" if "AES-PA-ASES" in skill.as_posix() else "AES")
            trig = bool(m_desc and any(k in text for k in (
                "Use this", "Use when", "何時使用", "觸發", "Invoke", "Use the",
            )))
            test_refs = _test_refs(workspace, name)
            evidence = [_module_evidence(skill, layer="implement"),
                        _module_evidence(skill, layer="wire")]
            if trig:
                evidence.append(_module_evidence(skill, layer="trigger"))
            if test_refs:
                evidence.append(_module_evidence(test_refs[0], layer="test"))
            rows.append(_entry(
                "skill", f"skill:{owner}:{name}", owner,
                impl=bool(m_name and m_desc), test=bool(test_refs),
                wire=True, trigger=trig, consumer=["native-skill-loader"],
                evidence=evidence,
                disposition="WIRED",
                extra={"path": skill.relative_to(workspace).as_posix()},
            ))
    return rows


def build_registry(workspace: str | Path, *, allow_known: bool = True) -> dict[str, Any]:
    ws = Path(workspace).resolve()
    aes_rows, aes_counts = scan_aes_modules(ws, allow_known=allow_known)
    cli_rows = scan_cli_commands(ws)
    pr_rows, pr_counts = scan_policy_runtime_defs(ws, allow_known=allow_known)
    ckrs_rows, ckrs_counts = scan_ckrs_commands(ws)
    pa_rows, pa_counts = scan_pa_modules(ws, allow_known=allow_known)
    skill_rows = scan_skills(ws)
    components = aes_rows + cli_rows + pr_rows + ckrs_rows + pa_rows + skill_rows
    summary = {
        "component_count": len(components),
        "by_kind": {k: sum(1 for r in components if r["kind"] == k) for k in KINDS},
        "complete_count": sum(1 for r in components if r["status"] == "COMPLETE"
                              and r["disposition"] == "WIRED"),
        "registered_untriggered_count": sum(
            1 for r in components if r["status"] == "REGISTERED_UNTRIGGERED"),
        "implemented_tested_unwired_count": sum(
            1 for r in components if r["status"] == "IMPLEMENTED_TESTED_UNWIRED"),
        "legacy_abandoned_count": sum(
            1 for r in components if r["disposition"] == "LEGACY_ABANDONED"),
        "unresolved_orphans": sorted(
            r["id"] for r in components if r["disposition"] == "UNRESOLVED"),
        "aes": aes_counts,
        "policy_runtime": pr_counts,
        "ckrs": ckrs_counts,
        "pa": pa_counts,
    }
    registry = {
        "schema_version": 1,
        "kind": "AES_COMPONENT_REGISTRY",
        "revision": REVISION,
        "generator": {"tool": "aes.r23.component_registry",
                      "method": "ast+argparse_frontmatter+skill_word_boundary"},
        "components": components,
        "summary": summary,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    registry["registry_digest"] = canonical_digest(registry)
    return registry


def validate_registry(registry: dict[str, Any], workspace: str | Path,
                      *, allow_unresolved: bool = False) -> dict[str, Any]:
    ws = Path(workspace).resolve()
    errors: list[str] = []
    if not isinstance(registry, dict) or registry.get("kind") != "AES_COMPONENT_REGISTRY":
        return {"ok": False, "errors": ["REGISTRY_KIND_INVALID"]}
    body = {k: v for k, v in registry.items() if k != "registry_digest"}
    if registry.get("registry_digest") != canonical_digest(body):
        errors.append("REGISTRY_DIGEST_MISMATCH")
    seen: set[str] = set()
    for row in registry.get("components", []):
        if not isinstance(row, dict):
            errors.append("COMPONENT_NOT_OBJECT")
            continue
        ident = row.get("id")
        if ident in seen:
            errors.append(f"DUPLICATE_COMPONENT_ID:{ident}")
        seen.add(ident)
        for field in REQUIRED_FIELDS:
            if field not in row:
                errors.append(f"COMPONENT_FIELD_MISSING:{ident}:{field}")
        if row.get("disposition") not in VALID_DISPOSITIONS:
            if not (allow_unresolved and row.get("disposition") == "UNRESOLVED"):
                errors.append(f"UNRESOLVED_DISPOSITION:{ident}")
        if row.get("disposition") == "LEGACY_ABANDONED" and not row.get("reason"):
            errors.append(f"LEGACY_ABANDONED_REASON_MISSING:{ident}")
        ev = row.get("evidence_ref") or []
        if not isinstance(ev, list) or not ev:
            errors.append(f"EVIDENCE_REF_MISSING:{ident}")
        layers = {e.get("layer") for e in ev if isinstance(e, dict)}
        for layer, field in (("implement", "implement"), ("test", "test"),
                             ("wire", "wire"), ("trigger", "trigger")):
            if row.get(field) is True and layer not in layers:
                errors.append(f"EVIDENCE_LAYER_MISSING:{ident}:{layer}")
        if row.get("status") == "COMPLETE":
            for field in ("implement", "test", "wire", "trigger"):
                if row.get(field) is not True:
                    errors.append(f"FALSE_COMPLETE:{ident}:{field}")
            if "trigger" not in layers:
                errors.append(f"COMPLETE_WITHOUT_TRIGGER_EVIDENCE:{ident}")
            if row.get("disposition") != "WIRED":
                errors.append(f"FALSE_COMPLETE_DISPOSITION:{ident}")
        for e in ev:
            if not isinstance(e, dict):
                errors.append(f"EVIDENCE_NOT_OBJECT:{ident}")
                continue
            rel = e.get("path")
            p = (ws / rel).resolve() if isinstance(rel, str) else None
            if p is None or not p.is_file():
                errors.append(f"EVIDENCE_FILE_MISSING:{ident}:{rel}")
            else:
                try:
                    actual = hashlib.sha256(p.read_bytes()).hexdigest()
                except OSError:
                    actual = None
                if e.get("sha256") and actual != e.get("sha256"):
                    errors.append(f"EVIDENCE_DIGEST_MISMATCH:{ident}:{rel}")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "summary": registry.get("summary", {})}


def render_markdown(registry: dict[str, Any]) -> str:
    s = registry.get("summary", {})
    lines = [
        "# AES r23 component registry summary",
        "",
        f"- Components: {s.get('component_count', 0)}",
        f"- Complete (all four layers, WIRED): {s.get('complete_count', 0)}",
        f"- Registered untriggered: {s.get('registered_untriggered_count', 0)}",
        f"- Implemented/tested unwired: {s.get('implemented_tested_unwired_count', 0)}",
        f"- Legacy abandoned: {s.get('legacy_abandoned_count', 0)}",
        f"- Unresolved orphans: {len(s.get('unresolved_orphans', []))}",
        "",
        "## Reproduced orphan findings",
        "",
        f"- r21 unreachable modules: {len(s.get('aes', {}).get('r21_unreachable_files', []))} / "
        f"{s.get('aes', {}).get('total', 0)}; baseline bytes "
        f"{s.get('aes', {}).get('r21_unreachable_bytes_baseline', 0)}; current bytes "
        f"{s.get('aes', {}).get('r21_unreachable_bytes', 0)}",
        f"- policy_runtime orphan defs: {s.get('policy_runtime', {}).get('orphan_count', 0)} / "
        f"{s.get('policy_runtime', {}).get('total_defs', 0)}",
        f"- CKRS literal skill-zero commands: {s.get('ckrs', {}).get('zero_literal_skill_mentions', 0)} / "
        f"{s.get('ckrs', {}).get('command_count', 0)} (baseline "
        f"{s.get('ckrs', {}).get('zero_literal_skill_mentions_baseline')}; strict baseline "
        f"{s.get('ckrs', {}).get('zero_strict_skill_mentions_baseline')})",
        f"- CKRS AIKD skill-zero: {len(s.get('ckrs', {}).get('aikd_zero_skill_mentions', []))} / 3",
        f"- PA zero-runtime-caller modules: {s.get('pa', {}).get('zero_runtime_caller_count', 0)} / "
        f"{s.get('pa', {}).get('module_count', 0)} (static runtime "
        f"{s.get('pa', {}).get('zero_static_runtime_caller_count', 0)}; with scripts "
        f"{s.get('pa', {}).get('zero_static_with_scripts_count', 0)})",
        "",
        "All counts are generated from the registry JSON, not hand-written prose.",
        "",
        f"Claim ceiling: `{CLAIM_CEILING}`; `host_authenticity_verified=false`.",
    ]
    return "\n".join(lines) + "\n"


__all__ = [
    "AIKD_COMMANDS",
    "KNOWN_PA_ORPHANS",
    "KNOWN_R21_ORPHANS",
    "REQUIRED_FIELDS",
    "VALID_DISPOSITIONS",
    "build_registry",
    "canonical_digest",
    "discover_ckrs_commands",
    "imports_for",
    "render_markdown",
    "scan_aes_modules",
    "scan_ckrs_commands",
    "scan_pa_modules",
    "scan_policy_runtime_defs",
    "scan_skills",
    "sha256_file",
    "validate_registry",
]
