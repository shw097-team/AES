"""The installed-tree verify action is a real read-only CLI observable."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_cli(*args):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    return subprocess.run([sys.executable, "-m", "pa_ases", *args],
                          cwd=str(ROOT), env=env, capture_output=True, text=True)


def test_deliver_verify_cli(tmp_path):
    from pa_ases.deliver import build_dist, install

    dist = tmp_path / "d"
    build_dist(ROOT, dist)
    install(dist, tmp_path / "home")
    proc = run_cli("deliver", "verify", "--dest", str(tmp_path / "home"))
    assert proc.returncode == 0, proc.stderr
    doc = json.loads(proc.stdout)
    manifest = json.loads((dist / "dist-manifest.json").read_text(encoding="utf-8"))
    assert doc["ok"] is True and doc["file_count"] == len(manifest["files"])


def test_deliver_verify_exits_nonzero_on_a_broken_tree(tmp_path):
    """A failed readback must fail the command, not only print ok=false."""
    proc = run_cli("deliver", "verify", "--dest", str(tmp_path / "missing"))
    assert proc.returncode == 1, proc.stdout
    assert json.loads(proc.stdout)["ok"] is False


def make_package(root: Path, name="demo"):
    from pa_ases.util import (canonical_json, normalize_text_bytes, sha256_bytes,
                              write_json)

    def put(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(normalize_text_bytes(text.encode("utf-8")))

    put(root / "core" / "manifest.json", '{"core": 1}\n')
    pkg = root / "packages" / name
    put(pkg / "SKILL.md", "---\nname: demo\ndescription: d\n---\n")
    files = []
    for rel in ("core/manifest.json", f"packages/{name}/SKILL.md"):
        data = (root / rel).read_bytes()
        files.append({"path": rel, "sha256": sha256_bytes(data), "bytes": len(data)})
    manifest = {"schema_version": 1, "name": name, "surface": "codex",
                "entry": "SKILL.md", "skills": [], "files": files,
                "file_count": len(files)}
    manifest["package_digest"] = sha256_bytes(canonical_json(manifest).encode("utf-8"))
    write_json(pkg / "manifest.json", manifest)
    return pkg


def test_deliver_verify_package_cli(tmp_path):
    from pa_ases.deliver import install_package

    product = tmp_path / "product"
    pkg = make_package(product)
    install_package(pkg, tmp_path / "skills", product)
    dest = tmp_path / "skills" / "pa-ases-demo"
    proc = run_cli("deliver", "verify-package", "--dest", str(dest))
    assert proc.returncode == 0, proc.stdout
    assert json.loads(proc.stdout)["ok"] is True


def test_deliver_verify_package_exits_nonzero_on_a_broken_package(tmp_path):
    proc = run_cli("deliver", "verify-package", "--dest", str(tmp_path / "missing"))
    assert proc.returncode == 1, proc.stdout
    assert json.loads(proc.stdout)["ok"] is False
