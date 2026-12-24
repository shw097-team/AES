"""Anchor release pins must come from shipped ZIP bytes and support LF normalization."""
from __future__ import annotations

import copy
import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from aes import trust_anchors
from aes.control_ledger import canonical_digest

TEXT = {".md", ".json", ".py", ".txt", ".tsv", ".yaml", ".yml", ".ps1", ".toml"}


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _lf(data: bytes, suffix: str) -> bytes:
    if suffix.lower() in TEXT:
        return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return data


def _fixture(tmp_path: Path, *, lf: bool):
    entries = {
        "aes/README.md": b"# AES\r\n\r\nline\r\n",
        "aes/plugin.json": b'{\r\n  "version": "1.0.0"\r\n}\r\n',
        "aes/runtime/AMBP/acceptance/cases.tsv": b"id\tstatus\r\n1\tok\r\n",
        "aes/runtime/src/aes/tcb.py": b"VALUE = 1\r\n",
    }
    root = tmp_path / "root"
    (root / ".git").mkdir(parents=True)
    zp = root / "release/aes-test.zip"
    zp.parent.mkdir(parents=True)
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in sorted(entries.items()):
            zf.writestr(name, data)
    for name, data in entries.items():
        rel = name[len("aes/"):]
        data = _lf(data, Path(rel).suffix) if lf else data
        _write(root / "plugin-dist/aes" / rel, data)
    tcb_data = entries["aes/runtime/src/aes/tcb.py"]
    _write(root / "src/aes/tcb.py", _lf(tcb_data, ".py") if lf else tcb_data)
    raw_dir = root / "evidence/r14/full-scope/raw"
    _write(raw_dir / "AC-AES-1.json", b"{}\n")
    evidence = b"evidence\r\n"
    _write(root / "evidence/example.txt", evidence)
    snap_bytes = json.dumps({"snapshot_digest": "snap-digest"}).encode() + b"\n"
    snap = root / "evidence/r14/full-scope/snapshot-MANIFEST.json"
    _write(snap, snap_bytes)
    _write(root / "core/release-pin.json",
           json.dumps({"release_zip": "release/aes-test.zip"}).encode())

    tcb, tcb_lf = trust_anchors.zip_tcb_pins(zp, ["src/aes/tcb.py"])
    pins = trust_anchors.zip_plugin_dist_pins(zp)
    assert pins["file_count"] == len(entries)
    anchor = {
        "schema_version": 1,
        "kind": "AES_EXTERNAL_TRUST_ANCHOR",
        "root_mode": "repo",
        "tcb_sha256": tcb,
        "tcb_sha256_lf": tcb_lf,
        "contract": {
            "sources_sha256": "sources",
            "scope_digest": "scope",
            "oracle_digest": "oracle",
            "cases_sha256": "cases",
            "plan_digest": "plan",
        },
        "candidate": {
            "subject_digest": "subject",
            "build_digest": "subject",
        },
        "release": {
            "sha256": _sha(zp.read_bytes()),
            "bytes": zp.stat().st_size,
            "plugin_dist_tree_digest": pins["plugin_dist_tree_digest"],
            "plugin_dist_tree_lf_digest": pins["plugin_dist_tree_lf_digest"],
        },
        "ledger": {
            "ledger_digest": "ledger-digest",
            "binding_digest": "binding-digest",
            "raw": {"AC-AES-1.json": _sha(b"{}\n")},
        },
        "evidence": {"evidence/example.txt": _sha(evidence)},
        "snapshot": {
            "snapshot_digest": "snap-digest",
            "manifest_sha256": _sha(snap_bytes),
            "brief_sha256": "b" * 64,
        },
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    anchor["anchor_digest"] = canonical_digest(anchor)
    return root, zp, anchor, pins


def _verify(anchor, root, tmp_path, monkeypatch):
    ap = tmp_path / "external-anchor.json"
    _write(ap, json.dumps(anchor).encode())
    monkeypatch.setenv("AES_TRUST_ANCHOR", str(ap))
    binding = {
        "plan_digest": "plan",
        "subject_digest": "subject",
        "build_digest": "subject",
        "binding_digest": "binding-digest",
    }
    return trust_anchors.verify(
        anchor, root,
        scope_digest="scope",
        oracle_digest="oracle",
        ledger={},
        ledger_digest_val="ledger-digest",
        binding=binding,
        review=None,
        require_review=False,
        subject_digest="subject",
        cases_sha256="cases",
        sources_sha256="sources",
    )


@pytest.mark.parametrize("variant", ["raw", "lf"])
def test_anchor_verify_accepts_raw_and_lf_tree_from_zip_bytes(
        tmp_path, monkeypatch, variant):
    root, zp, anchor, pins = _fixture(tmp_path, lf=(variant == "lf"))
    if variant == "lf":
        assert trust_anchors._tree_digest(root / "plugin-dist/aes") == \
            pins["plugin_dist_tree_lf_digest"]
        assert trust_anchors._tree_digest(root / "plugin-dist/aes") != \
            pins["plugin_dist_tree_digest"]
    assert _verify(anchor, root, tmp_path, monkeypatch) == []


def test_anchor_verify_rejects_mixed_tampered_and_unknown_trees(
        tmp_path, monkeypatch):
    root, zp, anchor, _pins = _fixture(tmp_path, lf=True)
    assert _verify(anchor, root, tmp_path, monkeypatch) == []

    # Mixed line endings in one file are not an exact raw or LF variant.
    readme = root / "plugin-dist/aes/README.md"
    readme.write_bytes(readme.read_bytes().replace(b"\n", b"\r\n"))
    errors = _verify(anchor, root, tmp_path, monkeypatch)
    assert "ANCHOR_PLUGIN_TREE_MISMATCH" in errors
    assert "ANCHOR_ZIP_TREE_MISMATCH" in errors
    readme.write_bytes(readme.read_bytes().replace(b"\r\n", b"\n"))
    assert _verify(anchor, root, tmp_path, monkeypatch) == []

    # Unknown extra file.
    extra = root / "plugin-dist/aes/extra.txt"
    extra.write_bytes(b"extra\n")
    errors = _verify(anchor, root, tmp_path, monkeypatch)
    assert "ANCHOR_PLUGIN_TREE_MISMATCH" in errors
    assert "ANCHOR_ZIP_TREE_MISMATCH" in errors
    extra.unlink()
    assert _verify(anchor, root, tmp_path, monkeypatch) == []

    # Tampered TCB content fails even when line endings are normalized.
    tcb = root / "src/aes/tcb.py"
    tcb.write_bytes(b"VALUE = 2\n")
    errors = _verify(anchor, root, tmp_path, monkeypatch)
    assert "ANCHOR_TCB_MISMATCH:src/aes/tcb.py" in errors
    tcb.write_bytes(b"VALUE = 1\n")
    assert _verify(anchor, root, tmp_path, monkeypatch) == []

    # LF variant must not pass if the LF pin is absent.
    no_lf = copy.deepcopy(anchor)
    no_lf["release"].pop("plugin_dist_tree_lf_digest")
    errors = _verify(no_lf, root, tmp_path, monkeypatch)
    assert "ANCHOR_PLUGIN_TREE_MISMATCH" in errors
    no_tcb_lf = copy.deepcopy(anchor)
    no_tcb_lf.pop("tcb_sha256_lf")
    errors = _verify(no_tcb_lf, root, tmp_path, monkeypatch)
    assert "ANCHOR_TCB_MISMATCH:src/aes/tcb.py" in errors

    # Tampered release ZIP bytes fail the release pin.
    zp.write_bytes(zp.read_bytes() + b"tamper")
    errors = _verify(anchor, root, tmp_path, monkeypatch)
    assert "ANCHOR_RELEASE_MISMATCH" in errors

    # Any anchor field tamper invalidates its own digest (raw pin tamper is
    # caught even when the LF pin remains valid).
    bad_anchor = copy.deepcopy(anchor)
    bad_anchor["release"]["plugin_dist_tree_digest"] = "0" * 64
    errors = _verify(bad_anchor, root, tmp_path, monkeypatch)
    assert "ANCHOR_DIGEST_MISMATCH" in errors

    # Even with a re-sealed anchor digest, TCB raw/LF pins must equal the
    # shipped ZIP's recomputed pins.
    bad_tcb = copy.deepcopy(anchor)
    bad_tcb["tcb_sha256"]["src/aes/tcb.py"] = "0" * 64
    bad_tcb["anchor_digest"] = canonical_digest(
        {k: v for k, v in bad_tcb.items() if k != "anchor_digest"})
    errors = _verify(bad_tcb, root, tmp_path, monkeypatch)
    assert "ANCHOR_TCB_MISMATCH:src/aes/tcb.py" in errors
    bad_tcb_lf = copy.deepcopy(anchor)
    bad_tcb_lf["tcb_sha256_lf"]["src/aes/tcb.py"] = "0" * 64
    bad_tcb_lf["anchor_digest"] = canonical_digest(
        {k: v for k, v in bad_tcb_lf.items() if k != "anchor_digest"})
    errors = _verify(bad_tcb_lf, root, tmp_path, monkeypatch)
    assert "ANCHOR_TCB_MISMATCH:src/aes/tcb.py" in errors
    bad_pd = copy.deepcopy(anchor)
    bad_pd["release"]["plugin_dist_tree_digest"] = "0" * 64
    bad_pd["anchor_digest"] = canonical_digest(
        {k: v for k, v in bad_pd.items() if k != "anchor_digest"})
    errors = _verify(bad_pd, root, tmp_path, monkeypatch)
    assert "ANCHOR_PLUGIN_TREE_MISMATCH" in errors
    bad_pd_lf = copy.deepcopy(anchor)
    bad_pd_lf["release"]["plugin_dist_tree_lf_digest"] = "0" * 64
    bad_pd_lf["anchor_digest"] = canonical_digest(
        {k: v for k, v in bad_pd_lf.items() if k != "anchor_digest"})
    errors = _verify(bad_pd_lf, root, tmp_path, monkeypatch)
    assert "ANCHOR_PLUGIN_TREE_MISMATCH" in errors
