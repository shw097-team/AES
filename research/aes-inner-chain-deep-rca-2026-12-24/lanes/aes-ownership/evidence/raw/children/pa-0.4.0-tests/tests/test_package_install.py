"""Private skill-package install, readback and rollback (B7 host install)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pa_ases.deliver import install_package, verify_package  # noqa: E402
from pa_ases.util import (PaAsesError, canonical_json, normalize_text_bytes,  # noqa: E402
                          sha256_bytes, write_json)


def make_product(root: Path, name="demo"):
    def put(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(normalize_text_bytes(text.encode("utf-8")))

    (root / "core").mkdir(parents=True, exist_ok=True)
    put(root / "core" / "manifest.json", '{"core": 1}\n')
    put(root / "core" / "skills" / "demo-skill" / "SKILL.md",
        "---\nname: demo\ndescription: d\n---\n")
    pkg = root / "packages" / name
    pkg.mkdir(parents=True, exist_ok=True)
    put(pkg / "SKILL.md", "---\nname: demo\ndescription: d\n---\n")
    files = []
    for rel in ("core/manifest.json", "core/skills/demo-skill/SKILL.md",
                f"packages/{name}/SKILL.md"):
        data = (root / rel).read_bytes()
        files.append({"path": rel, "sha256": sha256_bytes(data), "bytes": len(data)})
    manifest = {"schema_version": 1, "name": name, "surface": "codex",
                "entry": "SKILL.md", "skills": ["demo-skill"],
                "files": files, "file_count": len(files)}
    manifest["package_digest"] = sha256_bytes(canonical_json(manifest).encode("utf-8"))
    write_json(pkg / "manifest.json", manifest)
    return pkg, manifest


def test_install_writes_and_reads_back(tmp_path):
    product = tmp_path / "product"
    pkg, manifest = make_product(product)
    receipt = install_package(pkg, tmp_path / "skills", product)
    assert receipt["file_count"] == 4
    assert all(r["ok"] for r in receipt["readback"])
    assert receipt["package_digest"] == manifest["package_digest"]
    dest = tmp_path / "skills" / "pa-ases-demo"
    assert (dest / "SKILL.md").is_file()
    assert (dest / "core" / "manifest.json").is_file()
    assert verify_package(dest)["ok"] is True


def test_second_install_rotates_lkg_and_keeps_previous(tmp_path):
    product = tmp_path / "product"
    pkg, _ = make_product(product)
    install_package(pkg, tmp_path / "skills", product)
    receipt = install_package(pkg, tmp_path / "skills", product)
    assert receipt["previous_lkg"]
    # The backup must live outside the scanned skills root, or the host would
    # load the old copy as a second skill.
    assert (tmp_path / "skills-lkg" / "pa-ases-demo").is_dir()
    assert not list((tmp_path / "skills").glob("*.lkg"))


def test_no_backup_is_left_inside_the_skills_root(tmp_path):
    product = tmp_path / "product"
    pkg, _ = make_product(product)
    for _ in range(3):
        install_package(pkg, tmp_path / "skills", product)
    entries = [p.name for p in (tmp_path / "skills").iterdir()]
    assert entries == ["pa-ases-demo"], entries


def test_tampered_member_is_refused(tmp_path):
    product = tmp_path / "product"
    pkg, _ = make_product(product)
    (product / "core" / "manifest.json").write_text('{"core": 2}\n', encoding="utf-8")
    with pytest.raises(PaAsesError) as exc:
        install_package(pkg, tmp_path / "skills", product)
    assert exc.value.code == "DIGEST_MISMATCH"


def test_tampered_package_digest_is_refused(tmp_path):
    product = tmp_path / "product"
    pkg, manifest = make_product(product)
    manifest["package_digest"] = "0" * 64
    write_json(pkg / "manifest.json", manifest)
    with pytest.raises(PaAsesError) as exc:
        install_package(pkg, tmp_path / "skills", product)
    assert exc.value.code == "DIGEST_MISMATCH"


def test_verify_reports_a_missing_member(tmp_path):
    product = tmp_path / "product"
    pkg, _ = make_product(product)
    install_package(pkg, tmp_path / "skills", product)
    (tmp_path / "skills" / "pa-ases-demo" / "core" / "manifest.json").unlink()
    out = verify_package(tmp_path / "skills" / "pa-ases-demo")
    assert out["ok"] is False
    assert out["bad"]


def test_missing_member_in_source_is_refused(tmp_path):
    product = tmp_path / "product"
    pkg, _ = make_product(product)
    (product / "core" / "skills" / "demo-skill" / "SKILL.md").unlink()
    with pytest.raises(PaAsesError) as exc:
        install_package(pkg, tmp_path / "skills", product)
    assert exc.value.code == "MISSING_MEMBER"


def test_package_member_cannot_escape_the_install_root(tmp_path):
    product = tmp_path / "product"
    pkg, manifest = make_product(product)
    outside = tmp_path / "outside.txt"
    outside.write_text("outside", encoding="utf-8")
    manifest["files"].append({
        "path": "../outside.txt",
        "sha256": sha256_bytes(outside.read_bytes()),
        "bytes": outside.stat().st_size})
    manifest["file_count"] = len(manifest["files"])
    body = {k: v for k, v in manifest.items() if k != "package_digest"}
    manifest["package_digest"] = sha256_bytes(canonical_json(body).encode("utf-8"))
    write_json(pkg / "manifest.json", manifest)
    with pytest.raises(PaAsesError) as exc:
        install_package(pkg, tmp_path / "skills", product)
    assert exc.value.code == "UNSAFE_MEMBER_PATH"


def test_verify_package_reports_an_escaping_member(tmp_path):
    product = tmp_path / "product"
    pkg, _ = make_product(product)
    install_package(pkg, tmp_path / "skills", product)
    dest = tmp_path / "skills" / "pa-ases-demo"
    outside = tmp_path / "outside.txt"
    outside.write_text("outside", encoding="utf-8")
    installed = json.loads((dest / "manifest.json").read_text(encoding="utf-8"))
    installed["files"].append({
        "path": "../outside.txt",
        "sha256": sha256_bytes(outside.read_bytes()),
        "bytes": outside.stat().st_size})
    body = {k: v for k, v in installed.items() if k != "package_digest"}
    installed["package_digest"] = sha256_bytes(canonical_json(body).encode("utf-8"))
    write_json(dest / "manifest.json", installed)
    out = verify_package(dest)
    assert out["ok"] is False
    assert out["problem"] == "UNSAFE_MEMBER_PATH"
