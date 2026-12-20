import json
import zipfile
from pathlib import Path

from aes import AMBP_REVISION, __version__
from aes.orchestration import load_profile

ROOT = Path(__file__).resolve().parents[1]


def test_v050_promotion_release_metadata():
    assert __version__ == "0.5.0"
    assert AMBP_REVISION == "2026.12.20-r6"
    profile = load_profile(ROOT)
    assert profile["release_status"] == "MAIN_PRIMARY_RELEASED_V0_5_0"
    assert profile["release_tag"] == "v0.5.0"
    assert profile["claim_status"]["formal_release"] == "RELEASED_MAIN_PRIMARY_V0_5_0"
    lock = json.loads((ROOT / "core" / "AES.lock.json").read_text(encoding="utf-8"))
    assert lock["status"] == "RELEASED_MAIN_PRIMARY_V0_5_0"
    aes = lock["components"]["AES"]
    assert aes["governance_status"] == "AMBP_MAIN_PRIMARY_RELEASED"
    assert aes["release_status"] == "MAIN_PRIMARY_RELEASED_V0_5_0"
    assert aes["release_tag"] == "v0.5.0"
    assert lock["claim_boundaries"]["formal_release"] == "RELEASED_MAIN_PRIMARY_V0_5_0"
    assert (ROOT / "AMBP" / "OWNER-AUTHORIZATION-2026-12-20-v07.md").is_file()
    cr = (ROOT / "AMBP" / "governance" / "CR-REGISTER.md").read_text(encoding="utf-8")
    assert "CR-AES-021" in cr and "MAIN_PRIMARY_RELEASED_V0_5_0" in cr
    assert (ROOT / "RELEASE-v0.5.0.md").is_file()


def test_v050_plugin_package_manifest_and_zip():
    plugin_dir = ROOT / "plugin-dist" / "aes"
    manifest = json.loads((plugin_dir / "plugin.json").read_text(encoding="utf-8"))
    assert manifest["$schema"] == "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
    assert manifest["name"] == "aes" and manifest["version"] == "0.5.0"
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
    archive = ROOT / "release" / "aes-0.5.0-plugin.zip"
    assert archive.is_file()
    with zipfile.ZipFile(archive) as zf:
        names = set(zf.namelist())
        assert "aes/plugin.json" in names
        assert "aes/.codex-plugin/plugin.json" in names
        assert "aes/skills/aes-workflow/SKILL.md" in names
        assert "aes/scripts/aes_cli.py" in names
        assert "aes/runtime/src/aes/cli.py" in names
        assert all(n == "aes/" or n.startswith("aes/") for n in names)
