"""P1 trust-root slice tests: deterministic preflight, drift, freeze, phase0."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from aes.r23 import trust_root_slice as trs


def _mini_trust_tree(tmp_path: Path) -> Path:
    root = tmp_path / "AES"
    (root / "bootstrap").mkdir(parents=True)
    for name in trs.BOOTSTRAP_FILES:
        (root / "bootstrap" / name).write_text("bootstrap " + name + "\n", encoding="utf-8")
    (root / "plugin-dist/aes/runtime/bootstrap").mkdir(parents=True)
    for name in trs.BOOTSTRAP_FILES:
        (root / "plugin-dist/aes/runtime/bootstrap" / name).write_bytes(
            (root / "bootstrap" / name).read_bytes())
    (root / "src/aes").mkdir(parents=True)
    (root / "src/aes/x.py").write_text("VALUE = 1\n", encoding="utf-8")
    (root / "plugin-dist/aes/runtime/src/aes").mkdir(parents=True)
    (root / "plugin-dist/aes/runtime/src/aes/x.py").write_bytes(
        (root / "src/aes/x.py").read_bytes())
    return root


def test_canonical_preflight_deterministic_read_only(tmp_path: Path):
    root = _mini_trust_tree(tmp_path)
    before = {p: hashlib.sha256(p.read_bytes()).hexdigest()
              for p in root.rglob("*") if p.is_file()}
    r1 = trs.canonical_preflight(root)
    r2 = trs.canonical_preflight(root)
    assert r1["ok"] is True, r1["failed_checks"]
    assert r1["preflight_digest"] == r2["preflight_digest"]
    assert r1["elevation_required"] is False
    after = {p: hashlib.sha256(p.read_bytes()).hexdigest()
             for p in root.rglob("*") if p.is_file()}
    assert before == after, "preflight must be read-only"


def test_drift_pyc_and_freeze_bindings_fail_closed(tmp_path: Path):
    root = _mini_trust_tree(tmp_path)
    # One-byte drift between repo and plugin-dist is a blocker.
    (root / "plugin-dist/aes/runtime/bootstrap/common.ps1").write_text("tampered\n", encoding="utf-8")
    r = trs.canonical_preflight(root)
    assert r["ok"] is False
    assert "REPO_PLUGIN_TREE_PARITY" in r["failed_checks"]
    trs_fp = trs.detect_tree_drift(root)
    assert trs_fp["ok"] is False and trs_fp["drift_total"] >= 1
    # .pyc outside explicit ignore is a blocker (not silently excluded).
    root2 = _mini_trust_tree(tmp_path / "b")
    pc = root2 / "src/aes/__pycache__/x.cpython-312.pyc"
    pc.parent.mkdir()
    pc.write_bytes(b"fake")
    r2 = trs.canonical_preflight(root2)
    assert "NO_PYC_IN_CANONICAL_TREES" in r2["failed_checks"]
    # Freeze-before-review binds self-check hash and subject.
    root3 = _mini_trust_tree(tmp_path / "c")
    sc = root3 / "evidence/p1-pev3/SELF-CHECK.json"
    sc.parent.mkdir(parents=True)
    sc.write_text('{"ok":true}\n', encoding="utf-8")
    fr = trs.freeze_before_review(root3, subject_digest="s" * 64,
                                  self_check_path=sc, file_count=20)
    assert fr["ok"] is True
    v = trs.verify_freeze_binding(fr["freeze"], root=root3,
                                  current_subject_digest="s" * 64, current_file_count=20)
    assert v["ok"] is True
    assert trs.verify_freeze_binding(fr["freeze"], root=root3,
                                     current_subject_digest="t" * 64)["errors"] == ["FREEZE_SUBJECT_DRIFT"]
    sc.write_text('{"ok":false}\n', encoding="utf-8")
    assert "FREEZE_SELF_CHECK_HASH_MISMATCH" in trs.verify_freeze_binding(
        fr["freeze"], root=root3)["errors"]
    # Freeze file in preflight must validate.
    r3 = trs.canonical_preflight(root3, freeze_path=fr["freeze_path"],
                                 expected_subject_digest="t" * 64)
    assert "FREEZE_BINDING_VALID" in r3["failed_checks"]


def test_blocker_classification_unknown_fails_closed():
    good = trs.classify_blocker("EVENT_TRIGGERED_RESIDUAL", detail="future trigger")
    assert good["ok"] is True and good["requires_residual_fields"] is True
    info = trs.classify_blocker("INFO", detail="record only")
    assert info["ok"] is True and info["blocking"] is False
    for cat in ("CLOSURE_BLOCKER", "ELEVATION_REQUIRED"):
        b = trs.classify_blocker(cat)
        assert b["ok"] is False and b["blocking"] is True
    unknown = trs.classify_blocker("SOMETHING_NEW")
    assert unknown["ok"] is False and unknown["blocking"] is True
    assert unknown["code"] == "UNKNOWN_CLASSIFICATION_FAIL_CLOSED"
    assert trs.classify_blocker(None)["blocking"] is True


def test_preverified_install_package_phase0_checks_before_any_write(tmp_path: Path):
    root = _mini_trust_tree(tmp_path)
    src = root / "bootstrap/common.ps1"
    tgt = root / "installed/common.ps1"
    tgt.parent.mkdir()
    tgt.write_text("old target\n", encoding="utf-8")
    pf = trs.canonical_preflight(root)
    pkg = trs.build_preverified_install_package(
        root, preflight=pf,
        operations=[{"op_id": "op1", "source": "bootstrap/common.ps1",
                     "target": str(tgt),
                     "expected_pre_hash": hashlib.sha256(tgt.read_bytes()).hexdigest(),
                     "backup_target": str(root / "backup/common.ps1")}],
    )
    assert pkg["elevation_permitted"] is True
    assert pkg["max_uac_elevations"] == 1
    p0 = trs.phase0_check(pkg, root)
    assert p0["ok"] is True and p0["writes_performed"] == 0
    # Source one-byte mutation after sealing -> phase0 fails before write.
    src.write_text("mutated\n", encoding="utf-8")
    p0b = trs.phase0_check(pkg, root)
    assert p0b["ok"] is False
    assert any("SOURCE_HASH_MISMATCH" in e for e in p0b["errors"])
    # Preflight failure refuses elevation outright.
    src.write_bytes((root / "plugin-dist/aes/runtime/bootstrap/common.ps1").read_bytes())
    (root / "plugin-dist/aes/runtime/bootstrap/common.ps1").write_text("drift\n", encoding="utf-8")
    bad_pf = trs.canonical_preflight(root)
    assert bad_pf["ok"] is False
    bad_pkg = trs.build_preverified_install_package(
        root, preflight=bad_pf,
        operations=[{"op_id": "op1", "source": "bootstrap/common.ps1",
                     "target": str(tgt)}])
    assert bad_pkg["elevation_permitted"] is False
    assert "PREFLIGHT_NOT_OK" in bad_pkg["errors"]
    assert trs.phase0_check(bad_pkg, root)["ok"] is False
