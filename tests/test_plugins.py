"""Two private plugins, four skills, same core authority as the distribution."""
import json
import zipfile
from pathlib import Path

from pa_ases.admission import check_plugin

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_SKILLS = {"blueprint-compile", "owner-intent-reconstruct", "comparative-evaluation", "fde-execute", "fde-assure", "fde-deliver", "fde-sbb", "fde-rca"}


def test_plugin_dist_is_two_plugins_with_four_skills():
    zips = sorted((ROOT / "plugin-dist").glob("*.zip"))
    assert len(zips) == 2
    core = json.loads((ROOT / "core/manifest.json").read_text(encoding="utf-8"))
    assert core["baseline"]["revision"] == "2026.12.12-local.8-engineering-r4"
    assert core["baseline"]["spec_sha256"] == (
        "7e6478148e22c85668b54757c127175940950e3c7b4f5121fd4e7a9af42bf15c")
    skills = set()
    for archive in zips:
        with zipfile.ZipFile(archive) as zf:
            names = zf.namelist()
            plugin_files = [n for n in names if n.endswith("/plugin.json")]
            assert len(plugin_files) == 1, archive
            meta = json.loads(zf.read(plugin_files[0]))
            assert meta["name"] in ("pa-ases-blueprint-compiler", "pa-ases-fde-stack")
            refs = [n for n in names if n.endswith("/references/manifest.json")]
            assert len(refs) == 1, archive
            embedded = json.loads(zf.read(refs[0]))
            assert embedded["baseline"] == core["baseline"]
            for name in names:
                if name.endswith("/SKILL.md"):
                    text = zf.read(name).decode("utf-8")
                    assert text.startswith("---"), name
                    skills.add(name.split("/skills/", 1)[1].split("/", 1)[0])
    assert skills == EXPECTED_SKILLS


def test_package_manifests_admit_against_current_core():
    for name in ("blueprint-compiler", "fde-stack"):
        result = check_plugin(ROOT, ROOT / "packages" / name)
        assert result["admitted"] is True, (name, result["errors"])


def test_plugin_payload_is_lf_normalized():
    for path in (ROOT / "plugin-dist").rglob("*"):
        if path.is_file() and path.suffix.lower() in {".md", ".json", ".yaml", ".yml"}:
            assert b"\r" not in path.read_bytes(), path
    for archive in (ROOT / "plugin-dist").glob("*.zip"):
        with zipfile.ZipFile(archive) as zf:
            for name in zf.namelist():
                if name.endswith((".md", ".json", ".yaml", ".yml")):
                    assert b"\r" not in zf.read(name), (archive.name, name)
