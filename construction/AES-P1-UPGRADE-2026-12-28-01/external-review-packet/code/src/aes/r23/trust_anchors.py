"""Externally anchored trust roots for P1 gates (outside the AES repo tree).

Trust roots (release Owner/visibility/readback keys, A/I/V verifier keys,
countersign keys, residual-ledger head checkpoints and touch-surface baseline)
live in a workspace-level ``trust-anchors`` directory that is NOT inside the
repository root passed to the gate.  This prevents a caller who controls the
repo root / facts dict from generating its own trust store and self-signing
approvals.  All local anchors remain TEST_ENV_ONLY (not host attestation).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

# AES/src/aes/r23/trust_anchors.py -> parents[4] = workspace root
ANCHORS_DIR = Path(__file__).resolve().parents[4] / "trust-anchors"


class TrustAnchorError(ValueError):
    def __init__(self, code: str, message: str = ""):
        super().__init__(f"{code}:{message}" if message else code)
        self.code = code


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def canonical_digest(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def anchors_dir() -> Path:
    # Read module global at call time so tests can monkeypatch ANCHORS_DIR.
    return Path(ANCHORS_DIR)


def _dir(anchor_dir: str | Path | None = None) -> Path:
    return Path(anchor_dir) if anchor_dir is not None else anchors_dir()


def write_pinned_json(name: str, doc: dict[str, Any], *,
                      anchor_dir: str | Path | None = None) -> Path:
    d = _dir(anchor_dir)
    body = {k: v for k, v in doc.items() if k != "anchor_digest"}
    body["anchor_digest"] = canonical_digest(body)
    p = d / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(body, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    p.with_name(p.name + ".pin").write_text(body["anchor_digest"] + "\n", encoding="ascii")
    return p


def load_pinned_json(name: str, *,
                     anchor_dir: str | Path | None = None) -> dict[str, Any]:
    p = _dir(anchor_dir) / name
    pin_p = p.with_name(p.name + ".pin")
    if not p.is_file():
        raise TrustAnchorError("TRUST_ANCHOR_MISSING:" + name)
    if not pin_p.is_file():
        raise TrustAnchorError("TRUST_ANCHOR_PIN_MISSING:" + name)
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise TrustAnchorError("TRUST_ANCHOR_UNREADABLE:" + name) from exc
    if not isinstance(doc, dict):
        raise TrustAnchorError("TRUST_ANCHOR_NOT_OBJECT:" + name)
    body = {k: v for k, v in doc.items() if k != "anchor_digest"}
    digest = canonical_digest(body)
    pin = pin_p.read_text(encoding="ascii").strip()
    if doc.get("anchor_digest") != digest or pin != digest:
        raise TrustAnchorError("TRUST_ANCHOR_PIN_MISMATCH:" + name)
    return doc


def write_pinned_text(name: str, text: str, *,
                      anchor_dir: str | Path | None = None) -> Path:
    d = _dir(anchor_dir)
    p = d / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    p.with_name(p.name + ".pin").write_text(
        hashlib.sha256(text.encode("utf-8")).hexdigest() + "\n", encoding="ascii")
    return p


def load_pinned_text(name: str, *,
                     anchor_dir: str | Path | None = None) -> str:
    p = _dir(anchor_dir) / name
    pin_p = p.with_name(p.name + ".pin")
    if not p.is_file() or not pin_p.is_file():
        raise TrustAnchorError("TRUST_ANCHOR_TEXT_MISSING:" + name)
    text = p.read_text(encoding="utf-8")
    if hashlib.sha256(text.encode("utf-8")).hexdigest() != pin_p.read_text(encoding="ascii").strip():
        raise TrustAnchorError("TRUST_ANCHOR_TEXT_PIN_MISMATCH:" + name)
    return text


def ledger_anchor_path(ledger_path: str | Path) -> Path:
    key = hashlib.sha256(str(Path(ledger_path).resolve()).encode("utf-8")).hexdigest()[:24]
    return anchors_dir() / "ledger-heads" / (key + ".json")


def write_ledger_anchor(ledger_path: str | Path, *, seq: int, head_hash: str,
                        event_count: int) -> Path:
    d = anchors_dir() / "ledger-heads"
    d.mkdir(parents=True, exist_ok=True)
    p = ledger_anchor_path(ledger_path)
    body = {"schema_version": 1, "kind": "AES_RESIDUAL_LEDGER_HEAD_ANCHOR",
            "ledger_path_sha256": hashlib.sha256(
                str(Path(ledger_path).resolve()).encode("utf-8")).hexdigest(),
            "seq": seq, "event_count": event_count, "head_hash": head_hash}
    body["anchor_digest"] = canonical_digest(body)
    p.write_bytes((json.dumps(body, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8"))
    return p


def load_ledger_anchor(ledger_path: str | Path) -> dict[str, Any] | None:
    p = ledger_anchor_path(ledger_path)
    if not p.is_file():
        return None
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(doc, dict) or doc.get("kind") != "AES_RESIDUAL_LEDGER_HEAD_ANCHOR":
        return None
    body = {k: v for k, v in doc.items() if k != "anchor_digest"}
    if doc.get("anchor_digest") != canonical_digest(body):
        return None
    return doc


def reset_ledger_anchor(ledger_path: str | Path) -> None:
    p = ledger_anchor_path(ledger_path)
    if p.is_file():
        p.unlink()
