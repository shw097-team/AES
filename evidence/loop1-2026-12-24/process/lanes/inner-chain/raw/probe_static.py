"""Read-only AST import/reference probe for the inner-chain review lane."""
from __future__ import annotations

import ast
import json
from pathlib import Path


def find_workspace(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / "AES").is_dir() and (p / "AES-CKRS").is_dir() and (p / "AES-PA-ASES").is_dir():
            return p
    raise RuntimeError("workspace not found")


HERE = Path(__file__).resolve().parent
LANE = HERE.parent
WS = find_workspace(HERE)
PY_SUFFIX = ".py"
SKIP_PARTS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache"}

PA_V1 = (
    "oirp_v1",
    "compiler_v1",
    "sbb_v1",
    "fde_v1",
    "assure_v1",
    "delivery_v1",
)


def iter_py(root: Path, *, skip_evidence: bool = False):
    for p in root.rglob("*.py"):
        if any(part in SKIP_PARTS for part in p.parts):
            continue
        if skip_evidence and "evidence" in tuple(x.lower() for x in p.parts):
            continue
        yield p


def imported_names(tree: ast.AST, *, package: str) -> set[str]:
    """Return module-ish imported names (best effort for relative/local imports)."""
    out: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                out.add(alias.name)
                out.add(alias.name.split(".")[-1])
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if node.level:
                prefix = "." * node.level
                out.add(prefix + mod)
                out.add(mod.split(".")[-1] if mod else "")
            else:
                out.add(mod)
                out.add(mod.split(".")[-1] if mod else "")
            for alias in node.names:
                out.add(alias.name)
    return out


def parse(path: Path) -> ast.AST | None:
    try:
        return ast.parse(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return None


def area_of(path: Path) -> str:
    rel = path.relative_to(WS).as_posix()
    if rel.startswith("AES-PA-ASES/src/"):
        return "PA_src"
    if rel.startswith("AES-PA-ASES/tests/"):
        return "PA_tests"
    if rel.startswith("AES-PA-ASES/scripts/"):
        return "PA_scripts"
    if rel.startswith("AES-CKRS/plugin-dist/ckrs/scripts/"):
        return "CKRS_runtime"
    if rel.startswith("AES-CKRS/plugin-dist/ckrs/skills/"):
        return "CKRS_skills"
    if rel.startswith("AES-CKRS/plugin-dist/ckrs/tests/"):
        return "CKRS_tests"
    if rel.startswith("AES/src/aes/"):
        return "AES_src"
    if rel.startswith("AES/v1/tests/"):
        return "AES_v1_tests"
    if rel.startswith("AES/tests/"):
        return "AES_tests"
    if rel.startswith("AES/scripts/"):
        return "AES_scripts"
    if rel.startswith("AES/evidence/"):
        return "AES_evidence_scripts"
    if rel.startswith("AES/plugin-dist/aes/runtime/src/aes/"):
        return "AES_plugin_dist_src"
    return "other"


def rel(p: Path) -> str:
    return p.relative_to(WS).as_posix()


def reference_rows(needles: tuple[str, ...], roots: tuple[Path, ...]) -> list[dict]:
    rows = []
    seen: set[Path] = set()
    for root in roots:
        for p in iter_py(root):
            if p in seen:
                continue
            seen.add(p)
            tree = parse(p)
            if tree is None:
                continue
            names = imported_names(tree, package="")
            hits = sorted(n for n in names if n in needles)
            if not hits:
                # capture attribute/string references too
                text = p.read_text(encoding="utf-8-sig", errors="replace")
                literal_hits = sorted(n for n in needles if n in text)
                if not literal_hits:
                    continue
                hits = literal_hits
            rows.append({
                "file": rel(p),
                "area": area_of(p),
                "hits": hits,
            })
    return sorted(rows, key=lambda r: (r["area"], r["file"]))


def definition_summary(path: Path) -> dict:
    tree = parse(path)
    if tree is None:
        return {"exists": False}
    funcs = []
    classes = []
    imports = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            funcs.append(node.name)
        elif isinstance(node, ast.ClassDef):
            classes.append(node.name)
        elif isinstance(node, ast.Import):
            imports.extend(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            imports.append(("." * node.level) + (node.module or ""))
    return {
        "exists": True,
        "bytes": path.stat().st_size,
        "lines": len(path.read_text(encoding="utf-8-sig").splitlines()),
        "top_level_functions": funcs,
        "top_level_classes": classes,
        "top_level_imports": imports,
        "has_notimplemented": "NotImplemented" in path.read_text(encoding="utf-8-sig"),
    }


result: dict = {
    "workspace": str(WS),
    "ckrs_knowledge_v1_references": reference_rows(
        ("knowledge_v1",),
        (WS / "AES", WS / "AES-CKRS", WS / "AES-PA-ASES"),
    ),
    "pa_v1_references": {},
    "aes_adapter_ast": {},
    "aes_adapter_plugin_dist_equal": {},
    "pa_cli_import_edges": {},
    "ckrs_cli_import_edges": {},
    "owner_module_ast": {},
}

for mod in PA_V1:
    result["pa_v1_references"][mod] = reference_rows(
        (mod,),
        (WS / "AES", WS / "AES-PA-ASES"),
    )

for mod in ("oirp_v1", "compiler_v1", "sbb_v1", "fde_v1", "delivery_v1", "knowledge_v1"):
    src = WS / "AES/src/aes" / f"{mod}.py"
    dist = WS / "AES/plugin-dist/aes/runtime/src/aes" / f"{mod}.py"
    result["aes_adapter_ast"][mod] = definition_summary(src)
    result["aes_adapter_plugin_dist_equal"][mod] = (
        dist.is_file() and src.read_bytes() == dist.read_bytes()
    )

# PA CLI import edges: top-level and lazy imports, specifically v1 modules.
pa_cli = WS / "AES-PA-ASES/src/pa_ases/cli.py"
tree = parse(pa_cli)
top_imports: list[str] = []
lazy_imports: list[dict] = []
for node in tree.body:
    if isinstance(node, ast.Import):
        top_imports.extend(a.name for a in node.names)
    elif isinstance(node, ast.ImportFrom):
        base = ("." * node.level) + (node.module or "")
        top_imports.extend(f"{base}:{a.name}" for a in node.names)
for node in ast.walk(tree):
    if isinstance(node, ast.ImportFrom):
        base = ("." * node.level) + (node.module or "")
        if base.startswith(".assure") or base.startswith(".oirp") or base.startswith(".rca"):
            lazy_imports.append({
                "line": node.lineno,
                "module": base,
                "names": [a.name for a in node.names],
            })
result["pa_cli_import_edges"] = {
    "path": rel(pa_cli),
    "top_level_imports": top_imports,
    "direct_v1_top_level_imports": [
        x for x in top_imports if any(x.endswith(m) or (":" + m) in x for m in PA_V1)
    ],
    "lazy_assure_oirp_rca_imports": lazy_imports,
    "assure_py_v1_import": [
        {"line": n.lineno, "module": ("." * n.level) + (n.module or ""),
         "names": [a.name for a in n.names]}
        for n in ast.walk(parse(WS / "AES-PA-ASES/src/pa_ases/assure.py"))
        if isinstance(n, ast.ImportFrom) and (n.module or "") == "assure_v1"
    ],
}

# CKRS CLI/builtin import graph.
ckrs_builtin = WS / "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/builtin.py"
btree = parse(ckrs_builtin)
register_imports = []
register_defs = []
for node in ast.walk(btree):
    if isinstance(node, ast.FunctionDef) and node.name == "register":
        register_defs.append(node.lineno)
        for sub in ast.walk(node):
            if isinstance(sub, ast.ImportFrom):
                register_imports.append({
                    "line": sub.lineno,
                    "module": ("." * sub.level) + (sub.module or ""),
                    "names": [a.name for a in sub.names],
                })
result["ckrs_cli_import_edges"] = {
    "runtime_imports": sorted(
        {
            ("." * n.level) + (n.module or "")
            for p in iter_py(WS / "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime")
            for n in ast.walk(parse(p))
            if isinstance(n, ast.ImportFrom) and n.level
        }
    ),
    "builtin_register_line": register_defs,
    "builtin_register_imports": register_imports,
    "includes_knowledge_v1": any("knowledge_v1" in str(x) for x in register_imports),
}

for label, paths in {
    "pa": [
        WS / "AES-PA-ASES/src/pa_ases" / f"{m}.py" for m in PA_V1
    ],
    "ckrs": [WS / "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py"],
}.items():
    for p in paths:
        result["owner_module_ast"][rel(p)] = definition_summary(p)

out = HERE / "static_graph.json"
out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({
    "out": str(out),
    "ckrs_refs": len(result["ckrs_knowledge_v1_references"]),
    "pa_v1_ref_counts": {k: len(v) for k, v in result["pa_v1_references"].items()},
    "aes_adapters_plugin_dist_equal": result["aes_adapter_plugin_dist_equal"],
    "pa_cli_direct_v1": result["pa_cli_import_edges"]["direct_v1_top_level_imports"],
    "ckrs_register_includes_knowledge_v1": result["ckrs_cli_import_edges"]["includes_knowledge_v1"],
}, ensure_ascii=False, indent=2))
