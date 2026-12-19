import json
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


def test_ambp_bundle_verifies():
    bundle = ROOT / "AMBP" / "bundle"
    res = verify_bundle(bundle)
    assert res["ok"] is True
    assert res["mission_id"] == "AES"
    assert res["revision"] == "2026.12.19-r1"
    assert res["scope_state"] == "OPEN"
    assert res["files_verified"] >= 6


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


def test_sources_traceability():
    src = json.loads((ROOT / "AMBP" / "sources.json").read_text(encoding="utf-8"))
    assert src["mission_id"] == "AES" and src["revision"] == "2026.12.19-r1"
    reqs = [r["id"] for r in src["requirements"]]
    assert reqs == [f"REQ-AES-{i:03d}" for i in range(1, 13)]
    tasks = [t["task_id"] for t in src["dag"]]
    assert tasks == [f"T{i:02d}" for i in range(1, 13)]
    bundle = json.loads((ROOT / "AMBP" / "bundle" / "bundle.json").read_text(encoding="utf-8"))
    assert bundle["mission_id"] == "AES" and bundle["revision"] == "2026.12.19-r1"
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
    for i in range(1, 13):
        assert f"REQ-AES-{i:03d}" in spec
    assert spec.count("#### Scenario") >= 12
    cases = (ROOT / "AMBP" / "acceptance" / "cases.tsv").read_text(encoding="utf-8").splitlines()
    assert len(cases) == 19
    for line in cases[1:]:
        fields = line.split("\t")
        assert len(fields) == 6
        assert any(req.strip() in spec for req in fields[2].split(","))
        assert fields[5] in ("PLANNED", "TESTED", "PASS", "PASS_TESTED", "HOLD")
