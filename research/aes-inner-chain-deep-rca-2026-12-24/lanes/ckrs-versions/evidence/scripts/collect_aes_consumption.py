"""Read-only check of AES production consumption and CKRS pin metadata."""
from __future__ import annotations

import ast
import json
import os
import subprocess
from pathlib import Path

WORKSPACE = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
AES = WORKSPACE / "AES"
RAW = WORKSPACE / "research" / "aes-inner-chain-deep-rca-2026-12-24" / "lanes" / "ckrs-versions" / "evidence" / "raw"

ENV = os.environ.copy()
ENV.update({"GIT_OPTIONAL_LOCKS": "0", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"})


def git(*args: str) -> bytes:
    p = subprocess.run(
        ["git", "-C", str(AES), *args],
        env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if p.returncode not in (0, 1):
        raise RuntimeError(f"git {args} failed: {p.stderr[:1000]!r}")
    return p.stdout


def scan_tree(prefix: str) -> dict:
    paths = [
        p for p in git("ls-tree", "-r", "--name-only", "HEAD", prefix).decode().splitlines()
        if p.endswith(".py")
    ]
    importers = []
    contains = []
    for path in paths:
        src = git("show", f"HEAD:{path}").decode("utf-8", errors="replace")
        if "knowledge_v1" in src:
            contains.append(path)
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        mods = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                mods.extend(a.name for a in node.names)
            elif isinstance(node, ast.ImportFrom):
                base = ("." * node.level) + (node.module or "")
                mods.append(base)
                mods.extend(f"{base}.{alias.name}" for alias in node.names)
        hits = sorted({m for m in mods if "knowledge_v1" in m})
        if hits:
            importers.append({"path": path, "imports": hits})
    return {
        "prefix": prefix,
        "python_files_scanned": len(paths),
        "paths_containing_knowledge_v1": contains,
        "importers": importers,
    }


def main() -> int:
    shim = git("show", "HEAD:src/aes/knowledge_v1.py").decode("utf-8", errors="replace")
    out = {
        "head": git("rev-parse", "HEAD").decode().strip(),
        "production_src_scan": scan_tree("src/aes"),
        "production_packaged_runtime_scan": scan_tree("plugin-dist/aes/runtime/src/aes"),
        "shim_source": shim,
        "child_runtime_loader_evidence": git(
            "grep", "-n", "-E", "def load_ckrs_module|load_ckrs_module\\(", "HEAD", "--", "src/aes"
        ).decode("utf-8", errors="replace"),
        "ckrs_pin_grep": git(
            "grep", "-n", "-E", "0b37a6ee|25df2984|mounted_plugin_tree|plugin_tree_sha256",
            "HEAD", "--", "core/AES.lock.json", "core/profiles/aes-joint.json",
        ).decode("utf-8", errors="replace"),
        "dynamic_import_scan": git(
            "grep", "-n", "-E", "import_module|load_ckrs_module|load_pa_module",
            "HEAD", "--", "src/aes/*.py",
        ).decode("utf-8", errors="replace"),
    }
    path = RAW / "aes_consumption_scan.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "ok": True,
        "path": str(path),
        "src_importers": out["production_src_scan"]["importers"],
        "packaged_importers": out["production_packaged_runtime_scan"]["importers"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
