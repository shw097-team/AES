from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from aes import paases_bridge
from aes.control_ledger import canonical_digest
from aes.orchestration import AESError


ROOT = Path(__file__).resolve().parents[1]


def _copy_bundle(tmp_path: Path) -> Path:
    dst = tmp_path / "bundle"
    shutil.copytree(ROOT / "AMBP" / "bundle", dst)
    return dst


def _reseal(dst: Path) -> None:
    bp = dst / "bundle.json"
    bundle = json.loads(bp.read_text(encoding="utf-8"))
    bundle.pop("bundle_digest", None)
    bundle.pop("content_digest", None)
    content = {k: v for k, v in bundle.items() if k != "created_at"}
    bundle["content_digest"] = canonical_digest(content)
    bundle["bundle_digest"] = canonical_digest(bundle)
    bp.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")


def test_resealed_hold_bundle_is_rejected(tmp_path):
    dst = _copy_bundle(tmp_path)
    bp = dst / "bundle.json"
    bundle = json.loads(bp.read_text(encoding="utf-8"))
    bundle["scope_state"] = "HOLD"
    bp.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    _reseal(dst)
    with pytest.raises(AESError) as exc:
        paases_bridge.verify_bundle(dst)
    assert exc.value.code == "BUNDLE_SCOPE_HOLD"


def test_missing_content_digest_is_rejected(tmp_path):
    dst = _copy_bundle(tmp_path)
    bp = dst / "bundle.json"
    bundle = json.loads(bp.read_text(encoding="utf-8"))
    bundle.pop("content_digest", None)
    bundle.pop("bundle_digest", None)
    bundle["bundle_digest"] = canonical_digest(bundle)
    bp.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    with pytest.raises(AESError) as exc:
        paases_bridge.verify_bundle(dst)
    assert exc.value.code == "BUNDLE_INVALID"


def test_missing_discovery_payload_is_rejected_even_if_resealed(tmp_path):
    dst = _copy_bundle(tmp_path)
    (dst / "discovery.json").unlink()
    bp = dst / "bundle.json"
    bundle = json.loads(bp.read_text(encoding="utf-8"))
    bundle["files"] = [f for f in bundle["files"] if f["path"] != "discovery.json"]
    bp.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    _reseal(dst)
    with pytest.raises(AESError) as exc:
        paases_bridge.verify_bundle(dst)
    assert exc.value.code in ("BUNDLE_INVALID", "BUNDLE_MISSING_REQUIRED_MEMBER")


def test_resealed_open_bundle_passes(tmp_path):
    dst = _copy_bundle(tmp_path)
    _reseal(dst)
    res = paases_bridge.verify_bundle(dst)
    assert res["ok"] is True and res["files_verified"] == 6
