"""Fail-closed blind-input audit and sanitizer for CKRS evaluation protocols."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import tempfile
from pathlib import Path

FORBIDDEN_COMPONENT = re.compile(r"^\.?ckrs", re.IGNORECASE)
FORBIDDEN_NAMES = {
    "query-ledger.json", "batch-ledger.json", "roots-snapshot.json",
    "findings-full.json", "engineering-research.json", "tool-budget.json",
    "research-gate.json", "host-activation.json", "host-completion.json",
    "bootstrap-receipt.json", "jit-state.json", "delivery-manifest.json",
    "closeout-receipt.json",
}
ARM_MARKERS = (
    "ckrs", ".ckrs", "ckrs.py", "plugin-dist", "ckrs-local",
    "research-bootstrap", "host-receipt-verify", "research-closeout",
    "search-batch", "engineering-research", "[ckrs]", "[native]",
)


def _is_reparse(path: Path) -> bool:
    try:
        if path.is_symlink():
            return True
        if os.name == "nt":
            attrs = getattr(path.stat(), "st_file_attributes", 0)
            return bool(attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))
    except OSError:
        return True
    return False


def _tree_sha(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file() and not _is_reparse(p):
            rel = p.relative_to(root).as_posix().encode("utf-8")
            h.update(rel + b"\0")
            h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def _path_forbidden(rel: Path) -> str | None:
    for part in rel.parts:
        if FORBIDDEN_COMPONENT.match(part):
            return f"forbidden_component:{part}"
        if part.casefold() in {name.casefold() for name in FORBIDDEN_NAMES}:
            return f"forbidden_artifact:{part}"
    return None


def _content_findings(data: bytes, rel: str) -> list[dict]:
    if len(data) > 2 * 1024 * 1024:
        return [{"path": rel, "reason": "file_too_large_to_audit"}]
    text = data.decode("utf-8-sig", errors="replace").casefold()
    findings = []
    for marker in ARM_MARKERS:
        if marker in text:
            findings.append({"path": rel, "reason": f"marker:{marker}"})
    return findings


def audit_tree(root: Path) -> dict:
    root = Path(root).resolve()
    findings: list[dict] = []
    if not root.is_dir() or _is_reparse(root):
        return {
            "ok": False, "kind": "BlindAudit", "file_count": 0,
            "tree_sha256": None,
            "findings": [{"path": ".", "reason": "root_missing_or_reparse"}],
            "markers_checked": list(ARM_MARKERS),
        }
    file_count = 0
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        base = Path(dirpath)
        dirnames.sort()
        filenames.sort()
        for name in list(dirnames):
            p = base / name
            rel = p.relative_to(root)
            if _is_reparse(p):
                findings.append({"path": rel.as_posix(), "reason": "reparse_path"})
                dirnames.remove(name)
            elif _path_forbidden(rel):
                findings.append({
                    "path": rel.as_posix(),
                    "reason": _path_forbidden(rel),
                })
        for name in filenames:
            p = base / name
            rel = p.relative_to(root)
            if _is_reparse(p):
                findings.append({"path": rel.as_posix(), "reason": "reparse_path"})
                continue
            reason = _path_forbidden(rel)
            if reason:
                findings.append({"path": rel.as_posix(), "reason": reason})
                continue
            file_count += 1
            findings.extend(_content_findings(p.read_bytes(), rel.as_posix()))
    return {
        "schema_version": 1,
        "kind": "BlindAudit",
        "ok": not findings,
        "judge_root_ref": root.name,
        "file_count": file_count,
        "tree_sha256": _tree_sha(root),
        "findings": findings,
        "markers_checked": list(ARM_MARKERS),
    }


def sanitize_tree(src: Path, dst: Path) -> dict:
    src = Path(src).resolve()
    dst = Path(dst).resolve()
    if not src.is_dir():
        raise FileNotFoundError(f"src is not a directory: {src}")
    if dst.exists():
        raise FileExistsError(f"dst already exists: {dst}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(prefix=".blind-clean-", dir=str(dst.parent)))
    removed: list[str] = []
    errors: list[dict] = []
    try:
        for p in sorted(src.rglob("*")):
            rel = p.relative_to(src)
            if any(part == temp.name for part in rel.parts):
                continue
            reason = _path_forbidden(rel)
            if _is_reparse(p):
                removed.append(rel.as_posix())
                continue
            if reason:
                if not any(rel == Path(r) or Path(r) in rel.parents for r in removed):
                    removed.append(rel.as_posix())
                continue
            if p.is_file():
                data = p.read_bytes()
                content_hits = _content_findings(data, rel.as_posix())
                if content_hits:
                    errors.extend(content_hits)
                    continue
                target = temp / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
        report = audit_tree(temp)
        ok = report["ok"] and not errors
        if not ok:
            errors.extend(report["findings"])
            shutil.rmtree(temp, ignore_errors=True)
            return {
                "ok": False, "kind": "BlindSanitize", "removed": sorted(removed),
                "errors": errors, "dst_created": False,
            }
        os.replace(temp, dst)
        return {
            "ok": True, "kind": "BlindSanitize", "removed": sorted(removed),
            "errors": [], "dst_created": True,
            "tree_sha256": report["tree_sha256"],
            "file_count": report["file_count"],
        }
    finally:
        if temp.exists():
            shutil.rmtree(temp, ignore_errors=True)


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="blind_audit.py")
    sub = p.add_subparsers(dest="command", required=True)
    a = sub.add_parser("audit")
    a.add_argument("--judge-root", type=Path, required=True)
    a.add_argument("--out", type=Path, required=True)
    s = sub.add_parser("sanitize")
    s.add_argument("--src", type=Path, required=True)
    s.add_argument("--dst", type=Path, required=True)
    s.add_argument("--out", type=Path, required=True)
    return p


def main(argv: list[str] | None = None) -> int:
    ns = _parser().parse_args(argv)
    if ns.command == "audit":
        result = audit_tree(ns.judge_root)
        code = 0 if result["ok"] else 3
    else:
        try:
            result = sanitize_tree(ns.src, ns.dst)
        except Exception as exc:  # noqa: BLE001
            result = {"ok": False, "kind": "BlindSanitize",
                      "error": f"{type(exc).__name__}: {exc}"}
        code = 0 if result["ok"] else 3
    ns.out.parent.mkdir(parents=True, exist_ok=True)
    ns.out.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
