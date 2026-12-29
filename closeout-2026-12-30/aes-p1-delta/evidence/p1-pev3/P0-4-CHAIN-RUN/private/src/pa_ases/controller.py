"""Single-controller guard: one outer workflow per root (SRC05:T11)."""

from __future__ import annotations

from pathlib import Path

from .util import PaAsesError, now_iso, read_json, write_json

STATE = ".controller.json"


def claim(root: Path, kind: str) -> dict:
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    path = root / STATE
    key = (kind or "").strip().lower()
    if not key:
        raise PaAsesError("INVALID_REFERENCE", "controller 類型不可為空")
    if path.is_file():
        current = read_json(path)
        held = current.get("kind")
        if held != key:
            raise PaAsesError("DUAL_CONTROLLER", f"已有 {held} controller，拒絕 {key}")
        return {"code": "ALREADY_HELD", "kind": key, "since": current.get("claimed_at")}
    write_json(path, {"schema_version": 1, "kind": key, "claimed_at": now_iso()})
    return {"code": "CLAIMED", "kind": key}


def release(root: Path) -> dict:
    path = Path(root) / STATE
    if path.is_file():
        path.unlink()
        return {"code": "RELEASED"}
    return {"code": "NOT_HELD"}


def current(root: Path) -> dict:
    path = Path(root) / STATE
    if not path.is_file():
        return {"kind": None}
    data = read_json(path)
    return {"kind": data.get("kind"), "since": data.get("claimed_at")}
