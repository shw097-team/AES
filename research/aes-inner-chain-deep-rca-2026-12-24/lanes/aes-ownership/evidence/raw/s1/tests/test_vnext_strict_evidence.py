"""U06 strict evidence validation tests (candidate, TEST_ENV_ONLY)."""
import hashlib
from pathlib import Path

import pytest

from aes.orchestration import AESError
from aes.paases_evidence import validate_assure_receipt


def _receipt(tmp_path, **over):
    raw = tmp_path / "raw.txt"
    raw.write_text("raw evidence\n", encoding="utf-8")
    doc = {"kind": "PAASES_ASSURANCE_RECORD", "verdict": "PASS", "failures": [], "problems": [],
           "subject_tree_digest": "a" * 64, "exact_set": ["C1"],
           "cases": [{"case_id": "C1", "exit": 0, "raw_ref": "raw.txt",
                      "raw_sha256": hashlib.sha256(raw.read_bytes()).hexdigest()}]}
    doc.update(over)
    return doc


def test_strict_assure_requires_expected_subject_raw_and_hash(tmp_path):
    doc = _receipt(tmp_path)
    # non-strict keeps legacy behavior
    assert validate_assure_receipt(doc, raw_root=tmp_path)["ok"] is True
    # strict with trusted expected subject + raw/hash passes
    res = validate_assure_receipt(doc, raw_root=tmp_path, expected_subject_digest="a" * 64,
                                  expected_exact_ids=["C1"], strict=True)
    assert res["ok"] is True and res["strict"] is True
    # strict without expected subject fails closed
    with pytest.raises(AESError) as e:
        validate_assure_receipt(doc, raw_root=tmp_path, expected_exact_ids=["C1"], strict=True)
    assert e.value.code == "ASSURE_RECEIPT_INVALID"
    # strict missing raw_sha256 / raw_ref fails closed
    bad = _receipt(tmp_path)
    bad["cases"][0].pop("raw_sha256")
    with pytest.raises(AESError) as e2:
        validate_assure_receipt(bad, raw_root=tmp_path, expected_subject_digest="a" * 64,
                                expected_exact_ids=["C1"], strict=True)
    assert e2.value.code == "ASSURE_RECEIPT_INVALID"
    bad2 = _receipt(tmp_path)
    bad2["cases"][0]["raw_sha256"] = "b" * 64
    with pytest.raises(AESError) as e3:
        validate_assure_receipt(bad2, raw_root=tmp_path, expected_subject_digest="a" * 64,
                                expected_exact_ids=["C1"], strict=True)
    assert e3.value.code == "ASSURE_RECEIPT_INVALID"


def test_bundle_rejects_non_legal_listed_member(tmp_path):
    import hashlib, json, shutil
    from aes.paases_bridge import verify_bundle
    dst = tmp_path / "bundle"
    shutil.copytree(Path(__file__).resolve().parents[1] / "AMBP" / "bundle", dst)
    (dst / "revision.json").write_text("{}", encoding="utf-8")
    bp = dst / "bundle.json"
    b = json.loads(bp.read_text(encoding="utf-8"))
    b["files"].append({"path": "revision.json", "role": "revision",
                       "sha256": hashlib.sha256(b"{}").hexdigest()})
    bp.write_text(json.dumps(b), encoding="utf-8")
    with pytest.raises(AESError) as e:
        verify_bundle(dst)
    assert e.value.code == "BUNDLE_INVALID"
