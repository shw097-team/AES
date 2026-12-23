import json
import os
from pathlib import Path

import pytest

from aes.evidence import build_manifest, verify_manifest
from aes.orchestration import AESError
from aes.paases_bridge import verify_bundle

ROOT = Path(__file__).resolve().parents[1]


def test_manifest_build_and_verify_roundtrip(tmp_path):
    run = tmp_path / "run"
    (run / "sub").mkdir(parents=True)
    (run / "a.txt").write_text("alpha", encoding="utf-8")
    (run / "sub" / "b.json").write_text('{"b":1}', encoding="utf-8")
    (run / ".git").mkdir()
    (run / ".git" / "config").write_text("[core]\n", encoding="utf-8")
    out = run / "delivery-manifest.json"
    rec = build_manifest(run, out)
    assert rec["ok"] is True and rec["file_count"] == 2
    ver = verify_manifest(out, run)
    assert ver["ok"] is True and ver["files_verified"] == 2


def test_manifest_detects_missing_unlisted_tamper(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "a.txt").write_text("alpha", encoding="utf-8")
    out = run / "delivery-manifest.json"
    build_manifest(run, out)
    (run / "a.txt").write_text("alpha!", encoding="utf-8")
    ver = verify_manifest(out, run)
    assert ver["ok"] is False and ver["hash_mismatch"] == ["a.txt"] and ver["bytes_mismatch"] == ["a.txt"]
    (run / "extra.txt").write_text("x", encoding="utf-8")
    assert verify_manifest(out, run)["unlisted"] == ["extra.txt"]
    (run / "a.txt").unlink()
    assert "a.txt" in verify_manifest(out, run)["missing"]


def test_manifest_detects_unsafe_paths(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "a.txt").write_text("a", encoding="utf-8")
    out = run / "delivery-manifest.json"
    build_manifest(run, out)
    m = json.loads(out.read_text(encoding="utf-8"))
    m["files"].append({"path": "../evil.txt", "sha256": "0" * 64, "bytes": 1})
    m["files"].append({"path": "C:/abs.txt", "sha256": "0" * 64, "bytes": 1})
    out.write_text(json.dumps(m), encoding="utf-8")
    ver = verify_manifest(out, run)
    assert ver["ok"] is False and len(ver["unsafe_paths"]) == 2


def test_manifest_exclude_relative_and_out_roundtrip(tmp_path):
    run = tmp_path / "run"
    (run / "sub").mkdir(parents=True)
    (run / "nested").mkdir()
    (run / "a.txt").write_text("a", encoding="utf-8")
    (run / "sub" / "b.log").write_text("b", encoding="utf-8")
    (run / "nested" / "b.log").write_text("c", encoding="utf-8")
    out = run / "delivery-manifest.json"
    rec = build_manifest(run, out, exclude=["sub/b.log", "nested/b.log"])
    assert rec["ok"] is True and rec["file_count"] == 1
    m = json.loads(out.read_text(encoding="utf-8"))
    assert m["excluded"] == ["delivery-manifest.json", "nested/b.log", "sub/b.log"]
    ver = verify_manifest(out, run)
    assert ver["ok"] is True and ver["files_verified"] == 1 and ver["unlisted"] == []


def test_manifest_custom_out_inside_run_dir_roundtrip(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "a.txt").write_text("a", encoding="utf-8")
    out = run / "custom-manifest.json"
    assert build_manifest(run, out)["ok"] is True
    ver = verify_manifest(out, run)
    assert ver["ok"] is True and ver["unlisted"] == [] and ver["files_verified"] == 1


def test_manifest_rejects_bad_exclude(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    for bad in ("../x", "C:/x", "/abs", "a/../../b"):
        with pytest.raises(ValueError):
            build_manifest(run, run / "m.json", exclude=[bad])


def test_manifest_structural_tamper_detected(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "a.txt").write_text("a", encoding="utf-8")
    out = run / "delivery-manifest.json"
    build_manifest(run, out)
    m = json.loads(out.read_text(encoding="utf-8"))
    m_dup = json.loads(json.dumps(m))
    m_dup["files"].append(dict(m["files"][0]))
    out.write_text(json.dumps(m_dup), encoding="utf-8")
    v = verify_manifest(out, run)
    assert v["ok"] is False and "a.txt" in v["duplicates"]
    m2 = json.loads(json.dumps(m))
    m2["total_bytes"] = m2["total_bytes"] + 1
    m2["files"][0]["sha256"] = "zz"
    out.write_text(json.dumps(m2), encoding="utf-8")
    v2 = verify_manifest(out, run)
    assert v2["ok"] is False
    assert "TOTAL_BYTES_MISMATCH" in v2["errors"]
    assert any(e.startswith("SHA256_INVALID:") for e in v2["errors"])


def test_manifest_symlink_not_followed(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "a.txt").write_text("a", encoding="utf-8")
    target = tmp_path / "outside.txt"
    target.write_text("outside", encoding="utf-8")
    link = run / "link.txt"
    try:
        os.symlink(target, link)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation not permitted on this host; reparse guard still implemented")
    out = run / "delivery-manifest.json"
    rec = build_manifest(run, out)
    assert rec["ok"] is False and rec["links_skipped"] == ["link.txt"]
    ver = verify_manifest(out, run)
    assert ver["ok"] is False and "link.txt" in ver["unsafe_paths"]


def test_ambp_bundle_verifies():
    bundle = ROOT / "AMBP" / "bundle"
    res = verify_bundle(bundle)
    assert res["ok"] is True
    assert res["mission_id"] == "AES"
    assert res["revision"] == "2026.12.23-r14"
    assert res["scope_state"] == "OPEN"
    assert res["files_verified"] >= 6
    assert res["required_members_verified"] is True


def test_ambp_bundle_tamper_detected(tmp_path):
    import shutil
    dst = tmp_path / "bundle"
    shutil.copytree(ROOT / "AMBP" / "bundle", dst)
    p = dst / "packs" / "01-intent-outcomes.md"
    p.write_text(p.read_text(encoding="utf-8") + "\ntamper\n", encoding="utf-8")
    with pytest.raises(AESError) as e:
        verify_bundle(dst)
    assert e.value.code == "BUNDLE_DIGEST_MISMATCH"


def test_ambp_bundle_unexpected_member_detected(tmp_path):
    import shutil
    dst = tmp_path / "bundle"
    shutil.copytree(ROOT / "AMBP" / "bundle", dst)
    (dst / "extra.txt").write_text("extra", encoding="utf-8")
    with pytest.raises(AESError) as e:
        verify_bundle(dst)
    assert e.value.code == "BUNDLE_UNEXPECTED_MEMBER"


def test_ambp_bundle_rejects_missing_duplicate_unsafe_and_empty_role(tmp_path):
    import shutil
    dst = tmp_path / "bundle"
    shutil.copytree(ROOT / "AMBP" / "bundle", dst)
    (dst / "packs" / "02-domain-requirements.md").unlink()
    with pytest.raises(AESError) as e:
        verify_bundle(dst)
    assert e.value.code in ("BUNDLE_MEMBER_MISSING", "BUNDLE_MISSING_REQUIRED_MEMBER")

    dst2 = tmp_path / "bundle2"
    shutil.copytree(ROOT / "AMBP" / "bundle", dst2)
    bp = dst2 / "bundle.json"
    bundle = json.loads(bp.read_text(encoding="utf-8"))
    bundle["files"].append(dict(bundle["files"][0]))
    bp.write_text(json.dumps(bundle), encoding="utf-8")
    with pytest.raises(AESError) as e:
        verify_bundle(dst2)
    assert e.value.code == "BUNDLE_DUPLICATE_MEMBER"

    dst3 = tmp_path / "bundle3"
    shutil.copytree(ROOT / "AMBP" / "bundle", dst3)
    bp3 = dst3 / "bundle.json"
    b3 = json.loads(bp3.read_text(encoding="utf-8"))
    b3["files"][0]["path"] = "../evil.md"
    bp3.write_text(json.dumps(b3), encoding="utf-8")
    with pytest.raises(AESError) as e:
        verify_bundle(dst3)
    assert e.value.code == "BUNDLE_INVALID"

    dst4 = tmp_path / "bundle4"
    shutil.copytree(ROOT / "AMBP" / "bundle", dst4)
    bp4 = dst4 / "bundle.json"
    b4 = json.loads(bp4.read_text(encoding="utf-8"))
    b4["files"][0]["role"] = ""
    bp4.write_text(json.dumps(b4), encoding="utf-8")
    with pytest.raises(AESError) as e:
        verify_bundle(dst4)
    assert e.value.code == "BUNDLE_INVALID"


def test_sources_traceability():
    src = json.loads((ROOT / "AMBP" / "sources.json").read_text(encoding="utf-8"))
    assert src["mission_id"] == "AES" and src["revision"] == "2026.12.23-r14"
    assert len(src["turns"]) == 32 and any(t["id"] == "U13" for t in src["turns"]) and any(t["id"] == "U16" for t in src["turns"]) and any(t["id"] == "U21" for t in src["turns"]) and any(t["id"] == "U27" for t in src["turns"]) and any(t["id"] == "U28" for t in src["turns"])
    reqs = [r["id"] for r in src["requirements"]]
    assert reqs == [f"REQ-AES-{i:03d}" for i in range(1, 131)]
    tasks = [t["task_id"] for t in src["dag"]]
    assert tasks == [f"T{i:02d}" if i < 100 else f"T{i}" for i in range(1, 209)]
    bundle = json.loads((ROOT / "AMBP" / "bundle" / "bundle.json").read_text(encoding="utf-8"))
    assert bundle["mission_id"] == "AES" and bundle["revision"] == "2026.12.23-r14"
    dag = (ROOT / "AMBP" / "bundle" / "dag.tsv").read_text(encoding="utf-8")
    for t in tasks:
        assert t in dag
    assert (ROOT / "AMBP" / "bundle" / "discovery.json").is_file()


def test_openspec_traceability():
    changes = ROOT / "AMBP" / "openspec" / "changes"
    dirs = [p for p in changes.iterdir() if p.is_dir()]
    assert [p.name for p in dirs] == ["build-aes"]
    c = dirs[0]
    for name in ("proposal.md", "design.md", "tasks.md", "specs/aes/spec.md"):
        assert (c / name).is_file(), name
    spec = (c / "specs" / "aes" / "spec.md").read_text(encoding="utf-8")
    for i in range(1, 131):
        assert f"REQ-AES-{i:03d}" in spec
    assert spec.count("### REQ-AES-") >= 130
    cases = (ROOT / "AMBP" / "acceptance" / "cases.tsv").read_text(encoding="utf-8").splitlines()
    assert len(cases) == 229
    ids = [ln.split("\t")[0] for ln in cases[1:]]
    assert ids == [f"AC-AES-{i:02d}" if i < 100 else f"AC-AES-{i}" for i in range(1, 229)]
    for line in cases[1:]:
        fields = line.split("\t")
        assert len(fields) == 6
        assert any(req.strip() in spec for req in fields[2].split(","))
        assert fields[5] in ("PLANNED", "TESTED", "PASS", "PASS_TESTED", "HOLD", "DOC_CONTRACT_TESTED")


def test_manifest_rejects_listed_excluded_overlap_self_listed_and_miscount(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "a.txt").write_text("a", encoding="utf-8")
    (run / "b.txt").write_text("b", encoding="utf-8")
    out = run / "delivery-manifest.json"
    build_manifest(run, out)
    m = json.loads(out.read_text(encoding="utf-8"))
    m1 = json.loads(json.dumps(m))
    m1["excluded"] = ["a.txt"]
    out.write_text(json.dumps(m1), encoding="utf-8")
    v = verify_manifest(out, run)
    assert v["ok"] is False and any(e.startswith("LISTED_AND_EXCLUDED:a.txt") for e in v["errors"])
    m2 = json.loads(json.dumps(m))
    m2["files"].append({"path": "delivery-manifest.json", "sha256": "0" * 64, "bytes": 1})
    out.write_text(json.dumps(m2), encoding="utf-8")
    v2 = verify_manifest(out, run)
    assert v2["ok"] is False and any(e.startswith("MANIFEST_SELF_LISTED") for e in v2["errors"])
    out.write_text(json.dumps(m), encoding="utf-8")
    (run / "a.txt").write_text("tampered", encoding="utf-8")
    v3 = verify_manifest(out, run)
    assert v3["ok"] is False and v3["hash_mismatch"] == ["a.txt"] and v3["files_verified"] == 1
