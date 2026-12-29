"""Wave 0: validator read-only guard; default output goes to a temp directory."""
from __future__ import annotations

import hashlib
import shutil
import tempfile
from pathlib import Path
from typing import Any, Callable, Iterable

from ..r21.common import CLAIM_CEILING, canonical_digest

PROTECTED_PREFIXES = (
    "evidence", "AMBP", "release", "plugin-dist", "trust-anchors",
)
PROTECTED_EXACT_SUFFIXES = ("-pin.json", ".pin")


class ReadonlyViolation(ValueError):
    def __init__(self, code: str, message: str = ""):
        super().__init__(f"{code}: {message}" if message else code)
        self.code = code


def is_protected_output(root: str | Path, target: str | Path) -> bool:
    rootp = Path(root).resolve()
    targetp = Path(target).resolve()
    try:
        rel = targetp.relative_to(rootp).as_posix()
    except ValueError:
        return False
    parts = rel.split("/")
    if parts and parts[0] in PROTECTED_PREFIXES:
        return True
    name = targetp.name
    if name.endswith(PROTECTED_EXACT_SUFFIXES):
        return True
    return rel.startswith("gpt-upgrade-")


def _tree_digest(root: Path) -> str:
    entries = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if any(part in (".git", "__pycache__", ".pytest_cache") for part in p.parts):
            continue
        if p.suffix in (".pyc", ".pyo"):
            continue
        entries.append([rel, hashlib.sha256(p.read_bytes()).hexdigest()])
    return hashlib.sha256(
        ("\n".join(a + "\0" + b for a, b in entries)).encode("utf-8")
    ).hexdigest()


def guard_output_path(root: str | Path, target: str | Path | None) -> Path:
    rootp = Path(root).resolve()
    if target is None:
        tmp = Path(tempfile.mkdtemp(prefix="aes_validator_"))
        return tmp
    targetp = Path(target)
    if not targetp.is_absolute():
        targetp = rootp / targetp
    targetp = targetp.resolve()
    if is_protected_output(rootp, targetp):
        raise ReadonlyViolation(
            "VALIDATOR_PROTECTED_OUTPUT_REFUSED",
            f"refuse to write validator output into sealed/protected tree: {targetp}",
        )
    return targetp


def run_readonly_validator(
    root: str | Path,
    validator: Callable[[Path], dict[str, Any]],
    *,
    output_path: str | Path | None = None,
) -> dict[str, Any]:
    """Run a validator with temp-by-default output and sealed-tree invariance."""
    rootp = Path(root).resolve()
    before = _tree_digest(rootp)
    out = guard_output_path(rootp, output_path)
    tmp_created = output_path is None
    try:
        result = validator(out)
    finally:
        if tmp_created and out.is_dir():
            shutil.rmtree(out, ignore_errors=True)
    after = _tree_digest(rootp)
    errors: list[str] = []
    if before != after:
        errors.append("SEALED_PROTECTED_TREE_MUTATED_DURING_VALIDATION")
    if not isinstance(result, dict) or result.get("ok") is not True:
        errors.append("VALIDATOR_RESULT_NOT_OK")
    receipt = {
        "schema_version": 1,
        "kind": "AES_P2_READONLY_VALIDATOR_RECEIPT",
        "ok": not errors,
        "errors": sorted(set(errors)),
        "root": str(rootp),
        "output_path": str(out),
        "tmp_output_default": bool(tmp_created),
        "protected_tree_before": before,
        "protected_tree_after": after,
        "validator_result": result if isinstance(result, dict) else None,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    receipt["receipt_digest"] = canonical_digest(receipt)
    return receipt


__all__ = [
    "PROTECTED_PREFIXES", "ReadonlyViolation", "guard_output_path",
    "is_protected_output", "run_readonly_validator",
]
