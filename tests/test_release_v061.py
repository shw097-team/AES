import hashlib
import json
import zipfile
from pathlib import Path

from aes import AMBP_REVISION, __version__
from aes.orchestration import load_profile

ROOT = Path(__file__).resolve().parents[1]


def test_v061_promotion_release_metadata():
    assert __version__ == "0.6.1"
    assert AMBP_REVISION == "2026.12.21-r7"
    profile = load_profile(ROOT)
    assert profile["release_status"] == "MAIN_PRIMARY_RELEASED_V0_6_1"
    assert profile["release_tag"] == "v0.6.1"
    assert profile["claim_status"]["formal_release"] == "RELEASED_MAIN_PRIMARY_V0_6_1"
    lock = json.loads((ROOT / "core" / "AES.lock.json").read_text(encoding="utf-8"))
    assert lock["status"] == "RELEASED_MAIN_PRIMARY_V0_6_1"
    aes = lock["components"]["AES"]
    assert aes["governance_status"] == "AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION"
    assert aes["release_status"] == "MAIN_PRIMARY_RELEASED_V0_6_1"
    assert aes["release_tag"] == "v0.6.1"
    assert lock["claim_boundaries"]["formal_release"] == "RELEASED_MAIN_PRIMARY_V0_6_1"
    assert (ROOT / "AMBP" / "OWNER-AUTHORIZATION-2026-12-21-r9.md").is_file()
    cr = (ROOT / "AMBP" / "governance" / "CR-REGISTER.md").read_text(encoding="utf-8")
    assert "CR-AES-024" in cr and "MAIN_PRIMARY_RELEASED_V0_6_1" in cr
    assert (ROOT / "RELEASE-v0.5.0.md").is_file()
    assert (ROOT / "RELEASE-v0.6.0.md").is_file()
    assert (ROOT / "RELEASE-v0.6.1.md").is_file()
    # Historical published ZIP bytes remain immutable.
    old50 = ROOT / "release" / "aes-0.5.0-plugin.zip"
    assert old50.stat().st_size == 147580
    assert hashlib.sha256(old50.read_bytes()).hexdigest() == (
        "a55bdf8e3a6d1df89b2cdcc6fd2e65b26e627addb1838def474e32ecae17d674"
    )
    old60 = ROOT / "release" / "aes-0.6.0-plugin.zip"
    assert old60.stat().st_size == 158028
    assert hashlib.sha256(old60.read_bytes()).hexdigest() == (
        "55a8052062d07b1715affbb5d84640b9e0937efabc0fa235192d72fa6c1206d0"
    )


def test_v061_plugin_package_manifest_and_zip():
    plugin_dir = ROOT / "plugin-dist" / "aes"
    manifest = json.loads((plugin_dir / "plugin.json").read_text(encoding="utf-8"))
    assert manifest["$schema"] == "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
    assert manifest["name"] == "aes" and manifest["version"] == "0.6.1"
    interface = manifest["extensions"]["com.openai"]["interface"]
    assert 0 < len(interface["shortDescription"]) <= 30
    assert isinstance(interface["capabilities"], list)
    assert "interface" not in manifest and "skills" not in manifest
    overlay = json.loads((plugin_dir / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))
    assert overlay["name"] == manifest["name"] and overlay["version"] == manifest["version"]
    skill = (plugin_dir / "skills" / "aes-workflow" / "SKILL.md").read_text(encoding="utf-8")
    assert skill.startswith("---\n") and "name: aes-workflow" in skill and "description:" in skill
    assert (plugin_dir / "scripts" / "aes_cli.py").is_file()
    assert (plugin_dir / "runtime" / "src" / "aes" / "cli.py").is_file()
    assert (plugin_dir / "runtime" / "core" / "profiles" / "aes-joint.json").is_file()
    archive = ROOT / "release" / "aes-0.6.1-plugin.zip"
    assert archive.is_file()
    with zipfile.ZipFile(archive) as zf:
        names = set(zf.namelist())
        assert "aes/plugin.json" in names
        assert "aes/.codex-plugin/plugin.json" in names
        assert "aes/skills/aes-workflow/SKILL.md" in names
        assert "aes/scripts/aes_cli.py" in names
        assert "aes/runtime/src/aes/cli.py" in names
        assert all(n == "aes/" or n.startswith("aes/") for n in names)
        assert not any("__pycache__" in n or n.endswith(".pyc") for n in names)
        assert json.loads(zf.read("aes/plugin.json"))["version"] == "0.6.1"
        assert zf.read("aes/runtime/src/aes/cee.py") == (
            ROOT / "src" / "aes" / "cee.py"
        ).read_bytes()
        assert zf.read("aes/runtime/src/aes/orchestration.py") == (
            ROOT / "src" / "aes" / "orchestration.py"
        ).read_bytes()
